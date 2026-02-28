"""Tests for the BSML tag parser (recursive descent)."""

from bsml.parser.ast_nodes import (
    AbortNode,
    ASTNode,
    BinaryOpNode,
    BreakNode,
    CaseNode,
    DefaultCaseNode,
    DocumentNode,
    HTMLContentNode,
    IfBranch,
    IfNode,
    IncludeNode,
    LoopNode,
    OutputNode,
    ParamNode,
    PoundExpressionNode,
    ScriptAssignmentNode,
    ScriptBlockNode,
    SetNode,
    SwitchNode,
    VariableNode,
)
from bsml.parser.tag_parser import parse_cfml


class TestHTMLOnlyDocument:
    """Test parsing of pure HTML documents."""

    def test_plain_html(self) -> None:
        doc: DocumentNode = parse_cfml("<html><body>Hello</body></html>")
        assert isinstance(doc, DocumentNode)
        assert len(doc.children) == 1
        assert isinstance(doc.children[0], HTMLContentNode)
        assert doc.children[0].content == "<html><body>Hello</body></html>"

    def test_empty_document(self) -> None:
        doc: DocumentNode = parse_cfml("")
        assert isinstance(doc, DocumentNode)
        assert len(doc.children) == 0


class TestCFSetAssignment:
    """Test parsing of <cfset> assignment tags."""

    def test_simple_assignment(self) -> None:
        doc: DocumentNode = parse_cfml("<cfset x = 5>")
        assert len(doc.children) == 1
        set_node: ASTNode = doc.children[0]
        assert isinstance(set_node, SetNode)
        assert isinstance(set_node.expression, BinaryOpNode)
        assert set_node.expression.op == "="

    def test_string_assignment(self) -> None:
        doc: DocumentNode = parse_cfml('<cfset name = "Alice">')
        set_node: SetNode = doc.children[0]
        assert isinstance(set_node, SetNode)
        expr: BinaryOpNode = set_node.expression
        assert isinstance(expr, BinaryOpNode)
        assert isinstance(expr.left, VariableNode)
        assert expr.left.name == "name"

    def test_expression_assignment(self) -> None:
        doc: DocumentNode = parse_cfml("<cfset total = price + tax>")
        set_node: SetNode = doc.children[0]
        assert isinstance(set_node, SetNode)
        assert isinstance(set_node.expression, BinaryOpNode)


class TestCFOutputExpressions:
    """Test parsing of <cfoutput> with #...# expressions."""

    def test_cfoutput_with_text(self) -> None:
        doc: DocumentNode = parse_cfml("<cfoutput>Hello World</cfoutput>")
        assert len(doc.children) == 1
        output_node: OutputNode = doc.children[0]
        assert isinstance(output_node, OutputNode)
        assert len(output_node.children) > 0
        assert isinstance(output_node.children[0], HTMLContentNode)

    def test_cfoutput_with_pound_expression(self) -> None:
        doc: DocumentNode = parse_cfml("<cfoutput>#myVar#</cfoutput>")
        output_node: OutputNode = doc.children[0]
        assert isinstance(output_node, OutputNode)
        # Should contain a PoundExpressionNode
        pound_nodes: list[ASTNode] = [
            c for c in output_node.children if isinstance(c, PoundExpressionNode)
        ]
        assert len(pound_nodes) == 1
        assert isinstance(pound_nodes[0].expression, VariableNode)

    def test_cfoutput_mixed_content(self) -> None:
        doc: DocumentNode = parse_cfml("<cfoutput>Hello #name#!</cfoutput>")
        output_node: OutputNode = doc.children[0]
        assert isinstance(output_node, OutputNode)
        # Should have HTML, PoundExpression, HTML children
        assert len(output_node.children) >= 2
        has_html: bool = any(isinstance(c, HTMLContentNode) for c in output_node.children)
        has_expr: bool = any(isinstance(c, PoundExpressionNode) for c in output_node.children)
        assert has_html
        assert has_expr


class TestCFIfElseIfElse:
    """Test parsing of cfif/cfelseif/cfelse chains."""

    def test_simple_cfif(self) -> None:
        doc: DocumentNode = parse_cfml("<cfif x GT 5>big</cfif>")
        assert len(doc.children) == 1
        if_node: IfNode = doc.children[0]
        assert isinstance(if_node, IfNode)
        assert len(if_node.branches) == 1
        branch: IfBranch = if_node.branches[0]
        assert branch.condition is not None
        assert len(branch.children) == 1
        assert isinstance(branch.children[0], HTMLContentNode)

    def test_cfif_cfelse(self) -> None:
        source: str = "<cfif x GT 5>big<cfelse>small</cfif>"
        doc: DocumentNode = parse_cfml(source)
        if_node: IfNode = doc.children[0]
        assert isinstance(if_node, IfNode)
        assert len(if_node.branches) == 2
        # First branch has condition
        assert if_node.branches[0].condition is not None
        # Else branch has no condition
        assert if_node.branches[1].condition is None

    def test_cfif_cfelseif_cfelse(self) -> None:
        source: str = (
            "<cfif x GT 10>big"
            "<cfelseif x GT 5>medium"
            "<cfelse>small"
            "</cfif>"
        )
        doc: DocumentNode = parse_cfml(source)
        if_node: IfNode = doc.children[0]
        assert isinstance(if_node, IfNode)
        assert len(if_node.branches) == 3
        # cfif branch
        assert if_node.branches[0].condition is not None
        # cfelseif branch
        assert if_node.branches[1].condition is not None
        # cfelse branch
        assert if_node.branches[2].condition is None


class TestCFLoopIndex:
    """Test parsing of <cfloop> with index loop type."""

    def test_index_loop(self) -> None:
        source: str = '<cfloop from="1" to="10" index="i">item</cfloop>'
        doc: DocumentNode = parse_cfml(source)
        assert len(doc.children) == 1
        loop: LoopNode = doc.children[0]
        assert isinstance(loop, LoopNode)
        assert loop.loop_type == "index"
        assert loop.index_var == "i"
        assert loop.from_val is not None
        assert loop.to_val is not None
        assert len(loop.children) == 1


class TestCFLoopList:
    """Test parsing of <cfloop> with list loop type."""

    def test_list_loop(self) -> None:
        source: str = '<cfloop list="a,b,c" index="item">content</cfloop>'
        doc: DocumentNode = parse_cfml(source)
        loop: LoopNode = doc.children[0]
        assert isinstance(loop, LoopNode)
        assert loop.loop_type == "list"
        assert loop.index_var == "item"
        assert loop.list_expr is not None


class TestCFLoopCondition:
    """Test parsing of <cfloop> with condition loop type."""

    def test_condition_loop(self) -> None:
        source: str = '<cfloop condition="x LT 10">body</cfloop>'
        doc: DocumentNode = parse_cfml(source)
        loop: LoopNode = doc.children[0]
        assert isinstance(loop, LoopNode)
        assert loop.loop_type == "condition"
        assert loop.condition is not None


class TestCFSwitch:
    """Test parsing of cfswitch/cfcase/cfdefaultcase."""

    def test_switch_with_cases(self) -> None:
        source: str = (
            '<cfswitch expression="#color#">'
            '<cfcase value="red">Red!</cfcase>'
            '<cfcase value="blue">Blue!</cfcase>'
            "</cfswitch>"
        )
        doc: DocumentNode = parse_cfml(source)
        switch: SwitchNode = doc.children[0]
        assert isinstance(switch, SwitchNode)
        assert len(switch.cases) == 2
        assert isinstance(switch.cases[0], CaseNode)
        assert switch.cases[0].value == "red"
        assert switch.cases[1].value == "blue"

    def test_switch_with_default(self) -> None:
        source: str = (
            '<cfswitch expression="#x#">'
            '<cfcase value="1">One</cfcase>'
            "<cfdefaultcase>Other</cfdefaultcase>"
            "</cfswitch>"
        )
        doc: DocumentNode = parse_cfml(source)
        switch: SwitchNode = doc.children[0]
        assert isinstance(switch, SwitchNode)
        assert len(switch.cases) == 1
        assert switch.default_case is not None
        assert isinstance(switch.default_case, DefaultCaseNode)


class TestCFParam:
    """Test parsing of <cfparam>."""

    def test_cfparam_with_default(self) -> None:
        source: str = '<cfparam name="myVar" default="hello">'
        doc: DocumentNode = parse_cfml(source)
        assert len(doc.children) == 1
        param: ParamNode = doc.children[0]
        assert isinstance(param, ParamNode)
        assert param.name == "myVar"
        assert param.default is not None

    def test_cfparam_with_type(self) -> None:
        source: str = '<cfparam name="age" type="numeric" default="0">'
        doc: DocumentNode = parse_cfml(source)
        param: ParamNode = doc.children[0]
        assert isinstance(param, ParamNode)
        assert param.name == "age"
        assert param.param_type == "numeric"


class TestCFInclude:
    """Test parsing of <cfinclude>."""

    def test_simple_include(self) -> None:
        source: str = '<cfinclude template="header.cfm">'
        doc: DocumentNode = parse_cfml(source)
        assert len(doc.children) == 1
        include: IncludeNode = doc.children[0]
        assert isinstance(include, IncludeNode)
        assert include.template == "header.cfm"


class TestCFBreak:
    """Test parsing of <cfbreak>."""

    def test_cfbreak(self) -> None:
        source: str = "<cfbreak>"
        doc: DocumentNode = parse_cfml(source)
        assert len(doc.children) == 1
        assert isinstance(doc.children[0], BreakNode)


class TestCFAbort:
    """Test parsing of <cfabort>."""

    def test_cfabort(self) -> None:
        source: str = "<cfabort>"
        doc: DocumentNode = parse_cfml(source)
        assert len(doc.children) == 1
        assert isinstance(doc.children[0], AbortNode)


class TestCFScriptIntegration:
    """Test parsing of <cfscript> blocks (integration with script parser)."""

    def test_cfscript_with_assignment(self) -> None:
        source: str = "<cfscript>x = 1;</cfscript>"
        doc: DocumentNode = parse_cfml(source)
        assert len(doc.children) == 1
        script: ScriptBlockNode = doc.children[0]
        assert isinstance(script, ScriptBlockNode)
        assert len(script.statements) == 1
        assert isinstance(script.statements[0], ScriptAssignmentNode)

    def test_empty_cfscript(self) -> None:
        source: str = "<cfscript></cfscript>"
        doc: DocumentNode = parse_cfml(source)
        script: ScriptBlockNode = doc.children[0]
        assert isinstance(script, ScriptBlockNode)
        assert len(script.statements) == 0


class TestNestedTags:
    """Test parsing of nested CF tags."""

    def test_cfoutput_inside_cfif(self) -> None:
        source: str = (
            "<cfif showName>"
            "<cfoutput>#name#</cfoutput>"
            "</cfif>"
        )
        doc: DocumentNode = parse_cfml(source)
        if_node: IfNode = doc.children[0]
        assert isinstance(if_node, IfNode)
        assert len(if_node.branches) == 1
        branch_children: list[ASTNode] = if_node.branches[0].children
        output_nodes: list[ASTNode] = [
            c for c in branch_children if isinstance(c, OutputNode)
        ]
        assert len(output_nodes) == 1

    def test_cfloop_inside_cfoutput(self) -> None:
        source: str = (
            "<cfoutput>"
            '<cfloop from="1" to="3" index="i">'
            "#i#"
            "</cfloop>"
            "</cfoutput>"
        )
        doc: DocumentNode = parse_cfml(source)
        output: OutputNode = doc.children[0]
        assert isinstance(output, OutputNode)
        loop_nodes: list[ASTNode] = [
            c for c in output.children if isinstance(c, LoopNode)
        ]
        assert len(loop_nodes) == 1

    def test_cfset_and_html_mixed(self) -> None:
        source: str = "<cfset x = 1><p>Hello</p><cfset y = 2>"
        doc: DocumentNode = parse_cfml(source)
        assert len(doc.children) == 3
        assert isinstance(doc.children[0], SetNode)
        assert isinstance(doc.children[1], HTMLContentNode)
        assert isinstance(doc.children[2], SetNode)


class TestCFCommentsIgnored:
    """Test that CF comments are parsed but do not interfere with the tree."""

    def test_comment_between_tags(self) -> None:
        source: str = "<cfset x = 1><!--- a comment ---><cfset y = 2>"
        doc: DocumentNode = parse_cfml(source)
        # The comment node should be in the children list
        set_nodes: list[ASTNode] = [c for c in doc.children if isinstance(c, SetNode)]
        assert len(set_nodes) == 2

    def test_comment_only(self) -> None:
        source: str = "<!--- just a comment --->"
        doc: DocumentNode = parse_cfml(source)
        # Should have the comment as a child
        assert len(doc.children) == 1
