"""BSML tag handler base class and registry."""

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from bsml.parser.ast_nodes import ASTNode
    from bsml.transpiler.code_gen import CodeGenerator


class TagHandler(ABC):
    """Base class for all CF tag handlers."""

    @abstractmethod
    def handle(self, node: "ASTNode", gen: "CodeGenerator") -> None:
        """Emit Python code for the given AST node."""
        ...
