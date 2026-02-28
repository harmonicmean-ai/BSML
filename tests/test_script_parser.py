"""Tests for the BSML script parser (<cfscript> content)."""

import pytest

from bsml.parser.ast_nodes import (
    ASTNode,
    BinaryOpNode,
    DotAccessNode,
    FunctionCallNode,
    IfBranch,
    NumericLiteralNode,
    ScriptAssignmentNode,
    ScriptBreakNode,
    ScriptCaseNode,
    ScriptDefaultCaseNode,
    ScriptDoWhileNode,
    ScriptForNode,
    ScriptFunctionCallNode,
    ScriptIfNode,
    ScriptSwitchNode,
    ScriptWhileNode,
    StringLiteralNode,
    VariableNode,
)
from bsml.parser.script_parser import parse_script


class TestAssignmentStatements:
    """Test parsing of assignment statements."""

    def test_simple_assignment(self) -> None:
        stmts: list[ASTNode] = parse_script("x = 5;")
        assert len(stmts) == 1
        assign: ScriptAssignmentNode = stmts[0]
        assert isinstance(assign, ScriptAssignmentNode)
        assert isinstance(assign.target, VariableNode)
        assert assign.target.name == "x"
        assert isinstance(assign.value, NumericLiteralNode)
        assert assign.value.value == 5.0

    def test_string_assignment(self) -> None:
        stmts: list[ASTNode] = parse_script('name = "Alice";')
        assign: ScriptAssignmentNode = stmts[0]
        assert isinstance(assign, ScriptAssignmentNode)
        assert isinstance(assign.value, StringLiteralNode)
        assert assign.value.value == "Alice"

    def test_expression_assignment(self) -> None:
        stmts: list[ASTNode] = parse_script("total = price + tax;")
        assign: ScriptAssignmentNode = stmts[0]
        assert isinstance(assign, ScriptAssignmentNode)
        assert isinstance(assign.value, BinaryOpNode)
        assert assign.value.op == "+"

    def test_dotted_target_assignment(self) -> None:
        stmts: list[ASTNode] = parse_script("variables.foo = 42;")
        assign: ScriptAssignmentNode = stmts[0]
        assert isinstance(assign, ScriptAssignmentNode)
        assert isinstance(assign.target, DotAccessNode)
        assert assign.target.property_name == "foo"
        assert isinstance(assign.target.obj, VariableNode)
        assert assign.target.obj.name == "variables"

    def test_multiple_assignments(self) -> None:
        stmts: list[ASTNode] = parse_script("x = 1;\ny = 2;\nz = 3;")
        assert len(stmts) == 3
        for stmt in stmts:
            assert isinstance(stmt, ScriptAssignmentNode)


class TestIfElse:
    """Test parsing of if/else if/else statements."""

    def test_simple_if(self) -> None:
        source: str = "if (x) { y = 1; }"
        stmts: list[ASTNode] = parse_script(source)
        assert len(stmts) == 1
        if_node: ScriptIfNode = stmts[0]
        assert isinstance(if_node, ScriptIfNode)
        assert len(if_node.branches) == 1
        branch: IfBranch = if_node.branches[0]
        assert branch.condition is not None
        assert len(branch.children) == 1

    def test_if_else(self) -> None:
        source: str = "if (x) { y = 1; } else { y = 2; }"
        stmts: list[ASTNode] = parse_script(source)
        if_node: ScriptIfNode = stmts[0]
        assert isinstance(if_node, ScriptIfNode)
        assert len(if_node.branches) == 2
        # First branch has condition
        assert if_node.branches[0].condition is not None
        # Else branch has no condition
        assert if_node.branches[1].condition is None

    def test_if_else_if_else(self) -> None:
        source: str = (
            "if (x GT 10) { result = 1; } "
            "else if (x GT 5) { result = 2; } "
            "else { result = 3; }"
        )
        stmts: list[ASTNode] = parse_script(source)
        if_node: ScriptIfNode = stmts[0]
        assert isinstance(if_node, ScriptIfNode)
        assert len(if_node.branches) == 3
        assert if_node.branches[0].condition is not None
        assert if_node.branches[1].condition is not None
        assert if_node.branches[2].condition is None

    def test_if_with_complex_condition(self) -> None:
        source: str = "if (a GT 5 AND b LT 10) { x = 1; }"
        stmts: list[ASTNode] = parse_script(source)
        if_node: ScriptIfNode = stmts[0]
        assert isinstance(if_node, ScriptIfNode)
        condition: ASTNode = if_node.branches[0].condition
        assert isinstance(condition, BinaryOpNode)
        assert condition.op == "AND"


class TestForLoop:
    """Test parsing of for loops."""

    def test_simple_for_loop(self) -> None:
        source: str = "for (i = 1; i LT 10; i = i + 1) { x = i; }"
        stmts: list[ASTNode] = parse_script(source)
        assert len(stmts) == 1
        for_node: ScriptForNode = stmts[0]
        assert isinstance(for_node, ScriptForNode)
        # Init
        assert isinstance(for_node.init, ScriptAssignmentNode)
        assert isinstance(for_node.init.target, VariableNode)
        assert for_node.init.target.name == "i"
        # Condition
        assert isinstance(for_node.condition, BinaryOpNode)
        assert for_node.condition.op == "LT"
        # Update
        assert isinstance(for_node.update, ScriptAssignmentNode)
        # Body
        assert len(for_node.body) == 1

    def test_for_loop_body(self) -> None:
        source: str = "for (i = 0; i LT 5; i = i + 1) { a = 1; b = 2; }"
        stmts: list[ASTNode] = parse_script(source)
        for_node: ScriptForNode = stmts[0]
        assert isinstance(for_node, ScriptForNode)
        assert len(for_node.body) == 2


class TestWhileLoop:
    """Test parsing of while loops."""

    def test_simple_while(self) -> None:
        source: str = "while (x LT 10) { x = x + 1; }"
        stmts: list[ASTNode] = parse_script(source)
        assert len(stmts) == 1
        while_node: ScriptWhileNode = stmts[0]
        assert isinstance(while_node, ScriptWhileNode)
        assert isinstance(while_node.condition, BinaryOpNode)
        assert while_node.condition.op == "LT"
        assert len(while_node.body) == 1

    def test_while_with_multiple_statements(self) -> None:
        source: str = "while (running) { x = x + 1; y = y - 1; }"
        stmts: list[ASTNode] = parse_script(source)
        while_node: ScriptWhileNode = stmts[0]
        assert isinstance(while_node, ScriptWhileNode)
        assert len(while_node.body) == 2


class TestDoWhileLoop:
    """Test parsing of do-while loops."""

    def test_simple_do_while(self) -> None:
        source: str = "do { x = x + 1; } while (x LT 10);"
        stmts: list[ASTNode] = parse_script(source)
        assert len(stmts) == 1
        do_while: ScriptDoWhileNode = stmts[0]
        assert isinstance(do_while, ScriptDoWhileNode)
        assert isinstance(do_while.condition, BinaryOpNode)
        assert do_while.condition.op == "LT"
        assert len(do_while.body) == 1

    def test_do_while_with_multiple_body_statements(self) -> None:
        source: str = "do { a = 1; b = 2; } while (c);"
        stmts: list[ASTNode] = parse_script(source)
        do_while: ScriptDoWhileNode = stmts[0]
        assert isinstance(do_while, ScriptDoWhileNode)
        assert len(do_while.body) == 2


class TestSwitchCaseDefault:
    """Test parsing of switch/case/default statements."""

    def test_switch_with_cases(self) -> None:
        source: str = (
            "switch (color) { "
            'case "red": x = 1; break; '
            'case "blue": x = 2; break; '
            "}"
        )
        stmts: list[ASTNode] = parse_script(source)
        assert len(stmts) == 1
        switch: ScriptSwitchNode = stmts[0]
        assert isinstance(switch, ScriptSwitchNode)
        assert isinstance(switch.expression, VariableNode)
        assert len(switch.cases) == 2
        # Each case should have a value and body
        assert isinstance(switch.cases[0], ScriptCaseNode)
        assert isinstance(switch.cases[0].value, StringLiteralNode)
        assert switch.cases[0].value.value == "red"

    def test_switch_with_default(self) -> None:
        source: str = (
            "switch (x) { "
            "case 1: y = 1; break; "
            "default: y = 0; break; "
            "}"
        )
        stmts: list[ASTNode] = parse_script(source)
        switch: ScriptSwitchNode = stmts[0]
        assert isinstance(switch, ScriptSwitchNode)
        assert len(switch.cases) == 1
        assert switch.default_case is not None
        assert isinstance(switch.default_case, ScriptDefaultCaseNode)
        assert len(switch.default_case.body) > 0

    def test_switch_case_fallthrough(self) -> None:
        source: str = (
            "switch (x) { "
            "case 1: y = 1; break; "
            "case 2: y = 2; break; "
            "case 3: y = 3; break; "
            "}"
        )
        stmts: list[ASTNode] = parse_script(source)
        switch: ScriptSwitchNode = stmts[0]
        assert isinstance(switch, ScriptSwitchNode)
        assert len(switch.cases) == 3


class TestFunctionCallStatement:
    """Test parsing of function call statements."""

    def test_no_args_function_call(self) -> None:
        source: str = "doSomething();"
        stmts: list[ASTNode] = parse_script(source)
        assert len(stmts) == 1
        call_stmt: ScriptFunctionCallNode = stmts[0]
        assert isinstance(call_stmt, ScriptFunctionCallNode)
        assert isinstance(call_stmt.call, FunctionCallNode)
        assert call_stmt.call.name == "doSomething"
        assert len(call_stmt.call.args) == 0

    def test_function_call_with_args(self) -> None:
        source: str = 'writeOutput("hello");'
        stmts: list[ASTNode] = parse_script(source)
        call_stmt: ScriptFunctionCallNode = stmts[0]
        assert isinstance(call_stmt, ScriptFunctionCallNode)
        assert call_stmt.call.name == "writeOutput"
        assert len(call_stmt.call.args) == 1
        assert isinstance(call_stmt.call.args[0], StringLiteralNode)

    def test_dotted_function_call(self) -> None:
        source: str = "obj.method();"
        stmts: list[ASTNode] = parse_script(source)
        call_stmt: ScriptFunctionCallNode = stmts[0]
        assert isinstance(call_stmt, ScriptFunctionCallNode)
        assert call_stmt.call.name == "obj.method"

    def test_function_call_multiple_args(self) -> None:
        source: str = "myFunc(1, 2, 3);"
        stmts: list[ASTNode] = parse_script(source)
        call_stmt: ScriptFunctionCallNode = stmts[0]
        assert isinstance(call_stmt, ScriptFunctionCallNode)
        assert len(call_stmt.call.args) == 3


class TestBreakStatement:
    """Test parsing of break statements."""

    def test_break(self) -> None:
        source: str = "break;"
        stmts: list[ASTNode] = parse_script(source)
        assert len(stmts) == 1
        assert isinstance(stmts[0], ScriptBreakNode)

    def test_break_in_loop(self) -> None:
        source: str = "while (true) { break; }"
        stmts: list[ASTNode] = parse_script(source)
        while_node: ScriptWhileNode = stmts[0]
        assert isinstance(while_node, ScriptWhileNode)
        assert len(while_node.body) == 1
        assert isinstance(while_node.body[0], ScriptBreakNode)


class TestNestedBlocks:
    """Test parsing of nested blocks and compound structures."""

    def test_if_inside_while(self) -> None:
        source: str = (
            "while (x LT 10) { "
            "if (x EQ 5) { y = 1; } "
            "x = x + 1; "
            "}"
        )
        stmts: list[ASTNode] = parse_script(source)
        while_node: ScriptWhileNode = stmts[0]
        assert isinstance(while_node, ScriptWhileNode)
        assert len(while_node.body) == 2
        assert isinstance(while_node.body[0], ScriptIfNode)
        assert isinstance(while_node.body[1], ScriptAssignmentNode)

    def test_nested_if(self) -> None:
        source: str = (
            "if (a) { "
            "if (b) { x = 1; } "
            "else { x = 2; } "
            "}"
        )
        stmts: list[ASTNode] = parse_script(source)
        outer_if: ScriptIfNode = stmts[0]
        assert isinstance(outer_if, ScriptIfNode)
        inner_if: ScriptIfNode = outer_if.branches[0].children[0]
        assert isinstance(inner_if, ScriptIfNode)
        assert len(inner_if.branches) == 2

    def test_for_with_nested_switch(self) -> None:
        source: str = (
            "for (i = 0; i LT 3; i = i + 1) { "
            "switch (i) { "
            "case 0: x = 0; break; "
            "default: x = 1; break; "
            "} "
            "}"
        )
        stmts: list[ASTNode] = parse_script(source)
        for_node: ScriptForNode = stmts[0]
        assert isinstance(for_node, ScriptForNode)
        assert len(for_node.body) == 1
        switch: ScriptSwitchNode = for_node.body[0]
        assert isinstance(switch, ScriptSwitchNode)
        assert len(switch.cases) == 1
        assert switch.default_case is not None

    def test_multiple_top_level_statements(self) -> None:
        source: str = (
            "x = 1; "
            "if (x) { y = 2; } "
            "doStuff(); "
            "while (z) { z = z - 1; }"
        )
        stmts: list[ASTNode] = parse_script(source)
        assert len(stmts) == 4
        assert isinstance(stmts[0], ScriptAssignmentNode)
        assert isinstance(stmts[1], ScriptIfNode)
        assert isinstance(stmts[2], ScriptFunctionCallNode)
        assert isinstance(stmts[3], ScriptWhileNode)


class TestComments:
    """Test that comments are properly skipped by the script tokenizer."""

    def test_single_line_comment(self) -> None:
        source: str = "// this is a comment\nx = 1;"
        stmts: list[ASTNode] = parse_script(source)
        assert len(stmts) == 1
        assert isinstance(stmts[0], ScriptAssignmentNode)

    def test_multi_line_comment(self) -> None:
        source: str = "/* multi-line\ncomment */\nx = 1;"
        stmts: list[ASTNode] = parse_script(source)
        assert len(stmts) == 1
        assert isinstance(stmts[0], ScriptAssignmentNode)

    def test_comment_between_statements(self) -> None:
        source: str = "x = 1;\n// middle comment\ny = 2;"
        stmts: list[ASTNode] = parse_script(source)
        assert len(stmts) == 2


class TestEdgeCases:
    """Test edge cases and error conditions."""

    def test_empty_script(self) -> None:
        stmts: list[ASTNode] = parse_script("")
        assert len(stmts) == 0

    def test_whitespace_only_script(self) -> None:
        stmts: list[ASTNode] = parse_script("   \n  \t  ")
        assert len(stmts) == 0

    def test_missing_semicolon_raises(self) -> None:
        with pytest.raises(SyntaxError):
            parse_script("x = 1")

    def test_start_line_offset(self) -> None:
        # Verify that start_line/start_col are passed through
        # (should not raise even with offsets)
        stmts: list[ASTNode] = parse_script("x = 1;", start_line=10, start_col=5)
        assert len(stmts) == 1
