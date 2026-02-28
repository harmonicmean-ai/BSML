"""Decision built-in functions for ColdFusion compatibility (Phase 1 + Phase 3).

These functions test the type or validity of values, following CF's loose
typing conventions.
"""

import re
from datetime import datetime, date
from typing import Any

from bsml.builtins import register_builtin
from bsml.runtime.type_coercion import cf_to_string, cf_to_number, cf_to_bool
from bsml.runtime.cf_array import CFArray
from bsml.runtime.cf_struct import CFStruct


# ---------------------------------------------------------------------------
# Phase 1 - IsDefined
# ---------------------------------------------------------------------------


def _cf_is_defined(scope_manager: Any, name: str) -> bool:
    """CF IsDefined() - check if a variable is defined.

    Note: This function needs access to the scope manager, which is
    passed at runtime.
    """
    return scope_manager.is_defined(name)


# ---------------------------------------------------------------------------
# Type-checking functions
# ---------------------------------------------------------------------------


def _cf_is_simple_value(value: Any) -> bool:
    """CF IsSimpleValue(value) - returns True if the value is a string, number, boolean, or date."""
    return isinstance(value, (str, int, float, bool, datetime, date))


def _cf_is_numeric(value: Any) -> bool:
    """CF IsNumeric(value) - returns True if the value can be converted to a number."""
    if isinstance(value, bool):
        return True
    if isinstance(value, (int, float)):
        return True
    try:
        cf_to_number(value)
        return True
    except (ValueError, TypeError):
        return False


def _cf_is_date(value: Any) -> bool:
    """CF IsDate(value) - returns True if the value can be interpreted as a date."""
    if isinstance(value, (datetime, date)):
        return True
    s: str = cf_to_string(value).strip()
    if not s:
        return False
    # Try common date formats
    formats: list[str] = [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%d",
        "%m/%d/%Y %H:%M:%S",
        "%m/%d/%Y %H:%M",
        "%m/%d/%Y",
        "%d-%b-%Y %H:%M:%S",
        "%d-%b-%Y",
        "%b %d, %Y",
        "%B %d, %Y",
        "%Y-%m-%dT%H:%M:%S",
        "%m/%d/%y",
    ]
    for fmt in formats:
        try:
            datetime.strptime(s, fmt)
            return True
        except ValueError:
            continue
    return False


def _cf_is_array(value: Any) -> bool:
    """CF IsArray(value) - returns True if the value is a CF array or Python list."""
    return isinstance(value, (CFArray, list))


def _cf_is_struct(value: Any) -> bool:
    """CF IsStruct(value) - returns True if the value is a CF struct or Python dict."""
    return isinstance(value, (CFStruct, dict))


def _cf_is_query(value: Any) -> bool:
    """CF IsQuery(value) - returns True if the value is a CF query object.

    Checks for a 'recordcount' attribute as a duck-typing indicator of query objects.
    """
    return hasattr(value, "recordcount")


def _cf_is_boolean(value: Any) -> bool:
    """CF IsBoolean(value) - returns True if the value can be converted to a boolean."""
    try:
        cf_to_bool(value)
        return True
    except (ValueError, TypeError):
        return False


def _cf_is_valid(type_name: Any, value: Any) -> bool:
    """CF IsValid(type, value) - validate a value against a named type.

    Supported types: string, numeric, integer, date, boolean, email, url, uuid, regex, zipcode,
    telephone, creditcard, ssn.
    """
    t: str = cf_to_string(type_name).upper()
    s: str = cf_to_string(value)

    if t == "STRING":
        return isinstance(value, str) or _cf_is_simple_value(value)
    elif t == "NUMERIC":
        return _cf_is_numeric(value)
    elif t == "INTEGER":
        try:
            n: float | int = cf_to_number(value)
            return float(n) == int(n)
        except (ValueError, TypeError):
            return False
    elif t == "DATE":
        return _cf_is_date(value)
    elif t == "BOOLEAN":
        return _cf_is_boolean(value)
    elif t == "EMAIL":
        return bool(re.match(r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$", s))
    elif t == "URL":
        return bool(re.match(r"^https?://[^\s]+$", s, re.IGNORECASE))
    elif t == "UUID":
        return bool(re.match(
            r"^[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{16}$", s
        ))
    elif t == "GUID":
        return bool(re.match(
            r"^[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}$", s
        ))
    elif t == "REGEX":
        try:
            re.compile(s)
            return True
        except re.error:
            return False
    elif t == "ZIPCODE":
        return bool(re.match(r"^\d{5}(-\d{4})?$", s))
    elif t == "TELEPHONE":
        return bool(re.match(r"^[\d\s\-\(\)\+\.]{7,20}$", s))
    elif t == "CREDITCARD":
        digits: str = re.sub(r"\D", "", s)
        return len(digits) >= 13 and len(digits) <= 19
    elif t == "SSN":
        return bool(re.match(r"^\d{3}-\d{2}-\d{4}$", s))
    else:
        # Unknown type -- return False rather than error
        return False


def _cf_yes_no_format(value: Any) -> str:
    """CF YesNoFormat(value) - converts a boolean-like value to 'Yes' or 'No'."""
    return "Yes" if cf_to_bool(value) else "No"


def _cf_is_binary(value: Any) -> bool:
    """CF IsBinary(value) - returns True if the value is binary data (bytes)."""
    return isinstance(value, (bytes, bytearray))


def _cf_is_custom_function(value: Any) -> bool:
    """CF IsCustomFunction(value) - returns True if the value is a callable (UDF)."""
    return callable(value)


def _cf_is_object(value: Any) -> bool:
    """CF IsObject(value) - returns True if the value is a complex object (not a simple value)."""
    return not isinstance(value, (str, int, float, bool, type(None)))


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------


def register() -> None:
    """Register all decision built-in functions."""
    # Phase 1
    register_builtin("ISDEFINED", _cf_is_defined)

    # Phase 3 type-checking
    register_builtin("ISSIMPLEVALUE", _cf_is_simple_value)
    register_builtin("ISNUMERIC", _cf_is_numeric)
    register_builtin("ISDATE", _cf_is_date)
    register_builtin("ISARRAY", _cf_is_array)
    register_builtin("ISSTRUCT", _cf_is_struct)
    register_builtin("ISQUERY", _cf_is_query)
    register_builtin("ISBOOLEAN", _cf_is_boolean)
    register_builtin("ISVALID", _cf_is_valid)
    register_builtin("YESNOFORMAT", _cf_yes_no_format)
    register_builtin("ISBINARY", _cf_is_binary)
    register_builtin("ISCUSTOMFUNCTION", _cf_is_custom_function)
    register_builtin("ISOBJECT", _cf_is_object)
