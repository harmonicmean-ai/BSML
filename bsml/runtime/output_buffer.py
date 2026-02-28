"""Output buffer for BSML template rendering.

Collects HTML/text output during template execution, with optional
auto-escaping and suppress mode for <cfsilent>.
"""

from __future__ import annotations

import html
from io import StringIO
from typing import Any

from bsml.runtime.type_coercion import cf_to_string


class OutputBuffer:
    """Collects output during template rendering."""

    def __init__(self):
        self._buffer: StringIO = StringIO()
        self._suppress_depth: int = 0
        self._capture_stack: list[StringIO] = []

    def write(self, content: Any) -> None:
        """Write content to the buffer.

        ColdFusion does NOT auto-escape ``#...#`` expressions, so this
        behaves identically to :meth:`write_raw` for CF compatibility.
        Use :meth:`write_escaped` when explicit escaping is desired.
        """
        if self._suppress_depth > 0 and not self._capture_stack:
            return
        self._active_buffer().write(cf_to_string(content))

    def write_escaped(self, content: Any) -> None:
        """Write HTML-escaped content to the buffer."""
        if self._suppress_depth > 0 and not self._capture_stack:
            return
        text: str = self.escape(cf_to_string(content))
        self._active_buffer().write(text)

    def write_raw(self, content: Any) -> None:
        """Write raw content without escaping."""
        if self._suppress_depth > 0 and not self._capture_stack:
            return
        self._active_buffer().write(cf_to_string(content))

    def escape(self, text: str) -> str:
        """HTML-escape a string."""
        return html.escape(text, quote=True)

    def get_output(self) -> str:
        """Return all accumulated output."""
        return self._buffer.getvalue()

    def clear(self) -> None:
        """Clear the buffer."""
        self._buffer = StringIO()

    # ---- Suppress mode (<cfsilent>) ----

    def push_suppress(self) -> None:
        """Enter suppress mode -- output is discarded."""
        self._suppress_depth += 1

    def pop_suppress(self) -> None:
        """Leave suppress mode."""
        if self._suppress_depth > 0:
            self._suppress_depth -= 1

    @property
    def suppressed(self) -> bool:
        """True if output is currently suppressed."""
        return self._suppress_depth > 0

    # ---- Capture stack (<cfsavecontent>) ----

    def push_capture(self) -> None:
        """Start capturing output to a separate buffer."""
        self._capture_stack.append(StringIO())

    def pop_capture(self) -> str:
        """Stop capturing and return the captured output."""
        if not self._capture_stack:
            raise RuntimeError("No active capture to pop")
        return self._capture_stack.pop().getvalue()

    def _active_buffer(self) -> StringIO:
        """Return the current target buffer."""
        if self._capture_stack:
            return self._capture_stack[-1]
        return self._buffer
