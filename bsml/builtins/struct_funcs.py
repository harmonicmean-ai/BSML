"""Struct built-in functions for ColdFusion compatibility (Phase 3).

Uses the CFStruct class from bsml.runtime.cf_struct which provides
case-insensitive key access consistent with ColdFusion structs.
"""

import copy
from typing import Any

from bsml.builtins import register_builtin
from bsml.runtime.type_coercion import cf_to_string
from bsml.runtime.cf_struct import CFStruct
from bsml.runtime.cf_array import CFArray


# ---------------------------------------------------------------------------
# Struct creation
# ---------------------------------------------------------------------------


def _cf_struct_new() -> CFStruct:
    """CF StructNew() - create a new empty CF struct."""
    return CFStruct()


# ---------------------------------------------------------------------------
# Struct modification
# ---------------------------------------------------------------------------


def _cf_struct_insert(struct: Any, key: Any, value: Any, allow_overwrite: Any = True) -> bool:
    """CF StructInsert(struct, key, value[, allowOverwrite]) - insert a key/value pair.

    If allowOverwrite is False and the key exists, raises an error.
    Returns True on success.
    """
    if not isinstance(struct, (CFStruct, dict)):
        raise TypeError(f"StructInsert(): expected struct, got {type(struct).__name__}")
    k: str = cf_to_string(key)
    if not allow_overwrite and k.upper() in (str(x).upper() for x in struct.keys()):
        raise ValueError(f"StructInsert(): key '{k}' already exists and overwrite is not allowed")
    struct[k] = value
    return True


def _cf_struct_delete(struct: Any, key: Any, indicate_not_existing: Any = False) -> bool:
    """CF StructDelete(struct, key[, indicateNotExisting]) - remove a key.

    If indicateNotExisting is True, returns True if the key existed, False if not.
    If False (default), always returns True and ignores missing keys.
    """
    if not isinstance(struct, (CFStruct, dict)):
        raise TypeError(f"StructDelete(): expected struct, got {type(struct).__name__}")
    k: str = cf_to_string(key)
    if isinstance(struct, CFStruct):
        exists: bool = k in struct
    else:
        exists = k in struct
    if exists:
        del struct[k]
        return True
    if indicate_not_existing:
        return False
    return True


def _cf_struct_find(struct: Any, key: Any) -> Any:
    """CF StructFind(struct, key) - find a value by key. Returns the value or raises error."""
    if not isinstance(struct, (CFStruct, dict)):
        raise TypeError(f"StructFind(): expected struct, got {type(struct).__name__}")
    k: str = cf_to_string(key)
    try:
        return struct[k]
    except KeyError:
        raise KeyError(f"StructFind(): key '{k}' not found")


def _cf_struct_key_exists(struct: Any, key: Any) -> bool:
    """CF StructKeyExists(struct, key) - returns True if the key exists."""
    if not isinstance(struct, (CFStruct, dict)):
        raise TypeError(f"StructKeyExists(): expected struct, got {type(struct).__name__}")
    k: str = cf_to_string(key)
    return k in struct


def _cf_struct_key_list(struct: Any, delimiter: Any = ",") -> str:
    """CF StructKeyList(struct[, delimiter]) - returns a delimited list of keys."""
    if not isinstance(struct, (CFStruct, dict)):
        raise TypeError(f"StructKeyList(): expected struct, got {type(struct).__name__}")
    d: str = cf_to_string(delimiter)
    return d.join(str(k) for k in struct.keys())


def _cf_struct_key_array(struct: Any) -> CFArray:
    """CF StructKeyArray(struct) - returns an array of keys."""
    if not isinstance(struct, (CFStruct, dict)):
        raise TypeError(f"StructKeyArray(): expected struct, got {type(struct).__name__}")
    return CFArray(list(struct.keys()))


def _cf_struct_count(struct: Any) -> int:
    """CF StructCount(struct) - returns the number of key/value pairs."""
    if not isinstance(struct, (CFStruct, dict)):
        raise TypeError(f"StructCount(): expected struct, got {type(struct).__name__}")
    return len(struct)


def _cf_struct_clear(struct: Any) -> bool:
    """CF StructClear(struct) - remove all key/value pairs. Returns True."""
    if not isinstance(struct, (CFStruct, dict)):
        raise TypeError(f"StructClear(): expected struct, got {type(struct).__name__}")
    struct.clear()
    return True


def _cf_struct_copy(struct: Any) -> CFStruct:
    """CF StructCopy(struct) - returns a shallow copy of the struct."""
    if isinstance(struct, CFStruct):
        return struct.copy()
    if isinstance(struct, dict):
        return CFStruct(struct)
    raise TypeError(f"StructCopy(): expected struct, got {type(struct).__name__}")


def _cf_struct_append(struct1: Any, struct2: Any, overwrite: Any = True) -> bool:
    """CF StructAppend(struct1, struct2[, overwriteFlag]) - copy all keys from struct2 into struct1.

    If overwriteFlag is False, existing keys in struct1 are not overwritten.
    Returns True.
    """
    if not isinstance(struct1, (CFStruct, dict)):
        raise TypeError(f"StructAppend(): struct1 must be a struct, got {type(struct1).__name__}")
    if not isinstance(struct2, (CFStruct, dict)):
        raise TypeError(f"StructAppend(): struct2 must be a struct, got {type(struct2).__name__}")
    for k, v in struct2.items():
        if overwrite or k not in struct1:
            struct1[k] = v
    return True


def _cf_struct_is_empty(struct: Any) -> bool:
    """CF StructIsEmpty(struct) - returns True if the struct has no keys."""
    if not isinstance(struct, (CFStruct, dict)):
        raise TypeError(f"StructIsEmpty(): expected struct, got {type(struct).__name__}")
    return len(struct) == 0


def _cf_duplicate(value: Any) -> Any:
    """CF Duplicate(value) - deep copy any CF value (struct, array, or simple value)."""
    return copy.deepcopy(value)


def _cf_is_struct(value: Any) -> bool:
    """CF IsStruct(value) - returns True if the value is a CF struct or Python dict."""
    return isinstance(value, (CFStruct, dict))


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------


def register() -> None:
    """Register all struct built-in functions."""
    register_builtin("STRUCTNEW", _cf_struct_new)
    register_builtin("STRUCTINSERT", _cf_struct_insert)
    register_builtin("STRUCTDELETE", _cf_struct_delete)
    register_builtin("STRUCTFIND", _cf_struct_find)
    register_builtin("STRUCTKEYEXISTS", _cf_struct_key_exists)
    register_builtin("STRUCTKEYLIST", _cf_struct_key_list)
    register_builtin("STRUCTKEYARRAY", _cf_struct_key_array)
    register_builtin("STRUCTCOUNT", _cf_struct_count)
    register_builtin("STRUCTCLEAR", _cf_struct_clear)
    register_builtin("STRUCTCOPY", _cf_struct_copy)
    register_builtin("STRUCTAPPEND", _cf_struct_append)
    register_builtin("STRUCTISEMPTY", _cf_struct_is_empty)
    register_builtin("DUPLICATE", _cf_duplicate)
    register_builtin("ISSTRUCT", _cf_is_struct)
