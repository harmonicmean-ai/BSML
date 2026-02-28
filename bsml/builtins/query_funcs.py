"""Query built-in functions (Phase 2).

Implements CF query manipulation functions: QueryNew, QueryAddRow,
QueryAddColumn, QuerySetCell, IsQuery, ValueList, QuotedValueList.
"""

from typing import Any

from bsml.builtins import register_builtin
from bsml.runtime.query import CFQuery
from bsml.runtime.type_coercion import cf_to_string, cf_to_number


def _cf_query_new(column_list: str, column_types: str = "") -> CFQuery:
    """CF QueryNew(columnList [, columnTypes]) - create an empty query.

    Args:
        column_list: Comma-delimited list of column names.
        column_types: Optional comma-delimited list of column types (ignored
            at runtime -- CF compatibility only).

    Returns:
        An empty CFQuery with the specified columns.
    """
    columns: list[str] = [c.strip() for c in column_list.split(",") if c.strip()]
    return CFQuery(columns=columns)


def _cf_query_add_row(query: CFQuery, row_data: Any = None) -> int:
    """CF QueryAddRow(query [, rowData]) - add a row and return new row count.

    Args:
        query: The CFQuery to add a row to.
        row_data: Optional dict/struct of column-value pairs for the new row.

    Returns:
        The new row count after adding the row.
    """
    if row_data is not None and isinstance(row_data, dict):
        return query.add_row(dict(row_data))
    return query.add_row()


def _cf_query_add_column(query: CFQuery, column_name: str,
                         column_type: str = "varchar",
                         values: Any = None) -> None:
    """CF QueryAddColumn(query, columnName [, columnType] [, values]) - add a column.

    Args:
        query: The CFQuery to add a column to.
        column_name: Name of the new column.
        column_type: Type of the column (ignored at runtime -- CF compatibility).
        values: Optional list/array of values for existing rows.
    """
    query.add_column(column_name)
    if values is not None:
        # Set values for existing rows
        if hasattr(values, "__iter__") and not isinstance(values, str):
            for i, val in enumerate(values):
                row_num: int = i + 1
                if row_num <= query.RecordCount:
                    query.set_cell(column_name, row_num, val)


def _cf_query_set_cell(query: CFQuery, column: str, value: Any,
                       row: int = 0) -> None:
    """CF QuerySetCell(query, column, value [, row]) - set a cell value.

    Args:
        query: The CFQuery to modify.
        column: Column name.
        value: Value to set.
        row: 1-indexed row number. If 0, uses the current row during
            iteration or the last row.
    """
    if row == 0:
        # Default to current row during iteration, or last row
        row = max(query.CurrentRow, query.RecordCount)
    query.set_cell(column, int(cf_to_number(row)), value)


def _cf_is_query(value: Any) -> bool:
    """CF IsQuery(value) - return True if value is a CFQuery object.

    Args:
        value: The value to check.

    Returns:
        True if the value is a CFQuery instance.
    """
    return isinstance(value, CFQuery)


def _cf_value_list(query: CFQuery, column: str, delimiter: str = ",") -> str:
    """CF ValueList(query.column [, delimiter]) - return delimited list of column values.

    Args:
        query: The CFQuery to extract values from.
        column: Column name.
        delimiter: Delimiter string (defaults to comma).

    Returns:
        A delimiter-separated string of column values.
    """
    col_name: str = column.upper()
    values: list[str] = []
    for i in range(1, query.RecordCount + 1):
        values.append(cf_to_string(query.get_cell(col_name, i)))
    return delimiter.join(values)


def _cf_quoted_value_list(query: CFQuery, column: str,
                          delimiter: str = ",") -> str:
    """CF QuotedValueList(query.column [, delimiter]) - return quoted delimited list.

    Args:
        query: The CFQuery to extract values from.
        column: Column name.
        delimiter: Delimiter string (defaults to comma).

    Returns:
        A delimiter-separated string of single-quoted column values.
    """
    col_name: str = column.upper()
    values: list[str] = []
    for i in range(1, query.RecordCount + 1):
        val_str: str = cf_to_string(query.get_cell(col_name, i))
        values.append(f"'{val_str}'")
    return delimiter.join(values)


def register() -> None:
    """Register query built-in functions."""
    register_builtin("QUERYNEW", _cf_query_new)
    register_builtin("QUERYADDROW", _cf_query_add_row)
    register_builtin("QUERYADDCOLUMN", _cf_query_add_column)
    register_builtin("QUERYSETCELL", _cf_query_set_cell)
    register_builtin("ISQUERY", _cf_is_query)
    register_builtin("VALUELIST", _cf_value_list)
    register_builtin("QUOTEDVALUELIST", _cf_quoted_value_list)
