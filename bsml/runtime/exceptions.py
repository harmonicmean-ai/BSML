"""BSML runtime exceptions.

These exceptions control flow during template rendering.
"""


class BSMLError(Exception):
    """Base exception for all BSML errors."""
    pass


class CFAbort(BSMLError):
    """Raised by <cfabort> to stop template processing."""

    def __init__(self, show_error: str | None = None):
        self.show_error: str | None = show_error
        super().__init__(show_error or "cfabort")


class CFExit(BSMLError):
    """Raised by <cfexit> to exit a custom tag or template."""

    def __init__(self, method: str = "exittemplate"):
        self.method: str = method
        super().__init__(f"cfexit: {method}")


class CFLocation(BSMLError):
    """Raised by <cflocation> to redirect to a URL."""

    def __init__(self, url: str, status_code: int = 302):
        self.url: str = url
        self.status_code: int = status_code
        super().__init__(f"cflocation: {url}")


class UndefinedVariableError(BSMLError):
    """Raised when an undefined variable is accessed."""

    def __init__(self, name: str):
        self.name: str = name
        super().__init__(f"Undefined variable: {name}")


class CFThrowError(BSMLError):
    """Raised by <cfthrow>."""

    def __init__(self, message: str = "", throw_type: str = "Application",
                 detail: str = "", error_code: str = ""):
        self.cf_message: str = message
        self.throw_type: str = throw_type
        self.detail: str = detail
        self.error_code: str = error_code
        super().__init__(message)


class TranspileError(BSMLError):
    """Error during transpilation (compile-time)."""

    def __init__(self, message: str, line: int = 0, col: int = 0):
        self.line: int = line
        self.col: int = col
        super().__init__(f"Line {line}, Col {col}: {message}" if line else message)


class ParseError(BSMLError):
    """Error during CFML parsing."""

    def __init__(self, message: str, line: int = 0, col: int = 0):
        self.line: int = line
        self.col: int = col
        super().__init__(f"Line {line}, Col {col}: {message}" if line else message)
