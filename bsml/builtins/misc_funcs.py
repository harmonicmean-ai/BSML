"""Miscellaneous built-in functions for ColdFusion compatibility (Phase 1 + Phase 3).

Contains utility functions that do not fit neatly into other categories:
output, evaluation, path manipulation, temporary files, etc.
"""

import os
import tempfile
from datetime import datetime
from typing import Any

from bsml.builtins import register_builtin
from bsml.runtime.type_coercion import cf_to_string, cf_to_bool


# ---------------------------------------------------------------------------
# Phase 1 - WriteOutput and Now
# ---------------------------------------------------------------------------


def _cf_write_output(output_buffer: Any, value: Any) -> None:
    """CF WriteOutput() - write directly to the output buffer.

    Note: This needs the output buffer passed at runtime.
    """
    output_buffer.write_raw(cf_to_string(value))


def _cf_now() -> datetime:
    """CF Now() - returns the current date/time."""
    return datetime.now()


# ---------------------------------------------------------------------------
# Evaluation functions
# ---------------------------------------------------------------------------


def _cf_evaluate(expression: Any) -> Any:
    """CF Evaluate(string) - evaluate a string expression.

    Simplified implementation: handles simple variable names and literal values.
    Full expression evaluation would require the BSML expression parser.
    """
    s: str = cf_to_string(expression).strip()
    # Try numeric literal
    try:
        if "." in s:
            return float(s)
        return int(s)
    except ValueError:
        pass
    # Try boolean
    upper: str = s.upper()
    if upper == "TRUE":
        return True
    if upper == "FALSE":
        return False
    # Try string literal (quoted)
    if (s.startswith('"') and s.endswith('"')) or (s.startswith("'") and s.endswith("'")):
        return s[1:-1]
    # Return as-is (the runtime interpreter would normally handle variable resolution)
    return s


def _cf_iif(condition: Any, true_expr: Any, false_expr: Any) -> Any:
    """CF IIF(condition, true_expression, false_expression) - inline if.

    Evaluates condition as boolean, then evaluates and returns one of the two expressions.
    In simplified mode, the expressions are returned as-is rather than evaluated.
    """
    if cf_to_bool(condition):
        return _cf_evaluate(true_expr)
    return _cf_evaluate(false_expr)


def _cf_de(value: Any) -> str:
    """CF DE(string) - 'Delay Evaluation'. Returns the string wrapped for use with IIF/Evaluate.

    In CF, DE() wraps a string so that IIF treats it as a literal string
    rather than evaluating it as an expression.
    """
    return cf_to_string(value)


def _cf_set_variable(name: Any, value: Any) -> Any:
    """CF SetVariable(name, value) - set a variable by name. Returns the value.

    Note: In a full runtime, this would interact with the scope manager.
    This simplified version just returns the value.
    """
    return value


# ---------------------------------------------------------------------------
# Temp file / directory functions
# ---------------------------------------------------------------------------


def _cf_get_temp_file(directory: Any, prefix: Any = "tmp") -> str:
    """CF GetTempFile(directory, prefix) - create a temporary file and return its path."""
    d: str = cf_to_string(directory)
    p: str = cf_to_string(prefix)
    fd: int
    path: str
    fd, path = tempfile.mkstemp(prefix=p, dir=d if d else None)
    os.close(fd)
    return path


def _cf_get_temp_directory() -> str:
    """CF GetTempDirectory() - returns the system temporary directory path."""
    path: str = tempfile.gettempdir()
    if not path.endswith(os.sep):
        path += os.sep
    return path


# ---------------------------------------------------------------------------
# Path manipulation functions
# ---------------------------------------------------------------------------


def _cf_expand_path(path: Any) -> str:
    """CF ExpandPath(relative_path) - expand a relative path to an absolute path."""
    p: str = cf_to_string(path)
    return os.path.abspath(p)


def _cf_get_directory_from_path(path: Any) -> str:
    """CF GetDirectoryFromPath(path) - extract the directory portion of a file path."""
    p: str = cf_to_string(path)
    directory: str = os.path.dirname(p)
    if directory and not directory.endswith(os.sep):
        directory += os.sep
    return directory


def _cf_get_file_from_path(path: Any) -> str:
    """CF GetFileFromPath(path) - extract the filename portion of a file path."""
    p: str = cf_to_string(path)
    return os.path.basename(p)


# ---------------------------------------------------------------------------
# UUID and Hash (convenience registrations; canonical implementations in conversion_funcs)
# ---------------------------------------------------------------------------


def _cf_create_uuid() -> str:
    """CF CreateUUID() - delegates to conversion_funcs canonical implementation."""
    from bsml.builtins.conversion_funcs import _cf_create_uuid as _conv_create_uuid
    return _conv_create_uuid()


def _cf_hash(value: Any, algorithm: Any = "MD5", encoding: Any = "utf-8") -> str:
    """CF Hash(string[, algorithm][, encoding]) - delegates to conversion_funcs canonical implementation."""
    from bsml.builtins.conversion_funcs import _cf_hash as _conv_hash
    return _conv_hash(value, algorithm, encoding)


# ---------------------------------------------------------------------------
# GetMetaData
# ---------------------------------------------------------------------------


def _cf_get_meta_data(value: Any) -> dict[str, Any]:
    """CF GetMetaData(object) - returns metadata about an object.

    Returns a dictionary with type information and available attributes.
    """
    meta: dict[str, Any] = {
        "TYPE": type(value).__name__,
    }
    if hasattr(value, "__dict__"):
        meta["PROPERTIES"] = list(value.__dict__.keys())
    return meta


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------


def register() -> None:
    """Register all miscellaneous built-in functions."""
    # Phase 1
    register_builtin("WRITEOUTPUT", _cf_write_output)
    register_builtin("NOW", _cf_now)

    # Evaluation
    register_builtin("EVALUATE", _cf_evaluate)
    register_builtin("IIF", _cf_iif)
    register_builtin("DE", _cf_de)
    register_builtin("SETVARIABLE", _cf_set_variable)

    # Temp file / directory
    register_builtin("GETTEMPFILE", _cf_get_temp_file)
    register_builtin("GETTEMPDIRECTORY", _cf_get_temp_directory)

    # Path manipulation
    register_builtin("EXPANDPATH", _cf_expand_path)
    register_builtin("GETDIRECTORYFROMPATH", _cf_get_directory_from_path)
    register_builtin("GETFILEFROMPATH", _cf_get_file_from_path)

    # UUID and Hash
    register_builtin("CREATEUUID", _cf_create_uuid)
    register_builtin("HASH", _cf_hash)

    # Metadata
    register_builtin("GETMETADATA", _cf_get_meta_data)
