"""Integration tests: transpile fixture .cfm files and execute them."""

from pathlib import Path

import pytest

from bsml.transpiler.core import TranspilerPipeline
from bsml.runtime.scope_manager import ScopeManager
from bsml.runtime.output_buffer import OutputBuffer

FIXTURES_DIR: Path = Path(__file__).parent.parent / "fixtures"


def _transpile_and_render(fixture_name: str) -> str:
    """Transpile a fixture .cfm file and execute the generated code."""
    fixture_path: Path = FIXTURES_DIR / fixture_name
    source: str = fixture_path.read_text(encoding="utf-8")
    pipeline: TranspilerPipeline = TranspilerPipeline()
    code: str = pipeline.transpile_source(source, fixture_path.stem)

    exec_globals: dict = {}
    exec(code, exec_globals)
    sm: ScopeManager = ScopeManager()
    ob: OutputBuffer = OutputBuffer()
    exec_globals["render"](sm, ob)
    return ob.get_output()


class TestFixtures:
    """Test each fixture file transpiles and renders correctly."""

    def test_hello(self) -> None:
        result: str = _transpile_and_render("hello.cfm")
        assert "Hello World" in result
        assert "<h1>" in result

    def test_variables(self) -> None:
        result: str = _transpile_and_render("variables.cfm")
        assert "Hello from BSML" in result
        assert "v1" in result

    def test_conditional(self) -> None:
        result: str = _transpile_and_render("conditional.cfm")
        assert "Grade: B" in result
        assert "Grade: A" not in result
        assert "Grade: C" not in result

    def test_loop_index(self) -> None:
        result: str = _transpile_and_render("loop_index.cfm")
        for i in range(1, 6):
            assert str(i) in result

    def test_loop_list(self) -> None:
        result: str = _transpile_and_render("loop_list.cfm")
        assert "apple" in result
        assert "banana" in result
        assert "cherry" in result

    def test_loop_condition(self) -> None:
        result: str = _transpile_and_render("loop_condition.cfm")
        assert "1" in result
        assert "2" in result
        assert "3" in result

    def test_script_block(self) -> None:
        result: str = _transpile_and_render("script_block.cfm")
        assert "Total: 30" in result
        assert "Status: high" in result
