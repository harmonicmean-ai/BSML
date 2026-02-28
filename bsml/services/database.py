"""SQLAlchemy database service for BSML.

Manages per-datasource database connections and provides
query execution with parameterized SQL.
"""

from __future__ import annotations

from contextlib import contextmanager
from typing import Any, Generator

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine, Connection, CursorResult

from bsml.runtime.query import CFQuery


class DatabaseService:
    """Manages database connections and query execution."""

    def __init__(self):
        self._engines: dict[str, Engine] = {}

    def configure_datasource(self, name: str, connection_string: str) -> None:
        """Register a named datasource with its connection string."""
        key: str = name.upper()
        self._engines[key] = create_engine(connection_string)

    def get_engine(self, datasource: str) -> Engine:
        """Get the SQLAlchemy engine for a datasource."""
        key: str = datasource.upper()
        if key not in self._engines:
            raise ValueError(f"Unknown datasource: {datasource}")
        return self._engines[key]

    def execute_query(self, datasource: str, sql: str,
                      params: dict[str, Any] | None = None,
                      query_name: str = "") -> CFQuery:
        """Execute a SQL query and return a CFQuery result.

        For SELECT queries, returns the result rows.  For DML/DDL
        statements (INSERT, UPDATE, DELETE, CREATE, etc.) that do not
        return rows, commits the transaction and returns an empty CFQuery.
        """
        engine: Engine = self.get_engine(datasource)
        with engine.connect() as conn:
            result: CursorResult = conn.execute(text(sql), params or {})

            # Non-SELECT statements (DDL/DML) don't return rows
            if not result.returns_rows:
                conn.commit()
                return CFQuery(columns=[], data=[], name=query_name)

            columns: list[str] = list(result.keys())
            data: list[dict[str, Any]] = []
            for row in result:
                row_dict: dict[str, Any] = {}
                for i, col in enumerate(columns):
                    row_dict[col] = row[i]
                data.append(row_dict)

            return CFQuery(columns=columns, data=data, name=query_name)

    def execute_update(self, datasource: str, sql: str,
                       params: dict[str, Any] | None = None) -> int:
        """Execute an INSERT/UPDATE/DELETE and return affected row count."""
        engine: Engine = self.get_engine(datasource)
        with engine.connect() as conn:
            result: CursorResult = conn.execute(text(sql), params or {})
            conn.commit()
            return result.rowcount

    def execute_insert(self, datasource: str, table: str,
                       data: dict[str, Any]) -> int:
        """Insert a row into a table using parameterized SQL."""
        columns: list[str] = list(data.keys())
        placeholders: list[str] = [f":{col}" for col in columns]
        sql: str = f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({', '.join(placeholders)})"
        return self.execute_update(datasource, sql, data)

    def execute_table_update(self, datasource: str, table: str,
                             data: dict[str, Any],
                             where_col: str = "id") -> int:
        """Update a row in a table using parameterized SQL."""
        set_cols: list[str] = [f"{col} = :{col}" for col in data.keys() if col.upper() != where_col.upper()]
        where_val: Any = data.get(where_col, data.get(where_col.upper()))
        sql: str = f"UPDATE {table} SET {', '.join(set_cols)} WHERE {where_col} = :_where_val"
        params: dict[str, Any] = dict(data)
        params["_where_val"] = where_val
        return self.execute_update(datasource, sql, params)

    @contextmanager
    def transaction(self, datasource: str) -> Generator[Connection, None, None]:
        """Context manager for database transactions."""
        engine: Engine = self.get_engine(datasource)
        with engine.connect() as conn:
            trans = conn.begin()
            try:
                yield conn
                trans.commit()
            except Exception:
                trans.rollback()
                raise

    def close_all(self) -> None:
        """Dispose all engine connections."""
        for engine in self._engines.values():
            engine.dispose()
        self._engines.clear()
