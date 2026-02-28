"""List built-in functions for ColdFusion compatibility (Phase 3).

CF lists are delimited strings (default delimiter is comma).
Empty elements are skipped by default.
"""

import re
from typing import Any

from bsml.builtins import register_builtin
from bsml.runtime.type_coercion import cf_to_string, cf_to_number
from bsml.runtime.cf_array import CFArray


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _split_list(value: str, delimiters: str, include_empty: bool = False) -> list[str]:
    """Split a CF list string by one or more single-character delimiters, optionally skipping empties."""
    if not delimiters:
        return [value] if value else []
    pattern: str = "[" + re.escape(delimiters) + "]"
    parts: list[str] = re.split(pattern, value)
    if not include_empty:
        parts = [p for p in parts if p != ""]
    return parts


def _join_list(parts: list[str], delimiter: str) -> str:
    """Join a list of strings using the first character of the delimiter string."""
    d: str = delimiter[0] if delimiter else ","
    return d.join(parts)


# ---------------------------------------------------------------------------
# List functions
# ---------------------------------------------------------------------------


def _cf_list_len(value: Any, delimiters: Any = ",") -> int:
    """CF ListLen(list[, delimiters]) - count of non-empty elements in a delimited list."""
    return len(_split_list(cf_to_string(value), cf_to_string(delimiters)))


def _cf_list_first(value: Any, delimiters: Any = ",") -> str:
    """CF ListFirst(list[, delimiters]) - first non-empty element."""
    parts: list[str] = _split_list(cf_to_string(value), cf_to_string(delimiters))
    if not parts:
        raise ValueError("ListFirst(): list is empty")
    return parts[0]


def _cf_list_last(value: Any, delimiters: Any = ",") -> str:
    """CF ListLast(list[, delimiters]) - last non-empty element."""
    parts: list[str] = _split_list(cf_to_string(value), cf_to_string(delimiters))
    if not parts:
        raise ValueError("ListLast(): list is empty")
    return parts[-1]


def _cf_list_rest(value: Any, delimiters: Any = ",") -> str:
    """CF ListRest(list[, delimiters]) - list without the first element."""
    s: str = cf_to_string(value)
    d: str = cf_to_string(delimiters)
    parts: list[str] = _split_list(s, d)
    if len(parts) <= 1:
        return ""
    return _join_list(parts[1:], d)


def _cf_list_get_at(value: Any, position: Any, delimiters: Any = ",") -> str:
    """CF ListGetAt(list, position[, delimiters]) - get element at 1-based position."""
    parts: list[str] = _split_list(cf_to_string(value), cf_to_string(delimiters))
    pos: int = int(cf_to_number(position))
    if pos < 1 or pos > len(parts):
        raise ValueError(f"ListGetAt(): position {pos} out of range [1..{len(parts)}]")
    return parts[pos - 1]


def _cf_list_set_at(value: Any, position: Any, new_value: Any, delimiters: Any = ",") -> str:
    """CF ListSetAt(list, position, value[, delimiters]) - set element at 1-based position."""
    d: str = cf_to_string(delimiters)
    parts: list[str] = _split_list(cf_to_string(value), d)
    pos: int = int(cf_to_number(position))
    if pos < 1 or pos > len(parts):
        raise ValueError(f"ListSetAt(): position {pos} out of range [1..{len(parts)}]")
    parts[pos - 1] = cf_to_string(new_value)
    return _join_list(parts, d)


def _cf_list_delete_at(value: Any, position: Any, delimiters: Any = ",") -> str:
    """CF ListDeleteAt(list, position[, delimiters]) - remove element at 1-based position."""
    d: str = cf_to_string(delimiters)
    parts: list[str] = _split_list(cf_to_string(value), d)
    pos: int = int(cf_to_number(position))
    if pos < 1 or pos > len(parts):
        raise ValueError(f"ListDeleteAt(): position {pos} out of range [1..{len(parts)}]")
    parts.pop(pos - 1)
    return _join_list(parts, d)


def _cf_list_append(list1: Any, list2: Any, delimiters: Any = ",") -> str:
    """CF ListAppend(list1, list2[, delimiters]) - append list2 to list1."""
    s1: str = cf_to_string(list1)
    s2: str = cf_to_string(list2)
    d: str = cf_to_string(delimiters)
    sep: str = d[0] if d else ","
    if s1 == "":
        return s2
    if s2 == "":
        return s1
    return s1 + sep + s2


def _cf_list_prepend(list1: Any, list2: Any, delimiters: Any = ",") -> str:
    """CF ListPrepend(list1, list2[, delimiters]) - prepend list2 to list1."""
    s1: str = cf_to_string(list1)
    s2: str = cf_to_string(list2)
    d: str = cf_to_string(delimiters)
    sep: str = d[0] if d else ","
    if s1 == "":
        return s2
    if s2 == "":
        return s1
    return s2 + sep + s1


def _cf_list_insert_at(value: Any, position: Any, new_value: Any, delimiters: Any = ",") -> str:
    """CF ListInsertAt(list, position, value[, delimiters]) - insert element at 1-based position."""
    d: str = cf_to_string(delimiters)
    parts: list[str] = _split_list(cf_to_string(value), d)
    pos: int = int(cf_to_number(position))
    if pos < 1 or pos > len(parts) + 1:
        raise ValueError(f"ListInsertAt(): position {pos} out of range [1..{len(parts) + 1}]")
    parts.insert(pos - 1, cf_to_string(new_value))
    return _join_list(parts, d)


def _cf_list_contains(value: Any, substring: Any, delimiters: Any = ",") -> int:
    """CF ListContains(list, substring[, delimiters]) - case-sensitive substring search in elements.

    Returns the 1-based position of the first element containing the substring, or 0.
    """
    parts: list[str] = _split_list(cf_to_string(value), cf_to_string(delimiters))
    target: str = cf_to_string(substring)
    for i, part in enumerate(parts):
        if target in part:
            return i + 1
    return 0


def _cf_list_contains_no_case(value: Any, substring: Any, delimiters: Any = ",") -> int:
    """CF ListContainsNoCase(list, substring[, delimiters]) - case-insensitive substring search.

    Returns the 1-based position of the first element containing the substring, or 0.
    """
    parts: list[str] = _split_list(cf_to_string(value), cf_to_string(delimiters))
    target: str = cf_to_string(substring).upper()
    for i, part in enumerate(parts):
        if target in part.upper():
            return i + 1
    return 0


def _cf_list_find(value: Any, element: Any, delimiters: Any = ",") -> int:
    """CF ListFind(list, value[, delimiters]) - case-sensitive exact match. Returns 1-based position or 0."""
    parts: list[str] = _split_list(cf_to_string(value), cf_to_string(delimiters))
    target: str = cf_to_string(element)
    for i, part in enumerate(parts):
        if part == target:
            return i + 1
    return 0


def _cf_list_find_no_case(value: Any, element: Any, delimiters: Any = ",") -> int:
    """CF ListFindNoCase(list, value[, delimiters]) - case-insensitive exact match. Returns 1-based position or 0."""
    parts: list[str] = _split_list(cf_to_string(value), cf_to_string(delimiters))
    target: str = cf_to_string(element).upper()
    for i, part in enumerate(parts):
        if part.upper() == target:
            return i + 1
    return 0


def _cf_list_sort(value: Any, sort_type: Any = "text", sort_order: Any = "asc", delimiters: Any = ",") -> str:
    """CF ListSort(list[, sort_type][, sort_order][, delimiters]) - sort a delimited list.

    sort_type: text, textnocase, numeric
    sort_order: asc, desc
    """
    d: str = cf_to_string(delimiters)
    parts: list[str] = _split_list(cf_to_string(value), d)
    st: str = cf_to_string(sort_type).upper()
    so: str = cf_to_string(sort_order).upper()
    reverse: bool = so == "DESC"

    if st == "NUMERIC":
        parts.sort(key=lambda x: float(x) if x else 0, reverse=reverse)
    elif st == "TEXTNOCASE":
        parts.sort(key=lambda x: x.upper(), reverse=reverse)
    else:
        parts.sort(reverse=reverse)

    return _join_list(parts, d)


def _cf_list_value_count(value: Any, element: Any, delimiters: Any = ",") -> int:
    """CF ListValueCount(list, value[, delimiters]) - case-sensitive count of exact matches."""
    parts: list[str] = _split_list(cf_to_string(value), cf_to_string(delimiters))
    target: str = cf_to_string(element)
    return sum(1 for p in parts if p == target)


def _cf_list_value_count_no_case(value: Any, element: Any, delimiters: Any = ",") -> int:
    """CF ListValueCountNoCase(list, value[, delimiters]) - case-insensitive count of exact matches."""
    parts: list[str] = _split_list(cf_to_string(value), cf_to_string(delimiters))
    target: str = cf_to_string(element).upper()
    return sum(1 for p in parts if p.upper() == target)


def _cf_list_to_array(value: Any, delimiters: Any = ",") -> CFArray:
    """CF ListToArray(list[, delimiters]) - convert a delimited list to a CF array."""
    parts: list[str] = _split_list(cf_to_string(value), cf_to_string(delimiters))
    return CFArray(parts)


def _cf_array_to_list(arr: Any, delimiter: Any = ",") -> str:
    """CF ArrayToList(array[, delimiter]) - convert a CF array to a delimited list."""
    d: str = cf_to_string(delimiter)
    if isinstance(arr, CFArray):
        return arr.to_list(d)
    if isinstance(arr, list):
        return d.join(cf_to_string(item) for item in arr)
    raise TypeError(f"ArrayToList(): expected array, got {type(arr).__name__}")


def _cf_list_qualify(value: Any, qualifier: Any, delimiters: Any = ",", elements: Any = "ALL") -> str:
    """CF ListQualify(list, qualifier[, delimiters][, elements]) - wrap each element in qualifier chars.

    elements: ALL or CHAR (only non-numeric elements).
    """
    d: str = cf_to_string(delimiters)
    q: str = cf_to_string(qualifier)
    el: str = cf_to_string(elements).upper()
    parts: list[str] = _split_list(cf_to_string(value), d)
    result: list[str] = []
    for part in parts:
        if el == "CHAR":
            try:
                float(part)
                result.append(part)
                continue
            except ValueError:
                pass
        result.append(q + part + q)
    return _join_list(result, d)


def _cf_list_change_delims(value: Any, new_delimiter: Any, old_delimiter: Any = ",") -> str:
    """CF ListChangeDelims(list, new_delimiter[, old_delimiter]) - change list delimiters."""
    od: str = cf_to_string(old_delimiter)
    nd: str = cf_to_string(new_delimiter)
    parts: list[str] = _split_list(cf_to_string(value), od)
    return nd.join(parts)


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------


def register() -> None:
    """Register all list built-in functions."""
    register_builtin("LISTLEN", _cf_list_len)
    register_builtin("LISTFIRST", _cf_list_first)
    register_builtin("LISTLAST", _cf_list_last)
    register_builtin("LISTREST", _cf_list_rest)
    register_builtin("LISTGETAT", _cf_list_get_at)
    register_builtin("LISTSETAT", _cf_list_set_at)
    register_builtin("LISTDELETEAT", _cf_list_delete_at)
    register_builtin("LISTAPPEND", _cf_list_append)
    register_builtin("LISTPREPEND", _cf_list_prepend)
    register_builtin("LISTINSERTAT", _cf_list_insert_at)
    register_builtin("LISTCONTAINS", _cf_list_contains)
    register_builtin("LISTCONTAINSNOCASE", _cf_list_contains_no_case)
    register_builtin("LISTFIND", _cf_list_find)
    register_builtin("LISTFINDNOCASE", _cf_list_find_no_case)
    register_builtin("LISTSORT", _cf_list_sort)
    register_builtin("LISTVALUECOUNT", _cf_list_value_count)
    register_builtin("LISTVALUECOUNTNOCASE", _cf_list_value_count_no_case)
    register_builtin("LISTTOARRAY", _cf_list_to_array)
    register_builtin("ARRAYTOLIST", _cf_array_to_list)
    register_builtin("LISTQUALIFY", _cf_list_qualify)
    register_builtin("LISTCHANGEDELIMS", _cf_list_change_delims)
