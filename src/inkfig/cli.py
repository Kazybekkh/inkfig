"""Command line: ``inkfig build <spec files or folders> [--out DIR]``."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .expr import ExprError
from .render import render
from .spec import SpecError, parse_file


def find_specs(paths: list[str]) -> list[Path]:
    """Expand folders into the ``.ink`` files inside them, in sorted order."""
    found: list[Path] = []
    for raw in paths:
        p = Path(raw)
        if p.is_dir():
            found.extend(sorted(p.rglob("*.ink")))
        elif p.is_file():
            found.append(p)
        else:
            raise FileNotFoundError(f"{raw}: no such file or folder")
    return found


def output_path(spec_path: Path, out_dir: Path | None) -> Path:
    name = spec_path.with_suffix(".svg").name
    return (out_dir / name) if out_dir else spec_path.with_suffix(".svg")


def build(spec_path: Path, out_dir: Path | None = None) -> Path:
    """Build one spec. Nothing is written unless parsing and rendering succeed."""
    spec = parse_file(spec_path)
    try:
        svg = render(spec)
    except ExprError as exc:
        raise SpecError(str(exc), str(spec_path)) from exc
    target = output_path(spec_path, out_dir)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(svg)
    return target


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="inkfig", description="Plain, textbook-style maths figures from a few lines of text."
    )
    sub = parser.add_subparsers(dest="command", required=True)
    b = sub.add_parser("build", help="build SVG figures from .ink spec files")
    b.add_argument("paths", nargs="+", help="spec files, or folders to search for *.ink")
    b.add_argument("--out", type=Path, help="write SVGs here instead of next to each spec")
    args = parser.parse_args(argv)

    try:
        specs = find_specs(args.paths)
    except FileNotFoundError as exc:
        print(f"inkfig: error: {exc}", file=sys.stderr)
        return 1
    if not specs:
        print("inkfig: error: no .ink files found", file=sys.stderr)
        return 1

    failed = 0
    for path in specs:
        try:
            target = build(path, args.out)
        except SpecError as exc:
            print(f"inkfig: error: {exc}", file=sys.stderr)
            failed += 1
        except OSError as exc:
            print(f"inkfig: error: {path}: {exc}", file=sys.stderr)
            failed += 1
        else:
            print(f"{path} -> {target}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
