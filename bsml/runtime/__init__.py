"""BSML runtime package."""

import html as _html_module
import importlib.util
import os
import sys
from types import ModuleType
from typing import Any


_include_counter: int = 0


def load_include(caller_file: str, relative_path: str) -> ModuleType:
    """Load a transpiled include file relative to the calling module.

    The *caller_file* is the ``__file__`` of the generated module that contains
    the ``<cfinclude>`` tag.  *relative_path* is the original template attribute
    with ``.cfm`` replaced by ``.py`` and native path separators.

    Returns the loaded module so the caller can invoke its ``render()`` function.
    """
    global _include_counter
    base_dir: str = os.path.dirname(os.path.abspath(caller_file))
    inc_path: str = os.path.normpath(os.path.join(base_dir, relative_path))

    _include_counter += 1
    mod_name: str = f"_bsml_include_{_include_counter}"

    spec = importlib.util.spec_from_file_location(mod_name, inc_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load include from {inc_path}")
    module: ModuleType = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = module
    spec.loader.exec_module(module)
    return module


def bsml_dump(value: Any, label: str | None = None) -> str:
    """Generate an HTML debug dump of a value, similar to <cfdump>."""
    from bsml.runtime.cf_struct import CFStruct
    from bsml.runtime.cf_array import CFArray
    from bsml.runtime.query import CFQuery

    def _dump_value(val: Any, depth: int = 0) -> str:
        if depth > 5:
            return _html_module.escape(repr(val))

        if isinstance(val, CFStruct):
            rows: str = ""
            for key in val:
                rows += (
                    f"<tr><td style=\"background:#e0e0ff;padding:2px 6px;\">"
                    f"<strong>{_html_module.escape(str(key))}</strong></td>"
                    f"<td style=\"padding:2px 6px;\">"
                    f"{_dump_value(val[key], depth + 1)}</td></tr>"
                )
            return (
                f"<table style=\"border:1px solid #99f;border-collapse:collapse;\">"
                f"<tr><th colspan=\"2\" style=\"background:#99f;color:#fff;"
                f"padding:2px 6px;\">struct</th></tr>{rows}</table>"
            )

        if isinstance(val, (CFArray, list)):
            rows = ""
            items: list[Any] = list(val) if isinstance(val, CFArray) else val
            for i, item in enumerate(items, 1):
                rows += (
                    f"<tr><td style=\"background:#ffe0e0;padding:2px 6px;\">"
                    f"{i}</td><td style=\"padding:2px 6px;\">"
                    f"{_dump_value(item, depth + 1)}</td></tr>"
                )
            return (
                f"<table style=\"border:1px solid #f99;border-collapse:collapse;\">"
                f"<tr><th colspan=\"2\" style=\"background:#f99;color:#fff;"
                f"padding:2px 6px;\">array</th></tr>{rows}</table>"
            )

        if isinstance(val, CFQuery):
            cols: list[str] = val.column_list.split(",") if val.column_list else []
            header: str = "".join(
                f"<th style=\"background:#9f9;padding:2px 6px;\">"
                f"{_html_module.escape(c)}</th>" for c in cols
            )
            body: str = ""
            for row_idx in range(1, val.record_count + 1):
                cells: str = ""
                for col in cols:
                    cell_val: Any = val[row_idx][col.strip()] if hasattr(val[row_idx], "__getitem__") else ""
                    cells += f"<td style=\"padding:2px 6px;\">{_html_module.escape(str(cell_val))}</td>"
                body += f"<tr>{cells}</tr>"
            return (
                f"<table style=\"border:1px solid #9f9;border-collapse:collapse;\">"
                f"<tr><th colspan=\"{len(cols)}\" style=\"background:#9f9;"
                f"color:#fff;padding:2px 6px;\">query (rows: {val.record_count})"
                f"</th></tr><tr>{header}</tr>{body}</table>"
            )

        return _html_module.escape(repr(val))

    result: str = "<div style=\"border:1px solid #999;padding:8px;margin:4px;font-family:monospace;\">"
    if label:
        result += f"<strong>{_html_module.escape(label)}</strong><br>"
    result += _dump_value(value)
    result += "</div>"
    return result
