"""Recursive descent parser for <cfscript> block content.

Handles a CF5-subset of scripting: assignments, if/else if/else,
for loops, while loops, do-while loops, switch/case, function call
statements, and break.

The parser first tokenizes the source using the expression tokenizer
(with an extended token set for semicolons) and then performs
recursive descent over the resulting tokens to produce AST nodes.
"""

from __future__ import annotations

from dataclasses import dataclass

from bsml.parser.ast_nodes import (
    ASTNode,
    DotAccessNode,
    FunctionCallNode,
    IfBranch,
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
    VariableNode,
)
from bsml.parser.expr_parser import (
    ExpressionParser,
    ExprToken,
    ExprTokenType,
    PREC_NONE,
    _KEYWORD_MAP,
    _PUNCT_MAP,
)


# ---------------------------------------------------------------------------
# Extended token type for semicolons (not present in the expression tokenizer)
# ---------------------------------------------------------------------------

# We reuse ExprTokenType for all standard tokens and introduce a simple
# sentinel wrapper for semicolons.  Rather than modifying the shared Enum
# (which could break other code), we add a SEMICOLON pseudo-type as a
# lightweight dataclass that mirrors ExprToken.

@dataclass
class ScriptToken:
    """Wrapper around ExprToken that adds script-level token types.

    For most tokens, this simply delegates to the underlying ExprToken.
    The SEMICOLON token has no ExprTokenType counterpart, so we use a
    string type marker instead.
    """
    type: ExprTokenType | str
    value: str
    line: int = 1
    col: int = 1


SEMICOLON: str = "SEMICOLON"


# ---------------------------------------------------------------------------
# Script-level tokenizer
# ---------------------------------------------------------------------------

def _tokenize_script(source: str, start_line: int = 1, start_col: int = 1) -> list[ScriptToken]:
    """Tokenize cfscript source into ScriptTokens.

    This extends the expression tokenizer's logic to also recognise
    semicolons, which are statement terminators in <cfscript>.
    Line/col offsets are adjusted by *start_line* and *start_col* so that
    error messages refer to positions in the original CFML file.
    """
    tokens: list[ScriptToken] = []
    pos: int = 0
    length: int = len(source)
    line: int = start_line
    col: int = start_col

    while pos < length:
        ch: str = source[pos]

        # -- whitespace --
        if ch in " \t\r\n":
            if ch == "\n":
                line += 1
                col = 1
            else:
                col += 1
            pos += 1
            continue

        # -- single-line comments (// ... ) --
        if ch == "/" and pos + 1 < length and source[pos + 1] == "/":
            while pos < length and source[pos] != "\n":
                pos += 1
                col += 1
            continue

        # -- multi-line comments (/* ... */) --
        if ch == "/" and pos + 1 < length and source[pos + 1] == "*":
            pos += 2
            col += 2
            while pos + 1 < length:
                if source[pos] == "*" and source[pos + 1] == "/":
                    pos += 2
                    col += 2
                    break
                if source[pos] == "\n":
                    line += 1
                    col = 1
                else:
                    col += 1
                pos += 1
            else:
                # Reached end without closing */
                if pos < length:
                    pos += 1
                    col += 1
            continue

        # -- semicolons --
        if ch == ";":
            tokens.append(ScriptToken(SEMICOLON, ";", line, col))
            pos += 1
            col += 1
            continue

        # -- numbers --
        if ch.isdigit() or (ch == "." and pos + 1 < length and source[pos + 1].isdigit()):
            start_col_num: int = col
            start_pos: int = pos
            has_dot: bool = False
            while pos < length and (source[pos].isdigit() or (source[pos] == "." and not has_dot)):
                if source[pos] == ".":
                    has_dot = True
                pos += 1
                col += 1
            tokens.append(ScriptToken(ExprTokenType.NUMBER, source[start_pos:pos], line, start_col_num))
            continue

        # -- strings --
        if ch in "\"'":
            start_col_str: int = col
            quote: str = ch
            pos += 1
            col += 1
            buf: list[str] = []
            while pos < length:
                c: str = source[pos]
                if c == quote:
                    if pos + 1 < length and source[pos + 1] == quote:
                        buf.append(quote)
                        pos += 2
                        col += 2
                    else:
                        pos += 1
                        col += 1
                        break
                else:
                    buf.append(c)
                    if c == "\n":
                        line += 1
                        col = 1
                    else:
                        col += 1
                    pos += 1
            tokens.append(ScriptToken(ExprTokenType.STRING, "".join(buf), line, start_col_str))
            continue

        # -- identifiers and keywords --
        if ch.isalpha() or ch == "_":
            start_col_id: int = col
            start_pos = pos
            while pos < length and (source[pos].isalnum() or source[pos] == "_"):
                pos += 1
                col += 1
            word: str = source[start_pos:pos]
            upper: str = word.upper()
            if upper in _KEYWORD_MAP:
                tokens.append(ScriptToken(_KEYWORD_MAP[upper], word, line, start_col_id))
            else:
                tokens.append(ScriptToken(ExprTokenType.IDENT, word, line, start_col_id))
            continue

        # -- single-character punctuation --
        if ch in _PUNCT_MAP:
            tokens.append(ScriptToken(_PUNCT_MAP[ch], ch, line, col))
            pos += 1
            col += 1
            continue

        # -- unknown character: skip --
        pos += 1
        col += 1

    tokens.append(ScriptToken(ExprTokenType.EOF, "", line, col))
    return tokens


# ---------------------------------------------------------------------------
# ScriptParser -- recursive descent parser for <cfscript> content
# ---------------------------------------------------------------------------

class ScriptParser:
    """Recursive descent parser for <cfscript> body text.

    Tokenizes the source using a script-aware tokenizer (which extends
    the expression tokenizer with semicolons and comments) and then
    parses the resulting token stream into a list of AST statement nodes.
    """

    def __init__(self, source: str, start_line: int = 1, start_col: int = 1) -> None:
        self._source: str = source
        self._tokens: list[ScriptToken] = _tokenize_script(source, start_line, start_col)
        self._pos: int = 0

    # -- token helpers -------------------------------------------------------

    def _current(self) -> ScriptToken:
        """Return the token at the current position."""
        if self._pos < len(self._tokens):
            return self._tokens[self._pos]
        return ScriptToken(ExprTokenType.EOF, "", 0, 0)

    def _peek(self) -> ScriptToken:
        """Look-ahead without consuming."""
        return self._current()

    def _peek_offset(self, offset: int) -> ScriptToken:
        """Look ahead *offset* positions from the current token."""
        idx: int = self._pos + offset
        if idx < len(self._tokens):
            return self._tokens[idx]
        return ScriptToken(ExprTokenType.EOF, "", 0, 0)

    def _advance(self) -> ScriptToken:
        """Consume and return the current token."""
        tok: ScriptToken = self._current()
        self._pos += 1
        return tok

    def _expect(self, ttype: ExprTokenType | str) -> ScriptToken:
        """Consume the current token if it matches *ttype*, else raise."""
        tok: ScriptToken = self._current()
        if tok.type != ttype:
            expected_name: str = ttype.name if isinstance(ttype, ExprTokenType) else str(ttype)
            got_name: str = tok.type.name if isinstance(tok.type, ExprTokenType) else str(tok.type)
            raise SyntaxError(
                f"Expected {expected_name} but got {got_name} "
                f"({tok.value!r}) at line {tok.line}, col {tok.col}"
            )
        return self._advance()

    def _match(self, *ttypes: ExprTokenType | str) -> ScriptToken | None:
        """If the current token matches one of *ttypes*, consume and return it."""
        if self._current().type in ttypes:
            return self._advance()
        return None

    def _is_at_end(self) -> bool:
        """True when we have consumed all tokens."""
        return self._current().type == ExprTokenType.EOF

    # -- keyword helpers (case-insensitive) ----------------------------------

    def _check_keyword(self, *keywords: str) -> bool:
        """Check whether the current token is an IDENT matching one of *keywords* (case-insensitive)."""
        tok: ScriptToken = self._current()
        if tok.type != ExprTokenType.IDENT:
            return False
        return tok.value.upper() in [kw.upper() for kw in keywords]

    def _check_keyword_sequence(self, *keywords: str) -> bool:
        """Check whether the next N tokens are IDENTs matching *keywords* in order."""
        for i, kw in enumerate(keywords):
            tok: ScriptToken = self._peek_offset(i)
            if tok.type != ExprTokenType.IDENT:
                return False
            if tok.value.upper() != kw.upper():
                return False
        return True

    # -- main entry point ----------------------------------------------------

    def parse(self) -> list[ASTNode]:
        """Parse the token stream and return a list of statement AST nodes."""
        statements: list[ASTNode] = []
        while not self._is_at_end():
            stmt: ASTNode = self._parse_statement()
            statements.append(stmt)
        return statements

    # -- statement dispatch --------------------------------------------------

    def _parse_statement(self) -> ASTNode:
        """Parse a single statement."""
        tok: ScriptToken = self._peek()

        # -- if --
        if self._check_keyword("if"):
            return self._parse_if()

        # -- for --
        if self._check_keyword("for"):
            return self._parse_for()

        # -- while --
        if self._check_keyword("while"):
            return self._parse_while()

        # -- do-while --
        if self._check_keyword("do"):
            return self._parse_do_while()

        # -- switch --
        if self._check_keyword("switch"):
            return self._parse_switch()

        # -- break --
        if self._check_keyword("break"):
            return self._parse_break()

        # -- assignment or function call --
        # Both start with an identifier (possibly dotted).
        # If followed by "=" it is an assignment; if followed by "(" it is a function call.
        return self._parse_assignment_or_call()

    # -- block parsing -------------------------------------------------------

    def _parse_block(self) -> list[ASTNode]:
        """Parse a brace-delimited block: '{' statement* '}'."""
        self._expect(ExprTokenType.LBRACE)
        stmts: list[ASTNode] = []
        while not self._is_at_end() and self._peek().type != ExprTokenType.RBRACE:
            stmts.append(self._parse_statement())
        self._expect(ExprTokenType.RBRACE)
        return stmts

    # -- expression parsing (delegate to ExpressionParser) -------------------

    def _collect_tokens_until(self, *stop_types: ExprTokenType | str) -> list[ExprToken]:
        """Collect tokens from the current position up to (but not including)
        a token whose type is in *stop_types*.  Handles nested parentheses,
        brackets, and braces so that stop tokens inside nested groups are
        not mistakenly treated as the boundary.

        Returns a list of ExprToken objects suitable for the ExpressionParser.
        """
        result: list[ExprToken] = []
        depth_paren: int = 0
        depth_bracket: int = 0
        depth_brace: int = 0

        while not self._is_at_end():
            tok: ScriptToken = self._peek()

            # Only recognise a stop token at depth zero
            if depth_paren == 0 and depth_bracket == 0 and depth_brace == 0:
                if tok.type in stop_types:
                    break

            # Track nesting
            if tok.type == ExprTokenType.LPAREN:
                depth_paren += 1
            elif tok.type == ExprTokenType.RPAREN:
                depth_paren -= 1
            elif tok.type == ExprTokenType.LBRACKET:
                depth_bracket += 1
            elif tok.type == ExprTokenType.RBRACKET:
                depth_bracket -= 1
            elif tok.type == ExprTokenType.LBRACE:
                depth_brace += 1
            elif tok.type == ExprTokenType.RBRACE:
                depth_brace -= 1

            self._advance()
            # Convert ScriptToken -> ExprToken for the expression parser
            if isinstance(tok.type, ExprTokenType):
                result.append(ExprToken(tok.type, tok.value, tok.line, tok.col))
            # Semicolons and other non-ExprTokenType tokens should not appear
            # inside an expression, but if they do we skip them (they act as
            # a stop condition above).

        # Append an EOF sentinel so ExpressionParser can detect end-of-input
        eof_tok: ScriptToken = self._peek()
        result.append(ExprToken(ExprTokenType.EOF, "", eof_tok.line, eof_tok.col))
        return result

    def _parse_expression_until(self, *stop_types: ExprTokenType | str) -> ASTNode:
        """Collect tokens up to one of *stop_types* and parse them as a
        single CF expression using ExpressionParser."""
        expr_tokens: list[ExprToken] = self._collect_tokens_until(*stop_types)
        parser: ExpressionParser = ExpressionParser(expr_tokens, self._source)
        try:
            return parser.parse()
        except SyntaxError:
            raise
        except Exception as e:
            tok: ScriptToken = self._peek()
            raise SyntaxError(
                f"{type(e).__name__}: {str(e)} at line {tok.line}, col {tok.col}"
            ) from e

    # -- if / else if / else -------------------------------------------------

    def _parse_if(self) -> ScriptIfNode:
        """Parse: if (cond) { ... } [else if (cond) { ... }]* [else { ... }]"""
        start_tok: ScriptToken = self._advance()  # consume "if"
        branches: list[IfBranch] = []

        # First branch: if (condition) { body }
        condition: ASTNode = self._parse_parenthesized_expression()
        body: list[ASTNode] = self._parse_block()
        branches.append(IfBranch(condition=condition, children=body,
                                 line=start_tok.line, col=start_tok.col))

        # Subsequent branches: else if / else
        while self._check_keyword("else"):
            else_tok: ScriptToken = self._advance()  # consume "else"

            if self._check_keyword("if"):
                # else if
                self._advance()  # consume "if"
                condition = self._parse_parenthesized_expression()
                body = self._parse_block()
                branches.append(IfBranch(condition=condition, children=body,
                                         line=else_tok.line, col=else_tok.col))
            else:
                # plain else (no condition)
                body = self._parse_block()
                branches.append(IfBranch(condition=None, children=body,
                                         line=else_tok.line, col=else_tok.col))
                break  # else must be last

        return ScriptIfNode(branches=branches, line=start_tok.line, col=start_tok.col)

    def _parse_parenthesized_expression(self) -> ASTNode:
        """Parse '(' expression ')' and return the expression node."""
        self._expect(ExprTokenType.LPAREN)
        expr: ASTNode = self._parse_expression_until(ExprTokenType.RPAREN)
        self._expect(ExprTokenType.RPAREN)
        return expr

    # -- for loop ------------------------------------------------------------

    def _parse_for(self) -> ScriptForNode:
        """Parse: for (init; condition; update) { body }"""
        start_tok: ScriptToken = self._advance()  # consume "for"
        self._expect(ExprTokenType.LPAREN)

        # init assignment: target = value ;
        init: ScriptAssignmentNode = self._parse_inline_assignment(SEMICOLON)
        self._expect(SEMICOLON)

        # condition expression ;
        condition: ASTNode = self._parse_expression_until(SEMICOLON)
        self._expect(SEMICOLON)

        # update assignment: target = value )
        update: ScriptAssignmentNode = self._parse_inline_assignment(ExprTokenType.RPAREN)
        self._expect(ExprTokenType.RPAREN)

        body: list[ASTNode] = self._parse_block()

        return ScriptForNode(
            init=init, condition=condition, update=update, body=body,
            line=start_tok.line, col=start_tok.col,
        )

    def _parse_inline_assignment(self, stop_type: ExprTokenType | str) -> ScriptAssignmentNode:
        """Parse an inline assignment (target = value) that ends before *stop_type*.

        Used inside for-loop headers.
        """
        target: ASTNode = self._parse_target()
        self._expect(ExprTokenType.EQUALS)
        value: ASTNode = self._parse_expression_until(stop_type)
        return ScriptAssignmentNode(
            target=target, value=value,
            line=target.line, col=target.col,
        )

    # -- while loop ----------------------------------------------------------

    def _parse_while(self) -> ScriptWhileNode:
        """Parse: while (condition) { body }"""
        start_tok: ScriptToken = self._advance()  # consume "while"
        condition: ASTNode = self._parse_parenthesized_expression()
        body: list[ASTNode] = self._parse_block()
        return ScriptWhileNode(
            condition=condition, body=body,
            line=start_tok.line, col=start_tok.col,
        )

    # -- do-while loop -------------------------------------------------------

    def _parse_do_while(self) -> ScriptDoWhileNode:
        """Parse: do { body } while (condition) ;"""
        start_tok: ScriptToken = self._advance()  # consume "do"
        body: list[ASTNode] = self._parse_block()

        # Expect "while" keyword
        if not self._check_keyword("while"):
            tok: ScriptToken = self._peek()
            raise SyntaxError(
                f"Expected 'while' after do-block but got "
                f"{tok.value!r} at line {tok.line}, col {tok.col}"
            )
        self._advance()  # consume "while"

        condition: ASTNode = self._parse_parenthesized_expression()
        self._expect(SEMICOLON)

        return ScriptDoWhileNode(
            condition=condition, body=body,
            line=start_tok.line, col=start_tok.col,
        )

    # -- switch/case ---------------------------------------------------------

    def _parse_switch(self) -> ScriptSwitchNode:
        """Parse: switch (expr) { case val: ...; break; ... default: ...; }"""
        start_tok: ScriptToken = self._advance()  # consume "switch"
        expression: ASTNode = self._parse_parenthesized_expression()

        self._expect(ExprTokenType.LBRACE)

        cases: list[ScriptCaseNode] = []
        default_case: ScriptDefaultCaseNode | None = None

        while not self._is_at_end() and self._peek().type != ExprTokenType.RBRACE:
            if self._check_keyword("case"):
                case_tok: ScriptToken = self._advance()  # consume "case"
                case_value: ASTNode = self._parse_expression_until(ExprTokenType.COLON)
                self._expect(ExprTokenType.COLON)

                case_body: list[ASTNode] = []
                while (not self._is_at_end()
                       and self._peek().type != ExprTokenType.RBRACE
                       and not self._check_keyword("case")
                       and not self._check_keyword("default")):
                    case_body.append(self._parse_statement())

                cases.append(ScriptCaseNode(
                    value=case_value, body=case_body,
                    line=case_tok.line, col=case_tok.col,
                ))

            elif self._check_keyword("default"):
                default_tok: ScriptToken = self._advance()  # consume "default"
                self._expect(ExprTokenType.COLON)

                default_body: list[ASTNode] = []
                while (not self._is_at_end()
                       and self._peek().type != ExprTokenType.RBRACE
                       and not self._check_keyword("case")):
                    default_body.append(self._parse_statement())

                default_case = ScriptDefaultCaseNode(
                    body=default_body,
                    line=default_tok.line, col=default_tok.col,
                )
            else:
                # Unexpected token inside switch block
                tok: ScriptToken = self._peek()
                raise SyntaxError(
                    f"Expected 'case' or 'default' inside switch but got "
                    f"{tok.value!r} at line {tok.line}, col {tok.col}"
                )

        self._expect(ExprTokenType.RBRACE)

        return ScriptSwitchNode(
            expression=expression, cases=cases, default_case=default_case,
            line=start_tok.line, col=start_tok.col,
        )

    # -- break ---------------------------------------------------------------

    def _parse_break(self) -> ScriptBreakNode:
        """Parse: break ;"""
        start_tok: ScriptToken = self._advance()  # consume "break"
        self._expect(SEMICOLON)
        return ScriptBreakNode(line=start_tok.line, col=start_tok.col)

    # -- assignment or function call -----------------------------------------

    def _parse_assignment_or_call(self) -> ASTNode:
        """Parse either an assignment statement or a bare function call statement.

        Assignments: identifier = expr ;  OR  scope.var = expr ;
        Function calls: identifier(args) ;
        """
        tok: ScriptToken = self._peek()

        # We need to look ahead to distinguish assignment from function call.
        # Strategy: parse the target (identifier or dotted path), then check
        # whether the next token is "=" (assignment) or "(" (function call).

        # Save position in case we need to backtrack (we won't -- but useful
        # for validation).
        target: ASTNode = self._parse_target()

        next_tok: ScriptToken = self._peek()

        if next_tok.type == ExprTokenType.EQUALS:
            # Assignment: target = expression ;
            self._advance()  # consume "="
            value: ASTNode = self._parse_expression_until(SEMICOLON)
            self._expect(SEMICOLON)
            return ScriptAssignmentNode(
                target=target, value=value,
                line=target.line, col=target.col,
            )

        if next_tok.type == ExprTokenType.LPAREN:
            # Function call: target(args) ;
            call: FunctionCallNode = self._parse_function_call_args(target)
            self._expect(SEMICOLON)
            return ScriptFunctionCallNode(
                call=call,
                line=target.line, col=target.col,
            )

        # If neither = nor (, this is an error
        raise SyntaxError(
            f"Expected '=' or '(' after identifier but got "
            f"{next_tok.value!r} at line {next_tok.line}, col {next_tok.col}"
        )

    def _parse_target(self) -> ASTNode:
        """Parse an assignment target: a simple identifier or a dotted path.

        Returns a VariableNode for simple names, or a chain of DotAccessNode
        for dotted paths (e.g., 'variables.foo.bar').
        """
        tok: ScriptToken = self._peek()
        if tok.type != ExprTokenType.IDENT:
            raise SyntaxError(
                f"Expected identifier but got "
                f"{tok.value!r} at line {tok.line}, col {tok.col}"
            )
        self._advance()
        node: ASTNode = VariableNode(name=tok.value, line=tok.line, col=tok.col)

        while self._peek().type == ExprTokenType.DOT:
            dot_tok: ScriptToken = self._advance()  # consume "."
            prop_tok: ScriptToken = self._peek()
            if prop_tok.type != ExprTokenType.IDENT:
                # Keywords can also be used as property names in CF
                if isinstance(prop_tok.type, ExprTokenType) and prop_tok.type.name.startswith("KW_"):
                    self._advance()
                    node = DotAccessNode(
                        obj=node, property_name=prop_tok.value,
                        line=dot_tok.line, col=dot_tok.col,
                    )
                    continue
                raise SyntaxError(
                    f"Expected property name after '.' but got "
                    f"{prop_tok.value!r} at line {prop_tok.line}, col {prop_tok.col}"
                )
            self._advance()
            node = DotAccessNode(
                obj=node, property_name=prop_tok.value,
                line=dot_tok.line, col=dot_tok.col,
            )

        return node

    def _parse_function_call_args(self, callee: ASTNode) -> FunctionCallNode:
        """Parse function call arguments: '(' [expr (',' expr)*] ')'.

        Uses the ExpressionParser to parse each argument expression.
        """
        lparen_tok: ScriptToken = self._expect(ExprTokenType.LPAREN)

        func_name: str = self._resolve_func_name(callee)
        args: list[ASTNode] = []

        if self._peek().type != ExprTokenType.RPAREN:
            # Parse first argument
            args.append(self._parse_expression_until(ExprTokenType.COMMA, ExprTokenType.RPAREN))
            while self._match(ExprTokenType.COMMA):
                args.append(self._parse_expression_until(ExprTokenType.COMMA, ExprTokenType.RPAREN))

        self._expect(ExprTokenType.RPAREN)

        return FunctionCallNode(
            name=func_name, args=args,
            line=callee.line, col=callee.col,
        )

    def _resolve_func_name(self, callee: ASTNode) -> str:
        """Turn a callee AST node into a dotted function name string."""
        if isinstance(callee, VariableNode):
            return callee.name
        if isinstance(callee, DotAccessNode):
            parent_name: str = self._resolve_func_name(callee.obj)
            return f"{parent_name}.{callee.property_name}"
        return "<expr>"


# ---------------------------------------------------------------------------
# Convenience function
# ---------------------------------------------------------------------------

def parse_script(source: str, start_line: int = 1, start_col: int = 1) -> list[ASTNode]:
    """Parse <cfscript> body text and return a list of statement AST nodes.

    This is a one-shot convenience function that creates a ScriptParser
    and invokes its parse() method.

    Args:
        source: The raw text between <cfscript> and </cfscript>.
        start_line: Line offset for error reporting (defaults to 1).
        start_col: Column offset for error reporting (defaults to 1).

    Returns:
        A list of AST nodes representing the parsed statements.

    Raises:
        SyntaxError: If the source contains invalid script syntax.
    """
    parser: ScriptParser = ScriptParser(source, start_line, start_col)
    return parser.parse()
