"""Pratt parser (top-down operator precedence) for ColdFusion expressions.

Handles the full CF expression grammar including arithmetic, comparison,
logical, string-concat operators, function calls, array/struct literals,
dot/bracket access, and all CF keyword operators (case-insensitive).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto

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


# ---------------------------------------------------------------------------
# Expression token types and tokenizer
# ---------------------------------------------------------------------------

class ExprTokenType(Enum):
    """Token types produced by the expression tokenizer."""
    NUMBER = auto()
    STRING = auto()
    IDENT = auto()
    # single-character punctuation
    PLUS = auto()
    MINUS = auto()
    STAR = auto()
    SLASH = auto()
    BACKSLASH = auto()
    PERCENT = auto()
    AMPERSAND = auto()
    LPAREN = auto()
    RPAREN = auto()
    LBRACKET = auto()
    RBRACKET = auto()
    LBRACE = auto()
    RBRACE = auto()
    DOT = auto()
    COMMA = auto()
    EQUALS = auto()
    COLON = auto()
    HASH = auto()
    # keyword operators (stored uppercased)
    KW_EQ = auto()
    KW_NEQ = auto()
    KW_GT = auto()
    KW_GTE = auto()
    KW_GE = auto()
    KW_LT = auto()
    KW_LTE = auto()
    KW_LE = auto()
    KW_IS = auto()
    KW_CONTAINS = auto()
    KW_NOT = auto()
    KW_AND = auto()
    KW_OR = auto()
    KW_MOD = auto()
    KW_IMP = auto()
    KW_EQV = auto()
    KW_XOR = auto()
    KW_DOES = auto()
    # boolean literals
    KW_TRUE = auto()
    KW_FALSE = auto()
    KW_YES = auto()
    KW_NO = auto()
    # sentinel
    EOF = auto()


# Map from uppercased keyword text to token type
_KEYWORD_MAP: dict[str, ExprTokenType] = {
    "EQ": ExprTokenType.KW_EQ,
    "NEQ": ExprTokenType.KW_NEQ,
    "GT": ExprTokenType.KW_GT,
    "GTE": ExprTokenType.KW_GTE,
    "GE": ExprTokenType.KW_GE,
    "LT": ExprTokenType.KW_LT,
    "LTE": ExprTokenType.KW_LTE,
    "LE": ExprTokenType.KW_LE,
    "IS": ExprTokenType.KW_IS,
    "CONTAINS": ExprTokenType.KW_CONTAINS,
    "CONTAIN": ExprTokenType.KW_CONTAINS,
    "NOT": ExprTokenType.KW_NOT,
    "AND": ExprTokenType.KW_AND,
    "OR": ExprTokenType.KW_OR,
    "MOD": ExprTokenType.KW_MOD,
    "IMP": ExprTokenType.KW_IMP,
    "EQV": ExprTokenType.KW_EQV,
    "XOR": ExprTokenType.KW_XOR,
    "DOES": ExprTokenType.KW_DOES,
    "TRUE": ExprTokenType.KW_TRUE,
    "FALSE": ExprTokenType.KW_FALSE,
    "YES": ExprTokenType.KW_YES,
    "NO": ExprTokenType.KW_NO,
}

# Single-character to token type
_PUNCT_MAP: dict[str, ExprTokenType] = {
    "+": ExprTokenType.PLUS,
    "-": ExprTokenType.MINUS,
    "*": ExprTokenType.STAR,
    "/": ExprTokenType.SLASH,
    "\\": ExprTokenType.BACKSLASH,
    "%": ExprTokenType.PERCENT,
    "&": ExprTokenType.AMPERSAND,
    "(": ExprTokenType.LPAREN,
    ")": ExprTokenType.RPAREN,
    "[": ExprTokenType.LBRACKET,
    "]": ExprTokenType.RBRACKET,
    "{": ExprTokenType.LBRACE,
    "}": ExprTokenType.RBRACE,
    ".": ExprTokenType.DOT,
    ",": ExprTokenType.COMMA,
    "=": ExprTokenType.EQUALS,
    ":": ExprTokenType.COLON,
    "#": ExprTokenType.HASH,
}


@dataclass
class ExprToken:
    """A single token produced by the expression tokenizer."""
    type: ExprTokenType
    value: str
    line: int = 1
    col: int = 1


def tokenize_expression(source: str) -> list[ExprToken]:
    """Tokenize a CF expression string into a list of ExprTokens.

    Handles numbers, strings (double- and single-quoted with doubled-quote
    escapes), identifiers, keyword operators (case-insensitive), and
    single-character punctuation.
    """
    tokens: list[ExprToken] = []
    pos: int = 0
    length: int = len(source)
    line: int = 1
    col: int = 1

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

        # -- numbers --
        if ch.isdigit() or (ch == "." and pos + 1 < length and source[pos + 1].isdigit()):
            start_col: int = col
            start_pos: int = pos
            has_dot: bool = False
            while pos < length and (source[pos].isdigit() or (source[pos] == "." and not has_dot)):
                if source[pos] == ".":
                    has_dot = True
                pos += 1
                col += 1
            tokens.append(ExprToken(ExprTokenType.NUMBER, source[start_pos:pos], line, start_col))
            continue

        # -- strings --
        if ch in "\"'":
            start_col = col
            quote: str = ch
            pos += 1
            col += 1
            buf: list[str] = []
            while pos < length:
                c: str = source[pos]
                if c == quote:
                    # doubled-quote escape?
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
            tokens.append(ExprToken(ExprTokenType.STRING, "".join(buf), line, start_col))
            continue

        # -- identifiers and keywords --
        if ch.isalpha() or ch == "_":
            start_col = col
            start_pos = pos
            while pos < length and (source[pos].isalnum() or source[pos] == "_"):
                pos += 1
                col += 1
            word: str = source[start_pos:pos]
            upper: str = word.upper()
            if upper in _KEYWORD_MAP:
                tokens.append(ExprToken(_KEYWORD_MAP[upper], word, line, start_col))
            else:
                tokens.append(ExprToken(ExprTokenType.IDENT, word, line, start_col))
            continue

        # -- single-character punctuation --
        if ch in _PUNCT_MAP:
            tokens.append(ExprToken(_PUNCT_MAP[ch], ch, line, col))
            pos += 1
            col += 1
            continue

        # -- unknown character: skip with a best-effort approach --
        pos += 1
        col += 1

    tokens.append(ExprToken(ExprTokenType.EOF, "", line, col))
    return tokens


# ---------------------------------------------------------------------------
# Precedence levels (lowest to highest)
# ---------------------------------------------------------------------------

PREC_NONE: int = 0
PREC_ASSIGN: int = 5
PREC_IMP: int = 10
PREC_EQV: int = 20
PREC_XOR: int = 30
PREC_OR: int = 40
PREC_AND: int = 50
PREC_NOT: int = 60
PREC_COMPARISON: int = 70
PREC_CONCAT: int = 80
PREC_ADD: int = 90
PREC_MUL: int = 100
PREC_UNARY: int = 110
PREC_POSTFIX: int = 120

# Infix operator precedence mapping
_INFIX_PRECEDENCE: dict[ExprTokenType, int] = {
    # Assignment (lowest precedence, for <cfset> expressions)
    ExprTokenType.EQUALS: PREC_ASSIGN,
    # Logical keyword operators
    ExprTokenType.KW_IMP: PREC_IMP,
    ExprTokenType.KW_EQV: PREC_EQV,
    ExprTokenType.KW_XOR: PREC_XOR,
    ExprTokenType.KW_OR: PREC_OR,
    ExprTokenType.KW_AND: PREC_AND,
    # Comparison operators
    ExprTokenType.KW_EQ: PREC_COMPARISON,
    ExprTokenType.KW_NEQ: PREC_COMPARISON,
    ExprTokenType.KW_GT: PREC_COMPARISON,
    ExprTokenType.KW_GTE: PREC_COMPARISON,
    ExprTokenType.KW_GE: PREC_COMPARISON,
    ExprTokenType.KW_LT: PREC_COMPARISON,
    ExprTokenType.KW_LTE: PREC_COMPARISON,
    ExprTokenType.KW_LE: PREC_COMPARISON,
    ExprTokenType.KW_IS: PREC_COMPARISON,
    ExprTokenType.KW_CONTAINS: PREC_COMPARISON,
    ExprTokenType.KW_DOES: PREC_COMPARISON,
    # String concatenation
    ExprTokenType.AMPERSAND: PREC_CONCAT,
    # Addition / subtraction
    ExprTokenType.PLUS: PREC_ADD,
    ExprTokenType.MINUS: PREC_ADD,
    # Multiplication / division / integer division / modulo
    ExprTokenType.STAR: PREC_MUL,
    ExprTokenType.SLASH: PREC_MUL,
    ExprTokenType.BACKSLASH: PREC_MUL,
    ExprTokenType.KW_MOD: PREC_MUL,
    # Postfix: function call, bracket access, dot access
    ExprTokenType.LPAREN: PREC_POSTFIX,
    ExprTokenType.LBRACKET: PREC_POSTFIX,
    ExprTokenType.DOT: PREC_POSTFIX,
}

# Map from comparison token types to the canonical operator string stored in BinaryOpNode
_COMPARISON_OP_NAME: dict[ExprTokenType, str] = {
    ExprTokenType.KW_EQ: "EQ",
    ExprTokenType.KW_NEQ: "NEQ",
    ExprTokenType.KW_GT: "GT",
    ExprTokenType.KW_GTE: "GTE",
    ExprTokenType.KW_GE: "GTE",
    ExprTokenType.KW_LT: "LT",
    ExprTokenType.KW_LTE: "LTE",
    ExprTokenType.KW_LE: "LTE",
}

# Map from arithmetic/logical token types to operator strings
_BINARY_OP_NAME: dict[ExprTokenType, str] = {
    ExprTokenType.PLUS: "+",
    ExprTokenType.MINUS: "-",
    ExprTokenType.STAR: "*",
    ExprTokenType.SLASH: "/",
    ExprTokenType.BACKSLASH: "\\",
    ExprTokenType.KW_MOD: "MOD",
    ExprTokenType.AMPERSAND: "&",
    ExprTokenType.KW_AND: "AND",
    ExprTokenType.KW_OR: "OR",
    ExprTokenType.KW_IMP: "IMP",
    ExprTokenType.KW_EQV: "EQV",
    ExprTokenType.KW_XOR: "XOR",
}


# ---------------------------------------------------------------------------
# ExpressionParser -- the Pratt parser
# ---------------------------------------------------------------------------

class ExpressionParser:
    """Pratt parser for ColdFusion expressions.

    Accepts a pre-tokenized list of ExprToken objects and produces an AST tree
    using the node types defined in ``bsml.parser.ast_nodes``.
    """

    def __init__(self, tokens: list[ExprToken], source: str = ""):
        self._tokens: list[ExprToken] = tokens
        self._source: str = source
        self._pos: int = 0

    # -- token helpers -------------------------------------------------------

    def _current(self) -> ExprToken:
        """Return the token at the current position."""
        if self._pos < len(self._tokens):
            return self._tokens[self._pos]
        return ExprToken(ExprTokenType.EOF, "", 0, 0)

    def _peek(self) -> ExprToken:
        """Alias for _current (look-ahead without consuming)."""
        return self._current()

    def _advance(self) -> ExprToken:
        """Consume and return the current token, then advance."""
        tok: ExprToken = self._current()
        self._pos += 1
        return tok

    def _expect(self, ttype: ExprTokenType) -> ExprToken:
        """Consume the current token if it matches *ttype*, else raise."""
        tok: ExprToken = self._current()
        if tok.type != ttype:
            raise SyntaxError(
                f"Expected {ttype.name} but got {tok.type.name} "
                f"({tok.value!r}) at line {tok.line}, col {tok.col}"
            )
        return self._advance()

    def _match(self, *ttypes: ExprTokenType) -> ExprToken | None:
        """If the current token matches one of *ttypes*, consume and return it."""
        if self._current().type in ttypes:
            return self._advance()
        return None

    # -- main entry point ----------------------------------------------------

    def parse(self) -> ASTNode:
        """Parse the token stream and return a single AST expression node."""
        node: ASTNode = self._parse_expression(PREC_NONE)
        return node

    # -- Pratt core ----------------------------------------------------------

    def _parse_expression(self, min_prec: int) -> ASTNode:
        """Parse an expression with the given minimum precedence (Pratt core)."""
        left: ASTNode = self._parse_prefix()

        while True:
            tok: ExprToken = self._peek()
            prec: int = _INFIX_PRECEDENCE.get(tok.type, PREC_NONE)
            if prec <= min_prec:
                break
            left = self._parse_infix(left, tok, prec)

        return left

    # -- prefix (nud) --------------------------------------------------------

    def _parse_prefix(self) -> ASTNode:
        """Parse a prefix expression (literal, unary op, identifier, etc.)."""
        tok: ExprToken = self._peek()

        # -- numeric literal --
        if tok.type == ExprTokenType.NUMBER:
            return self._parse_number()

        # -- string literal --
        if tok.type == ExprTokenType.STRING:
            return self._parse_string()

        # -- boolean literals --
        if tok.type in (ExprTokenType.KW_TRUE, ExprTokenType.KW_YES):
            self._advance()
            return BooleanLiteralNode(value=True, line=tok.line, col=tok.col)
        if tok.type in (ExprTokenType.KW_FALSE, ExprTokenType.KW_NO):
            self._advance()
            return BooleanLiteralNode(value=False, line=tok.line, col=tok.col)

        # -- parenthesized expression --
        if tok.type == ExprTokenType.LPAREN:
            return self._parse_grouped()

        # -- array literal --
        if tok.type == ExprTokenType.LBRACKET:
            return self._parse_array_literal()

        # -- struct literal --
        if tok.type == ExprTokenType.LBRACE:
            return self._parse_struct_literal()

        # -- unary NOT --
        if tok.type == ExprTokenType.KW_NOT:
            self._advance()
            operand: ASTNode = self._parse_expression(PREC_NOT)
            return UnaryOpNode(op="NOT", operand=operand, line=tok.line, col=tok.col)

        # -- unary minus --
        if tok.type == ExprTokenType.MINUS:
            self._advance()
            operand = self._parse_expression(PREC_UNARY)
            return UnaryOpNode(op="-", operand=operand, line=tok.line, col=tok.col)

        # -- unary plus (no-op, but preserve it) --
        if tok.type == ExprTokenType.PLUS:
            self._advance()
            operand = self._parse_expression(PREC_UNARY)
            return UnaryOpNode(op="+", operand=operand, line=tok.line, col=tok.col)

        # -- hash-delimited expressions (e.g. #expr#) --
        if tok.type == ExprTokenType.HASH:
            self._advance()
            inner: ASTNode = self._parse_expression(PREC_NONE)
            self._expect(ExprTokenType.HASH)
            return inner

        # -- identifier (variable or function call resolved at infix stage) --
        if tok.type == ExprTokenType.IDENT:
            return self._parse_identifier()

        raise SyntaxError(
            f"Unexpected token {tok.type.name} ({tok.value!r}) "
            f"at line {tok.line}, col {tok.col}"
        )

    # -- infix / postfix (led) -----------------------------------------------

    def _parse_infix(self, left: ASTNode, tok: ExprToken, prec: int) -> ASTNode:
        """Parse an infix or postfix expression given the *left* operand."""

        # -- dot access: expr.property --
        if tok.type == ExprTokenType.DOT:
            self._advance()
            prop_tok: ExprToken = self._advance()
            # Allow identifiers and keyword tokens as property names
            # (CF permits struct.contains, struct.not, etc.)
            is_ident: bool = prop_tok.type == ExprTokenType.IDENT
            is_keyword: bool = prop_tok.type.name.startswith("KW_")
            if not is_ident and not is_keyword:
                raise SyntaxError(
                    f"Expected property name after '.' but got {prop_tok.type.name} "
                    f"({prop_tok.value!r}) at line {prop_tok.line}, col {prop_tok.col}"
                )
            return DotAccessNode(
                obj=left, property_name=prop_tok.value,
                line=tok.line, col=tok.col,
            )

        # -- bracket access: expr[index] --
        if tok.type == ExprTokenType.LBRACKET:
            self._advance()
            index: ASTNode = self._parse_expression(PREC_NONE)
            self._expect(ExprTokenType.RBRACKET)
            return ArrayAccessNode(
                obj=left, index=index,
                line=tok.line, col=tok.col,
            )

        # -- function call: expr(args) --
        if tok.type == ExprTokenType.LPAREN:
            return self._parse_function_call(left)

        # -- IS / IS NOT --
        if tok.type == ExprTokenType.KW_IS:
            self._advance()
            # check for IS NOT (two-keyword operator)
            if self._peek().type == ExprTokenType.KW_NOT:
                self._advance()
                right: ASTNode = self._parse_expression(prec)
                return BinaryOpNode(
                    op="NEQ", left=left, right=right,
                    line=tok.line, col=tok.col,
                )
            right = self._parse_expression(prec)
            return BinaryOpNode(
                op="EQ", left=left, right=right,
                line=tok.line, col=tok.col,
            )

        # -- DOES NOT CONTAIN --
        if tok.type == ExprTokenType.KW_DOES:
            self._advance()
            self._expect(ExprTokenType.KW_NOT)
            self._expect(ExprTokenType.KW_CONTAINS)
            right = self._parse_expression(prec)
            return BinaryOpNode(
                op="DOES NOT CONTAIN", left=left, right=right,
                line=tok.line, col=tok.col,
            )

        # -- CONTAINS --
        if tok.type == ExprTokenType.KW_CONTAINS:
            self._advance()
            right = self._parse_expression(prec)
            return BinaryOpNode(
                op="CONTAINS", left=left, right=right,
                line=tok.line, col=tok.col,
            )

        # -- comparison keywords: EQ, NEQ, GT, GTE, GE, LT, LTE, LE --
        if tok.type in _COMPARISON_OP_NAME:
            self._advance()
            right = self._parse_expression(prec)
            return BinaryOpNode(
                op=_COMPARISON_OP_NAME[tok.type], left=left, right=right,
                line=tok.line, col=tok.col,
            )

        # -- NOT in infix position: treated as "IS NOT" when preceded by IS
        #    (handled above), otherwise it's "NEQ" sugar when part of
        #    "IS NOT"; if we reach here with KW_NOT it shouldn't happen
        #    in normal CF but we handle gracefully by delegating to prefix

        # -- assignment: = (for <cfset> expressions) --
        if tok.type == ExprTokenType.EQUALS:
            self._advance()
            right = self._parse_expression(PREC_ASSIGN)
            return BinaryOpNode(
                op="=", left=left, right=right,
                line=tok.line, col=tok.col,
            )

        # -- arithmetic, concat, logical keyword operators --
        if tok.type in _BINARY_OP_NAME:
            self._advance()
            right = self._parse_expression(prec)
            return BinaryOpNode(
                op=_BINARY_OP_NAME[tok.type], left=left, right=right,
                line=tok.line, col=tok.col,
            )

        raise SyntaxError(
            f"Unexpected infix token {tok.type.name} ({tok.value!r}) "
            f"at line {tok.line}, col {tok.col}"
        )

    # -- sub-parsers ---------------------------------------------------------

    def _parse_number(self) -> NumericLiteralNode:
        """Parse a numeric literal token into a NumericLiteralNode."""
        tok: ExprToken = self._advance()
        value: float = float(tok.value)
        if value == int(value) and "." not in tok.value:
            value = float(int(tok.value))
        return NumericLiteralNode(value=value, line=tok.line, col=tok.col)

    def _parse_string(self) -> StringLiteralNode:
        """Parse a string literal token into a StringLiteralNode."""
        tok: ExprToken = self._advance()
        return StringLiteralNode(value=tok.value, line=tok.line, col=tok.col)

    def _parse_identifier(self) -> VariableNode:
        """Parse an identifier token into a VariableNode."""
        tok: ExprToken = self._advance()
        return VariableNode(name=tok.value, line=tok.line, col=tok.col)

    def _parse_grouped(self) -> ASTNode:
        """Parse a parenthesized expression: '(' expr ')'."""
        self._expect(ExprTokenType.LPAREN)
        expr: ASTNode = self._parse_expression(PREC_NONE)
        self._expect(ExprTokenType.RPAREN)
        return expr

    def _parse_array_literal(self) -> ArrayLiteralNode:
        """Parse an array literal: '[' expr (',' expr)* ']'."""
        tok: ExprToken = self._expect(ExprTokenType.LBRACKET)
        elements: list[ASTNode] = []

        if self._peek().type != ExprTokenType.RBRACKET:
            elements.append(self._parse_expression(PREC_NONE))
            while self._match(ExprTokenType.COMMA):
                elements.append(self._parse_expression(PREC_NONE))

        self._expect(ExprTokenType.RBRACKET)
        return ArrayLiteralNode(elements=elements, line=tok.line, col=tok.col)

    def _parse_struct_literal(self) -> StructLiteralNode:
        """Parse a struct literal: '{' (key '=' value | key ':' value) (',' ...)* '}'."""
        tok: ExprToken = self._expect(ExprTokenType.LBRACE)
        pairs: list[tuple[ASTNode, ASTNode]] = []

        if self._peek().type != ExprTokenType.RBRACE:
            pairs.append(self._parse_struct_pair())
            while self._match(ExprTokenType.COMMA):
                pairs.append(self._parse_struct_pair())

        self._expect(ExprTokenType.RBRACE)
        return StructLiteralNode(pairs=pairs, line=tok.line, col=tok.col)

    def _parse_struct_pair(self) -> tuple[ASTNode, ASTNode]:
        """Parse a single key=value or key:value pair inside a struct literal."""
        # The key can be an identifier, string, or number
        key: ASTNode = self._parse_struct_key()
        # Accept both '=' and ':' as the separator
        if not self._match(ExprTokenType.EQUALS, ExprTokenType.COLON):
            tok: ExprToken = self._peek()
            raise SyntaxError(
                f"Expected '=' or ':' in struct literal but got {tok.type.name} "
                f"({tok.value!r}) at line {tok.line}, col {tok.col}"
            )
        value: ASTNode = self._parse_expression(PREC_NONE)
        return (key, value)

    def _parse_struct_key(self) -> ASTNode:
        """Parse a struct key -- identifier, string literal, or number."""
        tok: ExprToken = self._peek()
        if tok.type == ExprTokenType.STRING:
            return self._parse_string()
        if tok.type == ExprTokenType.NUMBER:
            return self._parse_number()
        if tok.type == ExprTokenType.IDENT:
            return self._parse_identifier()
        # Allow keyword tokens as struct keys (e.g., {not=1, and=2})
        if tok.type.name.startswith("KW_"):
            self._advance()
            return VariableNode(name=tok.value, line=tok.line, col=tok.col)
        raise SyntaxError(
            f"Expected struct key (identifier, string, or number) but got "
            f"{tok.type.name} ({tok.value!r}) at line {tok.line}, col {tok.col}"
        )

    def _parse_function_call(self, callee: ASTNode) -> FunctionCallNode:
        """Parse a function call: callee '(' args ')'."""
        tok: ExprToken = self._expect(ExprTokenType.LPAREN)

        # Resolve the function name from the callee node
        func_name: str = self._resolve_func_name(callee)

        args: list[ASTNode] = []
        if self._peek().type != ExprTokenType.RPAREN:
            args.append(self._parse_expression(PREC_NONE))
            while self._match(ExprTokenType.COMMA):
                args.append(self._parse_expression(PREC_NONE))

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
        # Fallback: represent as a generic "<expr>"
        return "<expr>"


# ---------------------------------------------------------------------------
# Convenience helper
# ---------------------------------------------------------------------------

def parse_expression(source: str) -> ASTNode:
    """Tokenize and parse a CF expression string, returning an AST node.

    This is a one-shot convenience function combining the tokenizer and parser.

    Example::

        node = parse_expression('x + 1')
    """
    tokens: list[ExprToken] = tokenize_expression(source)
    parser: ExpressionParser = ExpressionParser(tokens, source)
    return parser.parse()
