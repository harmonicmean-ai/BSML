"""Email service for BSML.

Handles sending emails via configurable backends for the <cfmail> tag.
Supports attachments (<cfmailparam>), custom headers, and MIME multipart
messages (<cfmailpart>) with both plain-text and HTML parts.
"""

from __future__ import annotations

import logging
import mimetypes
import os
import smtplib
from pathlib import Path
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Any

from bsml.runtime.exceptions import BSMLError

logger: logging.Logger = logging.getLogger(__name__)


class EmailError(BSMLError):
    """Raised when an email operation fails."""
    pass


@dataclass
class EmailAttachment:
    """A single file attachment for an email message."""

    filename: str
    content: bytes
    mimetype: str = "application/octet-stream"


@dataclass
class EmailMessage:
    """Data class representing an email to be sent.

    Maps to the attributes available on <cfmail>, <cfmailparam>,
    and <cfmailpart> tags in CFML.
    """

    to: list[str]
    from_addr: str
    subject: str = ""
    body_text: str = ""
    body_html: str = ""
    attachments: list[EmailAttachment] = field(default_factory=list)
    custom_headers: dict[str, str] = field(default_factory=dict)
    cc: list[str] = field(default_factory=list)
    bcc: list[str] = field(default_factory=list)
    reply_to: str = ""

    def build_mime(self) -> MIMEMultipart:
        """Build a complete MIME message from this EmailMessage."""
        msg: MIMEMultipart = MIMEMultipart("mixed")

        msg["From"] = self.from_addr
        msg["To"] = ", ".join(self.to)
        msg["Subject"] = self.subject

        if self.cc:
            msg["Cc"] = ", ".join(self.cc)

        if self.reply_to:
            msg["Reply-To"] = self.reply_to

        for header_name, header_value in self.custom_headers.items():
            msg[header_name] = header_value

        # If both text and html bodies are present, wrap them in a
        # multipart/alternative part so mail clients can pick the best
        # representation.  This mirrors <cfmailpart> behaviour.
        has_text: bool = bool(self.body_text)
        has_html: bool = bool(self.body_html)

        if has_text and has_html:
            alternative: MIMEMultipart = MIMEMultipart("alternative")
            alternative.attach(MIMEText(self.body_text, "plain", "utf-8"))
            alternative.attach(MIMEText(self.body_html, "html", "utf-8"))
            msg.attach(alternative)
        elif has_html:
            msg.attach(MIMEText(self.body_html, "html", "utf-8"))
        elif has_text:
            msg.attach(MIMEText(self.body_text, "plain", "utf-8"))

        for att in self.attachments:
            mime_part: MIMEApplication = MIMEApplication(
                att.content, Name=att.filename
            )
            mime_part["Content-Disposition"] = (
                f"attachment; filename=\"{att.filename}\""
            )
            if att.mimetype and att.mimetype != "application/octet-stream":
                mime_part.set_type(att.mimetype)
            msg.attach(mime_part)

        return msg

    def all_recipients(self) -> list[str]:
        """Return the full list of recipients (to + cc + bcc)."""
        return self.to + self.cc + self.bcc


class EmailBackend(ABC):
    """Abstract base class for email sending backends.

    Concrete implementations must override the ``send`` method.
    """

    @abstractmethod
    def send(self, message: EmailMessage) -> None:
        """Send a single email message.

        Raises ``EmailError`` on failure.
        """
        ...


class SMTPBackend(EmailBackend):
    """Send email via SMTP using Python's smtplib."""

    def __init__(
        self,
        host: str = "localhost",
        port: int = 587,
        username: str = "",
        password: str = "",
        use_tls: bool = True,
    ) -> None:
        self.host: str = host
        self.port: int = port
        self.username: str = username
        self.password: str = password
        self.use_tls: bool = use_tls

    def send(self, message: EmailMessage) -> None:
        """Send *message* through the configured SMTP server."""
        mime_msg: MIMEMultipart = message.build_mime()
        recipients: list[str] = message.all_recipients()

        try:
            server: smtplib.SMTP = smtplib.SMTP(self.host, self.port)
            try:
                if self.use_tls:
                    server.starttls()
                if self.username:
                    server.login(self.username, self.password)
                server.sendmail(message.from_addr, recipients, mime_msg.as_string())
            finally:
                server.quit()
        except Exception as e:
            logger.error("Failed to send email via SMTP: %s: %s", type(e).__name__, str(e))
            raise EmailError(
                f"SMTP send failed: {type(e).__name__}: {str(e)}"
            ) from e


class EmailService:
    """High-level email dispatcher used by transpiled <cfmail> code.

    Reads the ``[email]`` section of the application configuration and
    creates the appropriate ``EmailBackend``.
    """

    # Registry of backend names to factory callables.
    _BACKEND_REGISTRY: dict[str, type[EmailBackend]] = {
        "smtp": SMTPBackend,
    }

    def __init__(self, config: dict[str, Any]) -> None:
        self._config: dict[str, Any] = config
        self._backend: EmailBackend = self._create_backend(config)

    @classmethod
    def register_backend(cls, name: str, backend_cls: type[EmailBackend]) -> None:
        """Register a custom email backend (e.g. SendGrid, SES, Mailgun)."""
        cls._BACKEND_REGISTRY[name] = backend_cls

    def _create_backend(self, config: dict[str, Any]) -> EmailBackend:
        """Instantiate the backend specified in *config*."""
        backend_name: str = config.get("backend", "smtp")
        backend_cls: type[EmailBackend] | None = self._BACKEND_REGISTRY.get(backend_name)
        if backend_cls is None:
            raise EmailError(
                f"Unknown email backend: {backend_name}. "
                f"Registered backends: {', '.join(self._BACKEND_REGISTRY.keys())}"
            )

        if backend_cls is SMTPBackend:
            return SMTPBackend(
                host=config.get("host", "localhost"),
                port=int(config.get("port", 587)),
                username=self._resolve_env(config.get("username", "")),
                password=self._resolve_env(config.get("password", "")),
                use_tls=bool(config.get("use_tls", True)),
            )

        # For third-party backends, pass the entire config dict so they
        # can pull whatever keys they need.
        return backend_cls(**config)  # type: ignore[call-arg]

    @staticmethod
    def _resolve_env(value: str) -> str:
        """Resolve ``env:VAR_NAME`` references to environment variables.

        Plain strings are returned unchanged.  This mirrors the convention
        used in ``retro_fusion.toml`` for secret values.
        """
        if isinstance(value, str) and value.startswith("env:"):
            var_name: str = value[4:]
            resolved: str | None = os.environ.get(var_name)
            if resolved is None:
                logger.warning(
                    "Environment variable %s referenced in email config is not set",
                    var_name,
                )
                return ""
            return resolved
        return str(value)

    @property
    def default_from(self) -> str:
        """Return the default *from* address from configuration."""
        return str(self._config.get("from_default", ""))

    def send(self, message: EmailMessage) -> None:
        """Send an ``EmailMessage`` through the configured backend.

        If *message.from_addr* is empty, the configured ``from_default``
        address is used.
        """
        if not message.from_addr:
            default: str = self.default_from
            if not default:
                raise EmailError(
                    "No from address specified and no from_default configured"
                )
            message.from_addr = default

        if not message.to:
            raise EmailError("No recipients specified")

        logger.debug(
            "Sending email to=%s subject=%s via %s",
            message.to,
            message.subject,
            type(self._backend).__name__,
        )
        self._backend.send(message)

    def send_simple(
        self,
        to: str | list[str],
        subject: str,
        body: str,
        from_addr: str = "",
        body_type: str = "text",
        cc: str | list[str] = "",
        bcc: str | list[str] = "",
    ) -> None:
        """Convenience wrapper that mirrors common <cfmail> attribute usage.

        Parameters
        ----------
        to:
            Single address or list of addresses.
        subject:
            Email subject line.
        body:
            The message body.
        from_addr:
            Sender address.  Falls back to ``from_default`` in config.
        body_type:
            ``"text"`` or ``"html"``.
        cc:
            Carbon-copy recipients.
        bcc:
            Blind-carbon-copy recipients.
        """
        to_list: list[str] = [to] if isinstance(to, str) else list(to)
        cc_list: list[str] = [cc] if isinstance(cc, str) and cc else (list(cc) if cc else [])
        bcc_list: list[str] = [bcc] if isinstance(bcc, str) and bcc else (list(bcc) if bcc else [])

        message: EmailMessage = EmailMessage(
            to=to_list,
            from_addr=from_addr,
            subject=subject,
            body_text=body if body_type == "text" else "",
            body_html=body if body_type == "html" else "",
            cc=cc_list,
            bcc=bcc_list,
        )
        self.send(message)


def attachment_from_file(filepath: str, filename: str = "") -> EmailAttachment:
    """Helper to create an ``EmailAttachment`` from a file on disk.

    Corresponds to ``<cfmailparam file="...">`` usage.
    """
    path: Path = Path(filepath)
    if not filename:
        filename = path.name

    mimetype: str | None
    mimetype, _ = mimetypes.guess_type(filepath)
    if mimetype is None:
        mimetype = "application/octet-stream"

    content: bytes = path.read_bytes()
    return EmailAttachment(filename=filename, content=content, mimetype=mimetype)
