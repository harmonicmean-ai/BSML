"""Tests for the BSML expression parser (Pratt parser)."""

import pytest

from bsml.parser.ast_nodes import (
    ASTNode,
    ArrayAccessNode,
    ArrayLiteralNode,
    BinaryOpNode,
    BooleanLiteralNode,
    DotAccessNode,
    FunctionCallNode,
    NumericLiteralNode,
    StringLiteralNode,
    StructLiteralNode,
    UnaryOpNode,
    VariableNode,
)
from bsml.parser.expr_parser import parse_expression


class TestNumericLiterals:
    """Test parsing of numeric literals."""

    def test_integer(self) -> None:
        node: ASTNode = parse_expression("42")
        assert isinstance(node, NumericLiteralNode)
        assert node.value == 42.0

    def test_float(self) -> None:
        node: ASTNode = parse_expression("3.14")
        assert isinstance(node, NumericLiteralNode)
        assert node.value == 3.14

    def test_zero(self) -> None:
        node: ASTNode = parse_expression("0")
        assert isinstance(node, NumericLiteralNode)
        assert node.value == 0.0

    def test_leading_dot_float(self) -> None:
        node: ASTNode = parse_expression(".5")
        assert isinstance(node, NumericLiteralNode)
        assert node.value == 0.5


class TestStringLiterals:
    """Test parsing of string literals."""

    def test_double_quoted_string(self) -> None:
        node: ASTNode = parse_expression('"hello world"')
        assert isinstance(node, StringLiteralNode)
        assert node.value == "hello world"

    def test_single_quoted_string(self) -> None:
        node: ASTNode = parse_expression("'goodbye'")
        assert isinstance(node, StringLiteralNode)
        assert node.value == "goodbye"

    def test_empty_string(self) -> None:
        node: ASTNode = parse_expression('""')
        assert isinstance(node, StringLiteralNode)
        assert node.value == ""

    def test_string_with_escaped_quotes(self) -> None:
        node: ASTNode = parse_expression('"she said ""hi"""')
        assert isinstance(node, StringLiteralNode)
        assert node.value == 'she said "hi"'


class TestBooleanLiterals:
    """Test parsing of boolean literals."""

    def test_true(self) -> None:
        node: ASTNode = parse_expression("true")
        assert isinstance(node, BooleanLiteralNode)
        assert node.value is True

    def test_false(self) -> None:
        node: ASTNode = parse_expression("false")
        assert isinstance(node, BooleanLiteralNode)
        assert node.value is False

    def test_yes(self) -> None:
        node: ASTNode = parse_expression("yes")
        assert isinstance(node, BooleanLiteralNode)
        assert node.value is True

    def test_no(self) -> None:
        node: ASTNode = parse_expression("no")
        assert isinstance(node, BooleanLiteralNode)
        assert node.value is False

    def test_case_insensitive_true(self) -> None:
        node: ASTNode = parse_expression("TRUE")
        assert isinstance(node, BooleanLiteralNode)
        assert node.value is True

    def test_case_insensitive_yes(self) -> None:
        node: ASTNode = parse_expression("YES")
        assert isinstance(node, BooleanLiteralNode)
        assert node.value is True


class TestVariableReferences:
    """Test parsing of variable references."""

    def test_simple_variable(self) -> None:
        node: ASTNode = parse_expression("myVar")
        assert isinstance(node, VariableNode)
        assert node.name == "myVar"

    def test_underscore_variable(self) -> None:
        node: ASTNode = parse_expression("_private")
        assert isinstance(node, VariableNode)
        assert node.name == "_private"


class TestDottedPaths:
    """Test parsing of dotted path access (scope.var)."""

    def test_simple_dot_access(self) -> None:
        node: ASTNode = parse_expression("variables.foo")
        assert isinstance(node, DotAccessNode)
        assert isinstance(node.obj, VariableNode)
        assert node.obj.name == "variables"
        assert node.property_name == "foo"

    def test_chained_dot_access(self) -> None:
        node: ASTNode = parse_expression("request.user.name")
        assert isinstance(node, DotAccessNode)
        assert node.property_name == "name"
        assert isinstance(node.obj, DotAccessNode)
        inner: DotAccessNode = node.obj
        assert inner.property_name == "user"
        assert isinstance(inner.obj, VariableNode)
        assert inner.obj.name == "request"


class TestArithmeticOperators:
    """Test parsing of arithmetic operators."""

    def test_addition(self) -> None:
        node: ASTNode = parse_expression("1 + 2")
        assert isinstance(node, BinaryOpNode)
        assert node.op == "+"
        assert isinstance(node.left, NumericLiteralNode)
        assert isinstance(node.right, NumericLiteralNode)

    def test_subtraction(self) -> None:
        node: ASTNode = parse_expression("10 - 3")
        assert isinstance(node, BinaryOpNode)
        assert node.op == "-"

    def test_multiplication(self) -> None:
        node: ASTNode = parse_expression("4 * 5")
        assert isinstance(node, BinaryOpNode)
        assert node.op == "*"

    def test_division(self) -> None:
        node: ASTNode = parse_expression("10 / 2")
        assert isinstance(node, BinaryOpNode)
        assert node.op == "/"

    def test_integer_division(self) -> None:
        node: ASTNode = parse_expression("10 \\ 3")
        assert isinstance(node, BinaryOpNode)
        assert node.op == "\\"

    def test_mod_operator(self) -> None:
        node: ASTNode = parse_expression("10 MOD 3")
        assert isinstance(node, BinaryOpNode)
        assert node.op == "MOD"

    def test_unary_minus(self) -> None:
        node: ASTNode = parse_expression("-5")
        assert isinstance(node, UnaryOpNode)
        assert node.op == "-"
        assert isinstance(node.operand, NumericLiteralNode)
        assert node.operand.value == 5.0

    def test_unary_plus(self) -> None:
        node: ASTNode = parse_expression("+5")
        assert isinstance(node, UnaryOpNode)
        assert node.op == "+"


class TestComparisonOperators:
    """Test parsing of comparison operators."""

    def test_eq(self) -> None:
        node: ASTNode = parse_expression("x EQ 5")
        assert isinstance(node, BinaryOpNode)
        assert node.op == "EQ"

    def test_neq(self) -> None:
        node: ASTNode = parse_expression("x NEQ 0")
        assert isinstance(node, BinaryOpNode)
        assert node.op == "NEQ"

    def test_gt(self) -> None:
        node: ASTNode = parse_expression("a GT b")
        assert isinstance(node, BinaryOpNode)
        assert node.op == "GT"

    def test_gte(self) -> None:
        node: ASTNode = parse_expression("a GTE b")
        assert isinstance(node, BinaryOpNode)
        assert node.op == "GTE"

    def test_ge_normalizes_to_gte(self) -> None:
        node: ASTNode = parse_expression("a GE b")
        assert isinstance(node, BinaryOpNode)
        assert node.op == "GTE"

    def test_lt(self) -> None:
        node: ASTNode = parse_expression("a LT b")
        assert isinstance(node, BinaryOpNode)
        assert node.op == "LT"

    def test_lte(self) -> None:
        node: ASTNode = parse_expression("a LTE b")
        assert isinstance(node, BinaryOpNode)
        assert node.op == "LTE"

    def test_le_normalizes_to_lte(self) -> None:
        node: ASTNode = parse_expression("a LE b")
        assert isinstance(node, BinaryOpNode)
        assert node.op == "LTE"


class TestLogicalOperators:
    """Test parsing of logical operators."""

    def test_and(self) -> None:
        node: ASTNode = parse_expression("x AND y")
        assert isinstance(node, BinaryOpNode)
        assert node.op == "AND"

    def test_or(self) -> None:
        node: ASTNode = parse_expression("x OR y")
        assert isinstance(node, BinaryOpNode)
        assert node.op == "OR"

    def test_not(self) -> None:
        node: ASTNode = parse_expression("NOT x")
        assert isinstance(node, UnaryOpNode)
        assert node.op == "NOT"
        assert isinstance(node.operand, VariableNode)
        assert node.operand.name == "x"


class TestStringConcatenation:
    """Test parsing of string concatenation operator."""

    def test_ampersand_concat(self) -> None:
        node: ASTNode = parse_expression('"hello" & " world"')
        assert isinstance(node, BinaryOpNode)
        assert node.op == "&"
        assert isinstance(node.left, StringLiteralNode)
        assert isinstance(node.right, StringLiteralNode)


class TestFunctionCalls:
    """Test parsing of function calls."""

    def test_no_args(self) -> None:
        node: ASTNode = parse_expression("now()")
        assert isinstance(node, FunctionCallNode)
        assert node.name == "now"
        assert len(node.args) == 0

    def test_one_arg(self) -> None:
        node: ASTNode = parse_expression("uCase(name)")
        assert isinstance(node, FunctionCallNode)
        assert node.name == "uCase"
        assert len(node.args) == 1
        assert isinstance(node.args[0], VariableNode)

    def test_multiple_args(self) -> None:
        node: ASTNode = parse_expression("mid(str, 1, 5)")
        assert isinstance(node, FunctionCallNode)
        assert node.name == "mid"
        assert len(node.args) == 3

    def test_dotted_function_call(self) -> None:
        node: ASTNode = parse_expression("obj.method()")
        assert isinstance(node, FunctionCallNode)
        assert node.name == "obj.method"
        assert len(node.args) == 0

    def test_nested_function_calls(self) -> None:
        node: ASTNode = parse_expression("uCase(trim(name))")
        assert isinstance(node, FunctionCallNode)
        assert node.name == "uCase"
        assert len(node.args) == 1
        inner: ASTNode = node.args[0]
        assert isinstance(inner, FunctionCallNode)
        assert inner.name == "trim"


class TestArrayAccess:
    """Test parsing of array bracket access."""

    def test_simple_array_access(self) -> None:
        node: ASTNode = parse_expression("arr[1]")
        assert isinstance(node, ArrayAccessNode)
        assert isinstance(node.obj, VariableNode)
        assert node.obj.name == "arr"
        assert isinstance(node.index, NumericLiteralNode)
        assert node.index.value == 1.0

    def test_variable_index(self) -> None:
        node: ASTNode = parse_expression("arr[i]")
        assert isinstance(node, ArrayAccessNode)
        assert isinstance(node.index, VariableNode)
        assert node.index.name == "i"


class TestNestedExpressions:
    """Test parsing of nested and parenthesized expressions."""

    def test_parenthesized_expression(self) -> None:
        node: ASTNode = parse_expression("(1 + 2)")
        assert isinstance(node, BinaryOpNode)
        assert node.op == "+"

    def test_nested_parentheses(self) -> None:
        node: ASTNode = parse_expression("((1 + 2) * 3)")
        assert isinstance(node, BinaryOpNode)
        assert node.op == "*"
        assert isinstance(node.left, BinaryOpNode)
        assert node.left.op == "+"


class TestOperatorPrecedence:
    """Test that operator precedence is handled correctly."""

    def test_mul_before_add(self) -> None:
        # 1 + 2 * 3 should be 1 + (2 * 3)
        node: ASTNode = parse_expression("1 + 2 * 3")
        assert isinstance(node, BinaryOpNode)
        assert node.op == "+"
        assert isinstance(node.left, NumericLiteralNode)
        assert node.left.value == 1.0
        assert isinstance(node.right, BinaryOpNode)
        assert node.right.op == "*"

    def test_and_before_or(self) -> None:
        # a OR b AND c should be a OR (b AND c)
        node: ASTNode = parse_expression("a OR b AND c")
        assert isinstance(node, BinaryOpNode)
        assert node.op == "OR"
        assert isinstance(node.right, BinaryOpNode)
        assert node.right.op == "AND"

    def test_comparison_before_logical(self) -> None:
        # x GT 5 AND y LT 10 should be (x GT 5) AND (y LT 10)
        node: ASTNode = parse_expression("x GT 5 AND y LT 10")
        assert isinstance(node, BinaryOpNode)
        assert node.op == "AND"
        assert isinstance(node.left, BinaryOpNode)
        assert node.left.op == "GT"
        assert isinstance(node.right, BinaryOpNode)
        assert node.right.op == "LT"

    def test_concat_before_comparison(self) -> None:
        # "a" & "b" EQ "ab" should be ("a" & "b") EQ "ab"
        node: ASTNode = parse_expression('"a" & "b" EQ "ab"')
        assert isinstance(node, BinaryOpNode)
        assert node.op == "EQ"
        assert isinstance(node.left, BinaryOpNode)
        assert node.left.op == "&"


class TestArrayLiterals:
    """Test parsing of array literals."""

    def test_simple_array(self) -> None:
        node: ASTNode = parse_expression("[1, 2, 3]")
        assert isinstance(node, ArrayLiteralNode)
        assert len(node.elements) == 3
        for i, elem in enumerate(node.elements):
            assert isinstance(elem, NumericLiteralNode)
            assert elem.value == float(i + 1)

    def test_empty_array(self) -> None:
        node: ASTNode = parse_expression("[]")
        assert isinstance(node, ArrayLiteralNode)
        assert len(node.elements) == 0

    def test_mixed_type_array(self) -> None:
        node: ASTNode = parse_expression('[1, "two", true]')
        assert isinstance(node, ArrayLiteralNode)
        assert len(node.elements) == 3
        assert isinstance(node.elements[0], NumericLiteralNode)
        assert isinstance(node.elements[1], StringLiteralNode)
        assert isinstance(node.elements[2], BooleanLiteralNode)


class TestStructLiterals:
    """Test parsing of struct literals."""

    def test_simple_struct_with_equals(self) -> None:
        node: ASTNode = parse_expression('{key="val"}')
        assert isinstance(node, StructLiteralNode)
        assert len(node.pairs) == 1
        key_node: ASTNode = node.pairs[0][0]
        val_node: ASTNode = node.pairs[0][1]
        assert isinstance(key_node, VariableNode)
        assert key_node.name == "key"
        assert isinstance(val_node, StringLiteralNode)
        assert val_node.value == "val"

    def test_struct_with_colon(self) -> None:
        node: ASTNode = parse_expression('{key: "val"}')
        assert isinstance(node, StructLiteralNode)
        assert len(node.pairs) == 1

    def test_empty_struct(self) -> None:
        node: ASTNode = parse_expression("{}")
        assert isinstance(node, StructLiteralNode)
        assert len(node.pairs) == 0

    def test_multi_pair_struct(self) -> None:
        node: ASTNode = parse_expression('{a="1", b="2"}')
        assert isinstance(node, StructLiteralNode)
        assert len(node.pairs) == 2


class TestAssignment:
    """Test parsing of assignment expressions."""

    def test_simple_assignment(self) -> None:
        node: ASTNode = parse_expression("x = 5")
        assert isinstance(node, BinaryOpNode)
        assert node.op == "="
        assert isinstance(node.left, VariableNode)
        assert node.left.name == "x"
        assert isinstance(node.right, NumericLiteralNode)
        assert node.right.value == 5.0

    def test_string_assignment(self) -> None:
        node: ASTNode = parse_expression('name = "Alice"')
        assert isinstance(node, BinaryOpNode)
        assert node.op == "="
        assert isinstance(node.right, StringLiteralNode)
        assert node.right.value == "Alice"


class TestContainsAndIsOperators:
    """Test CONTAINS, IS, and IS NOT operators."""

    def test_contains(self) -> None:
        node: ASTNode = parse_expression('"hello world" CONTAINS "hello"')
        assert isinstance(node, BinaryOpNode)
        assert node.op == "CONTAINS"

    def test_is_operator(self) -> None:
        # IS is equivalent to EQ
        node: ASTNode = parse_expression("x IS 5")
        assert isinstance(node, BinaryOpNode)
        assert node.op == "EQ"

    def test_is_not_operator(self) -> None:
        # IS NOT is equivalent to NEQ
        node: ASTNode = parse_expression("x IS NOT 5")
        assert isinstance(node, BinaryOpNode)
        assert node.op == "NEQ"

    def test_does_not_contain(self) -> None:
        node: ASTNode = parse_expression('"abc" DOES NOT CONTAIN "xyz"')
        assert isinstance(node, BinaryOpNode)
        assert node.op == "DOES NOT CONTAIN"


class TestEdgeCases:
    """Test various edge cases."""

    def test_complex_expression(self) -> None:
        node: ASTNode = parse_expression("(a + b) * c - d / e")
        assert isinstance(node, BinaryOpNode)
        # Should parse as ((a + b) * c) - (d / e)
        assert node.op == "-"

    def test_function_call_with_expression_arg(self) -> None:
        node: ASTNode = parse_expression("myFunc(a + b)")
        assert isinstance(node, FunctionCallNode)
        assert len(node.args) == 1
        assert isinstance(node.args[0], BinaryOpNode)

    def test_array_access_with_expression_index(self) -> None:
        node: ASTNode = parse_expression("arr[i + 1]")
        assert isinstance(node, ArrayAccessNode)
        assert isinstance(node.index, BinaryOpNode)

    def test_invalid_expression_raises(self) -> None:
        with pytest.raises(SyntaxError):
            parse_expression("+ +")
