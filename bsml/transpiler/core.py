"""Transpiler pipeline orchestrator.

Tokenize -> Parse -> Generate -> Write
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from bsml.parser.ast_nodes import DocumentNode
from bsml.parser.tokenizer import tokenize
from bsml.parser.tag_parser import TagParser
from bsml.transpiler.code_gen import CodeGenerator


class TranspilerPipeline:
    """Orchestrates the CFML-to-Python transpilation pipeline."""

    def __init__(self, config: dict[str, Any] | None = None):
        self.config: dict[str, Any] = config or {}

    def transpile_source(self, source: str, module_name: str = "page") -> str:
        """Transpile CFML source code to Python source code."""
        tokens = tokenize(source)
        parser: TagParser = TagParser(tokens)
        ast: DocumentNode = parser.parse()
        generator: CodeGenerator = CodeGenerator(module_name=module_name)
        return generator.generate(ast)

    def transpile_file(self, source_path: Path, output_path: Path) -> None:
        """Transpile a single .cfm file to a Python module."""
        source: str = source_path.read_text(encoding="utf-8")
        module_name: str = source_path.stem
        python_code: str = self.transpile_source(source, module_name)

        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(python_code, encoding="utf-8")
        print(f"  {source_path} -> {output_path}")

    def transpile_directory(self, source_dir: Path, output_dir: Path) -> None:
        """Transpile all .cfm files in a directory tree."""
        print(f"Transpiling {source_dir} -> {output_dir}")
        cfm_files: list[Path] = sorted(source_dir.rglob("*.cfm"))

        if not cfm_files:
            print("  No .cfm files found.")
            return

        for cfm_file in cfm_files:
            rel_path: Path = cfm_file.relative_to(source_dir)
            output_path: Path = output_dir / rel_path.with_suffix(".py")
            try:
                self.transpile_file(cfm_file, output_path)
            except Exception as e:
                print(f"  ERROR transpiling {cfm_file}: {type(e).__name__}: {str(e)}")

        # Write __init__.py files for packages
        self._write_init_files(output_dir)
        print(f"Done. Transpiled {len(cfm_files)} file(s).")

    def _write_init_files(self, output_dir: Path) -> None:
        """Write __init__.py in each directory of the output."""
        for dirpath, dirnames, filenames in os.walk(output_dir):
            init_path: Path = Path(dirpath) / "__init__.py"
            if not init_path.exists():
                init_path.write_text("", encoding="utf-8")
