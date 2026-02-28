"""Tests for the BSML transpiler and code generator."""

import pytest

from bsml.transpiler.core import TranspilerPipeline
from bsml.runtime.scope_manager import ScopeManager
from bsml.runtime.output_buffer import OutputBuffer


def _render(cfml: str) -> str:
    """Transpile CFML and execute the generated code, returning the output."""
    pipeline: TranspilerPipeline = TranspilerPipeline()
    code: str = pipeline.transpile_source(cfml, "test")
    exec_globals: dict = {}
    exec(code, exec_globals)
    sm: ScopeManager = ScopeManager()
    ob: OutputBuffer = OutputBuffer()
    exec_globals["render"](sm, ob)
    return ob.get_output()


class TestTranspilerBasic:
    """Basic transpiler tests."""

    def test_plain_html(self) -> None:
        result: str = _render("<html><body>Hello</body></html>")
        assert "Hello" in result

    def test_cfset_and_cfoutput(self) -> None:
        cfml: str = '<cfset x = "world"><cfoutput>hello #x#</cfoutput>'
        result: str = _render(cfml)
        assert "hello" in result
        assert "world" in result

    def test_cfset_numeric(self) -> None:
        cfml: str = "<cfset num = 42><cfoutput>#num#</cfoutput>"
        result: str = _render(cfml)
        assert "42" in result

    def test_cfset_expression(self) -> None:
        cfml: str = "<cfset a = 10><cfset b = 20><cfset c = a + b><cfoutput>#c#</cfoutput>"
        result: str = _render(cfml)
        assert "30" in result

    def test_string_concatenation(self) -> None:
        cfml: str = '<cfset a = "hello"><cfset b = " world"><cfset c = a & b><cfoutput>#c#</cfoutput>'
        result: str = _render(cfml)
        assert "hello world" in result


class TestTranspilerControlFlow:
    """Control flow transpiler tests."""

    def test_cfif_true(self) -> None:
        cfml: str = '<cfset x = 1><cfif x EQ 1>yes</cfif>'
        result: str = _render(cfml)
        assert "yes" in result

    def test_cfif_false(self) -> None:
        cfml: str = '<cfset x = 2><cfif x EQ 1>yes</cfif>'
        result: str = _render(cfml)
        assert "yes" not in result

    def test_cfif_else(self) -> None:
        cfml: str = '<cfset x = 2><cfif x EQ 1>yes<cfelse>no</cfif>'
        result: str = _render(cfml)
        assert "no" in result
        assert "yes" not in result

    def test_cfif_elseif(self) -> None:
        cfml: str = '<cfset x = 2><cfif x EQ 1>a<cfelseif x EQ 2>b<cfelse>c</cfif>'
        result: str = _render(cfml)
        assert "b" in result

    def test_cfloop_index(self) -> None:
        cfml: str = '<cfloop index="i" from="1" to="3"><cfoutput>#i#</cfoutput></cfloop>'
        result: str = _render(cfml)
        assert "1" in result
        assert "2" in result
        assert "3" in result

    def test_cfloop_list(self) -> None:
        cfml: str = '<cfset items = "a,b,c"><cfloop index="item" list="#items#"><cfoutput>#item#</cfoutput></cfloop>'
        result: str = _render(cfml)
        assert "a" in result
        assert "b" in result
        assert "c" in result

    def test_cfloop_condition(self) -> None:
        cfml: str = '''<cfset x = 0>
<cfloop condition="x LT 3">
<cfset x = x + 1>
</cfloop>
<cfoutput>#x#</cfoutput>'''
        result: str = _render(cfml)
        assert "3" in result

    def test_cfbreak(self) -> None:
        cfml: str = '''<cfset last = 0>
<cfloop index="i" from="1" to="10">
<cfset last = i>
<cfif i EQ 3><cfbreak></cfif>
</cfloop>
<cfoutput>#last#</cfoutput>'''
        result: str = _render(cfml)
        assert "3" in result


class TestTranspilerScript:
    """cfscript transpiler tests."""

    def test_script_assignment(self) -> None:
        cfml: str = '<cfscript>x = 42;</cfscript><cfoutput>#x#</cfoutput>'
        result: str = _render(cfml)
        assert "42" in result

    def test_script_arithmetic(self) -> None:
        cfml: str = '<cfscript>a = 10; b = 20; c = a + b;</cfscript><cfoutput>#c#</cfoutput>'
        result: str = _render(cfml)
        assert "30" in result

    def test_script_if_else(self) -> None:
        cfml: str = '''<cfscript>
x = 5;
if (x GT 3) {
    result = "big";
} else {
    result = "small";
}
</cfscript><cfoutput>#result#</cfoutput>'''
        result: str = _render(cfml)
        assert "big" in result

    def test_script_while(self) -> None:
        cfml: str = '''<cfscript>
counter = 0;
while (counter LT 5) {
    counter = counter + 1;
}
</cfscript><cfoutput>#counter#</cfoutput>'''
        result: str = _render(cfml)
        assert "5" in result

    def test_script_for(self) -> None:
        cfml: str = '''<cfscript>
total = 0;
for (i = 1; i LTE 5; i = i + 1) {
    total = total + i;
}
</cfscript><cfoutput>#total#</cfoutput>'''
        result: str = _render(cfml)
        assert "15" in result

    def test_script_do_while(self) -> None:
        cfml: str = '''<cfscript>
x = 0;
do {
    x = x + 1;
} while (x LT 3);
</cfscript><cfoutput>#x#</cfoutput>'''
        result: str = _render(cfml)
        assert "3" in result


class TestTranspilerAdvanced:
    """Advanced transpiler tests."""

    def test_cfparam_default(self) -> None:
        cfml: str = '<cfparam name="myvar" default="hello"><cfoutput>#myvar#</cfoutput>'
        result: str = _render(cfml)
        assert "hello" in result

    def test_nested_cfif(self) -> None:
        cfml: str = '''<cfset a = 1><cfset b = 2>
<cfif a EQ 1>
<cfif b EQ 2>both</cfif>
</cfif>'''
        result: str = _render(cfml)
        assert "both" in result

    def test_cfsilent(self) -> None:
        cfml: str = '<cfsilent><cfset x = 1>This should not appear</cfsilent><cfoutput>#x#</cfoutput>'
        result: str = _render(cfml)
        assert "should not appear" not in result
        assert "1" in result

    def test_cfabort(self) -> None:
        from bsml.runtime.exceptions import CFAbort
        cfml: str = '<cfoutput>before</cfoutput><cfabort><cfoutput>after</cfoutput>'
        pipeline: TranspilerPipeline = TranspilerPipeline()
        code: str = pipeline.transpile_source(cfml, "test")
        exec_globals: dict = {}
        exec(code, exec_globals)
        sm: ScopeManager = ScopeManager()
        ob: OutputBuffer = OutputBuffer()
        with pytest.raises(CFAbort):
            exec_globals["render"](sm, ob)
        assert "before" in ob.get_output()

    def test_cfsavecontent(self) -> None:
        cfml: str = '<cfsavecontent variable="captured">Hello Captured</cfsavecontent><cfoutput>#captured#</cfoutput>'
        result: str = _render(cfml)
        assert "Hello Captured" in result

    def test_no_auto_escaping(self) -> None:
        """ColdFusion does NOT auto-escape #...# expressions."""
        cfml: str = '<cfset danger = "<script>alert(1)</script>"><cfoutput>#danger#</cfoutput>'
        result: str = _render(cfml)
        assert "<script>alert(1)</script>" in result

    def test_comparison_operators(self) -> None:
        cfml: str = '<cfif 10 GT 5>gt<cfelse>not_gt</cfif>'
        assert "gt" in _render(cfml)

        cfml = '<cfif 5 LT 10>lt<cfelse>not_lt</cfif>'
        assert "lt" in _render(cfml)

        cfml = '<cfif 5 GTE 5>gte<cfelse>not_gte</cfif>'
        assert "gte" in _render(cfml)

        cfml = '<cfif 5 LTE 5>lte<cfelse>not_lte</cfif>'
        assert "lte" in _render(cfml)

        cfml = '<cfif 5 NEQ 3>neq<cfelse>not_neq</cfif>'
        assert "neq" in _render(cfml)
