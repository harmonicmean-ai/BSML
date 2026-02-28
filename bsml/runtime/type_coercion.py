"""CF type coercion rules.

ColdFusion is loosely typed -- values are automatically converted between
types in comparisons, arithmetic, and function calls.  This module
centralizes that behavior so the rest of the runtime can call a single set
of functions.
"""

from __future__ import annotations

import math
from typing import Any


# ---- Boolean coercion ----

_BOOL_TRUE_STRINGS: frozenset[str] = frozenset({"TRUE", "YES", "1"})
_BOOL_FALSE_STRINGS: frozenset[str] = frozenset({"FALSE", "NO", "0"})


def cf_to_bool(value: Any) -> bool:
    """Convert a CF value to a Python bool using CF rules.

    CF truthiness:
    - true/yes/1 (case-insensitive strings) -> True
    - false/no/0 -> False
    - Non-zero numbers -> True, zero -> False
    - Boolean Python values pass through
    - Empty string -> False
    - Other strings -> attempt numeric conversion
    """
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value != 0
    if isinstance(value, str):
        upper: str = value.strip().upper()
        if upper in _BOOL_TRUE_STRINGS:
            return True
        if upper in _BOOL_FALSE_STRINGS:
            return False
        # Try numeric conversion
        try:
            return float(value) != 0
        except (ValueError, TypeError):
            pass
        if upper == "":
            return False
        raise ValueError(f"Cannot convert '{value}' to boolean")
    if value is None:
        return False
    # CF treats existing objects as truthy
    return True


# ---- Numeric coercion ----


def cf_to_number(value: Any) -> float | int:
    """Convert a CF value to a number.

    CF rules: empty string -> 0, boolean true -> 1, false -> 0,
    strings parsed as numbers.
    """
    if isinstance(value, bool):
        return 1 if value else 0
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return value
    if isinstance(value, str):
        stripped: str = value.strip()
        if stripped == "":
            return 0
        upper: str = stripped.upper()
        if upper in _BOOL_TRUE_STRINGS:
            return 1
        if upper in _BOOL_FALSE_STRINGS:
            return 0
        try:
            if "." in stripped:
                return float(stripped)
            return int(stripped)
        except ValueError:
            raise ValueError(f"Cannot convert '{value}' to number")
    if value is None:
        return 0
    raise ValueError(f"Cannot convert '{value}' to number")


# ---- String coercion ----


def cf_to_string(value: Any) -> str:
    """Convert a CF value to a string."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float):
        if value == int(value) and not math.isinf(value):
            return str(int(value))
        return str(value)
    if value is None:
        return ""
    return str(value)


# ---- Comparison functions ----


def _both_numeric(a: Any, b: Any) -> tuple[float | int, float | int] | None:
    """Try to convert both operands to numbers. Return None if either fails."""
    try:
        na: float | int = cf_to_number(a)
        nb: float | int = cf_to_number(b)
        return (na, nb)
    except (ValueError, TypeError):
        return None


def cf_compare_eq(a: Any, b: Any) -> bool:
    """CF EQ comparison (case-insensitive for strings, numeric if possible).

    CF quirk: '' EQ 0 is true (both coerce to 0).
    """
    # Try numeric comparison first
    nums = _both_numeric(a, b)
    if nums is not None:
        return nums[0] == nums[1]
    # Fall back to case-insensitive string comparison
    return cf_to_string(a).upper() == cf_to_string(b).upper()


def cf_compare_neq(a: Any, b: Any) -> bool:
    """CF NEQ comparison."""
    return not cf_compare_eq(a, b)


def cf_compare_gt(a: Any, b: Any) -> bool:
    """CF GT comparison."""
    nums = _both_numeric(a, b)
    if nums is not None:
        return nums[0] > nums[1]
    return cf_to_string(a).upper() > cf_to_string(b).upper()


def cf_compare_gte(a: Any, b: Any) -> bool:
    """CF GTE comparison."""
    nums = _both_numeric(a, b)
    if nums is not None:
        return nums[0] >= nums[1]
    return cf_to_string(a).upper() >= cf_to_string(b).upper()


def cf_compare_lt(a: Any, b: Any) -> bool:
    """CF LT comparison."""
    nums = _both_numeric(a, b)
    if nums is not None:
        return nums[0] < nums[1]
    return cf_to_string(a).upper() < cf_to_string(b).upper()


def cf_compare_lte(a: Any, b: Any) -> bool:
    """CF LTE comparison."""
    nums = _both_numeric(a, b)
    if nums is not None:
        return nums[0] <= nums[1]
    return cf_to_string(a).upper() <= cf_to_string(b).upper()


def cf_contains(a: Any, b: Any) -> bool:
    """CF CONTAINS: true if string a contains string b (case-insensitive)."""
    return cf_to_string(b).upper() in cf_to_string(a).upper()


def cf_does_not_contain(a: Any, b: Any) -> bool:
    """CF DOES NOT CONTAIN."""
    return not cf_contains(a, b)


# ---- Arithmetic helpers ----


def cf_add(a: Any, b: Any) -> float | int:
    """CF addition with type coercion."""
    return cf_to_number(a) + cf_to_number(b)


def cf_subtract(a: Any, b: Any) -> float | int:
    """CF subtraction with type coercion."""
    return cf_to_number(a) - cf_to_number(b)


def cf_multiply(a: Any, b: Any) -> float | int:
    """CF multiplication with type coercion."""
    return cf_to_number(a) * cf_to_number(b)


def cf_divide(a: Any, b: Any) -> float:
    """CF division with type coercion."""
    return cf_to_number(a) / cf_to_number(b)


def cf_int_divide(a: Any, b: Any) -> int:
    """CF integer division (\\) with type coercion."""
    return int(cf_to_number(a)) // int(cf_to_number(b))


def cf_mod(a: Any, b: Any) -> float | int:
    """CF MOD with type coercion."""
    return cf_to_number(a) % cf_to_number(b)


def cf_negate(a: Any) -> float | int:
    """CF unary negation."""
    return -cf_to_number(a)


def cf_concat(a: Any, b: Any) -> str:
    """CF string concatenation (&)."""
    return cf_to_string(a) + cf_to_string(b)


def cf_power(a: Any, b: Any) -> float:
    """CF exponentiation (^)."""
    return cf_to_number(a) ** cf_to_number(b)
