"""String built-in functions for ColdFusion compatibility (Phase 1 + Phase 3)."""

import html
import re
import textwrap
import urllib.parse
from typing import Any

from bsml.builtins import register_builtin
from bsml.runtime.type_coercion import cf_to_string, cf_to_number


# ---------------------------------------------------------------------------
# Core string functions
# ---------------------------------------------------------------------------


def _cf_len(value: Any) -> int:
    """CF Len() - returns the length of a string."""
    return len(cf_to_string(value))


def _cf_left(string: Any, count: Any) -> str:
    """CF Left(string, count) - return the leftmost *count* characters."""
    s: str = cf_to_string(string)
    n: int = int(cf_to_number(count))
    if n < 0:
        raise ValueError("Left(): count must be non-negative")
    return s[:n]


def _cf_right(string: Any, count: Any) -> str:
    """CF Right(string, count) - return the rightmost *count* characters."""
    s: str = cf_to_string(string)
    n: int = int(cf_to_number(count))
    if n < 0:
        raise ValueError("Right(): count must be non-negative")
    if n == 0:
        return ""
    return s[-n:]


def _cf_mid(string: Any, start: Any, count: Any) -> str:
    """CF Mid(string, start, count) - substring starting at 1-based *start* for *count* chars."""
    s: str = cf_to_string(string)
    st: int = int(cf_to_number(start))
    ct: int = int(cf_to_number(count))
    if st < 1:
        raise ValueError("Mid(): start must be >= 1")
    if ct < 0:
        raise ValueError("Mid(): count must be non-negative")
    return s[st - 1:st - 1 + ct]


def _cf_find(substring: Any, string: Any, start: Any = 1) -> int:
    """CF Find(substring, string[, start]) - case-sensitive search. Returns 1-based position or 0."""
    sub: str = cf_to_string(substring)
    s: str = cf_to_string(string)
    st: int = int(cf_to_number(start))
    if st < 1:
        st = 1
    idx: int = s.find(sub, st - 1)
    return idx + 1 if idx >= 0 else 0


def _cf_find_no_case(substring: Any, string: Any, start: Any = 1) -> int:
    """CF FindNoCase(substring, string[, start]) - case-insensitive search. Returns 1-based position or 0."""
    sub: str = cf_to_string(substring).lower()
    s: str = cf_to_string(string).lower()
    st: int = int(cf_to_number(start))
    if st < 1:
        st = 1
    idx: int = s.find(sub, st - 1)
    return idx + 1 if idx >= 0 else 0


def _cf_replace(string: Any, sub1: Any, sub2: Any, scope: Any = "ONE") -> str:
    """CF Replace(string, sub1, sub2[, scope]) - replace occurrences. scope='ONE' or 'ALL'."""
    s: str = cf_to_string(string)
    old: str = cf_to_string(sub1)
    new: str = cf_to_string(sub2)
    sc: str = cf_to_string(scope).upper()
    if sc == "ALL":
        return s.replace(old, new)
    return s.replace(old, new, 1)


def _cf_replace_no_case(string: Any, sub1: Any, sub2: Any, scope: Any = "ONE") -> str:
    """CF ReplaceNoCase(string, sub1, sub2[, scope]) - case-insensitive replace."""
    s: str = cf_to_string(string)
    old: str = cf_to_string(sub1)
    new: str = cf_to_string(sub2)
    sc: str = cf_to_string(scope).upper()
    pattern: str = re.escape(old)
    count: int = 0 if sc == "ALL" else 1
    return re.sub(pattern, new, s, count=count, flags=re.IGNORECASE)


def _cf_re_find(reg_expression: Any, string: Any, start: Any = 1) -> int:
    """CF REFind(reg_expression, string[, start]) - regex search. Returns 1-based position or 0."""
    pattern: str = cf_to_string(reg_expression)
    s: str = cf_to_string(string)
    st: int = int(cf_to_number(start))
    if st < 1:
        st = 1
    m: re.Match | None = re.search(pattern, s[st - 1:])
    if m is None:
        return 0
    return m.start() + st


def _cf_re_replace(string: Any, reg_expression: Any, substring: Any, scope: Any = "ONE") -> str:
    """CF REReplace(string, reg_expression, substring[, scope]) - regex replace."""
    s: str = cf_to_string(string)
    pattern: str = cf_to_string(reg_expression)
    repl: str = cf_to_string(substring)
    sc: str = cf_to_string(scope).upper()
    count: int = 0 if sc == "ALL" else 1
    return re.sub(pattern, repl, s, count=count)


def _cf_re_replace_no_case(string: Any, reg_expression: Any, substring: Any, scope: Any = "ONE") -> str:
    """CF REReplaceNoCase(string, reg_expression, substring[, scope]) - case-insensitive regex replace."""
    s: str = cf_to_string(string)
    pattern: str = cf_to_string(reg_expression)
    repl: str = cf_to_string(substring)
    sc: str = cf_to_string(scope).upper()
    count: int = 0 if sc == "ALL" else 1
    return re.sub(pattern, repl, s, count=count, flags=re.IGNORECASE)


# ---------------------------------------------------------------------------
# Trim / case functions
# ---------------------------------------------------------------------------


def _cf_trim(value: Any) -> str:
    """CF Trim() - trims whitespace from both ends."""
    return cf_to_string(value).strip()


def _cf_ltrim(value: Any) -> str:
    """CF LTrim() - trims leading whitespace."""
    return cf_to_string(value).lstrip()


def _cf_rtrim(value: Any) -> str:
    """CF RTrim() - trims trailing whitespace."""
    return cf_to_string(value).rstrip()


def _cf_ucase(value: Any) -> str:
    """CF UCase() - converts to uppercase."""
    return cf_to_string(value).upper()


def _cf_lcase(value: Any) -> str:
    """CF LCase() - converts to lowercase."""
    return cf_to_string(value).lower()


def _cf_reverse(value: Any) -> str:
    """CF Reverse() - reverses a string."""
    return cf_to_string(value)[::-1]


def _cf_repeat_string(string: Any, count: Any) -> str:
    """CF RepeatString(string, count) - repeats string *count* times."""
    s: str = cf_to_string(string)
    n: int = int(cf_to_number(count))
    if n < 0:
        raise ValueError("RepeatString(): count must be non-negative")
    return s * n


def _cf_span_including(string: Any, charset: Any) -> str:
    """CF SpanIncluding(string, charset) - returns leading chars that are in charset."""
    s: str = cf_to_string(string)
    cs: set[str] = set(cf_to_string(charset))
    result: str = ""
    for ch in s:
        if ch in cs:
            result += ch
        else:
            break
    return result


def _cf_span_excluding(string: Any, charset: Any) -> str:
    """CF SpanExcluding(string, charset) - returns leading chars that are NOT in charset."""
    s: str = cf_to_string(string)
    cs: set[str] = set(cf_to_string(charset))
    result: str = ""
    for ch in s:
        if ch not in cs:
            result += ch
        else:
            break
    return result


# ---------------------------------------------------------------------------
# Character / ordinal functions
# ---------------------------------------------------------------------------


def _cf_asc(value: Any) -> int:
    """CF Asc(string) - returns the ASCII/Unicode code of the first character."""
    s: str = cf_to_string(value)
    if len(s) == 0:
        raise ValueError("Asc(): cannot get code of empty string")
    return ord(s[0])


def _cf_chr(value: Any) -> str:
    """CF Chr(number) - returns the character for the given ASCII/Unicode code."""
    n: int = int(cf_to_number(value))
    return chr(n)


# ---------------------------------------------------------------------------
# Comparison functions
# ---------------------------------------------------------------------------


def _cf_compare(string1: Any, string2: Any) -> int:
    """CF Compare(string1, string2) - case-sensitive comparison. Returns -1, 0, or 1."""
    s1: str = cf_to_string(string1)
    s2: str = cf_to_string(string2)
    if s1 < s2:
        return -1
    elif s1 > s2:
        return 1
    return 0


def _cf_compare_no_case(string1: Any, string2: Any) -> int:
    """CF CompareNoCase(string1, string2) - case-insensitive comparison. Returns -1, 0, or 1."""
    s1: str = cf_to_string(string1).upper()
    s2: str = cf_to_string(string2).upper()
    if s1 < s2:
        return -1
    elif s1 > s2:
        return 1
    return 0


# ---------------------------------------------------------------------------
# Insert / remove functions
# ---------------------------------------------------------------------------


def _cf_insert(substring: Any, string: Any, position: Any) -> str:
    """CF Insert(substring, string, position) - insert substring at 1-based position."""
    sub: str = cf_to_string(substring)
    s: str = cf_to_string(string)
    pos: int = int(cf_to_number(position))
    if pos < 0 or pos > len(s):
        raise ValueError(f"Insert(): position {pos} out of range [0..{len(s)}]")
    return s[:pos] + sub + s[pos:]


def _cf_remove_chars(string: Any, start: Any, count: Any) -> str:
    """CF RemoveChars(string, start, count) - remove *count* chars starting at 1-based *start*."""
    s: str = cf_to_string(string)
    st: int = int(cf_to_number(start))
    ct: int = int(cf_to_number(count))
    if st < 1:
        raise ValueError("RemoveChars(): start must be >= 1")
    if ct < 0:
        raise ValueError("RemoveChars(): count must be non-negative")
    return s[:st - 1] + s[st - 1 + ct:]


# ---------------------------------------------------------------------------
# Encoding / formatting functions
# ---------------------------------------------------------------------------


def _cf_html_edit_format(string: Any) -> str:
    """CF HTMLEditFormat(string) - escapes HTML special characters."""
    return html.escape(cf_to_string(string), quote=True)


def _cf_html_code_format(string: Any) -> str:
    """CF HTMLCodeFormat(string) - wraps in <pre> and escapes HTML entities."""
    escaped: str = html.escape(cf_to_string(string), quote=True)
    return "<pre>" + escaped + "</pre>"


def _cf_url_encoded_format(string: Any) -> str:
    """CF URLEncodedFormat(string) - URL-encodes a string."""
    return urllib.parse.quote(cf_to_string(string), safe="")


def _cf_url_decode(string: Any) -> str:
    """CF URLDecode(string) - URL-decodes a string."""
    return urllib.parse.unquote(cf_to_string(string))


def _cf_js_string_format(string: Any) -> str:
    """CF JSStringFormat(string) - escapes characters for use in JavaScript strings."""
    s: str = cf_to_string(string)
    s = s.replace("\\", "\\\\")
    s = s.replace("'", "\\'")
    s = s.replace('"', '\\"')
    s = s.replace("\n", "\\n")
    s = s.replace("\r", "\\r")
    s = s.replace("\t", "\\t")
    return s


# NOTE: List functions (ListLen, ListFirst, etc.) are implemented in list_funcs.py.
# NOTE: Base conversion functions (FormatBaseN, InputBaseN) are implemented in numeric_funcs.py.


# ---------------------------------------------------------------------------
# Misc string functions
# ---------------------------------------------------------------------------


def _cf_replace_list(string: Any, list1: Any, list2: Any) -> str:
    """CF ReplaceList(string, list1, list2) - replace each element in list1 with corresponding element in list2."""
    s: str = cf_to_string(string)
    from_parts: list[str] = cf_to_string(list1).split(",")
    to_parts: list[str] = cf_to_string(list2).split(",")
    for i, from_val in enumerate(from_parts):
        to_val: str = to_parts[i] if i < len(to_parts) else ""
        s = s.replace(from_val, to_val)
    return s


def _cf_strip_cr(string: Any) -> str:
    """CF StripCR(string) - remove carriage return characters."""
    return cf_to_string(string).replace("\r", "")


def _cf_wrap(string: Any, limit: Any = 80, strip: Any = False) -> str:
    """CF Wrap(string[, limit][, strip]) - wrap text at word boundaries."""
    s: str = cf_to_string(string)
    lim: int = int(cf_to_number(limit))
    return textwrap.fill(s, width=lim)


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------


def register() -> None:
    """Register all string built-in functions."""
    # Core string functions
    register_builtin("LEN", _cf_len)
    register_builtin("LEFT", _cf_left)
    register_builtin("RIGHT", _cf_right)
    register_builtin("MID", _cf_mid)
    register_builtin("FIND", _cf_find)
    register_builtin("FINDNOCASE", _cf_find_no_case)
    register_builtin("REPLACE", _cf_replace)
    register_builtin("REPLACENOCASE", _cf_replace_no_case)
    register_builtin("REFIND", _cf_re_find)
    register_builtin("REREPLACE", _cf_re_replace)
    register_builtin("REREPLACENOCASE", _cf_re_replace_no_case)

    # Trim / case
    register_builtin("TRIM", _cf_trim)
    register_builtin("LTRIM", _cf_ltrim)
    register_builtin("RTRIM", _cf_rtrim)
    register_builtin("UCASE", _cf_ucase)
    register_builtin("LCASE", _cf_lcase)
    register_builtin("REVERSE", _cf_reverse)
    register_builtin("REPEATSTRING", _cf_repeat_string)
    register_builtin("SPANINCLUDING", _cf_span_including)
    register_builtin("SPANEXCLUDING", _cf_span_excluding)

    # Character / ordinal
    register_builtin("ASC", _cf_asc)
    register_builtin("CHR", _cf_chr)

    # Comparison
    register_builtin("COMPARE", _cf_compare)
    register_builtin("COMPARENOCASE", _cf_compare_no_case)

    # Insert / remove
    register_builtin("INSERT", _cf_insert)
    register_builtin("REMOVECHARS", _cf_remove_chars)

    # Encoding / formatting
    register_builtin("HTMLEDITFORMAT", _cf_html_edit_format)
    register_builtin("HTMLCODEFORMAT", _cf_html_code_format)
    register_builtin("URLENCODEDFORMAT", _cf_url_encoded_format)
    register_builtin("URLDECODE", _cf_url_decode)
    register_builtin("JSSTRINGFORMAT", _cf_js_string_format)

    # NOTE: List functions are registered in list_funcs.py
    # NOTE: Base conversion functions are registered in numeric_funcs.py

    # Misc string
    register_builtin("REPLACELIST", _cf_replace_list)
    register_builtin("STRIPCR", _cf_strip_cr)
    register_builtin("WRAP", _cf_wrap)
