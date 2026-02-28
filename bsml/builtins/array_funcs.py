"""Array built-in functions for ColdFusion compatibility (Phase 3).

Uses the CFArray class from bsml.runtime.cf_array which provides
1-based indexing consistent with ColdFusion arrays.
"""

from typing import Any

from bsml.builtins import register_builtin
from bsml.runtime.type_coercion import cf_to_number, cf_to_string
from bsml.runtime.cf_array import CFArray


# ---------------------------------------------------------------------------
# Array creation
# ---------------------------------------------------------------------------


def _cf_array_new(dimension: Any = 1) -> CFArray:
    """CF ArrayNew([dimension]) - create a new empty CF array.

    CF supports multi-dimensional arrays, but we simplify to 1-D for now.
    """
    dim: int = int(cf_to_number(dimension))
    return CFArray(dimension=dim)


# ---------------------------------------------------------------------------
# Array inspection
# ---------------------------------------------------------------------------


def _cf_array_len(arr: Any) -> int:
    """CF ArrayLen(array) - returns the number of elements in the array."""
    if isinstance(arr, CFArray):
        return len(arr)
    if isinstance(arr, list):
        return len(arr)
    raise TypeError(f"ArrayLen(): expected array, got {type(arr).__name__}")


def _cf_is_array(value: Any) -> bool:
    """CF IsArray(value) - returns True if the value is a CF array or Python list."""
    return isinstance(value, (CFArray, list))


# ---------------------------------------------------------------------------
# Array modification
# ---------------------------------------------------------------------------


def _cf_array_append(arr: Any, value: Any) -> bool:
    """CF ArrayAppend(array, value) - append a value to the end. Returns True."""
    if isinstance(arr, CFArray):
        arr.append(value)
        return True
    if isinstance(arr, list):
        arr.append(value)
        return True
    raise TypeError(f"ArrayAppend(): expected array, got {type(arr).__name__}")


def _cf_array_prepend(arr: Any, value: Any) -> bool:
    """CF ArrayPrepend(array, value) - prepend a value to the beginning. Returns True."""
    if isinstance(arr, CFArray):
        arr.prepend(value)
        return True
    if isinstance(arr, list):
        arr.insert(0, value)
        return True
    raise TypeError(f"ArrayPrepend(): expected array, got {type(arr).__name__}")


def _cf_array_insert_at(arr: Any, position: Any, value: Any) -> bool:
    """CF ArrayInsertAt(array, position, value) - insert at 1-based position. Returns True."""
    pos: int = int(cf_to_number(position))
    if isinstance(arr, CFArray):
        arr.insert_at(pos, value)
        return True
    if isinstance(arr, list):
        if pos < 1 or pos > len(arr) + 1:
            raise IndexError(f"ArrayInsertAt(): position {pos} out of range")
        arr.insert(pos - 1, value)
        return True
    raise TypeError(f"ArrayInsertAt(): expected array, got {type(arr).__name__}")


def _cf_array_delete_at(arr: Any, position: Any) -> bool:
    """CF ArrayDeleteAt(array, position) - delete element at 1-based position. Returns True."""
    pos: int = int(cf_to_number(position))
    if isinstance(arr, CFArray):
        arr.delete_at(pos)
        return True
    if isinstance(arr, list):
        if pos < 1 or pos > len(arr):
            raise IndexError(f"ArrayDeleteAt(): position {pos} out of range")
        arr.pop(pos - 1)
        return True
    raise TypeError(f"ArrayDeleteAt(): expected array, got {type(arr).__name__}")


def _cf_array_sort(arr: Any, sort_type: Any = "text", sort_order: Any = "asc") -> bool:
    """CF ArraySort(array[, sort_type][, sort_order]) - sort the array in place. Returns True.

    sort_type: text, textnocase, numeric
    sort_order: asc, desc
    """
    st: str = cf_to_string(sort_type)
    so: str = cf_to_string(sort_order)
    if isinstance(arr, CFArray):
        arr.sort(st, so)
        return True
    if isinstance(arr, list):
        reverse: bool = so.upper() == "DESC"
        if st.upper() == "NUMERIC":
            arr.sort(key=lambda x: float(x) if x is not None else 0, reverse=reverse)
        elif st.upper() == "TEXTNOCASE":
            arr.sort(key=lambda x: str(x).upper(), reverse=reverse)
        else:
            arr.sort(key=lambda x: str(x), reverse=reverse)
        return True
    raise TypeError(f"ArraySort(): expected array, got {type(arr).__name__}")


def _cf_array_clear(arr: Any) -> bool:
    """CF ArrayClear(array) - remove all elements from the array. Returns True."""
    if isinstance(arr, CFArray):
        arr.clear()
        return True
    if isinstance(arr, list):
        arr.clear()
        return True
    raise TypeError(f"ArrayClear(): expected array, got {type(arr).__name__}")


def _cf_array_resize(arr: Any, minimum_size: Any) -> bool:
    """CF ArrayResize(array, minimum_size) - ensure array has at least minimum_size elements. Returns True."""
    min_size: int = int(cf_to_number(minimum_size))
    if isinstance(arr, CFArray):
        arr.resize(min_size)
        return True
    if isinstance(arr, list):
        while len(arr) < min_size:
            arr.append("")
        return True
    raise TypeError(f"ArrayResize(): expected array, got {type(arr).__name__}")


def _cf_array_swap(arr: Any, position1: Any, position2: Any) -> bool:
    """CF ArraySwap(array, position1, position2) - swap two elements at 1-based positions. Returns True."""
    pos1: int = int(cf_to_number(position1))
    pos2: int = int(cf_to_number(position2))
    if isinstance(arr, CFArray):
        arr.swap(pos1, pos2)
        return True
    if isinstance(arr, list):
        if pos1 < 1 or pos1 > len(arr) or pos2 < 1 or pos2 > len(arr):
            raise IndexError(f"ArraySwap(): position out of range")
        arr[pos1 - 1], arr[pos2 - 1] = arr[pos2 - 1], arr[pos1 - 1]
        return True
    raise TypeError(f"ArraySwap(): expected array, got {type(arr).__name__}")


def _cf_array_to_list(arr: Any, delimiter: Any = ",") -> str:
    """CF ArrayToList(array[, delimiter]) - convert array to delimited string."""
    d: str = cf_to_string(delimiter)
    if isinstance(arr, CFArray):
        return arr.to_list(d)
    if isinstance(arr, list):
        return d.join(cf_to_string(item) for item in arr)
    raise TypeError(f"ArrayToList(): expected array, got {type(arr).__name__}")


# ---------------------------------------------------------------------------
# Array aggregation
# ---------------------------------------------------------------------------


def _get_data_list(arr: Any) -> list[Any]:
    """Extract the underlying Python list from a CFArray or plain list."""
    if isinstance(arr, CFArray):
        return arr.data
    if isinstance(arr, list):
        return arr
    raise TypeError(f"Expected array, got {type(arr).__name__}")


def _cf_array_min(arr: Any) -> float | int:
    """CF ArrayMin(array) - returns the minimum numeric value in the array."""
    data: list[Any] = _get_data_list(arr)
    if not data:
        return 0
    return min(cf_to_number(item) for item in data)


def _cf_array_max(arr: Any) -> float | int:
    """CF ArrayMax(array) - returns the maximum numeric value in the array."""
    data: list[Any] = _get_data_list(arr)
    if not data:
        return 0
    return max(cf_to_number(item) for item in data)


def _cf_array_avg(arr: Any) -> float:
    """CF ArrayAvg(array) - returns the average of numeric values in the array."""
    data: list[Any] = _get_data_list(arr)
    if not data:
        return 0
    total: float = sum(cf_to_number(item) for item in data)
    return total / len(data)


def _cf_array_sum(arr: Any) -> float | int:
    """CF ArraySum(array) - returns the sum of numeric values in the array."""
    data: list[Any] = _get_data_list(arr)
    if not data:
        return 0
    return sum(cf_to_number(item) for item in data)


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------


def register() -> None:
    """Register all array built-in functions."""
    register_builtin("ARRAYNEW", _cf_array_new)
    register_builtin("ARRAYLEN", _cf_array_len)
    register_builtin("ISARRAY", _cf_is_array)
    register_builtin("ARRAYAPPEND", _cf_array_append)
    register_builtin("ARRAYPREPEND", _cf_array_prepend)
    register_builtin("ARRAYINSERTAT", _cf_array_insert_at)
    register_builtin("ARRAYDELETEAT", _cf_array_delete_at)
    register_builtin("ARRAYSORT", _cf_array_sort)
    register_builtin("ARRAYCLEAR", _cf_array_clear)
    register_builtin("ARRAYRESIZE", _cf_array_resize)
    register_builtin("ARRAYSWAP", _cf_array_swap)
    register_builtin("ARRAYTOLIST", _cf_array_to_list)
    register_builtin("ARRAYMIN", _cf_array_min)
    register_builtin("ARRAYMAX", _cf_array_max)
    register_builtin("ARRAYAVG", _cf_array_avg)
    register_builtin("ARRAYSUM", _cf_array_sum)
