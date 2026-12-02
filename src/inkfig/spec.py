"""Parsing ``.ink`` spec files.

A spec is one command per line. The parser is hand-written: each command has
a small regular expression or a few token checks, and every error names the
file, the line number and the problem.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from . import style
from .expr import Expr, ExprError, number


class SpecError(Exception):
    """A problem in a spec file, located by file name and line number."""

    def __init__(self, message: str, filename: str = "<spec>", lineno: int | None = None):
        self.message = message
        self.filename = filename
        self.lineno = lineno
        where = filename if lineno is None else f"{filename}:{lineno}"
        super().__init__(f"{where}: {message}")


# --- Figure items ---------------------------------------------------------


@dataclass
class Curve:
    f: Expr
    a: float | None = None
    b: float | None = None
    dashed: bool = False


@dataclass
class ShadeUnder:
    f: Expr
    a: float
    b: float
    signed: bool = False


@dataclass
class ShadeBetween:
    f: Expr
    g: Expr
    a: float
    b: float


@dataclass
class Riemann:
    rule: str  # "left", "right" or "mid"
    n: int
    f: Expr
    a: float
    b: float


@dataclass
class Line:
    p: tuple[float, float]
    q: tuple[float, float]
    dashed: bool = False


@dataclass
class Point:
    p: tuple[float, float]
    open: bool = False


@dataclass
class Label:
    text: str
    p: tuple[float, float]
    where: str = "above"


@dataclass
class Spec:
    size: tuple[float, float] = style.DEFAULT_SIZE
    window: tuple[float, float, float, float] | None = None  # xmin, xmax, ymin, ymax
    axes: bool = True
    xticks: list[tuple[float, str | None]] = field(default_factory=list)
    yticks: list[tuple[float, str | None]] = field(default_factory=list)
    items: list = field(default_factory=list)


# --- Small parsing helpers ------------------------------------------------

# A token is a run of non-space characters, where "quoted strings" may also
# contain spaces: `pi/2:"$\frac{\pi}{2}$"` and `"$y = x^2$"` are one token each.
TOKEN = re.compile(r'(?:[^\s"]+|"[^"]*")+')


def _tokens(text: str) -> list[str]:
    if text.count('"') % 2:
        raise ValueError("unterminated quoted string")
    return TOKEN.findall(text)


def _num(text: str) -> float:
    return number(text)


def _range(text: str) -> tuple[float, float]:
    """Parse `A..B` with A < B."""
    parts = text.split("..")
    if len(parts) != 2 or not all(p.strip() for p in parts):
        raise ValueError(f"expected a range like 0..2, got {text!r}")
    a, b = _num(parts[0]), _num(parts[1])
    if not a < b:
        raise ValueError(f"range {text!r} is empty: the start must be less than the end")
    return a, b


def _pair(text: str) -> tuple[float, float]:
    """Parse `X,Y`."""
    parts = text.split(",")
    if len(parts) != 2 or not all(p.strip() for p in parts):
        raise ValueError(f"expected a point like 1,2, got {text!r}")
    return _num(parts[0]), _num(parts[1])


def _span(a: str, b: str) -> tuple[float, float]:
    lo, hi = _num(a), _num(b)
    if not lo < hi:
        raise ValueError(f"'from {a} to {b}' is empty: the start must be less than the end")
    return lo, hi


def _unquote(token: str) -> str:
    if len(token) < 2 or token[0] != '"' or token[-1] != '"':
        raise ValueError(f"expected a quoted string, got {token}")
    return token[1:-1]


# --- One function per command ---------------------------------------------


def _cmd_size(spec: Spec, rest: str) -> None:
    toks = _tokens(rest)
    if len(toks) != 2:
        raise ValueError("usage: size W H")
    w, h = _num(toks[0]), _num(toks[1])
    if w <= 0 or h <= 0:
        raise ValueError("size must be positive")
    spec.size = (w, h)


WINDOW = re.compile(r"^x\s+(?P<x>\S+)\s+y\s+(?P<y>\S+)$")


def _cmd_window(spec: Spec, rest: str) -> None:
    m = WINDOW.match(rest)
    if not m:
        raise ValueError("usage: window x A..B y C..D")
    if spec.window is not None:
        raise ValueError("window is given more than once")
    spec.window = (*_range(m["x"]), *_range(m["y"]))


def _cmd_axes(spec: Spec, rest: str) -> None:
    if rest == "":
        spec.axes = True
    elif rest == "none":
        spec.axes = False
    else:
        raise ValueError("usage: axes  or  axes none")


def _cmd_ticks(spec: Spec, rest: str) -> None:
    toks = _tokens(rest)
    if len(toks) < 2 or toks[0] not in ("x", "y"):
        raise ValueError("usage: ticks x V1 V2 ...  or  ticks y V1 V2 ...")
    ticks = []
    for tok in toks[1:]:
        value, sep, label = tok.partition(":")
        ticks.append((_num(value), _unquote(label) if sep else None))
    if toks[0] == "x":
        spec.xticks = ticks
    else:
        spec.yticks = ticks


CURVE = re.compile(
    r"^y\s*=\s*(?P<f>.+?)(?:\s+from\s+(?P<a>\S+)\s+to\s+(?P<b>\S+))?(?:\s+(?P<dashed>dashed))?$"
)


def _cmd_curve(spec: Spec, rest: str) -> None:
    m = CURVE.match(rest)
    if not m:
        raise ValueError("usage: curve y = EXPR [from A to B] [dashed]")
    a = b = None
    if m["a"] is not None:
        a, b = _span(m["a"], m["b"])
    spec.items.append(Curve(Expr(m["f"]), a, b, dashed=bool(m["dashed"])))


SHADE_UNDER = re.compile(r"^under\s+(?P<f>.+?)\s+from\s+(?P<a>\S+)\s+to\s+(?P<b>\S+)(?:\s+(?P<signed>signed))?$")
SHADE_BETWEEN = re.compile(
    r"^between\s+(?P<f>.+?)\s+and\s+(?P<g>.+?)\s+from\s+(?P<a>\S+)\s+to\s+(?P<b>\S+)$"
)


def _cmd_shade(spec: Spec, rest: str) -> None:
    if m := SHADE_UNDER.match(rest):
        a, b = _span(m["a"], m["b"])
        spec.items.append(ShadeUnder(Expr(m["f"]), a, b, signed=bool(m["signed"])))
    elif m := SHADE_BETWEEN.match(rest):
        a, b = _span(m["a"], m["b"])
        spec.items.append(ShadeBetween(Expr(m["f"]), Expr(m["g"]), a, b))
    else:
        raise ValueError(
            "usage: shade under EXPR from A to B [signed]  or  "
            "shade between EXPR1 and EXPR2 from A to B"
        )


RIEMANN = re.compile(r"^(?P<rule>left|right|mid)\s+n\s*=\s*(?P<n>\S+)\s+of\s+(?P<f>.+?)\s+on\s+(?P<r>\S+)$")


def _cmd_riemann(spec: Spec, rest: str) -> None:
    m = RIEMANN.match(rest)
    if not m:
        raise ValueError("usage: riemann left|right|mid n=N of EXPR on A..B")
    if not m["n"].isdigit() or int(m["n"]) < 1:
        raise ValueError(f"n must be a positive whole number, got {m['n']!r}")
    a, b = _range(m["r"])
    spec.items.append(Riemann(m["rule"], int(m["n"]), Expr(m["f"]), a, b))


LINE = re.compile(r"^(?P<p>\S+)\s+to\s+(?P<q>\S+)(?:\s+(?P<dashed>dashed))?$")


def _cmd_line(spec: Spec, rest: str) -> None:
    m = LINE.match(rest)
    if not m:
        raise ValueError("usage: line X1,Y1 to X2,Y2 [dashed]")
    spec.items.append(Line(_pair(m["p"]), _pair(m["q"]), dashed=bool(m["dashed"])))


def _cmd_point(spec: Spec, rest: str) -> None:
    toks = _tokens(rest)
    if len(toks) not in (1, 2) or (len(toks) == 2 and toks[1] != "open"):
        raise ValueError("usage: point X,Y [open]")
    spec.items.append(Point(_pair(toks[0]), open=len(toks) == 2))


PLACES = ("above", "below", "left", "right")


def _cmd_label(spec: Spec, rest: str) -> None:
    toks = _tokens(rest)
    if len(toks) not in (3, 4) or toks[1] != "at":
        raise ValueError('usage: label "TEXT" at X,Y [above|below|left|right]')
    where = toks[3] if len(toks) == 4 else "above"
    if where not in PLACES:
        raise ValueError(f"label position must be one of {', '.join(PLACES)}, got {where!r}")
    spec.items.append(Label(_unquote(toks[0]), _pair(toks[2]), where))


COMMANDS = {
    "size": _cmd_size,
    "window": _cmd_window,
    "axes": _cmd_axes,
    "ticks": _cmd_ticks,
    "curve": _cmd_curve,
    "shade": _cmd_shade,
    "riemann": _cmd_riemann,
    "line": _cmd_line,
    "point": _cmd_point,
    "label": _cmd_label,
}


def _strip_comment(line: str) -> str:
    """Drop everything from the first `#` that is not inside quotes."""
    in_quotes = False
    for i, ch in enumerate(line):
        if ch == '"':
            in_quotes = not in_quotes
        elif ch == "#" and not in_quotes:
            return line[:i]
    return line


def parse(text: str, filename: str = "<spec>") -> Spec:
    """Parse spec text. Raises SpecError on the first problem."""
    spec = Spec()
    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = _strip_comment(raw).strip()
        if not line:
            continue
        cmd, *rest = line.split(None, 1)
        rest = rest[0].strip() if rest else ""
        handler = COMMANDS.get(cmd)
        if handler is None:
            raise SpecError(
                f"unknown command {cmd!r} (expected one of: {', '.join(COMMANDS)})",
                filename,
                lineno,
            )
        try:
            handler(spec, rest)
        except (ValueError, ExprError) as exc:
            raise SpecError(f"{cmd}: {exc}", filename, lineno) from exc
    if spec.window is None:
        raise SpecError("missing required command: window x A..B y C..D", filename)
    return spec


def parse_file(path: str | Path) -> Spec:
    path = Path(path)
    return parse(path.read_text(encoding="utf-8"), str(path))
