"""BSML CLI - command-line interface for the CFML transpiler.

Usage:
    bsml transpile <source_dir> <output_dir> [--config retro_fusion.toml]
    bsml serve <output_dir> [--config retro_fusion.toml]
"""

import argparse
import sys
from pathlib import Path
from typing import Any

from bsml.config import load_config


def _cmd_transpile(args: argparse.Namespace) -> None:
    """Transpile CFML source files to Python modules."""
    from bsml.transpiler.core import TranspilerPipeline

    config: dict[str, Any] = load_config(
        Path(args.config) if args.config else None
    )
    source_dir: Path = Path(args.source_dir)
    output_dir: Path = Path(args.output_dir)

    if not source_dir.exists():
        print(f"Error: source directory '{source_dir}' does not exist", file=sys.stderr)
        sys.exit(1)

    pipeline: TranspilerPipeline = TranspilerPipeline(config)
    pipeline.transpile_directory(source_dir, output_dir)


def _cmd_serve(args: argparse.Namespace) -> None:
    """Serve transpiled BSML pages via Flask."""
    from bsml.runtime.server import BSMLServer

    config: dict[str, Any] = load_config(
        Path(args.config) if args.config else None
    )
    output_dir: Path = Path(args.output_dir)

    if not output_dir.exists():
        print(f"Error: output directory '{output_dir}' does not exist", file=sys.stderr)
        sys.exit(1)

    server: BSMLServer = BSMLServer(str(output_dir), config)
    print(f"Serving BSML app from {output_dir}")
    host: str = config.get("server", {}).get("host", "127.0.0.1")
    port: int = config.get("server", {}).get("port", 5000)
    print(f"Running on http://{host}:{port}")
    server.run()


def main() -> None:
    """Main entry point for the BSML CLI."""
    parser: argparse.ArgumentParser = argparse.ArgumentParser(
        prog="bsml",
        description="BSML: A CFML-to-Python transpiler",
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # ---- transpile ----
    transpile_parser: argparse.ArgumentParser = subparsers.add_parser(
        "transpile",
        help="Transpile CFML source files to Python modules",
    )
    transpile_parser.add_argument(
        "source_dir",
        help="Directory containing .cfm source files",
    )
    transpile_parser.add_argument(
        "output_dir",
        help="Directory for transpiled Python output",
    )
    transpile_parser.add_argument(
        "--config",
        default=None,
        help="Path to retro_fusion.toml config file",
    )

    # ---- serve ----
    serve_parser: argparse.ArgumentParser = subparsers.add_parser(
        "serve",
        help="Serve transpiled BSML pages via Flask",
    )
    serve_parser.add_argument(
        "output_dir",
        help="Directory containing transpiled Python modules",
    )
    serve_parser.add_argument(
        "--config",
        default=None,
        help="Path to retro_fusion.toml config file",
    )

    args: argparse.Namespace = parser.parse_args()

    if args.command == "transpile":
        _cmd_transpile(args)
    elif args.command == "serve":
        _cmd_serve(args)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
