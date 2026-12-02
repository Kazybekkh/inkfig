"""Parsing ``.ink`` spec files.

A spec is one command per line. The parser is hand-written: each command has
a small regular expression or a few token checks, and every error names the
file, the line number and the problem.

A spec describes one of two kinds of figure:

* a 2D figure: graphs of functions, geometry, and graph-theory diagrams
  (nodes and edges). ``window x A..B y C..D`` sets the visible region; without
  it the window fits the content and no axes are drawn.
* a 3D figure, chosen by giving a ``z`` range: ``window x .. y .. z ..``.
"""

from __future__ import annotations

import math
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


Coord = tuple[float, ...]  # (x, y) in 2D, (x, y, z) in 3D


# --- Figure items ---------------------------------------------------------


@dataclass
class Item:
    line: int = field(default=0, kw_only=True, compare=False)


@dataclass
class Curve(Item):
    """y = f(x)"""

    f: Expr
    a: float | None = None
    b: float | None = None
    dashed: bool = False


@dataclass
class Parametric(Item):
    """x = fx(t), y = fy(t) [, z = fz(t)] for t in [a, b]. Polar curves become this too."""

    fx: Expr
    fy: Expr
    fz: Expr | None
    a: float
    b: float
    dashed: bool = False


@dataclass
class ShadeUnder(Item):
    f: Expr
    a: float
    b: float
    signed: bool = False


@dataclass
class ShadeBetween(Item):
    f: Expr
    g: Expr
    a: float
    b: float


@dataclass
class Riemann(Item):
    rule: str  # "left", "right" or "mid"
    n: int
    f: Expr
    a: float
    b: float


@dataclass
class Line(Item):
    p: Coord
    q: Coord
    dashed: bool = False


@dataclass
class Arrow(Item):
    p: Coord
    q: Coord
    dashed: bool = False


@dataclass
class Point(Item):
    p: Coord
    open: bool = False


@dataclass
class Label(Item):
    text: str
    p: Coord
    where: str = "above"


@dataclass
class Circle(Item):
    c: Coord
    r: float
    filled: bool = False
    dashed: bool = False


@dataclass
class Polygon(Item):
    points: list[Coord]
    filled: bool = False
    dashed: bool = False


@dataclass
class Angle(Item):
    """An angle mark at vertex ``at``, turning anticlockwise from ``p`` to ``q``."""

    at: Coord
    p: Coord
    q: Coord
    text: str | None = None
    right: bool = False
    radius: float = style.ANGLE_RADIUS  # pt


@dataclass
class Node(Item):
    name: str
    p: Coord
    text: str | None = None  # None: derived from the name
    shape: str = "circle"  # circle, dot or plain
    where: str = "above"  # label side, for dot nodes


@dataclass
class Edge(Item):
    a: str
    b: str
    kind: str = "--"  # --, ->, <- or <->
    text: str | None = None
    bend: float = 0.0  # degrees; positive bends to the left of a -> b
    dashed: bool = False
    swap: bool = False  # put the label on the other side
    loop: str = "above"  # direction of a self-loop


@dataclass
class Surface(Item):
    """z = f(x, y) (``fx`` and ``fy`` are None), or a parametric surface in u, v."""

    fx: Expr | None
    fy: Expr | None
    fz: Expr
    u: tuple[float, float] | None  # x range (graph) or u range; None: the window
    v: tuple[float, float] | None
    mesh: int = style.SURFACE_MESH


@dataclass
class Spec:
    size: tuple[float, float] = style.DEFAULT_SIZE
    window: tuple[float, float, float, float] | None = None  # xmin, xmax, ymin, ymax
    zrange: tuple[float, float] | None = None  # set for 3D figures
    axes: bool | None = None  # None: on when there is a window
    aspect: str | None = None  # "equal" or "auto"; None: equal when the window is fitted
    view: tuple[float, float] = style.VIEW_3D  # elevation, azimuth (degrees)
    xticks: list[tuple[float, str | None]] = field(default_factory=list)
    yticks: list[tuple[float, str | None]] = field(default_factory=list)
    items: list = field(default_factory=list)

    @property
    def is3d(self) -> bool:
        return self.zrange is not None

    @property
    def show_axes(self) -> bool:
        return self.axes if self.axes is not None else self.window is not None

    @property
    def equal_aspect(self) -> bool:
        if self.aspect is not None:
            return self.aspect == "equal"
        return self.window is None


# --- Small parsing helpers ------------------------------------------------

# A token is a run of non-space characters, where "quoted strings" may also
# contain spaces: `pi/2:"$\frac{\pi}{2}$"` and `"$y = x^2$"` are one token each.
TOKEN = re.compile(r'(?:[^\s"]+|"[^"]*")+')
NAME = re.compile(r"[A-Za-z][A-Za-z0-9_]*'*")
PLACES = ("above", "below", "left", "right")
SHAPES = ("circle", "dot", "plain")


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


def _coord(text: str) -> Coord:
    """Parse `X,Y` or `X,Y,Z`."""
    parts = text.split(",")
    if len(parts) not in (2, 3) or not all(p.strip() for p in parts):
        raise ValueError(f"expected a point like 1,2 or 1,2,3, got {text!r}")
    return tuple(_num(p) for p in parts)


def _span(a: str, b: str) -> tuple[float, float]:
    lo, hi = _num(a), _num(b)
    if not lo < hi:
        raise ValueError(f"'from {a} to {b}' is empty: the start must be less than the end")
    return lo, hi


def _is_quoted(token: str) -> bool:
    return len(token) >= 2 and token[0] == '"' and token[-1] == '"'


def _unquote(token: str) -> str:
    if not _is_quoted(token):
        raise ValueError(f"expected a quoted string, got {token}")
    return token[1:-1]


def _options(tokens: list[str], flags: tuple[str, ...] = (), keys: tuple[str, ...] = (),
             text: bool = False) -> dict:
    """Parse trailing options: bare flags, `key=value` pairs and one quoted text."""
    out: dict = {}
    for tok in tokens:
        if text and _is_quoted(tok) and "text" not in out:
            out["text"] = _unquote(tok)
        elif tok in flags:
            if tok in out:
                raise ValueError(f"{tok!r} is given twice")
            out[tok] = True
        elif "=" in tok and tok.split("=", 1)[0] in keys:
            key, value = tok.split("=", 1)
            out[key] = value
        else:
            allowed = [*flags, *(f"{k}=..." for k in keys), *(['"TEXT"'] if text else [])]
            raise ValueError(f"unexpected {tok!r} (allowed here: {', '.join(allowed) or 'nothing'})")
    return out


def _one_of(opts: dict, choices: tuple[str, ...], default: str) -> str:
    chosen = [c for c in choices if opts.get(c)]
    if len(chosen) > 1:
        raise ValueError(f"choose only one of {', '.join(choices)}")
    return chosen[0] if chosen else default


def _split_assignments(body: str, names: tuple[str, ...], variables: tuple[str, ...]):
    """Split `x = A, y = B[, z = C]` into expressions keyed by name."""
    parts = re.split(r"\s*,\s*(?=[a-z]\s*=)", body.strip())
    out = {}
    for part in parts:
        m = re.match(r"^([a-z])\s*=\s*(.+)$", part)
        if not m or m[1] not in names or m[1] in out:
            raise ValueError(f"expected {', '.join(n + ' = ...' for n in names)}, got {part!r}")
        out[m[1]] = Expr(m[2], variables)
    return out


# --- One function per command ---------------------------------------------


def _cmd_size(spec: Spec, rest: str) -> None:
    toks = _tokens(rest)
    if len(toks) != 2:
        raise ValueError("usage: size W H")
    w, h = _num(toks[0]), _num(toks[1])
    if w <= 0 or h <= 0:
        raise ValueError("size must be positive")
    spec.size = (w, h)


WINDOW = re.compile(r"^x\s+(?P<x>\S+)\s+y\s+(?P<y>\S+)(?:\s+z\s+(?P<z>\S+))?$")


def _cmd_window(spec: Spec, rest: str) -> None:
    m = WINDOW.match(rest)
    if not m:
        raise ValueError("usage: window x A..B y C..D [z E..F]")
    if spec.window is not None:
        raise ValueError("window is given more than once")
    spec.window = (*_range(m["x"]), *_range(m["y"]))
    if m["z"]:
        spec.zrange = _range(m["z"])


def _cmd_axes(spec: Spec, rest: str) -> None:
    if rest == "":
        spec.axes = True
    elif rest == "none":
        spec.axes = False
    else:
        raise ValueError("usage: axes  or  axes none")


def _cmd_aspect(spec: Spec, rest: str) -> None:
    if rest not in ("equal", "auto"):
        raise ValueError("usage: aspect equal  or  aspect auto")
    spec.aspect = rest


def _cmd_view(spec: Spec, rest: str) -> None:
    opts = _options(_tokens(rest), keys=("elev", "azim"))
    if not opts:
        raise ValueError("usage: view elev=DEGREES azim=DEGREES")
    elev, azim = spec.view
    spec.view = (_num(opts.get("elev", str(elev))), _num(opts.get("azim", str(azim))))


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


CURVE_Y = re.compile(
    r"^y\s*=\s*(?P<f>.+?)(?:\s+from\s+(?P<a>\S+)\s+to\s+(?P<b>\S+))?(?:\s+(?P<dashed>dashed))?$"
)
CURVE_R = re.compile(r"^r\s*=\s*(?P<f>.+?)\s+for\s+t\s+(?P<t>\S+)(?:\s+(?P<dashed>dashed))?$")
CURVE_XY = re.compile(r"^(?P<body>x\s*=.+?)\s+for\s+t\s+(?P<t>\S+)(?:\s+(?P<dashed>dashed))?$")
CURVE_USAGE = (
    "usage: curve y = EXPR [from A to B] [dashed]  or  curve r = EXPR for t A..B  or  "
    "curve x = EXPR, y = EXPR [, z = EXPR] for t A..B"
)


def _cmd_curve(spec: Spec, rest: str, line: int) -> None:
    dashed = False
    if m := CURVE_Y.match(rest):
        a = b = None
        if m["a"] is not None:
            a, b = _span(m["a"], m["b"])
        item = Curve(Expr(m["f"]), a, b, dashed=bool(m["dashed"]), line=line)
    elif m := CURVE_R.match(rest):
        r = m["f"]
        fx = Expr(f"({r})*cos(t)", ("t",))
        fy = Expr(f"({r})*sin(t)", ("t",))
        item = Parametric(fx, fy, None, *_range(m["t"]), dashed=bool(m["dashed"]), line=line)
    elif m := CURVE_XY.match(rest):
        fs = _split_assignments(m["body"], ("x", "y", "z"), ("t",))
        if "y" not in fs:
            raise ValueError("a parametric curve needs both x = ... and y = ...")
        item = Parametric(fs["x"], fs["y"], fs.get("z"), *_range(m["t"]),
                          dashed=bool(m["dashed"]), line=line)
    else:
        raise ValueError(CURVE_USAGE)
    spec.items.append(item)


SHADE_UNDER = re.compile(
    r"^under\s+(?P<f>.+?)\s+from\s+(?P<a>\S+)\s+to\s+(?P<b>\S+)(?:\s+(?P<signed>signed))?$"
)
SHADE_BETWEEN = re.compile(
    r"^between\s+(?P<f>.+?)\s+and\s+(?P<g>.+?)\s+from\s+(?P<a>\S+)\s+to\s+(?P<b>\S+)$"
)


def _cmd_shade(spec: Spec, rest: str, line: int) -> None:
    if m := SHADE_UNDER.match(rest):
        a, b = _span(m["a"], m["b"])
        spec.items.append(ShadeUnder(Expr(m["f"]), a, b, signed=bool(m["signed"]), line=line))
    elif m := SHADE_BETWEEN.match(rest):
        a, b = _span(m["a"], m["b"])
        spec.items.append(ShadeBetween(Expr(m["f"]), Expr(m["g"]), a, b, line=line))
    else:
        raise ValueError(
            "usage: shade under EXPR from A to B [signed]  or  "
            "shade between EXPR1 and EXPR2 from A to B"
        )


RIEMANN = re.compile(
    r"^(?P<rule>left|right|mid)\s+n\s*=\s*(?P<n>\S+)\s+of\s+(?P<f>.+?)\s+on\s+(?P<r>\S+)$"
)


def _cmd_riemann(spec: Spec, rest: str, line: int) -> None:
    m = RIEMANN.match(rest)
    if not m:
        raise ValueError("usage: riemann left|right|mid n=N of EXPR on A..B")
    if not m["n"].isdigit() or int(m["n"]) < 1:
        raise ValueError(f"n must be a positive whole number, got {m['n']!r}")
    a, b = _range(m["r"])
    spec.items.append(Riemann(m["rule"], int(m["n"]), Expr(m["f"]), a, b, line=line))


def _segment(rest: str, usage: str) -> tuple[Coord, Coord, bool]:
    toks = _tokens(rest)
    if len(toks) < 3 or toks[1] != "to":
        raise ValueError(usage)
    opts = _options(toks[3:], flags=("dashed",))
    p, q = _coord(toks[0]), _coord(toks[2])
    if len(p) != len(q):
        raise ValueError("both ends must have the same number of coordinates")
    return p, q, bool(opts.get("dashed"))


def _cmd_line(spec: Spec, rest: str, line: int) -> None:
    p, q, dashed = _segment(rest, "usage: line X1,Y1 to X2,Y2 [dashed]")
    spec.items.append(Line(p, q, dashed=dashed, line=line))


def _cmd_arrow(spec: Spec, rest: str, line: int) -> None:
    p, q, dashed = _segment(rest, "usage: arrow X1,Y1 to X2,Y2 [dashed]")
    spec.items.append(Arrow(p, q, dashed=dashed, line=line))


def _cmd_point(spec: Spec, rest: str, line: int) -> None:
    toks = _tokens(rest)
    if not toks:
        raise ValueError("usage: point X,Y [open]")
    opts = _options(toks[1:], flags=("open",))
    spec.items.append(Point(_coord(toks[0]), open=bool(opts.get("open")), line=line))


def _cmd_label(spec: Spec, rest: str, line: int) -> None:
    toks = _tokens(rest)
    if len(toks) not in (3, 4) or toks[1] != "at":
        raise ValueError('usage: label "TEXT" at X,Y [above|below|left|right]')
    where = toks[3] if len(toks) == 4 else "above"
    if where not in PLACES:
        raise ValueError(f"label position must be one of {', '.join(PLACES)}, got {where!r}")
    spec.items.append(Label(_unquote(toks[0]), _coord(toks[2]), where, line=line))


def _cmd_circle(spec: Spec, rest: str, line: int) -> None:
    toks = _tokens(rest)
    usage = "usage: circle X,Y r=R [filled] [dashed]"
    if len(toks) < 2 or not toks[1].startswith("r="):
        raise ValueError(usage)
    opts = _options(toks[2:], flags=("filled", "dashed"))
    r = _num(toks[1][2:])
    if r <= 0:
        raise ValueError("the radius must be positive")
    spec.items.append(Circle(_coord(toks[0]), r, filled=bool(opts.get("filled")),
                             dashed=bool(opts.get("dashed")), line=line))


def _cmd_polygon(spec: Spec, rest: str, line: int) -> None:
    toks = _tokens(rest)
    points = []
    while toks and toks[0] not in ("filled", "dashed"):
        points.append(_coord(toks.pop(0)))
    if len(points) < 3:
        raise ValueError("usage: polygon X1,Y1 X2,Y2 X3,Y3 ... [filled] [dashed]")
    opts = _options(toks, flags=("filled", "dashed"))
    spec.items.append(Polygon(points, filled=bool(opts.get("filled")),
                              dashed=bool(opts.get("dashed")), line=line))


def _cmd_angle(spec: Spec, rest: str, line: int) -> None:
    toks = _tokens(rest)
    usage = 'usage: angle at X,Y from X1,Y1 to X2,Y2 ["TEXT"] [right] [r=PT]'
    if len(toks) < 6 or (toks[0], toks[2], toks[4]) != ("at", "from", "to"):
        raise ValueError(usage)
    opts = _options(toks[6:], flags=("right",), keys=("r",), text=True)
    radius = _num(opts["r"]) if "r" in opts else style.ANGLE_RADIUS
    spec.items.append(Angle(_coord(toks[1]), _coord(toks[3]), _coord(toks[5]),
                            opts.get("text"), right=bool(opts.get("right")),
                            radius=radius, line=line))


def _node_name(token: str) -> str:
    if not NAME.fullmatch(token):
        raise ValueError(f"{token!r} is not a valid node name (use letters, digits, _ and ')")
    return token


def _cmd_node(spec: Spec, rest: str, line: int) -> None:
    toks = _tokens(rest)
    if len(toks) < 3 or toks[1] != "at":
        raise ValueError('usage: node NAME at X,Y ["TEXT"] [circle|dot|plain] '
                         '[above|below|left|right] [nolabel]')
    opts = _options(toks[3:], flags=SHAPES + PLACES + ("nolabel",), text=True)
    text = "" if opts.get("nolabel") else opts.get("text")
    spec.items.append(Node(_node_name(toks[0]), _coord(toks[2]), text,
                           _one_of(opts, SHAPES, "circle"), _one_of(opts, PLACES, "above"),
                           line=line))


def _cmd_nodes(spec: Spec, rest: str, line: int) -> None:
    """`nodes A B C around X,Y r=R [start=DEG] [circle|dot|plain]`: a regular polygon."""
    toks = _tokens(rest)
    usage = ("usage: nodes NAME1 NAME2 ... around X,Y r=R [start=DEGREES] [circle|dot|plain] "
             "[above|below|left|right] [nolabel]")
    if "around" not in toks:
        raise ValueError(usage)
    i = toks.index("around")
    names = [_node_name(t) for t in toks[:i]]
    if not names or len(toks) < i + 2:
        raise ValueError(usage)
    centre = _coord(toks[i + 1])
    opts = _options(toks[i + 2:], flags=SHAPES + PLACES + ("nolabel",), keys=("r", "start"))
    if "r" not in opts:
        raise ValueError(usage)
    r = _num(opts["r"])
    start = math.radians(_num(opts.get("start", "90")))
    shape = _one_of(opts, SHAPES, "circle")
    where = _one_of(opts, PLACES, "above")
    for k, name in enumerate(names):
        a = start + 2 * math.pi * k / len(names)
        p = (centre[0] + r * math.cos(a), centre[1] + r * math.sin(a))
        spec.items.append(Node(name, p, "" if opts.get("nolabel") else None, shape, where,
                               line=line))


EDGE_KINDS = ("<->", "--", "->", "<-")
EDGE_TOKEN = re.compile(rf"^({NAME.pattern})(<->|--|->|<-)({NAME.pattern})$")


def _cmd_edge(spec: Spec, rest: str, line: int) -> None:
    toks = _tokens(rest)
    usage = 'usage: edge A -- B ["TEXT"] [bend=DEGREES] [dashed] [swap]   (also ->, <-, <->)'
    if len(toks) < 3 or toks[1] not in EDGE_KINDS:
        raise ValueError(usage)
    opts = _options(toks[3:], flags=("dashed", "swap") + PLACES, keys=("bend",), text=True)
    spec.items.append(Edge(_node_name(toks[0]), _node_name(toks[2]), toks[1],
                           opts.get("text"), _num(opts.get("bend", "0")),
                           dashed=bool(opts.get("dashed")), swap=bool(opts.get("swap")),
                           loop=_one_of(opts, PLACES, "above"), line=line))


def _cmd_edges(spec: Spec, rest: str, line: int) -> None:
    toks = _tokens(rest)
    if not toks:
        raise ValueError("usage: edges A--B B->C ...")
    for tok in toks:
        m = EDGE_TOKEN.match(tok)
        if not m:
            raise ValueError(f"expected an edge like A--B or A->B, got {tok!r}")
        spec.items.append(Edge(m[1], m[3], m[2], line=line))


SURFACE_Z = re.compile(
    r"^z\s*=\s*(?P<f>.+?)(?:\s+over\s+x\s+(?P<x>\S+)\s+y\s+(?P<y>\S+))?"
    r"(?:\s+mesh\s*=\s*(?P<mesh>\S+))?$"
)
SURFACE_UV = re.compile(
    r"^(?P<body>x\s*=.+?)\s+for\s+u\s+(?P<u>\S+)\s+v\s+(?P<v>\S+)(?:\s+mesh\s*=\s*(?P<mesh>\S+))?$"
)


def _mesh(text: str | None) -> int:
    if text is None:
        return style.SURFACE_MESH
    if not text.isdigit() or not 2 <= int(text) <= 200:
        raise ValueError(f"mesh must be a whole number from 2 to 200, got {text!r}")
    return int(text)


def _cmd_surface(spec: Spec, rest: str, line: int) -> None:
    if m := SURFACE_Z.match(rest):
        u = _range(m["x"]) if m["x"] else None
        v = _range(m["y"]) if m["y"] else None
        item = Surface(None, None, Expr(m["f"], ("x", "y")), u, v, _mesh(m["mesh"]), line=line)
    elif m := SURFACE_UV.match(rest):
        fs = _split_assignments(m["body"], ("x", "y", "z"), ("u", "v"))
        if len(fs) != 3:
            raise ValueError("a parametric surface needs x = ..., y = ... and z = ...")
        item = Surface(fs["x"], fs["y"], fs["z"], _range(m["u"]), _range(m["v"]),
                       _mesh(m["mesh"]), line=line)
    else:
        raise ValueError(
            "usage: surface z = EXPR [over x A..B y C..D] [mesh=N]  or  "
            "surface x = EXPR, y = EXPR, z = EXPR for u A..B v C..D [mesh=N]"
        )
    spec.items.append(item)


SETTINGS = {
    "size": _cmd_size,
    "window": _cmd_window,
    "axes": _cmd_axes,
    "aspect": _cmd_aspect,
    "view": _cmd_view,
    "ticks": _cmd_ticks,
}
DRAWING = {
    "curve": _cmd_curve,
    "shade": _cmd_shade,
    "riemann": _cmd_riemann,
    "line": _cmd_line,
    "arrow": _cmd_arrow,
    "point": _cmd_point,
    "label": _cmd_label,
    "circle": _cmd_circle,
    "polygon": _cmd_polygon,
    "angle": _cmd_angle,
    "node": _cmd_node,
    "nodes": _cmd_nodes,
    "edge": _cmd_edge,
    "edges": _cmd_edges,
    "surface": _cmd_surface,
}
COMMANDS = [*SETTINGS, *DRAWING]

ONLY_2D = (Curve, ShadeUnder, ShadeBetween, Riemann, Circle, Angle, Node, Edge)
ONLY_3D = (Surface,)


def _strip_comment(line: str) -> str:
    """Drop everything from the first `#` that is not inside quotes."""
    in_quotes = False
    for i, ch in enumerate(line):
        if ch == '"':
            in_quotes = not in_quotes
        elif ch == "#" and not in_quotes:
            return line[:i]
    return line


def coords_of(item) -> list[Coord]:
    if isinstance(item, (Line, Arrow)):
        return [item.p, item.q]
    if isinstance(item, (Point, Label, Node)):
        return [item.p]
    if isinstance(item, Circle):
        return [item.c]
    if isinstance(item, Polygon):
        return item.points
    if isinstance(item, Angle):
        return [item.at, item.p, item.q]
    return []


def _validate(spec: Spec, filename: str) -> None:
    """Checks that need the whole spec: 2D vs 3D, node names, missing window."""
    dims = 3 if spec.is3d else 2
    nodes: dict[str, Node] = {}
    for item in spec.items:
        def fail(message):
            raise SpecError(message, filename, item.line)

        name = type(item).__name__.lower()
        if spec.is3d and isinstance(item, ONLY_2D):
            fail(f"{name} is only available in 2D figures (the window has a z range)")
        if not spec.is3d and isinstance(item, ONLY_3D):
            fail(f"{name} needs a 3D figure: give the window a z range, like window x .. y .. z ..")
        if isinstance(item, Parametric) and (item.fz is not None) != spec.is3d:
            fail("in a 3D figure a parametric curve needs x, y and z; in 2D only x and y")
        for c in coords_of(item):
            if len(c) != dims:
                fail(f"points in a {dims}D figure need {dims} coordinates, got {len(c)}")
        if isinstance(item, Node):
            if item.name in nodes:
                fail(f"node {item.name!r} is already defined on line {nodes[item.name].line}")
            nodes[item.name] = item
        if spec.window is None:
            if isinstance(item, Curve) and item.a is None:
                fail("without a window, a curve needs 'from A to B'")
            if isinstance(item, Surface) and item.u is None:
                fail("without a window, a surface needs 'over x A..B y C..D'")
    for item in spec.items:
        if isinstance(item, Edge):
            for end in (item.a, item.b):
                if end not in nodes:
                    raise SpecError(f"edge refers to unknown node {end!r}", filename, item.line)
    if spec.is3d and (spec.xticks or spec.yticks):
        raise SpecError("ticks are only available in 2D figures", filename)


def parse(text: str, filename: str = "<spec>") -> Spec:
    """Parse spec text. Raises SpecError on the first problem."""
    spec = Spec()
    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = _strip_comment(raw).strip()
        if not line:
            continue
        cmd, *rest = line.split(None, 1)
        rest = rest[0].strip() if rest else ""
        try:
            if cmd in SETTINGS:
                SETTINGS[cmd](spec, rest)
            elif cmd in DRAWING:
                DRAWING[cmd](spec, rest, lineno)
            else:
                raise SpecError(
                    f"unknown command {cmd!r} (expected one of: {', '.join(COMMANDS)})",
                    filename,
                    lineno,
                )
        except (ValueError, ExprError) as exc:
            raise SpecError(f"{cmd}: {exc}", filename, lineno) from exc
    if spec.window is None and not spec.items:
        raise SpecError("the spec draws nothing", filename)
    _validate(spec, filename)
    return spec


def parse_file(path: str | Path) -> Spec:
    path = Path(path)
    return parse(path.read_text(encoding="utf-8"), str(path))
