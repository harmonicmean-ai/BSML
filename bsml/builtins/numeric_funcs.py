"""Numeric built-in functions for ColdFusion compatibility (Phase 1 + Phase 3)."""

import math
import random
from typing import Any

from bsml.builtins import register_builtin
from bsml.runtime.type_coercion import cf_to_number, cf_to_string


# ---------------------------------------------------------------------------
# Val (Phase 1 - extracts leading numeric portion)
# ---------------------------------------------------------------------------


def _cf_val(value: Any) -> int | float:
    """CF Val() - extracts numeric value from string. Returns 0 if not numeric."""
    if isinstance(value, (int, float)):
        return value
    s: str = str(value).strip()
    if s == "":
        return 0
    # CF Val extracts the leading numeric portion
    num_str: str = ""
    for i, ch in enumerate(s):
        if ch in "0123456789":
            num_str += ch
        elif ch == "." and "." not in num_str:
            num_str += ch
        elif ch in "+-" and i == 0:
            num_str += ch
        else:
            break
    if num_str in ("", "+", "-", "."):
        return 0
    try:
        if "." in num_str:
            return float(num_str)
        return int(num_str)
    except ValueError:
        return 0


# ---------------------------------------------------------------------------
# Basic math functions
# ---------------------------------------------------------------------------


def _cf_abs(value: Any) -> int | float:
    """CF Abs(number) - returns absolute value."""
    return abs(cf_to_number(value))


def _cf_ceiling(value: Any) -> int:
    """CF Ceiling(number) - rounds up to the nearest integer."""
    return math.ceil(cf_to_number(value))


def _cf_floor(value: Any) -> int:
    """CF Floor(number) - rounds down to the nearest integer."""
    return math.floor(cf_to_number(value))


def _cf_round(value: Any, precision: Any = 0) -> int | float:
    """CF Round(number[, precision]) - rounds to nearest integer or given decimal places."""
    n: float | int = cf_to_number(value)
    p: int = int(cf_to_number(precision))
    if p == 0:
        return round(n)
    return round(n, p)


def _cf_int(value: Any) -> int:
    """CF Int(number) - returns the closest integer smaller than the number (truncates toward negative infinity)."""
    return math.floor(cf_to_number(value))


def _cf_fix(value: Any) -> int:
    """CF Fix(number) - truncates toward zero (unlike Int which truncates toward -infinity)."""
    n: float | int = cf_to_number(value)
    return int(math.trunc(n))


def _cf_max(value1: Any, value2: Any) -> int | float:
    """CF Max(number1, number2) - returns the larger of two values."""
    return max(cf_to_number(value1), cf_to_number(value2))


def _cf_min(value1: Any, value2: Any) -> int | float:
    """CF Min(number1, number2) - returns the smaller of two values."""
    return min(cf_to_number(value1), cf_to_number(value2))


def _cf_sgn(value: Any) -> int:
    """CF Sgn(number) - returns the sign: -1, 0, or 1."""
    n: float | int = cf_to_number(value)
    if n > 0:
        return 1
    elif n < 0:
        return -1
    return 0


# ---------------------------------------------------------------------------
# Random number functions
# ---------------------------------------------------------------------------


def _cf_rand() -> float:
    """CF Rand() - returns a random decimal between 0 and 1."""
    return random.random()


def _cf_rand_range(low: Any, high: Any) -> int:
    """CF RandRange(low, high) - returns a random integer between low and high (inclusive)."""
    lo: int = int(cf_to_number(low))
    hi: int = int(cf_to_number(high))
    return random.randint(lo, hi)


def _cf_randomize(seed: Any) -> None:
    """CF Randomize(seed) - seeds the random number generator."""
    random.seed(int(cf_to_number(seed)))


# ---------------------------------------------------------------------------
# Advanced math functions
# ---------------------------------------------------------------------------


def _cf_sqr(value: Any) -> float:
    """CF Sqr(number) - returns the square root."""
    n: float | int = cf_to_number(value)
    if n < 0:
        raise ValueError("Sqr(): cannot take square root of negative number")
    return math.sqrt(n)


def _cf_log(value: Any) -> float:
    """CF Log(number) - returns the natural logarithm (base e)."""
    n: float | int = cf_to_number(value)
    if n <= 0:
        raise ValueError("Log(): argument must be positive")
    return math.log(n)


def _cf_log10(value: Any) -> float:
    """CF Log10(number) - returns the base-10 logarithm."""
    n: float | int = cf_to_number(value)
    if n <= 0:
        raise ValueError("Log10(): argument must be positive")
    return math.log10(n)


def _cf_exp(value: Any) -> float:
    """CF Exp(number) - returns e raised to the given power."""
    return math.exp(cf_to_number(value))


def _cf_pi() -> float:
    """CF Pi() - returns the value of Pi."""
    return math.pi


# ---------------------------------------------------------------------------
# Number formatting functions
# ---------------------------------------------------------------------------


def _cf_number_format(number: Any, mask: Any = "") -> str:
    """CF NumberFormat(number[, mask]) - formats a number according to a mask.

    Supported mask characters:
      _ (underscore) = digit placeholder (space if no digit)
      9 = digit placeholder (same as _)
      0 = digit placeholder (zero if no digit)
      . = decimal point
      , = thousands separator
      + = plus/minus sign
      - = minus sign (only for negatives)
      ( ) = parentheses for negatives
      $ = dollar sign
      L = left-justify
      C = center
    """
    n: float | int = cf_to_number(number)
    m: str = cf_to_string(mask)
    if m == "":
        # Default: no mask, just return the number with commas
        if isinstance(n, float) and n != int(n):
            return f"{n:,.2f}"
        return f"{int(n):,}"

    # Simple mask handling for common patterns
    negative: bool = n < 0
    n = abs(n)

    # Count decimal places in mask
    decimal_places: int = 0
    if "." in m:
        decimal_part: str = m.split(".")[-1]
        decimal_places = len([c for c in decimal_part if c in "09_"])

    formatted: str = f"{n:.{decimal_places}f}"

    # Add thousands separator if comma in mask
    if "," in m:
        parts: list[str] = formatted.split(".")
        integer_part: str = parts[0]
        # Add commas
        groups: list[str] = []
        while len(integer_part) > 3:
            groups.insert(0, integer_part[-3:])
            integer_part = integer_part[:-3]
        groups.insert(0, integer_part)
        formatted = ",".join(groups)
        if len(parts) > 1:
            formatted += "." + parts[1]

    if negative:
        if "(" in m:
            formatted = "(" + formatted + ")"
        else:
            formatted = "-" + formatted
    elif "+" in m:
        formatted = "+" + formatted

    if "$" in m:
        if formatted.startswith("-"):
            formatted = "-$" + formatted[1:]
        elif formatted.startswith("+"):
            formatted = "+$" + formatted[1:]
        elif formatted.startswith("("):
            formatted = "($" + formatted[1:]
        else:
            formatted = "$" + formatted

    return formatted


def _cf_decimal_format(number: Any) -> str:
    """CF DecimalFormat(number) - formats with two decimal places and commas."""
    n: float | int = cf_to_number(number)
    return f"{n:,.2f}"


def _cf_dollar_format(number: Any) -> str:
    """CF DollarFormat(number) - formats as currency with dollar sign."""
    n: float | int = cf_to_number(number)
    if n < 0:
        return f"(${ abs(n):,.2f})"
    return f"${n:,.2f}"


def _cf_ls_number_format(number: Any, mask: Any = "") -> str:
    """CF LSNumberFormat(number[, mask]) - locale-sensitive number format.

    Simplified implementation that delegates to NumberFormat.
    """
    return _cf_number_format(number, mask)


# ---------------------------------------------------------------------------
# Bitwise operations
# ---------------------------------------------------------------------------


def _cf_bit_and(value1: Any, value2: Any) -> int:
    """CF BitAnd(number1, number2) - bitwise AND."""
    return int(cf_to_number(value1)) & int(cf_to_number(value2))


def _cf_bit_or(value1: Any, value2: Any) -> int:
    """CF BitOr(number1, number2) - bitwise OR."""
    return int(cf_to_number(value1)) | int(cf_to_number(value2))


def _cf_bit_xor(value1: Any, value2: Any) -> int:
    """CF BitXor(number1, number2) - bitwise XOR."""
    return int(cf_to_number(value1)) ^ int(cf_to_number(value2))


def _cf_bit_not(value: Any) -> int:
    """CF BitNot(number) - bitwise NOT (32-bit)."""
    n: int = int(cf_to_number(value))
    # CF uses 32-bit signed integers for BitNot
    return ~n & 0xFFFFFFFF if n >= 0 else ~n


def _cf_bit_shln(value: Any, shift: Any) -> int:
    """CF BitSHLN(number, shift) - bitwise shift left."""
    return int(cf_to_number(value)) << int(cf_to_number(shift))


def _cf_bit_shrn(value: Any, shift: Any) -> int:
    """CF BitSHRN(number, shift) - bitwise shift right."""
    return int(cf_to_number(value)) >> int(cf_to_number(shift))


def _cf_bit_mask_read(number: Any, start: Any, length: Any) -> int:
    """CF BitMaskRead(number, start, length) - read a bitmask from a number.

    start is 0-based bit position, length is number of bits to read.
    """
    n: int = int(cf_to_number(number))
    s: int = int(cf_to_number(start))
    l: int = int(cf_to_number(length))
    mask: int = (1 << l) - 1
    return (n >> s) & mask


def _cf_bit_mask_set(number: Any, mask: Any, start: Any, length: Any) -> int:
    """CF BitMaskSet(number, mask, start, length) - set bits in a number.

    start is 0-based bit position, length is number of bits to set.
    """
    n: int = int(cf_to_number(number))
    m: int = int(cf_to_number(mask))
    s: int = int(cf_to_number(start))
    l: int = int(cf_to_number(length))
    clear_mask: int = ~(((1 << l) - 1) << s)
    value_mask: int = (m & ((1 << l) - 1)) << s
    return (n & clear_mask) | value_mask


# ---------------------------------------------------------------------------
# Increment / Decrement
# ---------------------------------------------------------------------------


def _cf_increment_value(value: Any) -> int | float:
    """CF IncrementValue(number) - adds 1 to the number."""
    return cf_to_number(value) + 1


def _cf_decrement_value(value: Any) -> int | float:
    """CF DecrementValue(number) - subtracts 1 from the number."""
    return cf_to_number(value) - 1


# ---------------------------------------------------------------------------
# Base conversion
# ---------------------------------------------------------------------------


def _cf_input_base_n(string: Any, radix: Any) -> int:
    """CF InputBaseN(string, radix) - convert a string in the given base (2-36) to a number."""
    s: str = cf_to_string(string).strip()
    r: int = int(cf_to_number(radix))
    if r < 2 or r > 36:
        raise ValueError(f"InputBaseN(): radix {r} must be between 2 and 36")
    return int(s, r)


def _cf_format_base_n(number: Any, radix: Any) -> str:
    """CF FormatBaseN(number, radix) - convert a number to a string in the given base (2-36)."""
    n: int = int(cf_to_number(number))
    r: int = int(cf_to_number(radix))
    if r < 2 or r > 36:
        raise ValueError(f"FormatBaseN(): radix {r} must be between 2 and 36")
    if r == 10:
        return str(n)
    if r == 16:
        if n < 0:
            return "-" + hex(-n)[2:].upper()
        return hex(n)[2:].upper()
    if r == 8:
        if n < 0:
            return "-" + oct(-n)[2:]
        return oct(n)[2:]
    if r == 2:
        if n < 0:
            return "-" + bin(-n)[2:]
        return bin(n)[2:]
    # General case
    if n == 0:
        return "0"
    digits: str = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    negative: bool = n < 0
    n = abs(n)
    result: str = ""
    while n > 0:
        result = digits[n % r] + result
        n //= r
    if negative:
        result = "-" + result
    return result


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------


def register() -> None:
    """Register all numeric built-in functions."""
    # Phase 1
    register_builtin("VAL", _cf_val)

    # Basic math
    register_builtin("ABS", _cf_abs)
    register_builtin("CEILING", _cf_ceiling)
    register_builtin("FLOOR", _cf_floor)
    register_builtin("ROUND", _cf_round)
    register_builtin("INT", _cf_int)
    register_builtin("FIX", _cf_fix)
    register_builtin("MAX", _cf_max)
    register_builtin("MIN", _cf_min)
    register_builtin("SGN", _cf_sgn)

    # Random
    register_builtin("RAND", _cf_rand)
    register_builtin("RANDRANGE", _cf_rand_range)
    register_builtin("RANDOMIZE", _cf_randomize)

    # Advanced math
    register_builtin("SQR", _cf_sqr)
    register_builtin("LOG", _cf_log)
    register_builtin("LOG10", _cf_log10)
    register_builtin("EXP", _cf_exp)
    register_builtin("PI", _cf_pi)

    # Number formatting
    register_builtin("NUMBERFORMAT", _cf_number_format)
    register_builtin("DECIMALFORMAT", _cf_decimal_format)
    register_builtin("DOLLARFORMAT", _cf_dollar_format)
    register_builtin("LSNUMBERFORMAT", _cf_ls_number_format)

    # Bitwise
    register_builtin("BITAND", _cf_bit_and)
    register_builtin("BITOR", _cf_bit_or)
    register_builtin("BITXOR", _cf_bit_xor)
    register_builtin("BITNOT", _cf_bit_not)
    register_builtin("BITSHLN", _cf_bit_shln)
    register_builtin("BITSHRN", _cf_bit_shrn)
    register_builtin("BITMASKREAD", _cf_bit_mask_read)
    register_builtin("BITMASKSET", _cf_bit_mask_set)

    # Increment / Decrement
    register_builtin("INCREMENTVALUE", _cf_increment_value)
    register_builtin("DECREMENTVALUE", _cf_decrement_value)

    # Base conversion
    register_builtin("INPUTBASEN", _cf_input_base_n)
    register_builtin("FORMATBASEN", _cf_format_base_n)
