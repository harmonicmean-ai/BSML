"""CF variable scope chain resolution.

CF has a well-defined scope lookup chain. Unqualified variable access
walks the chain until a match is found.  Qualified access
(e.g. ``variables.foo``) goes directly to the named scope.

Scope precedence (unqualified, CF5):
  local -> arguments -> variables -> form -> url -> cgi ->
  cookie -> session -> application -> server
"""

from __future__ import annotations

from typing import Any

from bsml.runtime.cf_struct import CFStruct
from bsml.runtime.exceptions import UndefinedVariableError


# Ordered scope search chain for unqualified lookups
_SCOPE_CHAIN: list[str] = [
    "LOCAL",
    "ARGUMENTS",
    "VARIABLES",
    "FORM",
    "URL",
    "CGI",
    "COOKIE",
    "SESSION",
    "APPLICATION",
    "SERVER",
]


class ScopeManager:
    """Manages all CF variable scopes for a single request."""

    def __init__(self):
        self._scopes: dict[str, CFStruct] = {}
        for scope_name in _SCOPE_CHAIN:
            self._scopes[scope_name] = CFStruct()
        # Function scope stack for <cffunction> calls
        self._function_stack: list[dict[str, CFStruct]] = []

    def get_scope(self, name: str) -> CFStruct:
        """Get a scope dict by name (case-insensitive)."""
        key: str = name.upper()
        if key not in self._scopes:
            self._scopes[key] = CFStruct()
        return self._scopes[key]

    def set(self, scope_name: str, var_name: str, value: Any) -> None:
        """Set a variable in a specific scope."""
        self.get_scope(scope_name)[var_name.upper()] = value

    def get(self, scope_name: str, var_name: str) -> Any:
        """Get a variable from a specific scope."""
        return self.get_scope(scope_name)[var_name.upper()]

    def has(self, scope_name: str, var_name: str) -> bool:
        """Check if a variable exists in a specific scope."""
        return var_name.upper() in self.get_scope(scope_name)

    def resolve(self, name: str) -> Any:
        """Resolve a variable name, possibly qualified (scope.var.sub).

        Qualified: "variables.foo" -> scope["VARIABLES"]["FOO"]
        Unqualified: "foo" -> walk the scope chain
        Dotted after first segment: "foo.bar.baz" -> resolve "foo", then
        navigate .bar.baz via attribute/key access.
        """
        parts: list[str] = name.split(".")
        first: str = parts[0].upper()

        # Check if first part is a known scope name
        if first in self._scopes and len(parts) > 1:
            scope: CFStruct = self._scopes[first]
            return self._navigate(scope, parts[1:])

        # Unqualified: walk the chain
        for scope_name in _SCOPE_CHAIN:
            scope = self._scopes[scope_name]
            if first in scope:
                value: Any = scope[first]
                if len(parts) > 1:
                    return self._navigate_value(value, parts[1:])
                return value

        raise UndefinedVariableError(name)

    def resolve_or_default(self, name: str, default: Any = "") -> Any:
        """Resolve a variable, returning default if not found."""
        try:
            return self.resolve(name)
        except (UndefinedVariableError, KeyError, AttributeError):
            return default

    def is_defined(self, name: str) -> bool:
        """Check if a variable is defined anywhere in the scope chain."""
        try:
            self.resolve(name)
            return True
        except (UndefinedVariableError, KeyError, AttributeError):
            return False

    def set_variable(self, name: str, value: Any) -> None:
        """Set a variable using a possibly-qualified name.

        "variables.foo" -> scope VARIABLES, key FOO
        "foo" -> scope VARIABLES, key FOO (default)
        """
        parts: list[str] = name.split(".")
        first: str = parts[0].upper()

        if first in self._scopes and len(parts) > 1:
            # Qualified: set in the named scope
            scope: CFStruct = self._scopes[first]
            if len(parts) == 2:
                scope[parts[1].upper()] = value
            else:
                self._navigate_and_set(scope, parts[1:], value)
        else:
            # Unqualified: set in VARIABLES scope
            if len(parts) == 1:
                self._scopes["VARIABLES"][first] = value
            else:
                # e.g. "foo.bar" -> set foo in VARIABLES, then navigate
                if first not in self._scopes["VARIABLES"]:
                    self._scopes["VARIABLES"][first] = CFStruct()
                self._navigate_and_set(
                    self._scopes["VARIABLES"], parts, value
                )

    def _navigate(self, scope: CFStruct, parts: list[str]) -> Any:
        """Navigate into a scope through dotted parts."""
        current: Any = scope
        for part in parts:
            key: str = part.upper()
            if isinstance(current, dict):
                current = current[key]
            elif hasattr(current, key):
                current = getattr(current, key)
            else:
                raise UndefinedVariableError(".".join(parts))
        return current

    def _navigate_value(self, value: Any, parts: list[str]) -> Any:
        """Navigate into a value through dotted parts."""
        current: Any = value
        for part in parts:
            key: str = part.upper()
            if isinstance(current, dict):
                if key in current:
                    current = current[key]
                else:
                    raise UndefinedVariableError(".".join(parts))
            elif hasattr(current, "__getattr__"):
                current = getattr(current, key)
            elif hasattr(current, key):
                current = getattr(current, key)
            else:
                raise UndefinedVariableError(".".join(parts))
        return current

    def _navigate_and_set(self, scope: Any, parts: list[str], value: Any) -> None:
        """Navigate through parts and set the final key."""
        current: Any = scope
        for part in parts[:-1]:
            key: str = part.upper()
            if isinstance(current, dict):
                if key not in current:
                    current[key] = CFStruct()
                current = current[key]
            else:
                if not hasattr(current, key):
                    setattr(current, key, CFStruct())
                current = getattr(current, key)
        final_key: str = parts[-1].upper()
        if isinstance(current, dict):
            current[final_key] = value
        else:
            setattr(current, final_key, value)

    # ---- Function scope management ----

    def push_function_scope(self) -> None:
        """Push a new function scope (for <cffunction> calls)."""
        saved: dict[str, CFStruct] = {
            "LOCAL": self._scopes["LOCAL"],
            "ARGUMENTS": self._scopes["ARGUMENTS"],
        }
        self._function_stack.append(saved)
        self._scopes["LOCAL"] = CFStruct()
        self._scopes["ARGUMENTS"] = CFStruct()

    def pop_function_scope(self) -> None:
        """Pop a function scope, restoring previous local/arguments."""
        if self._function_stack:
            saved: dict[str, CFStruct] = self._function_stack.pop()
            self._scopes["LOCAL"] = saved["LOCAL"]
            self._scopes["ARGUMENTS"] = saved["ARGUMENTS"]
