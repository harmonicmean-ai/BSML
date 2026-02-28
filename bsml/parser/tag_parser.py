"""Recursive descent parser that converts a CFML token stream into an AST.

Takes Token objects produced by ``bsml.parser.tokenizer`` and builds a tree
of AST nodes defined in ``bsml.parser.ast_nodes``.  Attribute values that
contain ``#...#`` expressions are routed through the expression parser.
"""

from __future__ import annotations

import logging

from bsml.parser.ast_nodes import (
    AbortNode,
    ApplicationNode,
    ASTNode,
    ArgumentNode,
    BreakNode,
    CaseNode,
    CatchNode,
    CFCommentNode,
    ContentNode,
    CookieNode,
    DefaultCaseNode,
    DirectoryNode,
    DocumentNode,
    DumpNode,
    ExitNode,
    FileNode,
    FormNode,
    FunctionDefNode,
    HTMLContentNode,
    HeaderNode,
    HttpNode,
    HttpParamNode,
    IfBranch,
    IfNode,
    IncludeNode,
    InputNode,
    InsertNode,
    InvokeNode,
    LocationNode,
    LockNode,
    LoginNode,
    LoginUserNode,
    LogNode,
    LogoutNode,
    LoopNode,
    MailNode,
    ModuleNode,
    OutputNode,
    ParamNode,
    PoundExpressionNode,
    QueryNode,
    QueryParamNode,
    ReturnNode,
    RethrowNode,
    SaveContentNode,
    ScriptBlockNode,
    SelectNode,
    SetNode,
    SettingNode,
    SilentNode,
    StringLiteralNode,
    SwitchNode,
    ThrowNode,
    TransactionNode,
    TryNode,
    UpdateNode,
    VariableNode,
)
from bsml.parser.expr_parser import parse_expression
from bsml.parser.script_parser import parse_script
from bsml.parser.tokenizer import Token, TokenType, tokenize

logger: logging.Logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Tag classification
# ---------------------------------------------------------------------------

_BODY_TAGS: set[str] = {
    "cfif", "cfoutput", "cfloop", "cfsilent", "cfsavecontent", "cfscript",
    "cftry", "cffunction", "cflock", "cfform", "cfselect", "cfswitch",
    "cfmail", "cflogin", "cftransaction", "cfmodule", "cfquery", "cfhttp",
}

_SELF_CLOSING_TAGS: set[str] = {
    "cfset", "cfparam", "cfinclude", "cfbreak", "cfabort", "cfexit",
    "cflocation", "cfcookie", "cfheader", "cfcontent", "cflog", "cfsetting",
    "cfdump", "cfqueryparam", "cfargument", "cfreturn", "cfthrow",
    "cfrethrow", "cfinsert", "cfupdate", "cfhttpparam", "cfmailparam",
    "cfinput", "cfloginuser", "cflogout", "cffile", "cfdirectory",
    "cfinvoke", "cfapplication",
}

# Tags that participate in the <cfif> chain but are not standalone openers.
_IF_CHAIN_TAGS: set[str] = {"cfelseif", "cfelse"}

# Tags that live only inside <cfswitch>.
_SWITCH_CHILD_TAGS: set[str] = {"cfcase", "cfdefaultcase"}

# Tags that live only inside <cftry>.
_TRY_CHILD_TAGS: set[str] = {"cfcatch"}


# ---------------------------------------------------------------------------
# Parser error
# ---------------------------------------------------------------------------


class TagParserError(Exception):
    """Raised when the tag parser encounters an invalid construct."""

    def __init__(self, message: str, line: int = 0, col: int = 0) -> None:
        self.line: int = line
        self.col: int = col
        super().__init__(f"Line {line}, Col {col}: {message}")


# ---------------------------------------------------------------------------
# Attribute-value helpers
# ---------------------------------------------------------------------------


def _strip_quotes(value: str) -> str:
    """Remove surrounding quotes from an attribute value token, if present."""
    if len(value) >= 2 and value[0] in "\"'" and value[-1] == value[0]:
        return value[1:-1]
    return value


def _parse_attr_value(raw: str, line: int, col: int) -> ASTNode:
    """Parse an attribute value string.

    If the string contains ``#...#`` expression delimiters it is routed
    through the expression parser.  Otherwise it is returned as a plain
    ``StringLiteralNode``.
    """
    stripped: str = _strip_quotes(raw)

    # Fast path: no pound signs at all -- plain string.
    if "#" not in stripped:
        return StringLiteralNode(value=stripped, line=line, col=col)

    # If the entire value is a single ``#expr#`` expression, parse it and
    # return the expression node directly (no wrapping in PoundExpressionNode
    # -- match how the rest of the AST uses it for attribute values).
    inner: str | None = _extract_single_expression(stripped)
    if inner is not None:
        try:
            return parse_expression(inner)
        except SyntaxError as e:
            logger.warning(
                "Failed to parse attribute expression %r: %s: %s",
                inner, type(e).__name__, str(e),
            )
            return StringLiteralNode(value=stripped, line=line, col=col)

    # Mixed literal/expression content -- return as a plain string for now.
    # A future enhancement could produce a concatenation tree.
    return StringLiteralNode(value=stripped, line=line, col=col)


def _extract_single_expression(text: str) -> str | None:
    """If *text* is exactly ``#expr#`` (possibly with leading/trailing
    whitespace), return the inner expression string.  Otherwise return None.
    """
    s: str = text.strip()
    if not s.startswith("#") or not s.endswith("#"):
        return None
    # Must have at least ``#x#`` (length >= 3).
    if len(s) < 3:
        return None
    inner: str = s[1:-1]
    # Make sure there are no unescaped intermediate ``#`` characters.
    # (Escaped ``##`` should not be present inside an expression.)
    if "#" in inner:
        return None
    return inner


def _cf_bool(value: str) -> bool:
    """Convert a CFML boolean attribute value to a Python bool."""
    return value.lower() in ("true", "yes", "1")


# ---------------------------------------------------------------------------
# TagParser
# ---------------------------------------------------------------------------


class TagParser:
    """Recursive descent parser converting a Token list into an AST.

    Usage::

        parser = TagParser(tokens)
        doc = parser.parse()
    """

    def __init__(self, tokens: list[Token]) -> None:
        self._tokens: list[Token] = tokens
        self._pos: int = 0

    # -- token helpers -------------------------------------------------------

    def _current(self) -> Token:
        """Return the token at the current position."""
        if self._pos < len(self._tokens):
            return self._tokens[self._pos]
        return Token(type=TokenType.EOF, value="", line=0, col=0)

    def _peek(self, offset: int = 0) -> Token:
        """Look ahead *offset* tokens from the current position."""
        idx: int = self._pos + offset
        if idx < len(self._tokens):
            return self._tokens[idx]
        return Token(type=TokenType.EOF, value="", line=0, col=0)

    def _advance(self) -> Token:
        """Consume and return the current token."""
        tok: Token = self._current()
        self._pos += 1
        return tok

    def _at_end(self) -> bool:
        return self._current().type == TokenType.EOF

    def _expect(self, ttype: TokenType) -> Token:
        """Consume the current token if it matches *ttype*, else raise."""
        tok: Token = self._current()
        if tok.type != ttype:
            raise TagParserError(
                f"Expected {ttype.name} but got {tok.type.name} ({tok.value!r})",
                tok.line, tok.col,
            )
        return self._advance()

    # -- attribute collection ------------------------------------------------

    def _collect_attributes(self) -> tuple[dict[str, ASTNode], int, int]:
        """Consume attribute tokens until TAG_CLOSE or CF_SELF_CLOSE.

        Returns ``(attrs_dict, closing_line, closing_col)`` where
        *closing_line/col* are the position of the closing token
        (``>`` or ``/>``).
        """
        attrs: dict[str, ASTNode] = {}

        while not self._at_end():
            tok: Token = self._current()

            if tok.type == TokenType.TAG_CLOSE:
                self._advance()
                return attrs, tok.line, tok.col

            if tok.type == TokenType.CF_SELF_CLOSE:
                self._advance()
                return attrs, tok.line, tok.col

            if tok.type == TokenType.ATTRIBUTE_NAME:
                attr_name_tok: Token = self._advance()
                attr_name: str = attr_name_tok.value.lower()

                # Check for ``= value``
                if self._current().type == TokenType.EQUALS:
                    self._advance()  # consume '='
                    if self._current().type == TokenType.ATTRIBUTE_VALUE:
                        val_tok: Token = self._advance()
                        attrs[attr_name] = _parse_attr_value(
                            val_tok.value, val_tok.line, val_tok.col,
                        )
                    else:
                        # ``=`` with no value -- treat as empty string.
                        attrs[attr_name] = StringLiteralNode(
                            value="", line=attr_name_tok.line,
                            col=attr_name_tok.col,
                        )
                else:
                    # Bare attribute (no ``= value``).
                    attrs[attr_name] = StringLiteralNode(
                        value=attr_name, line=attr_name_tok.line,
                        col=attr_name_tok.col,
                    )
                continue

            # Safety: skip unexpected tokens to avoid infinite loops.
            self._advance()

        # Reached EOF without closing the tag.
        last: Token = self._tokens[-1] if self._tokens else Token(
            type=TokenType.EOF, value="", line=0, col=0,
        )
        return attrs, last.line, last.col

    def _was_self_closed(self) -> bool:
        """Check whether the most recently consumed closing token was ``/>``
        (CF_SELF_CLOSE).  We look one token behind the current position.
        """
        if self._pos == 0:
            return False
        return self._tokens[self._pos - 1].type == TokenType.CF_SELF_CLOSE

    # -- attribute convenience extractors ------------------------------------

    @staticmethod
    def _attr_str(attrs: dict[str, ASTNode], key: str, default: str = "") -> str:
        """Extract a plain string from *attrs*, returning *default* when
        the key is absent or the node is not a StringLiteralNode."""
        node: ASTNode | None = attrs.get(key)
        if node is None:
            return default
        if isinstance(node, StringLiteralNode):
            return node.value
        if isinstance(node, VariableNode):
            return node.name
        return default

    @staticmethod
    def _attr_node(attrs: dict[str, ASTNode], key: str) -> ASTNode | None:
        """Return the AST node for *key*, or None if absent."""
        return attrs.get(key)

    # -- public interface ----------------------------------------------------

    def parse(self) -> DocumentNode:
        """Parse the full token stream and return a ``DocumentNode``."""
        children: list[ASTNode] = self._parse_children(stop_tags=set())
        return DocumentNode(children=children, line=1, col=1)

    # -- recursive child parsing ---------------------------------------------

    def _parse_children(
        self,
        stop_tags: set[str],
    ) -> list[ASTNode]:
        """Parse children until EOF or until a CF_TAG_END whose tag name is
        in *stop_tags* is encountered.

        The closing end-tag is **not** consumed -- the caller is responsible
        for consuming it.
        """
        children: list[ASTNode] = []

        while not self._at_end():
            tok: Token = self._current()

            # Check for an end-tag that should terminate this level.
            if tok.type == TokenType.CF_TAG_END and tok.value in stop_tags:
                break

            # Also stop when we see ``cfelseif`` / ``cfelse`` start tags
            # inside a ``cfif`` body -- the caller (_parse_cfif) handles them.
            if tok.type == TokenType.CF_TAG_START and tok.value in _IF_CHAIN_TAGS:
                break

            # Stop when we see ``cfcase`` / ``cfdefaultcase`` inside cfswitch.
            if tok.type == TokenType.CF_TAG_START and tok.value in _SWITCH_CHILD_TAGS:
                break

            # Stop when we see ``cfcatch`` inside cftry.
            if tok.type == TokenType.CF_TAG_START and tok.value in _TRY_CHILD_TAGS:
                break

            node: ASTNode | None = self._parse_node()
            if node is not None:
                children.append(node)

        return children

    # -- single node dispatch ------------------------------------------------

    def _parse_node(self) -> ASTNode | None:
        """Dispatch to the correct handler based on the current token."""
        tok: Token = self._current()

        if tok.type == TokenType.HTML_CONTENT:
            self._advance()
            return HTMLContentNode(content=tok.value, line=tok.line, col=tok.col)

        if tok.type == TokenType.CF_COMMENT:
            self._advance()
            return CFCommentNode(content=tok.value, line=tok.line, col=tok.col)

        if tok.type == TokenType.CF_TAG_START:
            return self._parse_cf_tag()

        if tok.type == TokenType.CF_TAG_END:
            # Orphan end-tag at the top level -- log and skip.
            logger.warning(
                "Unexpected closing tag </%s> at line %d, col %d -- skipping",
                tok.value, tok.line, tok.col,
            )
            self._advance()
            return None

        # Inline #...# expression tokens (POUND_SIGN, EXPRESSION).
        if tok.type == TokenType.POUND_SIGN:
            return self._parse_pound_expression()

        # CFSCRIPT_CONTENT outside of a cfscript tag context (shouldn't
        # normally happen, but handle gracefully).
        if tok.type == TokenType.CFSCRIPT_CONTENT:
            self._advance()
            return ScriptBlockNode(
                statements=[], line=tok.line, col=tok.col,
            )

        # Anything else: skip to avoid infinite loops.
        self._advance()
        return None

    # -- pound expression parsing (#...#) ------------------------------------

    def _parse_pound_expression(self) -> PoundExpressionNode:
        """Parse a ``#expr#`` sequence from the token stream.

        Expects the current token to be POUND_SIGN, followed by EXPRESSION
        and another POUND_SIGN.
        """
        open_tok: Token = self._expect(TokenType.POUND_SIGN)
        expr_text: str = ""

        if self._current().type == TokenType.EXPRESSION:
            expr_tok: Token = self._advance()
            expr_text = expr_tok.value

        # Consume closing POUND_SIGN if present.
        if self._current().type == TokenType.POUND_SIGN:
            self._advance()

        # Parse the expression text through the expression parser.
        expr_node: ASTNode
        if expr_text:
            try:
                expr_node = parse_expression(expr_text)
            except SyntaxError as e:
                logger.warning(
                    "Failed to parse pound expression %r: %s: %s",
                    expr_text, type(e).__name__, str(e),
                )
                expr_node = StringLiteralNode(
                    value=expr_text, line=open_tok.line, col=open_tok.col,
                )
        else:
            expr_node = StringLiteralNode(
                value="", line=open_tok.line, col=open_tok.col,
            )

        return PoundExpressionNode(
            expression=expr_node, line=open_tok.line, col=open_tok.col,
        )

    # -- CF tag dispatch -----------------------------------------------------

    def _parse_cf_tag(self) -> ASTNode | None:
        """Dispatch to a tag-specific handler based on the tag name."""
        tok: Token = self._current()
        tag_name: str = tok.value

        # Specialized body-tag handlers
        if tag_name == "cfif":
            return self._parse_cfif()
        if tag_name == "cfoutput":
            return self._parse_cfoutput()
        if tag_name == "cfloop":
            return self._parse_cfloop()
        if tag_name == "cfswitch":
            return self._parse_cfswitch()
        if tag_name == "cftry":
            return self._parse_cftry()
        if tag_name == "cfscript":
            return self._parse_cfscript()
        if tag_name == "cffunction":
            return self._parse_cffunction()
        if tag_name == "cfsilent":
            return self._parse_cfsilent()
        if tag_name == "cfsavecontent":
            return self._parse_cfsavecontent()
        if tag_name == "cflock":
            return self._parse_cflock()
        if tag_name == "cfform":
            return self._parse_cfform()
        if tag_name == "cfselect":
            return self._parse_cfselect()
        if tag_name == "cfmail":
            return self._parse_cfmail()
        if tag_name == "cflogin":
            return self._parse_cflogin()
        if tag_name == "cftransaction":
            return self._parse_cftransaction()
        if tag_name == "cfquery":
            return self._parse_cfquery()
        if tag_name == "cfhttp":
            return self._parse_cfhttp()
        if tag_name == "cfmodule":
            return self._parse_cfmodule()

        # Specialized self-closing tag handlers
        if tag_name == "cfset":
            return self._parse_cfset()
        if tag_name == "cfparam":
            return self._parse_cfparam()
        if tag_name == "cfinclude":
            return self._parse_cfinclude()
        if tag_name == "cfbreak":
            return self._parse_cfbreak()
        if tag_name == "cfabort":
            return self._parse_cfabort()
        if tag_name == "cfexit":
            return self._parse_cfexit()
        if tag_name == "cflocation":
            return self._parse_cflocation()
        if tag_name == "cfcookie":
            return self._parse_cfcookie()
        if tag_name == "cfheader":
            return self._parse_cfheader()
        if tag_name == "cfcontent":
            return self._parse_cfcontent()
        if tag_name == "cflog":
            return self._parse_cflog()
        if tag_name == "cfsetting":
            return self._parse_cfsetting()
        if tag_name == "cfdump":
            return self._parse_cfdump()
        if tag_name == "cfqueryparam":
            return self._parse_cfqueryparam()
        if tag_name == "cfargument":
            return self._parse_cfargument()
        if tag_name == "cfreturn":
            return self._parse_cfreturn()
        if tag_name == "cfthrow":
            return self._parse_cfthrow()
        if tag_name == "cfrethrow":
            return self._parse_cfrethrow()
        if tag_name == "cfinsert":
            return self._parse_cfinsert()
        if tag_name == "cfupdate":
            return self._parse_cfupdate()
        if tag_name == "cfhttpparam":
            return self._parse_cfhttpparam()
        if tag_name == "cfinput":
            return self._parse_cfinput()
        if tag_name == "cfloginuser":
            return self._parse_cfloginuser()
        if tag_name == "cflogout":
            return self._parse_cflogout()
        if tag_name == "cffile":
            return self._parse_cffile()
        if tag_name == "cfdirectory":
            return self._parse_cfdirectory()
        if tag_name == "cfinvoke":
            return self._parse_cfinvoke()
        if tag_name == "cfapplication":
            return self._parse_cfapplication()

        # Unknown/unhandled tag -- consume its opening and treat as self-closing
        # or body tag depending on how it was closed.
        return self._parse_generic_tag()

    # -----------------------------------------------------------------------
    # Body tag handlers
    # -----------------------------------------------------------------------

    def _parse_cfif(self) -> IfNode:
        """Parse ``<cfif cond>...</cfif>`` including cfelseif/cfelse chains."""
        start_tok: Token = self._advance()  # consume CF_TAG_START "cfif"

        # The condition for cfif is everything between the tag name and >.
        # The tokenizer delivers the condition as attribute tokens.  We need
        # to reconstruct the condition text and parse it as an expression.
        condition: ASTNode = self._collect_condition()

        branches: list[IfBranch] = []
        # First branch: the <cfif> itself.
        body: list[ASTNode] = self._parse_children(stop_tags={"cfif"})
        branches.append(IfBranch(
            condition=condition, children=body,
            line=start_tok.line, col=start_tok.col,
        ))

        # Handle <cfelseif> and <cfelse> branches.
        while not self._at_end():
            tok: Token = self._current()

            if tok.type == TokenType.CF_TAG_START and tok.value == "cfelseif":
                branch_tok: Token = self._advance()  # consume CF_TAG_START "cfelseif"
                branch_cond: ASTNode = self._collect_condition()
                branch_body: list[ASTNode] = self._parse_children(stop_tags={"cfif"})
                branches.append(IfBranch(
                    condition=branch_cond, children=branch_body,
                    line=branch_tok.line, col=branch_tok.col,
                ))
                continue

            if tok.type == TokenType.CF_TAG_START and tok.value == "cfelse":
                branch_tok = self._advance()  # consume CF_TAG_START "cfelse"
                # <cfelse> has no condition -- just consume the closing >.
                self._collect_attributes()
                branch_body = self._parse_children(stop_tags={"cfif"})
                branches.append(IfBranch(
                    condition=None, children=branch_body,
                    line=branch_tok.line, col=branch_tok.col,
                ))
                continue

            # Anything else means we should see </cfif>.
            break

        # Consume the closing </cfif>.
        if self._current().type == TokenType.CF_TAG_END and self._current().value == "cfif":
            self._advance()

        return IfNode(branches=branches, line=start_tok.line, col=start_tok.col)

    def _collect_condition(self) -> ASTNode:
        """Collect tokens to reconstruct a condition/expression.

        For expression-based tags (cfset, cfif, cfelseif, cfreturn), the
        tokenizer now emits a single EXPRESSION token containing the full
        expression text. For backward compatibility, we also handle the old
        ATTRIBUTE_NAME/EQUALS/ATTRIBUTE_VALUE pattern.
        """
        parts: list[str] = []
        line: int = self._current().line
        col: int = self._current().col

        while not self._at_end():
            tok: Token = self._current()

            if tok.type in (TokenType.TAG_CLOSE, TokenType.CF_SELF_CLOSE):
                self._advance()
                break

            if tok.type == TokenType.EXPRESSION:
                parts.append(tok.value)
                self._advance()
                continue

            if tok.type == TokenType.ATTRIBUTE_NAME:
                parts.append(tok.value)
                self._advance()
                continue

            if tok.type == TokenType.EQUALS:
                parts.append("=")
                self._advance()
                continue

            if tok.type == TokenType.ATTRIBUTE_VALUE:
                parts.append(tok.value)
                self._advance()
                continue

            # Unexpected token -- include it as-is.
            parts.append(tok.value)
            self._advance()

        condition_text: str = " ".join(parts)

        if not condition_text:
            return StringLiteralNode(value="", line=line, col=col)

        try:
            return parse_expression(condition_text)
        except SyntaxError as e:
            logger.warning(
                "Failed to parse condition %r: %s: %s",
                condition_text, type(e).__name__, str(e),
            )
            return StringLiteralNode(value=condition_text, line=line, col=col)

    def _parse_cfoutput(self) -> OutputNode:
        """Parse ``<cfoutput>...</cfoutput>``."""
        start_tok: Token = self._advance()  # consume CF_TAG_START "cfoutput"
        attrs, _, _ = self._collect_attributes()

        if self._was_self_closed():
            return OutputNode(
                children=[], line=start_tok.line, col=start_tok.col,
                query=self._attr_str(attrs, "query") or None,
                group=self._attr_str(attrs, "group") or None,
            )

        children: list[ASTNode] = self._parse_children(stop_tags={"cfoutput"})

        # Consume </cfoutput>.
        if self._current().type == TokenType.CF_TAG_END and self._current().value == "cfoutput":
            self._advance()

        return OutputNode(
            children=children, line=start_tok.line, col=start_tok.col,
            query=self._attr_str(attrs, "query") or None,
            group=self._attr_str(attrs, "group") or None,
        )

    def _parse_cfloop(self) -> LoopNode:
        """Parse ``<cfloop ...>...</cfloop>``."""
        start_tok: Token = self._advance()  # consume CF_TAG_START
        attrs, _, _ = self._collect_attributes()

        if self._was_self_closed():
            return self._build_loop_node(attrs, [], start_tok)

        children: list[ASTNode] = self._parse_children(stop_tags={"cfloop"})

        if self._current().type == TokenType.CF_TAG_END and self._current().value == "cfloop":
            self._advance()

        return self._build_loop_node(attrs, children, start_tok)

    def _build_loop_node(
        self,
        attrs: dict[str, ASTNode],
        children: list[ASTNode],
        tok: Token,
    ) -> LoopNode:
        """Determine the loop type from attributes and build a LoopNode."""
        node: LoopNode = LoopNode(
            children=children, line=tok.line, col=tok.col,
        )

        # Index loop: from/to required.
        if "from" in attrs and "to" in attrs:
            node.loop_type = "index"
            node.index_var = self._attr_str(attrs, "index")
            node.from_val = attrs.get("from")
            node.to_val = attrs.get("to")
            node.step_val = attrs.get("step")
            return node

        # List loop: list attribute required.
        if "list" in attrs:
            node.loop_type = "list"
            node.index_var = self._attr_str(attrs, "index")
            node.list_expr = attrs.get("list")
            delimiters: str = self._attr_str(attrs, "delimiters", ",")
            node.delimiters = delimiters
            return node

        # Query loop.
        if "query" in attrs:
            node.loop_type = "query"
            node.query_name = self._attr_str(attrs, "query")
            return node

        # Collection loop.
        if "collection" in attrs:
            node.loop_type = "collection"
            node.collection = attrs.get("collection")
            node.item_var = self._attr_str(attrs, "item")
            node.index_var = self._attr_str(attrs, "index")
            return node

        # Condition loop.
        if "condition" in attrs:
            node.loop_type = "condition"
            cond_text: str = self._attr_str(attrs, "condition")
            if cond_text:
                try:
                    node.condition = parse_expression(cond_text)
                except SyntaxError as e:
                    logger.warning(
                        "Failed to parse loop condition %r: %s: %s",
                        cond_text, type(e).__name__, str(e),
                    )
                    node.condition = StringLiteralNode(
                        value=cond_text, line=tok.line, col=tok.col,
                    )
            return node

        # Fallback: unknown loop type.
        return node

    def _parse_cfswitch(self) -> SwitchNode:
        """Parse ``<cfswitch expression="...">...<cfcase>...<cfdefaultcase>...</cfswitch>``."""
        start_tok: Token = self._advance()  # consume CF_TAG_START
        attrs, _, _ = self._collect_attributes()

        expression: ASTNode = attrs.get("expression", StringLiteralNode(
            value="", line=start_tok.line, col=start_tok.col,
        ))

        cases: list[CaseNode] = []
        default_case: DefaultCaseNode | None = None

        # Parse until </cfswitch>.
        while not self._at_end():
            tok: Token = self._current()

            if tok.type == TokenType.CF_TAG_END and tok.value == "cfswitch":
                self._advance()
                break

            if tok.type == TokenType.CF_TAG_START and tok.value == "cfcase":
                cases.append(self._parse_cfcase())
                continue

            if tok.type == TokenType.CF_TAG_START and tok.value == "cfdefaultcase":
                default_case = self._parse_cfdefaultcase()
                continue

            # Whitespace or HTML between cases -- skip silently.
            if tok.type == TokenType.HTML_CONTENT:
                self._advance()
                continue

            if tok.type == TokenType.CF_COMMENT:
                self._advance()
                continue

            # Skip anything unexpected.
            self._advance()

        return SwitchNode(
            expression=expression, cases=cases, default_case=default_case,
            line=start_tok.line, col=start_tok.col,
        )

    def _parse_cfcase(self) -> CaseNode:
        """Parse a single ``<cfcase value="...">...</cfcase>``."""
        start_tok: Token = self._advance()  # consume CF_TAG_START "cfcase"
        attrs, _, _ = self._collect_attributes()

        case_value: str = self._attr_str(attrs, "value")

        children: list[ASTNode] = self._parse_children(stop_tags={"cfcase"})

        if self._current().type == TokenType.CF_TAG_END and self._current().value == "cfcase":
            self._advance()

        return CaseNode(
            value=case_value, children=children,
            line=start_tok.line, col=start_tok.col,
        )

    def _parse_cfdefaultcase(self) -> DefaultCaseNode:
        """Parse ``<cfdefaultcase>...</cfdefaultcase>``."""
        start_tok: Token = self._advance()  # consume CF_TAG_START
        self._collect_attributes()

        children: list[ASTNode] = self._parse_children(stop_tags={"cfdefaultcase"})

        if self._current().type == TokenType.CF_TAG_END and self._current().value == "cfdefaultcase":
            self._advance()

        return DefaultCaseNode(
            children=children, line=start_tok.line, col=start_tok.col,
        )

    def _parse_cftry(self) -> TryNode:
        """Parse ``<cftry>...<cfcatch>...</cftry>``."""
        start_tok: Token = self._advance()  # consume CF_TAG_START
        self._collect_attributes()

        body: list[ASTNode] = self._parse_children(stop_tags={"cftry"})

        catches: list[CatchNode] = []

        # Parse <cfcatch> blocks.
        while not self._at_end():
            tok: Token = self._current()

            if tok.type == TokenType.CF_TAG_END and tok.value == "cftry":
                self._advance()
                break

            if tok.type == TokenType.CF_TAG_START and tok.value == "cfcatch":
                catches.append(self._parse_cfcatch())
                continue

            # Skip unexpected content.
            self._advance()

        return TryNode(
            body=body, catches=catches,
            line=start_tok.line, col=start_tok.col,
        )

    def _parse_cfcatch(self) -> CatchNode:
        """Parse a single ``<cfcatch type="...">...</cfcatch>``."""
        start_tok: Token = self._advance()  # consume CF_TAG_START "cfcatch"
        attrs, _, _ = self._collect_attributes()

        catch_type: str = self._attr_str(attrs, "type", "any")

        children: list[ASTNode] = self._parse_children(stop_tags={"cfcatch"})

        if self._current().type == TokenType.CF_TAG_END and self._current().value == "cfcatch":
            self._advance()

        return CatchNode(
            catch_type=catch_type, children=children,
            line=start_tok.line, col=start_tok.col,
        )

    def _parse_cfscript(self) -> ScriptBlockNode:
        """Parse ``<cfscript>...</cfscript>``.

        The tokenizer has already captured the raw body as a
        ``CFSCRIPT_CONTENT`` token and the closing ``</cfscript>`` as a
        ``CF_TAG_END``.  We just wrap the raw content in a
        ``ScriptBlockNode`` for later processing by the script parser.
        """
        start_tok: Token = self._advance()  # consume CF_TAG_START "cfscript"
        self._collect_attributes()

        raw_content: str = ""
        if self._current().type == TokenType.CFSCRIPT_CONTENT:
            raw_tok: Token = self._advance()
            raw_content = raw_tok.value

        # Consume the closing </cfscript>.
        if self._current().type == TokenType.CF_TAG_END and self._current().value == "cfscript":
            self._advance()

        # Parse the script content through the script parser.
        statements: list[ASTNode] = []
        if raw_content:
            try:
                statements = parse_script(
                    raw_content,
                    start_line=start_tok.line,
                    start_col=start_tok.col,
                )
            except Exception as e:
                logger.warning(
                    "Failed to parse <cfscript> content: %s: %s",
                    type(e).__name__, str(e),
                )

        return ScriptBlockNode(
            statements=statements, line=start_tok.line, col=start_tok.col,
        )

    def _parse_cffunction(self) -> FunctionDefNode:
        """Parse ``<cffunction name="..." returntype="..." access="...">...</cffunction>``."""
        start_tok: Token = self._advance()  # consume CF_TAG_START
        attrs, _, _ = self._collect_attributes()

        name: str = self._attr_str(attrs, "name")
        return_type: str = self._attr_str(attrs, "returntype", "any")
        access: str = self._attr_str(attrs, "access", "public")

        if self._was_self_closed():
            return FunctionDefNode(
                name=name, return_type=return_type, access=access,
                arguments=[], body=[],
                line=start_tok.line, col=start_tok.col,
            )

        # Parse children -- <cfargument> tags and body content.
        all_children: list[ASTNode] = self._parse_children(stop_tags={"cffunction"})

        if self._current().type == TokenType.CF_TAG_END and self._current().value == "cffunction":
            self._advance()

        # Separate <cfargument> nodes from the body.
        arguments: list[ArgumentNode] = []
        body: list[ASTNode] = []
        for child in all_children:
            if isinstance(child, ArgumentNode):
                arguments.append(child)
            else:
                body.append(child)

        return FunctionDefNode(
            name=name, return_type=return_type, access=access,
            arguments=arguments, body=body,
            line=start_tok.line, col=start_tok.col,
        )

    def _parse_cfsilent(self) -> SilentNode:
        """Parse ``<cfsilent>...</cfsilent>``."""
        start_tok: Token = self._advance()
        self._collect_attributes()

        if self._was_self_closed():
            return SilentNode(children=[], line=start_tok.line, col=start_tok.col)

        children: list[ASTNode] = self._parse_children(stop_tags={"cfsilent"})

        if self._current().type == TokenType.CF_TAG_END and self._current().value == "cfsilent":
            self._advance()

        return SilentNode(children=children, line=start_tok.line, col=start_tok.col)

    def _parse_cfsavecontent(self) -> SaveContentNode:
        """Parse ``<cfsavecontent variable="...">...</cfsavecontent>``."""
        start_tok: Token = self._advance()
        attrs, _, _ = self._collect_attributes()

        variable: str = self._attr_str(attrs, "variable")

        if self._was_self_closed():
            return SaveContentNode(
                variable=variable, children=[],
                line=start_tok.line, col=start_tok.col,
            )

        children: list[ASTNode] = self._parse_children(stop_tags={"cfsavecontent"})

        if self._current().type == TokenType.CF_TAG_END and self._current().value == "cfsavecontent":
            self._advance()

        return SaveContentNode(
            variable=variable, children=children,
            line=start_tok.line, col=start_tok.col,
        )

    def _parse_cflock(self) -> LockNode:
        """Parse ``<cflock ...>...</cflock>``."""
        start_tok: Token = self._advance()
        attrs, _, _ = self._collect_attributes()

        lock_name: str | None = self._attr_str(attrs, "name") or None
        lock_type: str = self._attr_str(attrs, "type", "exclusive")
        timeout_str: str = self._attr_str(attrs, "timeout", "30")
        scope: str | None = self._attr_str(attrs, "scope") or None

        timeout: int = 30
        try:
            timeout = int(timeout_str)
        except ValueError:
            pass

        if self._was_self_closed():
            return LockNode(
                lock_name=lock_name, lock_type=lock_type,
                timeout=timeout, scope=scope, children=[],
                line=start_tok.line, col=start_tok.col,
            )

        children: list[ASTNode] = self._parse_children(stop_tags={"cflock"})

        if self._current().type == TokenType.CF_TAG_END and self._current().value == "cflock":
            self._advance()

        return LockNode(
            lock_name=lock_name, lock_type=lock_type,
            timeout=timeout, scope=scope, children=children,
            line=start_tok.line, col=start_tok.col,
        )

    def _parse_cfform(self) -> FormNode:
        """Parse ``<cfform ...>...</cfform>``."""
        start_tok: Token = self._advance()
        attrs, _, _ = self._collect_attributes()

        action: str = self._attr_str(attrs, "action")
        method: str = self._attr_str(attrs, "method", "POST")

        # Collect remaining attributes.
        extra_attrs: dict[str, ASTNode] = {
            k: v for k, v in attrs.items() if k not in ("action", "method")
        }

        if self._was_self_closed():
            return FormNode(
                action=action, method=method, attributes=extra_attrs,
                children=[], line=start_tok.line, col=start_tok.col,
            )

        children: list[ASTNode] = self._parse_children(stop_tags={"cfform"})

        if self._current().type == TokenType.CF_TAG_END and self._current().value == "cfform":
            self._advance()

        return FormNode(
            action=action, method=method, attributes=extra_attrs,
            children=children, line=start_tok.line, col=start_tok.col,
        )

    def _parse_cfselect(self) -> SelectNode:
        """Parse ``<cfselect ...>...</cfselect>``."""
        start_tok: Token = self._advance()
        attrs, _, _ = self._collect_attributes()

        name: str = self._attr_str(attrs, "name")
        query: str | None = self._attr_str(attrs, "query") or None
        display: str | None = self._attr_str(attrs, "display") or None
        value_col: str | None = self._attr_str(attrs, "value") or None
        extra_attrs: dict[str, ASTNode] = {
            k: v for k, v in attrs.items()
            if k not in ("name", "query", "display", "value")
        }

        if self._was_self_closed():
            return SelectNode(
                name=name, query=query, display=display, value_col=value_col,
                attributes=extra_attrs, children=[],
                line=start_tok.line, col=start_tok.col,
            )

        children: list[ASTNode] = self._parse_children(stop_tags={"cfselect"})

        if self._current().type == TokenType.CF_TAG_END and self._current().value == "cfselect":
            self._advance()

        return SelectNode(
            name=name, query=query, display=display, value_col=value_col,
            attributes=extra_attrs, children=children,
            line=start_tok.line, col=start_tok.col,
        )

    def _parse_cfmail(self) -> MailNode:
        """Parse ``<cfmail ...>...</cfmail>``."""
        start_tok: Token = self._advance()
        attrs, _, _ = self._collect_attributes()

        default_node: ASTNode = StringLiteralNode(
            value="", line=start_tok.line, col=start_tok.col,
        )
        to_node: ASTNode = attrs.get("to", default_node)
        from_node: ASTNode = attrs.get("from", default_node)
        subject_node: ASTNode = attrs.get("subject", default_node)
        extra_attrs: dict[str, ASTNode] = {
            k: v for k, v in attrs.items()
            if k not in ("to", "from", "subject")
        }

        if self._was_self_closed():
            return MailNode(
                to=to_node, from_addr=from_node, subject=subject_node,
                children=[], attributes=extra_attrs,
                line=start_tok.line, col=start_tok.col,
            )

        children: list[ASTNode] = self._parse_children(stop_tags={"cfmail"})

        if self._current().type == TokenType.CF_TAG_END and self._current().value == "cfmail":
            self._advance()

        return MailNode(
            to=to_node, from_addr=from_node, subject=subject_node,
            children=children, attributes=extra_attrs,
            line=start_tok.line, col=start_tok.col,
        )

    def _parse_cflogin(self) -> LoginNode:
        """Parse ``<cflogin>...</cflogin>``."""
        start_tok: Token = self._advance()
        self._collect_attributes()

        if self._was_self_closed():
            return LoginNode(children=[], line=start_tok.line, col=start_tok.col)

        children: list[ASTNode] = self._parse_children(stop_tags={"cflogin"})

        if self._current().type == TokenType.CF_TAG_END and self._current().value == "cflogin":
            self._advance()

        return LoginNode(children=children, line=start_tok.line, col=start_tok.col)

    def _parse_cftransaction(self) -> TransactionNode:
        """Parse ``<cftransaction ...>...</cftransaction>``."""
        start_tok: Token = self._advance()
        attrs, _, _ = self._collect_attributes()

        action: str | None = self._attr_str(attrs, "action") or None

        if self._was_self_closed():
            return TransactionNode(
                action=action, children=[],
                line=start_tok.line, col=start_tok.col,
            )

        children: list[ASTNode] = self._parse_children(stop_tags={"cftransaction"})

        if self._current().type == TokenType.CF_TAG_END and self._current().value == "cftransaction":
            self._advance()

        return TransactionNode(
            action=action, children=children,
            line=start_tok.line, col=start_tok.col,
        )

    def _parse_cfquery(self) -> QueryNode:
        """Parse ``<cfquery name="..." datasource="...">...</cfquery>``."""
        start_tok: Token = self._advance()
        attrs, _, _ = self._collect_attributes()

        name: str = self._attr_str(attrs, "name")
        datasource: str = self._attr_str(attrs, "datasource")

        if self._was_self_closed():
            return QueryNode(
                name=name, datasource=datasource, children=[],
                line=start_tok.line, col=start_tok.col,
            )

        children: list[ASTNode] = self._parse_children(stop_tags={"cfquery"})

        if self._current().type == TokenType.CF_TAG_END and self._current().value == "cfquery":
            self._advance()

        return QueryNode(
            name=name, datasource=datasource, children=children,
            line=start_tok.line, col=start_tok.col,
        )

    def _parse_cfhttp(self) -> HttpNode:
        """Parse ``<cfhttp url="..." method="...">...</cfhttp>``."""
        start_tok: Token = self._advance()
        attrs, _, _ = self._collect_attributes()

        url_node: ASTNode = attrs.get("url", StringLiteralNode(
            value="", line=start_tok.line, col=start_tok.col,
        ))
        method: str = self._attr_str(attrs, "method", "GET")
        result_var: str = self._attr_str(attrs, "result", "cfhttp")
        extra_attrs: dict[str, ASTNode] = {
            k: v for k, v in attrs.items()
            if k not in ("url", "method", "result")
        }

        if self._was_self_closed():
            return HttpNode(
                url=url_node, method=method, result_var=result_var,
                children=[], attributes=extra_attrs,
                line=start_tok.line, col=start_tok.col,
            )

        children: list[ASTNode] = self._parse_children(stop_tags={"cfhttp"})

        if self._current().type == TokenType.CF_TAG_END and self._current().value == "cfhttp":
            self._advance()

        return HttpNode(
            url=url_node, method=method, result_var=result_var,
            children=children, attributes=extra_attrs,
            line=start_tok.line, col=start_tok.col,
        )

    def _parse_cfmodule(self) -> ModuleNode:
        """Parse ``<cfmodule>`` -- may be self-closing or have a body."""
        start_tok: Token = self._advance()
        attrs, _, _ = self._collect_attributes()

        template: str | None = self._attr_str(attrs, "template") or None
        name: str | None = self._attr_str(attrs, "name") or None
        extra_attrs: dict[str, ASTNode] = {
            k: v for k, v in attrs.items()
            if k not in ("template", "name")
        }

        if self._was_self_closed():
            return ModuleNode(
                template=template, name=name, attributes=extra_attrs,
                children=[], line=start_tok.line, col=start_tok.col,
            )

        children: list[ASTNode] = self._parse_children(stop_tags={"cfmodule"})

        if self._current().type == TokenType.CF_TAG_END and self._current().value == "cfmodule":
            self._advance()

        return ModuleNode(
            template=template, name=name, attributes=extra_attrs,
            children=children, line=start_tok.line, col=start_tok.col,
        )

    # -----------------------------------------------------------------------
    # Self-closing tag handlers
    # -----------------------------------------------------------------------

    def _parse_cfset(self) -> SetNode:
        """Parse ``<cfset expression>`` or ``<cfset expression />``.

        The expression for cfset is everything between the tag name and
        the closing ``>`` / ``/>``.  We reconstruct and parse it similarly
        to conditions.
        """
        start_tok: Token = self._advance()  # consume CF_TAG_START "cfset"
        expr_node: ASTNode = self._collect_condition()
        return SetNode(expression=expr_node, line=start_tok.line, col=start_tok.col)

    def _parse_cfparam(self) -> ParamNode:
        """Parse ``<cfparam name="..." default="..." type="...">``."""
        start_tok: Token = self._advance()
        attrs, _, _ = self._collect_attributes()

        name: str = self._attr_str(attrs, "name")
        default: ASTNode | None = self._attr_node(attrs, "default")
        param_type: str | None = self._attr_str(attrs, "type") or None

        return ParamNode(
            name=name, default=default, param_type=param_type,
            line=start_tok.line, col=start_tok.col,
        )

    def _parse_cfinclude(self) -> IncludeNode:
        """Parse ``<cfinclude template="...">``."""
        start_tok: Token = self._advance()
        attrs, _, _ = self._collect_attributes()

        template: str = self._attr_str(attrs, "template")

        return IncludeNode(
            template=template, line=start_tok.line, col=start_tok.col,
        )

    def _parse_cfbreak(self) -> BreakNode:
        """Parse ``<cfbreak>``."""
        start_tok: Token = self._advance()
        self._collect_attributes()
        return BreakNode(line=start_tok.line, col=start_tok.col)

    def _parse_cfabort(self) -> AbortNode:
        """Parse ``<cfabort showerror="...">``."""
        start_tok: Token = self._advance()
        attrs, _, _ = self._collect_attributes()

        show_error: str | None = self._attr_str(attrs, "showerror") or None

        return AbortNode(
            show_error=show_error, line=start_tok.line, col=start_tok.col,
        )

    def _parse_cfexit(self) -> ExitNode:
        """Parse ``<cfexit method="...">``."""
        start_tok: Token = self._advance()
        attrs, _, _ = self._collect_attributes()

        method: str = self._attr_str(attrs, "method", "exittemplate")

        return ExitNode(method=method, line=start_tok.line, col=start_tok.col)

    def _parse_cflocation(self) -> LocationNode:
        """Parse ``<cflocation url="..." addtoken="..." statuscode="...">``."""
        start_tok: Token = self._advance()
        attrs, _, _ = self._collect_attributes()

        url_node: ASTNode = attrs.get("url", StringLiteralNode(
            value="", line=start_tok.line, col=start_tok.col,
        ))
        add_token: bool = _cf_bool(self._attr_str(attrs, "addtoken", "true"))
        status_code: int = 302
        sc_str: str = self._attr_str(attrs, "statuscode", "302")
        try:
            status_code = int(sc_str)
        except ValueError:
            pass

        return LocationNode(
            url=url_node, add_token=add_token, status_code=status_code,
            line=start_tok.line, col=start_tok.col,
        )

    def _parse_cfcookie(self) -> CookieNode:
        """Parse ``<cfcookie name="..." value="..." expires="...">``."""
        start_tok: Token = self._advance()
        attrs, _, _ = self._collect_attributes()

        name: str = self._attr_str(attrs, "name")
        value: ASTNode | None = self._attr_node(attrs, "value")
        expires: str | None = self._attr_str(attrs, "expires") or None
        extra_attrs: dict[str, ASTNode] = {
            k: v for k, v in attrs.items()
            if k not in ("name", "value", "expires")
        }

        return CookieNode(
            name=name, value=value, expires=expires,
            attributes=extra_attrs,
            line=start_tok.line, col=start_tok.col,
        )

    def _parse_cfheader(self) -> HeaderNode:
        """Parse ``<cfheader name="..." value="..." statuscode="...">``."""
        start_tok: Token = self._advance()
        attrs, _, _ = self._collect_attributes()

        name: str | None = self._attr_str(attrs, "name") or None
        value: ASTNode | None = self._attr_node(attrs, "value")
        status_code: int | None = None
        sc_str: str = self._attr_str(attrs, "statuscode")
        if sc_str:
            try:
                status_code = int(sc_str)
            except ValueError:
                pass

        return HeaderNode(
            name=name, value=value, status_code=status_code,
            line=start_tok.line, col=start_tok.col,
        )

    def _parse_cfcontent(self) -> ContentNode:
        """Parse ``<cfcontent type="..." reset="...">``."""
        start_tok: Token = self._advance()
        attrs, _, _ = self._collect_attributes()

        content_type: str | None = self._attr_str(attrs, "type") or None
        reset: bool = _cf_bool(self._attr_str(attrs, "reset", "false"))

        return ContentNode(
            content_type=content_type, reset=reset,
            line=start_tok.line, col=start_tok.col,
        )

    def _parse_cflog(self) -> LogNode:
        """Parse ``<cflog text="..." type="..." file="...">``."""
        start_tok: Token = self._advance()
        attrs, _, _ = self._collect_attributes()

        text_node: ASTNode = attrs.get("text", StringLiteralNode(
            value="", line=start_tok.line, col=start_tok.col,
        ))
        log_type: str = self._attr_str(attrs, "type", "information")
        log_file: str | None = self._attr_str(attrs, "file") or None

        return LogNode(
            text=text_node, log_type=log_type, log_file=log_file,
            line=start_tok.line, col=start_tok.col,
        )

    def _parse_cfsetting(self) -> SettingNode:
        """Parse ``<cfsetting enablecfoutputonly="..." showdebugoutput="...">``."""
        start_tok: Token = self._advance()
        attrs, _, _ = self._collect_attributes()

        enable_cfoutput_only: bool | None = None
        show_debug_output: bool | None = None

        eco_str: str = self._attr_str(attrs, "enablecfoutputonly")
        if eco_str:
            enable_cfoutput_only = _cf_bool(eco_str)

        sdo_str: str = self._attr_str(attrs, "showdebugoutput")
        if sdo_str:
            show_debug_output = _cf_bool(sdo_str)

        return SettingNode(
            enable_cfoutput_only=enable_cfoutput_only,
            show_debug_output=show_debug_output,
            line=start_tok.line, col=start_tok.col,
        )

    def _parse_cfdump(self) -> DumpNode:
        """Parse ``<cfdump var="#expr#" label="...">``."""
        start_tok: Token = self._advance()
        attrs, _, _ = self._collect_attributes()

        expr_node: ASTNode = attrs.get("var", StringLiteralNode(
            value="", line=start_tok.line, col=start_tok.col,
        ))
        label: str | None = self._attr_str(attrs, "label") or None

        return DumpNode(
            expression=expr_node, label=label,
            line=start_tok.line, col=start_tok.col,
        )

    def _parse_cfqueryparam(self) -> QueryParamNode:
        """Parse ``<cfqueryparam value="..." cfsqltype="...">``."""
        start_tok: Token = self._advance()
        attrs, _, _ = self._collect_attributes()

        value_node: ASTNode = attrs.get("value", StringLiteralNode(
            value="", line=start_tok.line, col=start_tok.col,
        ))
        cf_sql_type: str = self._attr_str(attrs, "cfsqltype", "cf_sql_varchar")

        return QueryParamNode(
            value=value_node, cf_sql_type=cf_sql_type,
            line=start_tok.line, col=start_tok.col,
        )

    def _parse_cfargument(self) -> ArgumentNode:
        """Parse ``<cfargument name="..." type="..." required="..." default="...">``."""
        start_tok: Token = self._advance()
        attrs, _, _ = self._collect_attributes()

        name: str = self._attr_str(attrs, "name")
        arg_type: str = self._attr_str(attrs, "type", "any")
        required: bool = _cf_bool(self._attr_str(attrs, "required", "false"))
        default: ASTNode | None = self._attr_node(attrs, "default")

        return ArgumentNode(
            name=name, arg_type=arg_type, required=required,
            default=default,
            line=start_tok.line, col=start_tok.col,
        )

    def _parse_cfreturn(self) -> ReturnNode:
        """Parse ``<cfreturn expression>``.

        Like cfset, the expression is everything between the tag name and >.
        """
        start_tok: Token = self._advance()
        expr_node: ASTNode = self._collect_condition()

        # If the expression is empty, this is a bare <cfreturn>.
        expression: ASTNode | None = expr_node
        if isinstance(expr_node, StringLiteralNode) and expr_node.value == "":
            expression = None

        return ReturnNode(
            expression=expression, line=start_tok.line, col=start_tok.col,
        )

    def _parse_cfthrow(self) -> ThrowNode:
        """Parse ``<cfthrow message="..." type="..." detail="...">``."""
        start_tok: Token = self._advance()
        attrs, _, _ = self._collect_attributes()

        message: str | None = self._attr_str(attrs, "message") or None
        throw_type: str | None = self._attr_str(attrs, "type") or None
        detail: str | None = self._attr_str(attrs, "detail") or None

        return ThrowNode(
            message=message, throw_type=throw_type, detail=detail,
            line=start_tok.line, col=start_tok.col,
        )

    def _parse_cfrethrow(self) -> RethrowNode:
        """Parse ``<cfrethrow>``."""
        start_tok: Token = self._advance()
        self._collect_attributes()
        return RethrowNode(line=start_tok.line, col=start_tok.col)

    def _parse_cfinsert(self) -> InsertNode:
        """Parse ``<cfinsert datasource="..." tablename="..." formfields="...">``."""
        start_tok: Token = self._advance()
        attrs, _, _ = self._collect_attributes()

        datasource: str = self._attr_str(attrs, "datasource")
        table_name: str = self._attr_str(attrs, "tablename")
        form_fields: str | None = self._attr_str(attrs, "formfields") or None

        return InsertNode(
            datasource=datasource, table_name=table_name,
            form_fields=form_fields,
            line=start_tok.line, col=start_tok.col,
        )

    def _parse_cfupdate(self) -> UpdateNode:
        """Parse ``<cfupdate datasource="..." tablename="..." formfields="...">``."""
        start_tok: Token = self._advance()
        attrs, _, _ = self._collect_attributes()

        datasource: str = self._attr_str(attrs, "datasource")
        table_name: str = self._attr_str(attrs, "tablename")
        form_fields: str | None = self._attr_str(attrs, "formfields") or None

        return UpdateNode(
            datasource=datasource, table_name=table_name,
            form_fields=form_fields,
            line=start_tok.line, col=start_tok.col,
        )

    def _parse_cfhttpparam(self) -> HttpParamNode:
        """Parse ``<cfhttpparam type="..." name="..." value="...">``."""
        start_tok: Token = self._advance()
        attrs, _, _ = self._collect_attributes()

        param_type: str = self._attr_str(attrs, "type")
        name: str = self._attr_str(attrs, "name")
        value_node: ASTNode = attrs.get("value", StringLiteralNode(
            value="", line=start_tok.line, col=start_tok.col,
        ))

        return HttpParamNode(
            param_type=param_type, name=name, value=value_node,
            line=start_tok.line, col=start_tok.col,
        )

    def _parse_cfinput(self) -> InputNode:
        """Parse ``<cfinput type="..." name="..." ...>``."""
        start_tok: Token = self._advance()
        attrs, _, _ = self._collect_attributes()

        input_type: str = self._attr_str(attrs, "type", "text")
        name: str = self._attr_str(attrs, "name")
        extra_attrs: dict[str, ASTNode] = {
            k: v for k, v in attrs.items()
            if k not in ("type", "name")
        }

        return InputNode(
            input_type=input_type, name=name, attributes=extra_attrs,
            line=start_tok.line, col=start_tok.col,
        )

    def _parse_cfloginuser(self) -> LoginUserNode:
        """Parse ``<cfloginuser name="..." password="..." roles="...">``."""
        start_tok: Token = self._advance()
        attrs, _, _ = self._collect_attributes()

        default_node: ASTNode = StringLiteralNode(
            value="", line=start_tok.line, col=start_tok.col,
        )
        name_node: ASTNode = attrs.get("name", default_node)
        password_node: ASTNode = attrs.get("password", default_node)
        roles_node: ASTNode = attrs.get("roles", default_node)

        return LoginUserNode(
            name=name_node, password=password_node, roles=roles_node,
            line=start_tok.line, col=start_tok.col,
        )

    def _parse_cflogout(self) -> LogoutNode:
        """Parse ``<cflogout>``."""
        start_tok: Token = self._advance()
        self._collect_attributes()
        return LogoutNode(line=start_tok.line, col=start_tok.col)

    def _parse_cffile(self) -> FileNode:
        """Parse ``<cffile action="..." ...>``."""
        start_tok: Token = self._advance()
        attrs, _, _ = self._collect_attributes()

        action: str = self._attr_str(attrs, "action")
        extra_attrs: dict[str, ASTNode] = {
            k: v for k, v in attrs.items() if k != "action"
        }

        return FileNode(
            action=action, attributes=extra_attrs,
            line=start_tok.line, col=start_tok.col,
        )

    def _parse_cfdirectory(self) -> DirectoryNode:
        """Parse ``<cfdirectory action="..." ...>``."""
        start_tok: Token = self._advance()
        attrs, _, _ = self._collect_attributes()

        action: str = self._attr_str(attrs, "action")
        extra_attrs: dict[str, ASTNode] = {
            k: v for k, v in attrs.items() if k != "action"
        }

        return DirectoryNode(
            action=action, attributes=extra_attrs,
            line=start_tok.line, col=start_tok.col,
        )

    def _parse_cfinvoke(self) -> InvokeNode:
        """Parse ``<cfinvoke method="..." returnvariable="..." ...>``."""
        start_tok: Token = self._advance()
        attrs, _, _ = self._collect_attributes()

        method: str = self._attr_str(attrs, "method")
        return_variable: str | None = self._attr_str(attrs, "returnvariable") or None
        arg_attrs: dict[str, ASTNode] = {
            k: v for k, v in attrs.items()
            if k not in ("method", "returnvariable", "component")
        }

        return InvokeNode(
            method=method, return_variable=return_variable,
            arguments=arg_attrs,
            line=start_tok.line, col=start_tok.col,
        )

    def _parse_cfapplication(self) -> ApplicationNode:
        """Parse ``<cfapplication name="..." sessionmanagement="..." ...>``."""
        start_tok: Token = self._advance()
        attrs, _, _ = self._collect_attributes()

        name: str = self._attr_str(attrs, "name")
        session_mgmt: str = self._attr_str(attrs, "sessionmanagement").lower()
        session_timeout: str | None = self._attr_str(attrs, "sessiontimeout") or None
        extra_attrs: dict[str, ASTNode] = {
            k: v for k, v in attrs.items()
            if k not in ("name", "sessionmanagement", "sessiontimeout")
        }

        return ApplicationNode(
            name=name,
            session_management=(session_mgmt in ("yes", "true", "1")),
            session_timeout=session_timeout,
            attributes=extra_attrs,
            line=start_tok.line, col=start_tok.col,
        )

    # -----------------------------------------------------------------------
    # Generic / unknown tag fallback
    # -----------------------------------------------------------------------

    def _parse_generic_tag(self) -> HTMLContentNode:
        """Handle an unknown CF tag by consuming it and returning an
        HTMLContentNode with the tag name for debugging purposes.
        """
        start_tok: Token = self._advance()  # consume CF_TAG_START
        tag_name: str = start_tok.value

        logger.warning(
            "Unknown CF tag <%s> at line %d, col %d -- treating as generic",
            tag_name, start_tok.line, start_tok.col,
        )

        self._collect_attributes()

        # If self-closed, just return a placeholder.
        if self._was_self_closed():
            return HTMLContentNode(
                content=f"<{tag_name} />",
                line=start_tok.line, col=start_tok.col,
            )

        # Otherwise consume until the matching end tag.
        children: list[ASTNode] = self._parse_children(stop_tags={tag_name})

        if self._current().type == TokenType.CF_TAG_END and self._current().value == tag_name:
            self._advance()

        # Return a placeholder HTML node.
        return HTMLContentNode(
            content=f"<{tag_name}>...</{tag_name}>",
            line=start_tok.line, col=start_tok.col,
        )


# ---------------------------------------------------------------------------
# Convenience function
# ---------------------------------------------------------------------------


def parse_cfml(source: str) -> DocumentNode:
    """Convenience function: tokenize CFML source and parse into an AST.

    Args:
        source: Raw CFML source text.

    Returns:
        A ``DocumentNode`` representing the parsed AST.

    Raises:
        TagParserError: If the tag structure is invalid.
    """
    tokens: list[Token] = tokenize(source)
    parser: TagParser = TagParser(tokens)
    return parser.parse()
