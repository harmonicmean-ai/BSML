"""Tests for the BSML CFML tokenizer."""

import pytest

from bsml.parser.tokenizer import Token, TokenType, TokenizerError, tokenize


class TestHTMLContent:
    """Test tokenization of plain HTML content."""

    def test_html_only(self) -> None:
        tokens: list[Token] = tokenize("<html><body>Hello</body></html>")
        assert tokens[0].type == TokenType.HTML_CONTENT
        assert tokens[0].value == "<html><body>Hello</body></html>"

    def test_html_preserves_whitespace(self) -> None:
        tokens: list[Token] = tokenize("  hello  world  ")
        assert tokens[0].type == TokenType.HTML_CONTENT
        assert tokens[0].value == "  hello  world  "


class TestCFTagTokenization:
    """Test tokenization of CF tags."""

    def test_cfset_produces_tag_start_and_expression(self) -> None:
        tokens: list[Token] = tokenize("<cfset x = 1>")
        assert tokens[0].type == TokenType.CF_TAG_START
        assert tokens[0].value == "cfset"
        assert tokens[1].type == TokenType.EXPRESSION
        assert tokens[1].value == "x = 1"

    def test_cfloop_produces_tag_start_and_attributes(self) -> None:
        tokens: list[Token] = tokenize('<cfloop from="1" to="10" index="i">')
        assert tokens[0].type == TokenType.CF_TAG_START
        assert tokens[0].value == "cfloop"
        # Should have attribute name/equals/value tokens
        attr_names: list[str] = [
            t.value for t in tokens if t.type == TokenType.ATTRIBUTE_NAME
        ]
        assert "from" in attr_names
        assert "to" in attr_names
        assert "index" in attr_names

    def test_cfoutput_tag_start(self) -> None:
        tokens: list[Token] = tokenize("<cfoutput>hello</cfoutput>")
        assert tokens[0].type == TokenType.CF_TAG_START
        assert tokens[0].value == "cfoutput"

    def test_cfif_produces_expression_token(self) -> None:
        tokens: list[Token] = tokenize("<cfif x GT 5>")
        assert tokens[0].type == TokenType.CF_TAG_START
        assert tokens[0].value == "cfif"
        assert tokens[1].type == TokenType.EXPRESSION
        assert tokens[1].value == "x GT 5"

    def test_cfelseif_produces_expression_token(self) -> None:
        tokens: list[Token] = tokenize("<cfelseif y EQ 0>")
        assert tokens[0].type == TokenType.CF_TAG_START
        assert tokens[0].value == "cfelseif"
        assert tokens[1].type == TokenType.EXPRESSION
        assert tokens[1].value == "y EQ 0"

    def test_tag_name_case_insensitive(self) -> None:
        tokens: list[Token] = tokenize("<CFSET x = 1>")
        assert tokens[0].type == TokenType.CF_TAG_START
        assert tokens[0].value == "cfset"

    def test_closing_tag(self) -> None:
        tokens: list[Token] = tokenize("</cfloop>")
        assert tokens[0].type == TokenType.CF_TAG_END
        assert tokens[0].value == "cfloop"


class TestCFComment:
    """Test tokenization of CF comments."""

    def test_simple_comment(self) -> None:
        tokens: list[Token] = tokenize("<!--- This is a comment --->")
        assert tokens[0].type == TokenType.CF_COMMENT
        assert tokens[0].value == " This is a comment "

    def test_nested_comment(self) -> None:
        tokens: list[Token] = tokenize("<!--- outer <!--- inner ---> outer --->")
        assert tokens[0].type == TokenType.CF_COMMENT
        # The body should include the nested comment markers and content
        assert "inner" in tokens[0].value
        assert "outer" in tokens[0].value

    def test_unterminated_comment_raises(self) -> None:
        with pytest.raises(TokenizerError):
            tokenize("<!--- unclosed comment")


class TestExpressionTags:
    """Test that expression-based tags produce EXPRESSION tokens."""

    def test_cfset_expression(self) -> None:
        tokens: list[Token] = tokenize('<cfset myVar = "hello">')
        expr_tokens: list[Token] = [t for t in tokens if t.type == TokenType.EXPRESSION]
        assert len(expr_tokens) == 1
        assert "myVar" in expr_tokens[0].value

    def test_cfif_expression(self) -> None:
        tokens: list[Token] = tokenize("<cfif a AND b>")
        expr_tokens: list[Token] = [t for t in tokens if t.type == TokenType.EXPRESSION]
        assert len(expr_tokens) == 1
        assert "a AND b" == expr_tokens[0].value

    def test_cfreturn_expression(self) -> None:
        tokens: list[Token] = tokenize("<cfreturn result>")
        assert tokens[0].type == TokenType.CF_TAG_START
        assert tokens[0].value == "cfreturn"
        expr_tokens: list[Token] = [t for t in tokens if t.type == TokenType.EXPRESSION]
        assert len(expr_tokens) == 1
        assert expr_tokens[0].value == "result"


class TestAttributes:
    """Test attribute tokenization."""

    def test_name_equals_quoted_value(self) -> None:
        tokens: list[Token] = tokenize('<cfparam name="foo">')
        attr_name_tok: Token | None = None
        equals_tok: Token | None = None
        attr_val_tok: Token | None = None
        for t in tokens:
            if t.type == TokenType.ATTRIBUTE_NAME and t.value == "name":
                attr_name_tok = t
            elif t.type == TokenType.EQUALS:
                equals_tok = t
            elif t.type == TokenType.ATTRIBUTE_VALUE:
                attr_val_tok = t
        assert attr_name_tok is not None
        assert equals_tok is not None
        assert attr_val_tok is not None
        assert attr_val_tok.value == '"foo"'

    def test_multiple_attributes(self) -> None:
        tokens: list[Token] = tokenize('<cfloop from="1" to="10" index="i">')
        attr_values: list[str] = [t.value for t in tokens if t.type == TokenType.ATTRIBUTE_VALUE]
        assert '"1"' in attr_values
        assert '"10"' in attr_values
        assert '"i"' in attr_values

    def test_single_quoted_attribute_value(self) -> None:
        tokens: list[Token] = tokenize("<cfparam name='bar'>")
        attr_val_tok: Token | None = None
        for t in tokens:
            if t.type == TokenType.ATTRIBUTE_VALUE:
                attr_val_tok = t
                break
        assert attr_val_tok is not None
        assert attr_val_tok.value == "'bar'"


class TestCFScriptRawBody:
    """Test cfscript raw body capture."""

    def test_cfscript_content_token(self) -> None:
        tokens: list[Token] = tokenize("<cfscript>x = 1;</cfscript>")
        script_tokens: list[Token] = [t for t in tokens if t.type == TokenType.CFSCRIPT_CONTENT]
        assert len(script_tokens) == 1
        assert script_tokens[0].value == "x = 1;"

    def test_cfscript_empty_body(self) -> None:
        tokens: list[Token] = tokenize("<cfscript></cfscript>")
        # No CFSCRIPT_CONTENT token for empty body
        script_tokens: list[Token] = [t for t in tokens if t.type == TokenType.CFSCRIPT_CONTENT]
        assert len(script_tokens) == 0
        # But should have CF_TAG_START and CF_TAG_END
        assert tokens[0].type == TokenType.CF_TAG_START
        assert tokens[0].value == "cfscript"

    def test_cfscript_multiline_body(self) -> None:
        source: str = "<cfscript>\nx = 1;\ny = 2;\n</cfscript>"
        tokens: list[Token] = tokenize(source)
        script_tokens: list[Token] = [t for t in tokens if t.type == TokenType.CFSCRIPT_CONTENT]
        assert len(script_tokens) == 1
        assert "x = 1;" in script_tokens[0].value
        assert "y = 2;" in script_tokens[0].value


class TestCFOutputPoundExpressions:
    """Test #...# expression detection inside cfoutput."""

    def test_pound_expression_in_cfoutput(self) -> None:
        tokens: list[Token] = tokenize("<cfoutput>#myVar#</cfoutput>")
        pound_tokens: list[Token] = [t for t in tokens if t.type == TokenType.POUND_SIGN]
        expr_tokens: list[Token] = [t for t in tokens if t.type == TokenType.EXPRESSION]
        # Should have opening and closing pound signs
        assert len(pound_tokens) == 2
        # Should have one expression
        assert len(expr_tokens) == 1
        assert expr_tokens[0].value == "myVar"

    def test_double_hash_escape_in_cfoutput(self) -> None:
        tokens: list[Token] = tokenize("<cfoutput>Price: ##5.00</cfoutput>")
        # ## is escaped to a single # in HTML content
        html_tokens: list[Token] = [t for t in tokens if t.type == TokenType.HTML_CONTENT]
        # One of the HTML content tokens should contain the escaped #
        all_html: str = "".join(t.value for t in html_tokens)
        assert "#" in all_html
        # No POUND_SIGN tokens for escaped ##
        pound_tokens: list[Token] = [t for t in tokens if t.type == TokenType.POUND_SIGN]
        assert len(pound_tokens) == 0

    def test_hash_outside_cfoutput_is_literal(self) -> None:
        tokens: list[Token] = tokenize("#notAnExpression#")
        # Outside cfoutput, # is just literal content
        html_tokens: list[Token] = [t for t in tokens if t.type == TokenType.HTML_CONTENT]
        assert len(html_tokens) > 0
        all_html: str = "".join(t.value for t in html_tokens)
        assert "#notAnExpression#" == all_html

    def test_expression_with_function_call(self) -> None:
        tokens: list[Token] = tokenize("<cfoutput>#uCase(name)#</cfoutput>")
        expr_tokens: list[Token] = [t for t in tokens if t.type == TokenType.EXPRESSION]
        assert len(expr_tokens) == 1
        assert expr_tokens[0].value == "uCase(name)"


class TestSelfClosingTags:
    """Test self-closing tag tokenization."""

    def test_self_closing_with_slash(self) -> None:
        tokens: list[Token] = tokenize("<cfparam name=\"x\" />")
        self_close_tokens: list[Token] = [t for t in tokens if t.type == TokenType.CF_SELF_CLOSE]
        assert len(self_close_tokens) == 1
        assert self_close_tokens[0].value == "/>"

    def test_cfset_tag_close(self) -> None:
        # cfset is an expression tag, so it produces TAG_CLOSE or CF_SELF_CLOSE
        tokens: list[Token] = tokenize("<cfset x = 5>")
        close_tokens: list[Token] = [t for t in tokens if t.type == TokenType.TAG_CLOSE]
        assert len(close_tokens) == 1


class TestEOFToken:
    """Test that EOF token is always produced."""

    def test_empty_input(self) -> None:
        tokens: list[Token] = tokenize("")
        assert len(tokens) == 1
        assert tokens[0].type == TokenType.EOF

    def test_eof_at_end(self) -> None:
        tokens: list[Token] = tokenize("<cfset x = 1>")
        assert tokens[-1].type == TokenType.EOF

    def test_html_then_eof(self) -> None:
        tokens: list[Token] = tokenize("Hello World")
        assert tokens[-1].type == TokenType.EOF
        assert tokens[0].type == TokenType.HTML_CONTENT


class TestLineColTracking:
    """Test that tokens have correct line/col information."""

    def test_first_token_starts_at_line_1(self) -> None:
        tokens: list[Token] = tokenize("<cfset x = 1>")
        assert tokens[0].line == 1
        assert tokens[0].col == 1

    def test_multiline_tracking(self) -> None:
        source: str = "line1\n<cfset x = 1>"
        tokens: list[Token] = tokenize(source)
        cfset_tok: Token | None = None
        for t in tokens:
            if t.type == TokenType.CF_TAG_START:
                cfset_tok = t
                break
        assert cfset_tok is not None
        assert cfset_tok.line == 2
