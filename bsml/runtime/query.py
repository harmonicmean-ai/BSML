"""CFQuery result object.

Mimics ColdFusion's query result object with 1-indexed row access,
column access, iteration support, and metadata (RecordCount, ColumnList).
"""

from __future__ import annotations

from typing import Any, Iterator

from bsml.runtime.cf_struct import CFStruct


class CFQueryColumn:
    """Represents a single column of a CFQuery, supporting 1-indexed row access."""

    def __init__(self, name: str, data: list[Any]):
        self._name: str = name.upper()
        self._data: list[Any] = data

    def __getitem__(self, index: int) -> Any:
        """1-indexed row access."""
        if index < 1 or index > len(self._data):
            raise IndexError(f"Row index {index} out of range [1..{len(self._data)}]")
        return self._data[index - 1]

    def __len__(self) -> int:
        return len(self._data)

    def __repr__(self) -> str:
        return f"CFQueryColumn({self._name}, {len(self._data)} rows)"


class CFQuery:
    """A ColdFusion query result object.

    Supports:
    - query.RecordCount -> number of rows
    - query.ColumnList -> comma-delimited column names
    - query.columnName -> CFQueryColumn for column access
    - query.columnName[rowNum] -> specific cell (1-indexed)
    - for row in query: ... -> iteration setting _current_row
    - query["columnName"] -> current row value when iterating
    """

    def __init__(self, columns: list[str] | None = None,
                 data: list[dict[str, Any]] | None = None,
                 name: str = ""):
        self._name: str = name.upper()
        self._columns: list[str] = [c.upper() for c in (columns or [])]
        self._data: list[dict[str, Any]] = []
        self._current_row: int = 0  # 1-indexed, 0 = not iterating

        if data:
            for row in data:
                normalized: dict[str, Any] = {k.upper(): v for k, v in row.items()}
                self._data.append(normalized)

    @property
    def RecordCount(self) -> int:
        """Number of rows in the query."""
        return len(self._data)

    @property
    def RECORDCOUNT(self) -> int:
        """Case-insensitive alias."""
        return self.RecordCount

    @property
    def ColumnList(self) -> str:
        """Comma-delimited list of column names."""
        return ",".join(self._columns)

    @property
    def COLUMNLIST(self) -> str:
        """Case-insensitive alias."""
        return self.ColumnList

    @property
    def CurrentRow(self) -> int:
        """Current row number during iteration (1-indexed)."""
        return max(1, self._current_row)

    @property
    def CURRENTROW(self) -> int:
        """Case-insensitive alias."""
        return self.CurrentRow

    def add_row(self, row_data: dict[str, Any] | None = None) -> int:
        """Add a row and return the new row count."""
        normalized: dict[str, Any] = {}
        if row_data:
            normalized = {k.upper(): v for k, v in row_data.items()}
        # Ensure all columns have a value
        for col in self._columns:
            if col not in normalized:
                normalized[col] = ""
        self._data.append(normalized)
        return len(self._data)

    def add_column(self, name: str, default: Any = "") -> None:
        """Add a new column to the query."""
        col_name: str = name.upper()
        if col_name not in self._columns:
            self._columns.append(col_name)
        for row in self._data:
            if col_name not in row:
                row[col_name] = default

    def set_cell(self, column: str, row: int, value: Any) -> None:
        """Set a cell value (1-indexed row)."""
        col_name: str = column.upper()
        if row < 1 or row > len(self._data):
            raise IndexError(f"Row {row} out of range [1..{len(self._data)}]")
        self._data[row - 1][col_name] = value

    def get_cell(self, column: str, row: int) -> Any:
        """Get a cell value (1-indexed row)."""
        col_name: str = column.upper()
        if row < 1 or row > len(self._data):
            raise IndexError(f"Row {row} out of range [1..{len(self._data)}]")
        return self._data[row - 1].get(col_name, "")

    def get_column(self, name: str) -> CFQueryColumn:
        """Get a column as a CFQueryColumn object."""
        col_name: str = name.upper()
        values: list[Any] = [row.get(col_name, "") for row in self._data]
        return CFQueryColumn(col_name, values)

    def __getattr__(self, name: str) -> Any:
        """Support query.columnName access."""
        if name.startswith("_"):
            raise AttributeError(name)
        upper_name: str = name.upper()
        # Check built-in properties first
        if upper_name == "RECORDCOUNT":
            return self.RecordCount
        if upper_name == "COLUMNLIST":
            return self.ColumnList
        if upper_name == "CURRENTROW":
            return self.CurrentRow
        # Column access
        if upper_name in self._columns:
            if self._current_row > 0:
                # During iteration, return current row's value
                return self._data[self._current_row - 1].get(upper_name, "")
            # Outside iteration, return first row value (CF behavior)
            if self._data:
                return self._data[0].get(upper_name, "")
            return ""
        raise AttributeError(f"CFQuery has no column '{name}'")

    def __getitem__(self, key: Any) -> Any:
        """Support query["columnName"] and query[rowNum] access."""
        if isinstance(key, str):
            upper_key: str = key.upper()
            if self._current_row > 0:
                return self._data[self._current_row - 1].get(upper_key, "")
            # Outside iteration, return first row value (CF behavior)
            if self._data:
                return self._data[0].get(upper_key, "")
            return ""
        if isinstance(key, (int, float)):
            row_idx: int = int(key)
            if row_idx < 1 or row_idx > len(self._data):
                raise IndexError(f"Row {row_idx} out of range")
            return CFStruct(self._data[row_idx - 1])
        raise TypeError(f"CFQuery index must be str or int, got {type(key).__name__}")

    def __iter__(self) -> Iterator["CFQuery"]:
        """Iterate over rows, yielding self with _current_row updated."""
        for i in range(len(self._data)):
            self._current_row = i + 1
            yield self
        self._current_row = 0

    def __len__(self) -> int:
        return len(self._data)

    def __bool__(self) -> bool:
        return len(self._data) > 0

    def __repr__(self) -> str:
        return f"CFQuery(name={self._name!r}, columns={self._columns}, rows={len(self._data)})"


def query_new(column_list: str, column_types: str = "") -> CFQuery:
    """CF QueryNew() - create an empty query with specified columns."""
    columns: list[str] = [c.strip() for c in column_list.split(",") if c.strip()]
    return CFQuery(columns=columns)
