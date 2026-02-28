"""CFML tokenizer/lexer for the BSML transpiler.

Produces a stream of Token objects from raw CFML source code. The tokenizer
is a character-by-character scanner that handles CF tags, CF comments (with
nesting), HTML content, #...# expressions, attributes, and cfscript blocks.
"""

from dataclasses import dataclass
from enum import Enum, auto


class TokenType(Enum):
    """All token types produced by the CFML tokenizer."""

    HTML_CONTENT = auto()
    CF_TAG_START = auto()       # e.g. <cfset, <cfif, <cfloop
    CF_TAG_END = auto()         # e.g. </cfif>, </cfloop>
    CF_SELF_CLOSE = auto()      # the /> that self-closes a tag
    CF_COMMENT = auto()         # <!--- ... --->
    ATTRIBUTE_NAME = auto()     # e.g. name, value, condition
    EQUALS = auto()             # =
    ATTRIBUTE_VALUE = auto()    # quoted string value (includes quotes)
    TAG_CLOSE = auto()          # the > that closes a tag opening
    POUND_SIGN = auto()         # a literal # delimiter for expressions
    EXPRESSION = auto()         # the content between #...# delimiters
    CFSCRIPT_CONTENT = auto()   # raw body of <cfscript>...</cfscript>
    EOF = auto()


@dataclass
class Token:
    """A single token produced by the CFML tokenizer."""

    type: TokenType
    value: str
    line: int
    col: int

    def __repr__(self) -> str:
        return f"Token({self.type.name}, {self.value!r}, {self.line}:{self.col})"


class TokenizerError(Exception):
    """Raised when the tokenizer encounters invalid input."""

    def __init__(self, message: str, line: int, col: int) -> None:
        self.line: int = line
        self.col: int = col
        super().__init__(f"Line {line}, Col {col}: {message}")


# ---------------------------------------------------------------------------
# Tag names that have body content closed by a matching end tag, where
# the body should be treated as raw content (not further tokenized as CFML).
# ---------------------------------------------------------------------------

_RAW_BODY_TAGS: set[str] = {"cfscript"}

# Tags whose content between the tag name and > is a single expression,
# not named attributes. E.g. <cfset x = 1>, <cfif x GT 5>.
_EXPRESSION_TAGS: set[str] = {"cfset", "cfif", "cfelseif", "cfreturn"}

# Tags that are always self-closing (no closing tag and no body).
_VOID_CF_TAGS: set[str] = {
    "cfset", "cfparam", "cfinclude", "cfbreak", "cfabort",
    "cflocation", "cfcontent", "cfheader", "cfcookie",
    "cfdump", "cfargument", "cfreturn", "cfqueryparam",
    "cfrethrow", "cfthrow", "cfsetting", "cfexit",
    "cfloginuser", "cflogout", "cflog", "cfinsert", "cfupdate",
    "cfhttpparam", "cfinput",
}


class _Scanner:
    """Low-level character scanner with line/col tracking."""

    def __init__(self, source: str) -> None:
        self.source: str = source
        self.pos: int = 0
        self.line: int = 1
        self.col: int = 1

    # -- Predicates ----------------------------------------------------------

    @property
    def eof(self) -> bool:
        return self.pos >= len(self.source)

    def peek(self, offset: int = 0) -> str:
        """Return the character at current position + offset, or '' if past end."""
        idx: int = self.pos + offset
        if idx < len(self.source):
            return self.source[idx]
        return ""

    def peek_ahead(self, length: int) -> str:
        """Return the next *length* characters from current position."""
        return self.source[self.pos:self.pos + length]

    def matches(self, text: str) -> bool:
        """Return True if the source starting at pos matches *text* exactly."""
        return self.source[self.pos:self.pos + len(text)] == text

    def matches_ci(self, text: str) -> bool:
        """Case-insensitive version of matches()."""
        return self.source[self.pos:self.pos + len(text)].lower() == text.lower()

    # -- Movement ------------------------------------------------------------

    def advance(self, count: int = 1) -> str:
        """Advance *count* characters, tracking line/col. Returns consumed text."""
        consumed: str = ""
        for _ in range(count):
            if self.pos >= len(self.source):
                break
            ch: str = self.source[self.pos]
            consumed += ch
            self.pos += 1
            if ch == "\n":
                self.line += 1
                self.col = 1
            else:
                self.col += 1
        return consumed

    def skip_whitespace(self) -> None:
        """Skip over spaces, tabs, newlines, carriage returns."""
        while not self.eof and self.peek() in " \t\r\n":
            self.advance()


class _Tokenizer:
    """Stateful CFML tokenizer that drives a _Scanner."""

    def __init__(self, source: str) -> None:
        self._scanner: _Scanner = _Scanner(source)
        self._tokens: list[Token] = []
        # Track whether we are inside a CF tag declaration (between
        # <cfXXX and the closing > or />) so we know to scan attributes.
        self._in_tag: bool = False
        # Track whether we are inside a <cfoutput> context so we know
        # to interpret #...# expressions in HTML content.
        self._cfoutput_depth: int = 0

    # -- Public interface ----------------------------------------------------

    def tokenize(self) -> list[Token]:
        """Run the tokenizer to completion and return the token list."""
        while not self._scanner.eof:
            self._scan_next()
        self._emit(TokenType.EOF, "", self._scanner.line, self._scanner.col)
        return self._tokens

    # -- Token emission ------------------------------------------------------

    def _emit(self, token_type: TokenType, value: str, line: int, col: int) -> None:
        self._tokens.append(Token(type=token_type, value=value, line=line, col=col))

    # -- Top-level dispatch --------------------------------------------------

    def _scan_next(self) -> None:
        """Dispatch to the appropriate sub-scanner based on current state."""
        if self._in_tag:
            self._scan_tag_interior()
        elif self._scanner.matches("<!---"):
            self._scan_cf_comment()
        elif self._is_cf_tag_start():
            self._scan_cf_tag_open()
        elif self._is_cf_end_tag():
            self._scan_cf_tag_close()
        else:
            self._scan_html_content()

    # -- CF comment scanning (nested) ----------------------------------------

    def _scan_cf_comment(self) -> None:
        """Scan a CFML comment: <!--- ... --->. Supports nesting."""
        start_line: int = self._scanner.line
        start_col: int = self._scanner.col

        # Consume the opening <!---
        self._scanner.advance(5)
        depth: int = 1
        body: str = ""

        while not self._scanner.eof and depth > 0:
            if self._scanner.matches("<!---"):
                body += self._scanner.advance(5)
                depth += 1
            elif self._scanner.matches("--->"):
                depth -= 1
                if depth > 0:
                    body += self._scanner.advance(4)
                else:
                    self._scanner.advance(4)
            else:
                body += self._scanner.advance()

        if depth > 0:
            raise TokenizerError(
                "Unterminated CF comment", start_line, start_col
            )

        self._emit(TokenType.CF_COMMENT, body, start_line, start_col)

    # -- CF tag open scanning ------------------------------------------------

    def _is_cf_tag_start(self) -> bool:
        """Check if current position is the start of a CF opening tag."""
        if not self._scanner.matches("<"):
            return False
        # Must be <cf (case-insensitive) but NOT </cf
        if self._scanner.peek(1) == "/":
            return False
        rest: str = self._scanner.source[self._scanner.pos + 1:self._scanner.pos + 3]
        return rest.lower() == "cf"

    def _scan_cf_tag_open(self) -> None:
        """Scan an opening CF tag like <cfset, <cfif, etc."""
        start_line: int = self._scanner.line
        start_col: int = self._scanner.col

        # Consume the < character
        self._scanner.advance(1)

        # Read the tag name (e.g. cfset, cfloop)
        tag_name: str = ""
        while not self._scanner.eof and self._scanner.peek() not in " \t\r\n>/":
            tag_name += self._scanner.advance()

        tag_name_lower: str = tag_name.lower()
        self._emit(TokenType.CF_TAG_START, tag_name_lower, start_line, start_col)

        # Expression-based tags: capture everything until > as a single EXPRESSION
        if tag_name_lower in _EXPRESSION_TAGS:
            self._scan_expression_tag_content()
        else:
            self._in_tag = True

            # Now scan the tag interior (attributes, closing >, />, etc.)
            self._scan_tag_interior()

            # If this is a raw-body tag (like cfscript), capture its content.
            if tag_name_lower in _RAW_BODY_TAGS:
                self._scan_raw_body(tag_name_lower)

            # Track cfoutput depth for #...# expression handling.
            if tag_name_lower == "cfoutput":
                self._cfoutput_depth += 1

    # -- CF tag close scanning -----------------------------------------------

    def _is_cf_end_tag(self) -> bool:
        """Check if current position is the start of a CF closing tag (</cf...)."""
        if not self._scanner.matches("</"):
            return False
        rest: str = self._scanner.source[self._scanner.pos + 2:self._scanner.pos + 4]
        return rest.lower() == "cf"

    def _scan_cf_tag_close(self) -> None:
        """Scan a closing CF tag like </cfif>, </cfloop>."""
        start_line: int = self._scanner.line
        start_col: int = self._scanner.col

        # Consume </
        self._scanner.advance(2)

        # Read the tag name
        tag_name: str = ""
        while not self._scanner.eof and self._scanner.peek() not in " \t\r\n>":
            tag_name += self._scanner.advance()

        tag_name_lower: str = tag_name.lower()

        # Track cfoutput depth.
        if tag_name_lower == "cfoutput":
            self._cfoutput_depth = max(0, self._cfoutput_depth - 1)

        # Skip optional whitespace before >
        self._scanner.skip_whitespace()

        # Consume the closing >
        if not self._scanner.eof and self._scanner.peek() == ">":
            self._scanner.advance()

        self._emit(TokenType.CF_TAG_END, tag_name_lower, start_line, start_col)

    # -- Expression tag content scanning ------------------------------------

    def _scan_expression_tag_content(self) -> None:
        """Capture the content of an expression-based tag (cfset, cfif, etc.)
        as a single EXPRESSION token. Handles quoted strings so that > inside
        quotes is not mistaken for the tag close."""
        self._scanner.skip_whitespace()
        start_line: int = self._scanner.line
        start_col: int = self._scanner.col
        expr: str = ""

        while not self._scanner.eof:
            ch: str = self._scanner.peek()

            if ch == ">":
                # End of tag
                break

            if self._scanner.matches("/>"):
                break

            if ch in "\"'":
                # Consume quoted string (keeps quotes for the expression parser)
                expr += self._scan_quoted_string()
                continue

            expr += self._scanner.advance()

        expr = expr.strip()
        if expr:
            self._emit(TokenType.EXPRESSION, expr, start_line, start_col)

        # Consume the closing > or />
        if not self._scanner.eof:
            close_line: int = self._scanner.line
            close_col: int = self._scanner.col
            if self._scanner.matches("/>"):
                self._scanner.advance(2)
                self._emit(TokenType.CF_SELF_CLOSE, "/>", close_line, close_col)
            elif self._scanner.peek() == ">":
                self._scanner.advance()
                self._emit(TokenType.TAG_CLOSE, ">", close_line, close_col)

    # -- Tag interior scanning (attributes) ----------------------------------

    def _scan_tag_interior(self) -> None:
        """Scan the inside of a CF tag: attributes, then > or />."""
        while not self._scanner.eof:
            self._scanner.skip_whitespace()

            if self._scanner.eof:
                break

            ch: str = self._scanner.peek()

            # Self-closing />
            if self._scanner.matches("/>"):
                line: int = self._scanner.line
                col: int = self._scanner.col
                self._scanner.advance(2)
                self._emit(TokenType.CF_SELF_CLOSE, "/>", line, col)
                self._in_tag = False
                return

            # Normal tag close >
            if ch == ">":
                line = self._scanner.line
                col = self._scanner.col
                self._scanner.advance()
                self._emit(TokenType.TAG_CLOSE, ">", line, col)
                self._in_tag = False
                return

            # Attribute name
            self._scan_attribute()

    def _scan_attribute(self) -> None:
        """Scan a single attribute: NAME (=VALUE)?"""
        start_line: int = self._scanner.line
        start_col: int = self._scanner.col

        # Read the attribute name.  Attribute names may contain letters,
        # digits, hyphens, underscores, colons, and dots.
        attr_name: str = ""
        while not self._scanner.eof and self._scanner.peek() not in " \t\r\n=>/\"'":
            attr_name += self._scanner.advance()

        if not attr_name:
            # Safety valve: consume one character to avoid infinite loops.
            self._scanner.advance()
            return

        self._emit(TokenType.ATTRIBUTE_NAME, attr_name, start_line, start_col)

        # Check for =
        self._scanner.skip_whitespace()
        if not self._scanner.eof and self._scanner.peek() == "=":
            eq_line: int = self._scanner.line
            eq_col: int = self._scanner.col
            self._scanner.advance()
            self._emit(TokenType.EQUALS, "=", eq_line, eq_col)

            self._scanner.skip_whitespace()
            self._scan_attribute_value()

    def _scan_attribute_value(self) -> None:
        """Scan an attribute value (quoted string or bare word)."""
        if self._scanner.eof:
            return

        start_line: int = self._scanner.line
        start_col: int = self._scanner.col
        ch: str = self._scanner.peek()

        if ch in "\"'":
            value: str = self._scan_quoted_string()
            self._emit(TokenType.ATTRIBUTE_VALUE, value, start_line, start_col)
        else:
            # Bare (unquoted) attribute value -- read until whitespace or > or />.
            value = ""
            while not self._scanner.eof and self._scanner.peek() not in " \t\r\n>/":
                value += self._scanner.advance()
            if value:
                self._emit(TokenType.ATTRIBUTE_VALUE, value, start_line, start_col)

    def _scan_quoted_string(self) -> str:
        """Scan a quoted string (single or double), returning the full text
        including surrounding quotes. Handles ## as escaped pound sign."""
        quote_char: str = self._scanner.peek()
        result: str = self._scanner.advance()  # opening quote

        while not self._scanner.eof:
            ch: str = self._scanner.peek()

            if ch == quote_char:
                result += self._scanner.advance()
                # In CFML, doubled quote chars inside the same quote type
                # are an escape (e.g. "" inside "...").
                if not self._scanner.eof and self._scanner.peek() == quote_char:
                    result += self._scanner.advance()
                    continue
                # End of string
                return result

            result += self._scanner.advance()

        # If we reach EOF without closing the string, return what we have.
        return result

    # -- Raw body scanning (cfscript, etc.) ----------------------------------

    def _scan_raw_body(self, tag_name: str) -> None:
        """Capture everything between an opening raw-body tag and its
        corresponding closing tag as a single token.

        For example, between <cfscript> and </cfscript>, all content
        becomes a CFSCRIPT_CONTENT token.
        """
        close_tag: str = "</" + tag_name + ">"
        token_type_map: dict[str, TokenType] = {
            "cfscript": TokenType.CFSCRIPT_CONTENT,
        }
        token_type: TokenType = token_type_map.get(tag_name, TokenType.HTML_CONTENT)

        start_line: int = self._scanner.line
        start_col: int = self._scanner.col
        body: str = ""

        while not self._scanner.eof:
            # Check for the closing tag (case-insensitive).
            if self._scanner.matches_ci(close_tag):
                break
            body += self._scanner.advance()

        # Emit the body content (may be empty for <cfscript></cfscript>).
        if body:
            self._emit(token_type, body, start_line, start_col)

        # Now scan the closing tag normally (it will emit CF_TAG_END).
        if self._scanner.matches_ci(close_tag):
            self._scan_cf_tag_close()

    # -- HTML content scanning -----------------------------------------------

    def _scan_html_content(self) -> None:
        """Scan HTML/text content between CF tags. When inside a <cfoutput>
        context, #...# expressions are recognized and tokenized."""
        start_line: int = self._scanner.line
        start_col: int = self._scanner.col
        html: str = ""

        while not self._scanner.eof:
            # Stop if we see any CF tag or comment starting.
            if self._scanner.matches("<!---"):
                break
            if self._is_cf_tag_start():
                break
            if self._is_cf_end_tag():
                break

            # Handle # characters.
            if self._scanner.peek() == "#":
                if self._scanner.peek(1) == "#":
                    # ## is a literal pound sign escape -- include one # in content.
                    html += "#"
                    self._scanner.advance(2)
                    continue

                if self._cfoutput_depth > 0:
                    # We are in a cfoutput context: emit any accumulated HTML,
                    # then tokenize the #...# expression.
                    if html:
                        self._emit(TokenType.HTML_CONTENT, html, start_line, start_col)
                        html = ""
                    self._scan_pound_expression()
                    start_line = self._scanner.line
                    start_col = self._scanner.col
                    continue
                else:
                    # Not in cfoutput context -- treat # as literal content.
                    html += self._scanner.advance()
                    continue

            html += self._scanner.advance()

        if html:
            self._emit(TokenType.HTML_CONTENT, html, start_line, start_col)

    def _scan_pound_expression(self) -> None:
        """Scan a #...# expression inside cfoutput content. Emits
        POUND_SIGN, EXPRESSION, POUND_SIGN tokens."""
        # Opening #
        open_line: int = self._scanner.line
        open_col: int = self._scanner.col
        self._scanner.advance()
        self._emit(TokenType.POUND_SIGN, "#", open_line, open_col)

        # Expression body -- read until the closing #, respecting quoted
        # strings so that # characters inside strings are not confused
        # with the closing delimiter.
        expr_line: int = self._scanner.line
        expr_col: int = self._scanner.col
        expr: str = ""
        paren_depth: int = 0

        while not self._scanner.eof:
            ch: str = self._scanner.peek()

            if ch == "#" and paren_depth == 0:
                # Closing #
                break

            if ch in "\"'":
                expr += self._scan_quoted_string()
                continue

            if ch == "(":
                paren_depth += 1
            elif ch == ")":
                paren_depth = max(0, paren_depth - 1)

            expr += self._scanner.advance()

        if expr:
            self._emit(TokenType.EXPRESSION, expr, expr_line, expr_col)

        # Closing #
        if not self._scanner.eof and self._scanner.peek() == "#":
            close_line: int = self._scanner.line
            close_col: int = self._scanner.col
            self._scanner.advance()
            self._emit(TokenType.POUND_SIGN, "#", close_line, close_col)


# ---------------------------------------------------------------------------
# Public interface
# ---------------------------------------------------------------------------


def tokenize(source: str) -> list[Token]:
    """Tokenize CFML source code into a list of Token objects.

    Args:
        source: The raw CFML source text.

    Returns:
        A list of Token objects ending with an EOF token.

    Raises:
        TokenizerError: If the source contains unterminated constructs.
    """
    tokenizer: _Tokenizer = _Tokenizer(source)
    return tokenizer.tokenize()
