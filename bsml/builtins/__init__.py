"""BSML built-in function registry.

All CF built-in function names are case-insensitive. The registry stores
them in uppercase for uniform lookup.
"""

from typing import Callable, Any

_BUILTIN_REGISTRY: dict[str, Callable[..., Any]] = {}


def register_builtin(name: str, func: Callable[..., Any]) -> None:
    """Register a built-in CF function under its uppercase name."""
    _BUILTIN_REGISTRY[name.upper()] = func


def resolve_function(name: str, scope_manager: Any = None) -> Callable[..., Any]:
    """Look up a function by name, checking UDFs in scope first, then builtins.

    When *scope_manager* is provided the function first attempts to resolve
    *name* from the variable scopes (user-defined functions live there).
    Falls back to the built-in registry.  Raises KeyError if not found
    anywhere.
    """
    key: str = name.upper()
    # Check user-defined functions first (stored in variables scope)
    if scope_manager is not None:
        try:
            val: Any = scope_manager.resolve(key)
            if callable(val):
                return val
        except Exception:
            pass
    # Fall back to built-in registry
    if key not in _BUILTIN_REGISTRY:
        raise KeyError(f"Unknown built-in function: {name}")
    return _BUILTIN_REGISTRY[key]


def has_builtin(name: str) -> bool:
    """Return True if a built-in with the given name exists."""
    return name.upper() in _BUILTIN_REGISTRY


_INITIALIZED: bool = False


def init_builtins() -> None:
    """Register all built-in functions. Called once at startup."""
    global _INITIALIZED
    if _INITIALIZED:
        return
    _INITIALIZED = True

    from bsml.builtins import string_funcs
    from bsml.builtins import numeric_funcs
    from bsml.builtins import decision_funcs
    from bsml.builtins import misc_funcs
    from bsml.builtins import date_funcs
    from bsml.builtins import list_funcs
    from bsml.builtins import array_funcs
    from bsml.builtins import struct_funcs
    from bsml.builtins import query_funcs
    from bsml.builtins import conversion_funcs

    string_funcs.register()
    numeric_funcs.register()
    decision_funcs.register()
    misc_funcs.register()
    date_funcs.register()
    list_funcs.register()
    array_funcs.register()
    struct_funcs.register()
    query_funcs.register()
    conversion_funcs.register()
