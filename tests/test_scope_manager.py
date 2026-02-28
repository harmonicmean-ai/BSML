"""Tests for the BSML runtime scope manager."""

import pytest

from bsml.runtime.cf_struct import CFStruct
from bsml.runtime.exceptions import UndefinedVariableError
from bsml.runtime.scope_manager import ScopeManager


class TestScopeManager:
    """Tests for ScopeManager."""

    def test_set_and_get_variables_scope(self) -> None:
        sm: ScopeManager = ScopeManager()
        sm.set("variables", "foo", 42)
        assert sm.get("variables", "foo") == 42

    def test_case_insensitive_variable_names(self) -> None:
        sm: ScopeManager = ScopeManager()
        sm.set("variables", "MyVar", "hello")
        assert sm.get("variables", "myvar") == "hello"
        assert sm.get("variables", "MYVAR") == "hello"

    def test_case_insensitive_scope_names(self) -> None:
        sm: ScopeManager = ScopeManager()
        sm.set("Variables", "x", 1)
        assert sm.get("VARIABLES", "x") == 1

    def test_resolve_unqualified(self) -> None:
        sm: ScopeManager = ScopeManager()
        sm.set("variables", "greeting", "hello")
        assert sm.resolve("greeting") == "hello"

    def test_resolve_qualified(self) -> None:
        sm: ScopeManager = ScopeManager()
        sm.set("url", "id", "123")
        assert sm.resolve("url.id") == "123"

    def test_resolve_scope_chain_precedence(self) -> None:
        sm: ScopeManager = ScopeManager()
        sm.set("variables", "x", "from_variables")
        sm.set("url", "x", "from_url")
        # Variables comes before URL in the chain
        assert sm.resolve("x") == "from_variables"

    def test_resolve_undefined_raises(self) -> None:
        sm: ScopeManager = ScopeManager()
        with pytest.raises(UndefinedVariableError):
            sm.resolve("nonexistent")

    def test_resolve_or_default(self) -> None:
        sm: ScopeManager = ScopeManager()
        assert sm.resolve_or_default("nonexistent", "default_val") == "default_val"

    def test_is_defined_true(self) -> None:
        sm: ScopeManager = ScopeManager()
        sm.set("variables", "exists", True)
        assert sm.is_defined("exists") is True

    def test_is_defined_false(self) -> None:
        sm: ScopeManager = ScopeManager()
        assert sm.is_defined("nope") is False

    def test_is_defined_qualified(self) -> None:
        sm: ScopeManager = ScopeManager()
        sm.set("form", "field1", "value1")
        assert sm.is_defined("form.field1") is True
        assert sm.is_defined("form.field2") is False

    def test_set_variable_unqualified(self) -> None:
        sm: ScopeManager = ScopeManager()
        sm.set_variable("x", 42)
        assert sm.get("variables", "x") == 42

    def test_set_variable_qualified(self) -> None:
        sm: ScopeManager = ScopeManager()
        sm.set_variable("session.user", "alice")
        assert sm.get("session", "user") == "alice"

    def test_push_pop_function_scope(self) -> None:
        sm: ScopeManager = ScopeManager()
        sm.set("local", "x", "outer")
        sm.push_function_scope()
        sm.set("local", "x", "inner")
        assert sm.get("local", "x") == "inner"
        sm.pop_function_scope()
        assert sm.get("local", "x") == "outer"

    def test_multiple_scopes(self) -> None:
        sm: ScopeManager = ScopeManager()
        sm.set("variables", "a", 1)
        sm.set("form", "b", 2)
        sm.set("url", "c", 3)
        assert sm.resolve("a") == 1
        assert sm.resolve("b") == 2
        assert sm.resolve("c") == 3

    def test_dotted_navigation(self) -> None:
        sm: ScopeManager = ScopeManager()
        struct: CFStruct = CFStruct()
        struct["name"] = "test"
        sm.set("variables", "obj", struct)
        assert sm.resolve("obj.name") == "test"


class TestTypeCoercion:
    """Tests for CF type coercion functions."""

    def test_cf_to_bool_true_values(self) -> None:
        from bsml.runtime.type_coercion import cf_to_bool
        assert cf_to_bool(True) is True
        assert cf_to_bool(1) is True
        assert cf_to_bool("true") is True
        assert cf_to_bool("yes") is True
        assert cf_to_bool("1") is True
        assert cf_to_bool(42) is True

    def test_cf_to_bool_false_values(self) -> None:
        from bsml.runtime.type_coercion import cf_to_bool
        assert cf_to_bool(False) is False
        assert cf_to_bool(0) is False
        assert cf_to_bool("false") is False
        assert cf_to_bool("no") is False
        assert cf_to_bool("0") is False
        assert cf_to_bool("") is False

    def test_cf_compare_eq(self) -> None:
        from bsml.runtime.type_coercion import cf_compare_eq
        assert cf_compare_eq("hello", "HELLO") is True
        assert cf_compare_eq(1, "1") is True
        assert cf_compare_eq("", 0) is True
        assert cf_compare_eq("hello", "world") is False

    def test_cf_compare_gt(self) -> None:
        from bsml.runtime.type_coercion import cf_compare_gt
        assert cf_compare_gt(10, 5) is True
        assert cf_compare_gt(5, 10) is False
        assert cf_compare_gt("10", "5") is True

    def test_cf_concat(self) -> None:
        from bsml.runtime.type_coercion import cf_concat
        assert cf_concat("hello", " world") == "hello world"
        assert cf_concat("num", 42) == "num42"

    def test_cf_add(self) -> None:
        from bsml.runtime.type_coercion import cf_add
        assert cf_add(10, 20) == 30
        assert cf_add("10", "20") == 30

    def test_cf_to_number(self) -> None:
        from bsml.runtime.type_coercion import cf_to_number
        assert cf_to_number("42") == 42
        assert cf_to_number("3.14") == 3.14
        assert cf_to_number("") == 0
        assert cf_to_number(True) == 1
        assert cf_to_number(False) == 0


class TestCFArray:
    """Tests for 1-indexed CFArray."""

    def test_one_indexed_access(self) -> None:
        from bsml.runtime.cf_array import CFArray
        arr: CFArray = CFArray([10, 20, 30])
        assert arr[1] == 10
        assert arr[2] == 20
        assert arr[3] == 30

    def test_out_of_range(self) -> None:
        from bsml.runtime.cf_array import CFArray
        arr: CFArray = CFArray([1, 2, 3])
        with pytest.raises(IndexError):
            _ = arr[0]
        with pytest.raises(IndexError):
            _ = arr[4]

    def test_append(self) -> None:
        from bsml.runtime.cf_array import CFArray
        arr: CFArray = CFArray()
        arr.append("a")
        arr.append("b")
        assert len(arr) == 2
        assert arr[1] == "a"
        assert arr[2] == "b"

    def test_set_item(self) -> None:
        from bsml.runtime.cf_array import CFArray
        arr: CFArray = CFArray([1, 2, 3])
        arr[2] = 99
        assert arr[2] == 99


class TestCFStruct:
    """Tests for case-insensitive CFStruct."""

    def test_case_insensitive_keys(self) -> None:
        s: CFStruct = CFStruct()
        s["Name"] = "test"
        assert s["name"] == "test"
        assert s["NAME"] == "test"

    def test_dot_access(self) -> None:
        s: CFStruct = CFStruct()
        s["key"] = "value"
        assert s.KEY == "value"

    def test_contains(self) -> None:
        s: CFStruct = CFStruct()
        s["foo"] = "bar"
        assert "foo" in s
        assert "FOO" in s
        assert "baz" not in s

    def test_key_list(self) -> None:
        s: CFStruct = CFStruct()
        s["a"] = 1
        s["b"] = 2
        assert s.key_list(",") == "A,B"
