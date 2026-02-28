"""1-indexed array wrapper for CF compatibility.

CF arrays are 1-indexed.  This class wraps a Python list so that
arr[1] accesses list[0], etc.
"""

from __future__ import annotations

from typing import Any, Iterator


class CFArray:
    """A 1-indexed array mimicking CF arrays."""

    def __init__(self, data: list[Any] | None = None, dimension: int = 1):
        self._data: list[Any] = data if data is not None else []
        self._dimension: int = dimension

    def _validate_index(self, index: int) -> int:
        """Convert 1-based CF index to 0-based Python index."""
        if not isinstance(index, (int, float)):
            raise TypeError(f"Array index must be numeric, got {type(index).__name__}")
        idx: int = int(index)
        if idx < 1 or idx > len(self._data):
            raise IndexError(
                f"Array index {idx} out of range [1..{len(self._data)}]"
            )
        return idx - 1

    def __getitem__(self, index: int) -> Any:
        return self._data[self._validate_index(index)]

    def __setitem__(self, index: int, value: Any) -> None:
        self._data[self._validate_index(index)] = value

    def __len__(self) -> int:
        return len(self._data)

    def __iter__(self) -> Iterator[Any]:
        return iter(self._data)

    def __contains__(self, item: Any) -> bool:
        return item in self._data

    def __repr__(self) -> str:
        return f"CFArray({self._data!r})"

    def __bool__(self) -> bool:
        return len(self._data) > 0

    def append(self, value: Any) -> int:
        """Append a value and return the new length (CF ArrayAppend returns True)."""
        self._data.append(value)
        return len(self._data)

    def prepend(self, value: Any) -> int:
        """Prepend a value and return the new length."""
        self._data.insert(0, value)
        return len(self._data)

    def insert_at(self, index: int, value: Any) -> None:
        """Insert at 1-based position."""
        if index < 1 or index > len(self._data) + 1:
            raise IndexError(f"Insert index {index} out of range")
        self._data.insert(index - 1, value)

    def delete_at(self, index: int) -> Any:
        """Delete at 1-based position and return the removed value."""
        return self._data.pop(self._validate_index(index))

    def clear(self) -> None:
        """Clear the array."""
        self._data.clear()

    def sort(self, sort_type: str = "text", sort_order: str = "asc") -> None:
        """Sort the array in place (CF ArraySort)."""
        reverse: bool = sort_order.upper() == "DESC"
        if sort_type.upper() == "NUMERIC":
            self._data.sort(key=lambda x: float(x) if x is not None else 0, reverse=reverse)
        elif sort_type.upper() == "TEXTNOCASE":
            self._data.sort(key=lambda x: str(x).upper(), reverse=reverse)
        else:
            self._data.sort(key=lambda x: str(x), reverse=reverse)

    def to_list(self, delimiter: str = ",") -> str:
        """Convert to a delimited string (CF ArrayToList)."""
        return delimiter.join(str(item) for item in self._data)

    @property
    def data(self) -> list[Any]:
        """Access the underlying Python list."""
        return self._data

    def swap(self, pos1: int, pos2: int) -> None:
        """Swap two elements at 1-based positions."""
        i1: int = self._validate_index(pos1)
        i2: int = self._validate_index(pos2)
        self._data[i1], self._data[i2] = self._data[i2], self._data[i1]

    def resize(self, min_size: int) -> None:
        """Ensure the array has at least min_size elements."""
        while len(self._data) < min_size:
            self._data.append("")


def cf_array_get(arr: Any, index: Any) -> Any:
    """Safe array/struct bracket access with 1-based indexing for arrays."""
    if isinstance(arr, CFArray):
        return arr[int(index)]
    if isinstance(arr, list):
        return arr[int(index) - 1]
    if isinstance(arr, dict):
        return arr[index]
    raise TypeError(f"Cannot index {type(arr).__name__}")
