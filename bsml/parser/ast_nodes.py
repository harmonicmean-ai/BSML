"""AST node definitions for the BSML CFML parser.

Every node carries line/col for error reporting. All nodes are dataclasses.
"""

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ASTNode:
    """Base class for all AST nodes."""
    line: int = 0
    col: int = 0


# ---------------------------------------------------------------------------
# Document-level nodes
# ---------------------------------------------------------------------------

@dataclass
class DocumentNode(ASTNode):
    """Top-level node: a list of children (tags, HTML, expressions)."""
    children: list[ASTNode] = field(default_factory=list)


@dataclass
class HTMLContentNode(ASTNode):
    """Raw HTML/text content between CF tags."""
    content: str = ""


@dataclass
class CFCommentNode(ASTNode):
    """A CFML comment (<!--- ... --->)."""
    content: str = ""


# ---------------------------------------------------------------------------
# Expression nodes
# ---------------------------------------------------------------------------

@dataclass
class StringLiteralNode(ASTNode):
    """A string literal (double- or single-quoted)."""
    value: str = ""


@dataclass
class NumericLiteralNode(ASTNode):
    """A numeric literal (integer or float)."""
    value: float = 0


@dataclass
class BooleanLiteralNode(ASTNode):
    """A boolean literal (true/false, yes/no)."""
    value: bool = False


@dataclass
class VariableNode(ASTNode):
    """A variable reference like 'foo' or 'scope.var.sub'."""
    name: str = ""


@dataclass
class ArrayAccessNode(ASTNode):
    """Array/struct bracket access: expr[index]."""
    obj: ASTNode = field(default_factory=ASTNode)
    index: ASTNode = field(default_factory=ASTNode)


@dataclass
class DotAccessNode(ASTNode):
    """Dot access: expr.property."""
    obj: ASTNode = field(default_factory=ASTNode)
    property_name: str = ""


@dataclass
class BinaryOpNode(ASTNode):
    """A binary operation: left OP right."""
    op: str = ""
    left: ASTNode = field(default_factory=ASTNode)
    right: ASTNode = field(default_factory=ASTNode)


@dataclass
class UnaryOpNode(ASTNode):
    """A unary operation: OP operand (e.g., NOT, -)."""
    op: str = ""
    operand: ASTNode = field(default_factory=ASTNode)


@dataclass
class FunctionCallNode(ASTNode):
    """A function call: name(arg1, arg2, ...)."""
    name: str = ""
    args: list[ASTNode] = field(default_factory=list)


@dataclass
class InterpolationNode(ASTNode):
    """A #...# interpolation expression inside strings or output."""
    expression: ASTNode = field(default_factory=ASTNode)


@dataclass
class PoundExpressionNode(ASTNode):
    """A #expr# expression inside <cfoutput> or attribute values."""
    expression: ASTNode = field(default_factory=ASTNode)


@dataclass
class ArrayLiteralNode(ASTNode):
    """An array literal: [expr1, expr2, ...]."""
    elements: list[ASTNode] = field(default_factory=list)


@dataclass
class StructLiteralNode(ASTNode):
    """A struct literal: {key1: val1, key2: val2}."""
    pairs: list[tuple[ASTNode, ASTNode]] = field(default_factory=list)


@dataclass
class TernaryNode(ASTNode):
    """A ternary expression (CF doesn't have ?:, but IIF is similar)."""
    condition: ASTNode = field(default_factory=ASTNode)
    true_expr: ASTNode = field(default_factory=ASTNode)
    false_expr: ASTNode = field(default_factory=ASTNode)


# ---------------------------------------------------------------------------
# Tag nodes
# ---------------------------------------------------------------------------

@dataclass
class SetNode(ASTNode):
    """<cfset expression>."""
    expression: ASTNode = field(default_factory=ASTNode)


@dataclass
class OutputNode(ASTNode):
    """<cfoutput> ... </cfoutput>. Children may contain PoundExpressionNodes."""
    children: list[ASTNode] = field(default_factory=list)
    group: str | None = None
    query: str | None = None


@dataclass
class IfBranch(ASTNode):
    """A single if/elseif/else branch."""
    condition: ASTNode | None = None  # None for <cfelse>
    children: list[ASTNode] = field(default_factory=list)


@dataclass
class IfNode(ASTNode):
    """<cfif>/<cfelseif>/<cfelse> chain."""
    branches: list[IfBranch] = field(default_factory=list)


@dataclass
class LoopNode(ASTNode):
    """<cfloop> with various loop types."""
    loop_type: str = ""  # "index", "list", "condition", "query", "collection"
    # index loop
    index_var: str = ""
    from_val: ASTNode | None = None
    to_val: ASTNode | None = None
    step_val: ASTNode | None = None
    # list loop
    list_expr: ASTNode | None = None
    delimiters: str = ","
    # condition loop
    condition: ASTNode | None = None
    # query loop
    query_name: str = ""
    # collection loop
    collection: ASTNode | None = None
    item_var: str = ""
    # body
    children: list[ASTNode] = field(default_factory=list)


@dataclass
class BreakNode(ASTNode):
    """<cfbreak>."""
    pass


@dataclass
class AbortNode(ASTNode):
    """<cfabort>."""
    show_error: str | None = None


@dataclass
class IncludeNode(ASTNode):
    """<cfinclude template="...">."""
    template: str = ""


@dataclass
class ParamNode(ASTNode):
    """<cfparam name="..." default="..." type="...">."""
    name: str = ""
    default: ASTNode | None = None
    param_type: str | None = None


@dataclass
class DumpNode(ASTNode):
    """<cfdump var="#expr#">."""
    expression: ASTNode = field(default_factory=ASTNode)
    label: str | None = None


@dataclass
class LocationNode(ASTNode):
    """<cflocation url="..." addtoken="..." statuscode="...">."""
    url: ASTNode = field(default_factory=ASTNode)
    add_token: bool = True
    status_code: int = 302


@dataclass
class ContentNode(ASTNode):
    """<cfcontent type="..." reset="...">."""
    content_type: str | None = None
    reset: bool = False


@dataclass
class HeaderNode(ASTNode):
    """<cfheader name="..." value="..." statuscode="...">."""
    name: str | None = None
    value: ASTNode | None = None
    status_code: int | None = None


@dataclass
class SilentNode(ASTNode):
    """<cfsilent> ... </cfsilent>."""
    children: list[ASTNode] = field(default_factory=list)


@dataclass
class SaveContentNode(ASTNode):
    """<cfsavecontent variable="..."> ... </cfsavecontent>."""
    variable: str = ""
    children: list[ASTNode] = field(default_factory=list)


@dataclass
class SwitchNode(ASTNode):
    """<cfswitch expression="...">."""
    expression: ASTNode = field(default_factory=ASTNode)
    cases: list["CaseNode"] = field(default_factory=list)
    default_case: "DefaultCaseNode | None" = None


@dataclass
class CaseNode(ASTNode):
    """<cfcase value="...">."""
    value: str = ""
    children: list[ASTNode] = field(default_factory=list)


@dataclass
class DefaultCaseNode(ASTNode):
    """<cfdefaultcase>."""
    children: list[ASTNode] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Database nodes (Phase 2 stubs)
# ---------------------------------------------------------------------------

@dataclass
class QueryNode(ASTNode):
    """<cfquery name="..." datasource="...">."""
    name: str = ""
    datasource: str = ""
    children: list[ASTNode] = field(default_factory=list)


@dataclass
class QueryParamNode(ASTNode):
    """<cfqueryparam value="..." cfsqltype="...">."""
    value: ASTNode = field(default_factory=ASTNode)
    cf_sql_type: str = "cf_sql_varchar"


# ---------------------------------------------------------------------------
# Error handling nodes (Phase 7 stubs)
# ---------------------------------------------------------------------------

@dataclass
class TryNode(ASTNode):
    """<cftry> ... <cfcatch> ... </cftry>."""
    body: list[ASTNode] = field(default_factory=list)
    catches: list["CatchNode"] = field(default_factory=list)


@dataclass
class CatchNode(ASTNode):
    """<cfcatch type="...">."""
    catch_type: str = "any"
    children: list[ASTNode] = field(default_factory=list)


@dataclass
class ThrowNode(ASTNode):
    """<cfthrow message="..." type="..." detail="...">."""
    message: str | None = None
    throw_type: str | None = None
    detail: str | None = None


@dataclass
class RethrowNode(ASTNode):
    """<cfrethrow>."""
    pass


# ---------------------------------------------------------------------------
# Function nodes (Phase 6 stubs)
# ---------------------------------------------------------------------------

@dataclass
class FunctionDefNode(ASTNode):
    """<cffunction name="..." returntype="..." access="...">."""
    name: str = ""
    return_type: str = "any"
    access: str = "public"
    arguments: list["ArgumentNode"] = field(default_factory=list)
    body: list[ASTNode] = field(default_factory=list)


@dataclass
class ArgumentNode(ASTNode):
    """<cfargument name="..." type="..." required="..." default="...">."""
    name: str = ""
    arg_type: str = "any"
    required: bool = False
    default: ASTNode | None = None


@dataclass
class ReturnNode(ASTNode):
    """<cfreturn expression>."""
    expression: ASTNode | None = None


@dataclass
class InvokeNode(ASTNode):
    """<cfinvoke method="..." returnvariable="...">."""
    method: str = ""
    return_variable: str | None = None
    arguments: dict[str, ASTNode] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Module node
# ---------------------------------------------------------------------------

@dataclass
class ModuleNode(ASTNode):
    """<cfmodule template="..." name="..." ...>."""
    template: str | None = None
    name: str | None = None
    attributes: dict[str, ASTNode] = field(default_factory=dict)
    children: list[ASTNode] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Email nodes (Phase 4 stubs)
# ---------------------------------------------------------------------------

@dataclass
class MailNode(ASTNode):
    """<cfmail to="..." from="..." subject="...">."""
    to: ASTNode = field(default_factory=ASTNode)
    from_addr: ASTNode = field(default_factory=ASTNode)
    subject: ASTNode = field(default_factory=ASTNode)
    children: list[ASTNode] = field(default_factory=list)
    attributes: dict[str, ASTNode] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Session/app nodes (Phase 5 stubs)
# ---------------------------------------------------------------------------

@dataclass
class ApplicationNode(ASTNode):
    """<cfapplication name="..." ...>."""
    name: str = ""
    session_management: bool = False
    session_timeout: str | None = None
    attributes: dict[str, ASTNode] = field(default_factory=dict)


@dataclass
class CookieNode(ASTNode):
    """<cfcookie name="..." value="..." ...>."""
    name: str = ""
    value: ASTNode | None = None
    expires: str | None = None
    attributes: dict[str, ASTNode] = field(default_factory=dict)


@dataclass
class LockNode(ASTNode):
    """<cflock name="..." type="..." timeout="...">."""
    lock_name: str | None = None
    lock_type: str = "exclusive"
    timeout: int = 30
    scope: str | None = None
    children: list[ASTNode] = field(default_factory=list)


# ---------------------------------------------------------------------------
# File/HTTP nodes (Phase 7 stubs)
# ---------------------------------------------------------------------------

@dataclass
class FileNode(ASTNode):
    """<cffile action="..." ...>."""
    action: str = ""
    attributes: dict[str, ASTNode] = field(default_factory=dict)


@dataclass
class DirectoryNode(ASTNode):
    """<cfdirectory action="..." ...>."""
    action: str = ""
    attributes: dict[str, ASTNode] = field(default_factory=dict)


@dataclass
class HttpNode(ASTNode):
    """<cfhttp url="..." method="...">."""
    url: ASTNode = field(default_factory=ASTNode)
    method: str = "GET"
    result_var: str = "cfhttp"
    children: list[ASTNode] = field(default_factory=list)
    attributes: dict[str, ASTNode] = field(default_factory=dict)


@dataclass
class HttpParamNode(ASTNode):
    """<cfhttpparam type="..." name="..." value="...">."""
    param_type: str = ""
    name: str = ""
    value: ASTNode = field(default_factory=ASTNode)


# ---------------------------------------------------------------------------
# Transaction node (Phase 2 stub)
# ---------------------------------------------------------------------------

@dataclass
class TransactionNode(ASTNode):
    """<cftransaction>.</cftransaction>"""
    action: str | None = None
    children: list[ASTNode] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Insert/Update nodes (Phase 2 stubs)
# ---------------------------------------------------------------------------

@dataclass
class InsertNode(ASTNode):
    """<cfinsert datasource="..." tablename="..." formfields="...">."""
    datasource: str = ""
    table_name: str = ""
    form_fields: str | None = None


@dataclass
class UpdateNode(ASTNode):
    """<cfupdate datasource="..." tablename="..." formfields="...">."""
    datasource: str = ""
    table_name: str = ""
    form_fields: str | None = None


# ---------------------------------------------------------------------------
# Login nodes (Phase 5 stubs)
# ---------------------------------------------------------------------------

@dataclass
class LoginNode(ASTNode):
    """<cflogin>."""
    children: list[ASTNode] = field(default_factory=list)


@dataclass
class LoginUserNode(ASTNode):
    """<cfloginuser name="..." password="..." roles="...">."""
    name: ASTNode = field(default_factory=ASTNode)
    password: ASTNode = field(default_factory=ASTNode)
    roles: ASTNode = field(default_factory=ASTNode)


@dataclass
class LogoutNode(ASTNode):
    """<cflogout>."""
    pass


# ---------------------------------------------------------------------------
# Misc nodes
# ---------------------------------------------------------------------------

@dataclass
class LogNode(ASTNode):
    """<cflog text="..." type="..." file="...">."""
    text: ASTNode = field(default_factory=ASTNode)
    log_type: str = "information"
    log_file: str | None = None


@dataclass
class SettingNode(ASTNode):
    """<cfsetting enablecfoutputonly="..." showdebugoutput="...">."""
    enable_cfoutput_only: bool | None = None
    show_debug_output: bool | None = None


@dataclass
class ExitNode(ASTNode):
    """<cfexit method="...">."""
    method: str = "exittemplate"


# ---------------------------------------------------------------------------
# Script block nodes
# ---------------------------------------------------------------------------

@dataclass
class ScriptBlockNode(ASTNode):
    """<cfscript> ... </cfscript>."""
    statements: list[ASTNode] = field(default_factory=list)


@dataclass
class ScriptAssignmentNode(ASTNode):
    """An assignment inside <cfscript>: var = expr."""
    target: ASTNode = field(default_factory=ASTNode)
    value: ASTNode = field(default_factory=ASTNode)


@dataclass
class ScriptIfNode(ASTNode):
    """if/else if/else in <cfscript>."""
    branches: list[IfBranch] = field(default_factory=list)


@dataclass
class ScriptForNode(ASTNode):
    """for loop in <cfscript>."""
    init: ASTNode | None = None
    condition: ASTNode | None = None
    update: ASTNode | None = None
    body: list[ASTNode] = field(default_factory=list)


@dataclass
class ScriptWhileNode(ASTNode):
    """while loop in <cfscript>."""
    condition: ASTNode = field(default_factory=ASTNode)
    body: list[ASTNode] = field(default_factory=list)


@dataclass
class ScriptDoWhileNode(ASTNode):
    """do-while loop in <cfscript>."""
    condition: ASTNode = field(default_factory=ASTNode)
    body: list[ASTNode] = field(default_factory=list)


@dataclass
class ScriptSwitchNode(ASTNode):
    """switch in <cfscript>."""
    expression: ASTNode = field(default_factory=ASTNode)
    cases: list["ScriptCaseNode"] = field(default_factory=list)
    default_case: "ScriptDefaultCaseNode | None" = None


@dataclass
class ScriptCaseNode(ASTNode):
    """case in <cfscript> switch."""
    value: ASTNode = field(default_factory=ASTNode)
    body: list[ASTNode] = field(default_factory=list)


@dataclass
class ScriptDefaultCaseNode(ASTNode):
    """default in <cfscript> switch."""
    body: list[ASTNode] = field(default_factory=list)


@dataclass
class ScriptFunctionCallNode(ASTNode):
    """A bare function call statement in <cfscript>."""
    call: FunctionCallNode = field(default_factory=FunctionCallNode)


@dataclass
class ScriptBreakNode(ASTNode):
    """break statement in <cfscript>."""
    pass


# ---------------------------------------------------------------------------
# Form nodes (Phase 8 stubs)
# ---------------------------------------------------------------------------

@dataclass
class FormNode(ASTNode):
    """<cfform action="..." method="...">."""
    action: str = ""
    method: str = "POST"
    attributes: dict[str, ASTNode] = field(default_factory=dict)
    children: list[ASTNode] = field(default_factory=list)


@dataclass
class InputNode(ASTNode):
    """<cfinput type="..." name="..." ...>."""
    input_type: str = "text"
    name: str = ""
    attributes: dict[str, ASTNode] = field(default_factory=dict)


@dataclass
class SelectNode(ASTNode):
    """<cfselect name="..." query="..." ...>."""
    name: str = ""
    query: str | None = None
    display: str | None = None
    value_col: str | None = None
    attributes: dict[str, ASTNode] = field(default_factory=dict)
    children: list[ASTNode] = field(default_factory=list)
