"""HTTP client service for BSML.

Implements <cfhttp> functionality, providing HTTP request execution
with support for query parameters, form fields, file uploads,
custom headers, basic authentication, SSL, and timeouts.

The ``requests`` library is imported lazily because it is an
optional dependency.
"""

from __future__ import annotations

import logging
from typing import Any, BinaryIO

from bsml.runtime.cf_struct import CFStruct

logger: logging.Logger = logging.getLogger(__name__)

# Lazily-loaded reference to the ``requests`` module.
_requests_module: Any = None

# HTTP methods supported by <cfhttp>.
SUPPORTED_METHODS: set[str] = {"GET", "POST", "PUT", "DELETE", "HEAD", "OPTIONS"}


def _get_requests() -> Any:
    """Lazily import and return the ``requests`` module.

    Raises ImportError with a helpful message if the library is not
    installed.
    """
    global _requests_module
    if _requests_module is None:
        try:
            import requests as _req
            _requests_module = _req
        except ImportError:
            raise ImportError(
                "The 'requests' package is required for <cfhttp> support. "
                "Install it with: pip install requests"
            )
    return _requests_module


def _build_result(
    file_content: str = "",
    status_code: str = "0",
    mime_type: str = "",
    raw_header: str = "",
    response_header: CFStruct | None = None,
    error_detail: str = "",
) -> CFStruct:
    """Create the CF-standard result struct returned by <cfhttp>.

    Keys are stored in uppercase by CFStruct, matching ColdFusion
    conventions: FILECONTENT, STATUSCODE, MIMETYPE, HEADER,
    RESPONSEHEADER, ERRORDETAIL.
    """
    result: CFStruct = CFStruct()
    result["FILECONTENT"] = file_content
    result["STATUSCODE"] = status_code
    result["MIMETYPE"] = mime_type
    result["HEADER"] = raw_header
    result["RESPONSEHEADER"] = response_header if response_header is not None else CFStruct()
    result["ERRORDETAIL"] = error_detail
    return result


class HttpService:
    """HTTP client service emulating ColdFusion's <cfhttp> tag.

    Each call to :meth:`execute` performs a single HTTP request and
    returns a ``CFStruct`` whose keys mirror the ColdFusion ``cfhttp``
    result variable.
    """

    def execute(
        self,
        method: str,
        url: str,
        params: dict[str, str] | None = None,
        headers: dict[str, str] | None = None,
        body: str | bytes | None = None,
        files: dict[str, tuple[str, BinaryIO, str]] | None = None,
        username: str | None = None,
        password: str | None = None,
        timeout: float | None = None,
        charset: str = "utf-8",
    ) -> CFStruct:
        """Execute an HTTP request and return a CF-compatible result struct.

        Parameters
        ----------
        method:
            HTTP method (GET, POST, PUT, DELETE, HEAD, OPTIONS).
        url:
            The target URL.
        params:
            Query-string parameters appended to the URL.
        headers:
            Additional HTTP headers to send with the request.
        body:
            Raw request body (used when *files* is ``None``).
        files:
            Multipart file uploads as expected by ``requests``.  Each
            value is a ``(filename, file_object, content_type)`` tuple.
        username:
            Username for HTTP Basic authentication.
        password:
            Password for HTTP Basic authentication.
        timeout:
            Request timeout in seconds.
        charset:
            Character set used to decode the response body.  Defaults
            to ``"utf-8"``.

        Returns
        -------
        CFStruct
            A struct with keys FILECONTENT, STATUSCODE, MIMETYPE,
            HEADER, RESPONSEHEADER, and ERRORDETAIL.
        """
        requests = _get_requests()

        method_upper: str = method.upper()
        if method_upper not in SUPPORTED_METHODS:
            return _build_result(
                error_detail=f"Unsupported HTTP method: {method}",
                status_code="Connection Failure",
            )

        # Build optional basic-auth tuple.
        auth: tuple[str, str] | None = None
        if username is not None:
            auth = (username, password or "")

        try:
            response = requests.request(
                method=method_upper,
                url=url,
                params=params,
                headers=headers,
                data=body if files is None else None,
                files=files,
                auth=auth,
                timeout=timeout,
                verify=True,
            )
        except requests.exceptions.ConnectionError as e:
            logger.error("HTTP connection error: %s: %s", type(e).__name__, str(e))
            return _build_result(
                error_detail=f"Connection Failure. {type(e).__name__}: {str(e)}",
                status_code="Connection Failure",
            )
        except requests.exceptions.Timeout as e:
            logger.error("HTTP timeout: %s: %s", type(e).__name__, str(e))
            return _build_result(
                error_detail=f"Connection Failure. {type(e).__name__}: {str(e)}",
                status_code="Connection Failure",
            )
        except requests.exceptions.RequestException as e:
            logger.error("HTTP request error: %s: %s", type(e).__name__, str(e))
            return _build_result(
                error_detail=f"Connection Failure. {type(e).__name__}: {str(e)}",
                status_code="Connection Failure",
            )

        # ----- Decode response body -----
        file_content: str
        try:
            response.encoding = charset
            file_content = response.text
        except (UnicodeDecodeError, LookupError) as e:
            logger.warning("Charset decode issue (%s), falling back to latin-1: %s: %s",
                           charset, type(e).__name__, str(e))
            response.encoding = "latin-1"
            file_content = response.text

        # ----- Status code (CF format: "200 OK") -----
        status_code: str = f"{response.status_code} {response.reason}"

        # ----- MIME type -----
        content_type: str = response.headers.get("Content-Type", "")
        mime_type: str = content_type.split(";")[0].strip() if content_type else ""

        # ----- Raw headers as a single string (CF HEADER key) -----
        raw_header_lines: list[str] = []
        # Include the HTTP status line.
        http_version: str = "HTTP/1.1"
        raw_header_lines.append(f"{http_version} {response.status_code} {response.reason}")
        for hdr_name, hdr_value in response.headers.items():
            raw_header_lines.append(f"{hdr_name}: {hdr_value}")
        raw_header: str = "\r\n".join(raw_header_lines)

        # ----- Individual response headers as a CFStruct -----
        response_header: CFStruct = CFStruct()
        for hdr_name, hdr_value in response.headers.items():
            response_header[hdr_name] = hdr_value

        return _build_result(
            file_content=file_content,
            status_code=status_code,
            mime_type=mime_type,
            raw_header=raw_header,
            response_header=response_header,
            error_detail="",
        )
