"""Case-insensitive struct (dictionary) for CF compatibility.

CF structs are case-insensitive on keys and support both bracket and dot
notation.  Internally, keys are stored in uppercase for uniform lookup.
"""

from __future__ import annotations

from collections import OrderedDict
from typing import Any, Iterator


class CFStruct(OrderedDict):
    """A case-insensitive ordered dictionary mimicking CF structs."""

    def __init__(self, *args: Any, **kwargs: Any):
        super().__init__()
        if args:
            if isinstance(args[0], dict):
                for k, v in args[0].items():
                    self[k] = v
            else:
                for k, v in args[0]:
                    self[k] = v
        for k, v in kwargs.items():
            self[k] = v

    def __setitem__(self, key: Any, value: Any) -> None:
        super().__setitem__(str(key).upper(), value)

    def __getitem__(self, key: Any) -> Any:
        return super().__getitem__(str(key).upper())

    def __contains__(self, key: Any) -> bool:
        return super().__contains__(str(key).upper())

    def __delitem__(self, key: Any) -> None:
        super().__delitem__(str(key).upper())

    def get(self, key: Any, default: Any = None) -> Any:
        return super().get(str(key).upper(), default)

    def pop(self, key: Any, *args: Any) -> Any:
        return super().pop(str(key).upper(), *args)

    def __getattr__(self, name: str) -> Any:
        if name.startswith("_"):
            raise AttributeError(name)
        try:
            return self[name]
        except KeyError:
            raise AttributeError(f"CFStruct has no key '{name}'")

    def __setattr__(self, name: str, value: Any) -> None:
        if name.startswith("_"):
            super().__setattr__(name, value)
        else:
            self[name] = value

    def key_list(self, delimiter: str = ",") -> str:
        """Return a delimited list of keys (CF StructKeyList)."""
        return delimiter.join(self.keys())

    def copy(self) -> "CFStruct":
        """Return a shallow copy."""
        new: CFStruct = CFStruct()
        for k, v in self.items():
            OrderedDict.__setitem__(new, k, v)
        return new

    def __repr__(self) -> str:
        items: str = ", ".join(f"{k}: {v!r}" for k, v in self.items())
        return f"CFStruct({{{items}}})"
