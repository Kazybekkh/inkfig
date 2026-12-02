"""Turning a parsed Spec into SVG bytes with matplotlib."""

from __future__ import annotations

import io

import matplotlib
import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.markers import MarkerStyle
from matplotlib.patches import Rectangle
from matplotlib.path import Path as MPath
from matplotlib.transforms import Affine2D

from . import style
from .expr import Expr
from .spec import Curve, Label, Line, Point, Riemann, ShadeBetween, ShadeUnder, Spec

SAMPLES = 801  # points per curve

# Drawing order, whatever the order of lines in the spec.
Z_SHADE, Z_CURVE, Z_AXES, Z_TOP = 1, 2, 3, 4


# --- Maths ----------------------------------------------------------------


def riemann_heights(f, a: float, b: float, n: int, rule: str = "left"):
    """Rectangle left edges, the common width, and heights for a Riemann sum.

    ``rule`` is "left", "right" or "mid". The sum is ``width * heights.sum()``.
    """
    if n < 1:
        raise ValueError("n must be at least 1")
    offset = {"left": 0.0, "right": 1.0, "mid": 0.5}[rule]
    width = (b - a) / n
    i = np.arange(n)
    lefts = a + i * width
    heights = np.asarray(f(a + (i + offset) * width), dtype=float)
    return lefts, width, heights


def riemann_sum(f, a: float, b: float, n: int, rule: str = "left") -> float:
    _, width, heights = riemann_heights(f, a, b, n, rule)
    return float(width * heights.sum())


def _sample(f: Expr, a: float, b: float):
    xs = np.linspace(a, b, SAMPLES)
    ys = np.asarray(f(xs), dtype=float)
    ys = np.where(np.isfinite(ys), ys, np.nan)
    return xs, ys


# --- Drawing --------------------------------------------------------------


def _arrowhead(direction: str) -> MarkerStyle:
    """A small filled arrowhead whose tip sits exactly on the marker point."""
    half = 0.5 * style.ARROW_WIDTH / style.ARROW_LENGTH
    if direction == "right":
        verts = [(0, 0), (-1, half), (-1, -half), (0, 0)]
    else:  # up
        verts = [(0, 0), (-half, -1), (half, -1), (0, 0)]
    codes = [MPath.MOVETO, MPath.LINETO, MPath.LINETO, MPath.CLOSEPOLY]
    return MarkerStyle(MPath(verts, codes))


def _tick_label(value: float, label: str | None) -> str:
    if label is not None:
        return label
    # mathtext gives a proper minus sign and matches the cm font.
    return f"${value:g}$"


def _draw_axes(ax, spec: Spec) -> None:
    xmin, xmax, ymin, ymax = spec.window
    # The axes cross at the origin, or at the nearest window edge.
    x0 = float(np.clip(0.0, xmin, xmax))
    y0 = float(np.clip(0.0, ymin, ymax))

    for name in ("top", "right"):
        ax.spines[name].set_visible(False)
    ax.spines["left"].set_position(("data", x0))
    ax.spines["bottom"].set_position(("data", y0))
    for name in ("left", "bottom"):
        ax.spines[name].set_linewidth(style.AXES_LW)
        ax.spines[name].set_color(style.INK)
        ax.spines[name].set_zorder(Z_AXES)
        ax.spines[name].set_capstyle("butt")

    # Tick marks come from matplotlib; their labels are placed by
    # _place_tick_labels so they can step aside from curves and shading.
    ax.set_xticks([v for v, _ in spec.xticks])
    ax.set_yticks([v for v, _ in spec.yticks])
    ax.tick_params(
        direction="inout", length=style.TICK_LENGTH, width=style.AXES_LW,
        colors=style.INK, labelbottom=False, labelleft=False,
    )
    ax.xaxis.set_zorder(Z_AXES)
    ax.yaxis.set_zorder(Z_AXES)

    size = 2 * style.ARROW_LENGTH  # a marker's size is twice its unit radius
    common = dict(color=style.INK, markersize=size, markeredgewidth=0, clip_on=False, zorder=Z_AXES)
    ax.plot(1, y0, marker=_arrowhead("right"), transform=ax.get_yaxis_transform(), **common)
    ax.plot(x0, 1, marker=_arrowhead("up"), transform=ax.get_xaxis_transform(), **common)

    _place_tick_labels(ax, spec, x0, y0)

    text = dict(textcoords="offset points", annotation_clip=False, zorder=Z_AXES, color=style.INK)
    ax.annotate("$x$", (1, y0), xycoords=ax.get_yaxis_transform(), xytext=(4, 0),
                ha="left", va="center", **text)
    ax.annotate("$y$", (x0, 1), xycoords=ax.get_xaxis_transform(), xytext=(0, 4),
                ha="center", va="bottom", **text)


# Where a tick label may go, in order of preference: (offset in pt, ha, va).
_G = style.TICK_LENGTH / 2 + style.TICK_LABEL_GAP
_S = style.TICK_LABEL_SHIFT
X_TICK_PLACES = [
    ((0, -_G), "center", "top"),
    ((_S, -_G), "left", "top"),
    ((-_S, -_G), "right", "top"),
    ((0, _G), "center", "bottom"),
    ((_S, _G), "left", "bottom"),
    ((-_S, _G), "right", "bottom"),
]
Y_TICK_PLACES = [
    ((-_G, 0), "right", "center"),
    ((-_G, _S), "right", "bottom"),
    ((-_G, -_S), "right", "top"),
    ((_G, 0), "left", "center"),
]


def _ink_paths(ax):
    """Everything drawn so far, as (display-space path, filled) pairs."""
    out = []
    for line in ax.lines:
        xy = line.get_transform().transform(line.get_xydata())
        xy = xy[np.isfinite(xy).all(axis=1)]
        if line.get_marker() not in (None, "None", "", " "):
            r = line.get_markersize() / 72 * ax.figure.dpi / 2
            for px, py in xy:  # a marker counts as a small filled square
                out.append((MPath.unit_rectangle().transformed(
                    Affine2D().scale(2 * r).translate(px - r, py - r)), True))
        elif len(xy) >= 2:
            out.append((MPath(xy), False))
    for coll in ax.collections:
        tr = coll.get_transform()
        out.extend((tr.transform_path(path), True) for path in coll.get_paths())
    for patch in ax.patches:
        out.append((patch.get_transform().transform_path(patch.get_path()), True))
    return out


def _place_tick_labels(ax, spec: Spec, x0: float, y0: float) -> None:
    renderer = FigureCanvasAgg(ax.figure).get_renderer()
    obstacles = _ink_paths(ax)
    margin = style.TICK_LABEL_MARGIN / 72 * ax.figure.dpi

    def place(text, xy, places):
        ann = ax.annotate(text, xy, xytext=places[0][0], textcoords="offset points",
                          ha=places[0][1], va=places[0][2], annotation_clip=False,
                          zorder=Z_AXES, color=style.INK)
        for offset, ha, va in places:
            ann.set_position(offset)
            ann.set_ha(ha)
            ann.set_va(va)
            box = ann.get_window_extent(renderer).expanded(1, 1).padded(margin)
            if not any(path.intersects_bbox(box, filled=filled) for path, filled in obstacles):
                return
        # Nothing is clear: fall back to the preferred place.
        ann.set_position(places[0][0])
        ann.set_ha(places[0][1])
        ann.set_va(places[0][2])

    for v, label in spec.xticks:
        place(_tick_label(v, label), (v, y0), X_TICK_PLACES)
    for v, label in spec.yticks:
        place(_tick_label(v, label), (x0, v), Y_TICK_PLACES)


def _draw_item(ax, item, spec: Spec) -> None:
    xmin, xmax, _, _ = spec.window

    if isinstance(item, ShadeUnder):
        xs, ys = _sample(item.f, item.a, item.b)
        if not item.signed:
            ax.fill_between(xs, ys, 0, zorder=Z_SHADE, **style.shade_kwargs())
            return
        pos, neg = ys >= 0, ys <= 0
        ax.fill_between(xs, ys, 0, where=pos, interpolate=True, zorder=Z_SHADE, **style.shade_kwargs())
        ax.fill_between(xs, ys, 0, where=neg, interpolate=True, zorder=Z_SHADE, **style.shade_kwargs())
        ax.fill_between(xs, ys, 0, where=neg, interpolate=True, zorder=Z_SHADE, **style.hatch_kwargs())

    elif isinstance(item, ShadeBetween):
        xs, ys = _sample(item.f, item.a, item.b)
        _, zs = _sample(item.g, item.a, item.b)
        ax.fill_between(xs, ys, zs, zorder=Z_SHADE, **style.shade_kwargs())

    elif isinstance(item, Riemann):
        lefts, width, heights = riemann_heights(item.f, item.a, item.b, item.n, item.rule)
        for left, height in zip(lefts, heights):
            if np.isfinite(height):
                ax.add_patch(Rectangle((left, 0), width, height, zorder=Z_SHADE, **style.rect_kwargs()))

    elif isinstance(item, Curve):
        a = xmin if item.a is None else item.a
        b = xmax if item.b is None else item.b
        xs, ys = _sample(item.f, a, b)
        ax.plot(xs, ys, zorder=Z_CURVE, **style.line_kwargs("curve", item.dashed))

    elif isinstance(item, Line):
        (x1, y1), (x2, y2) = item.p, item.q
        ax.plot([x1, x2], [y1, y2], zorder=Z_CURVE, **style.line_kwargs("line", item.dashed))

    elif isinstance(item, Point):
        face = style.PAPER if item.open else style.INK
        ax.plot(*item.p, marker="o", linestyle="none", markersize=2 * style.POINT_RADIUS,
                markerfacecolor=face, markeredgecolor=style.INK,
                markeredgewidth=style.POINT_EDGE_LW if item.open else 0,
                clip_on=False, zorder=Z_TOP)

    elif isinstance(item, Label):
        d = style.LABEL_OFFSET
        offset, ha, va = {
            "above": ((0, d), "center", "bottom"),
            "below": ((0, -d), "center", "top"),
            "left": ((-d, 0), "right", "center"),
            "right": ((d, 0), "left", "center"),
        }[item.where]
        ax.annotate(item.text, item.p, xytext=offset, textcoords="offset points",
                    ha=ha, va=va, annotation_clip=False, zorder=Z_TOP, color=style.INK)

    else:  # pragma: no cover - the parser only produces the types above
        raise TypeError(f"unknown item {item!r}")


def render(spec: Spec) -> bytes:
    """Render a spec to SVG bytes. Deterministic for a given spec."""
    with matplotlib.rc_context(style.RCPARAMS):
        fig = Figure(figsize=spec.size)
        ax = fig.add_axes((0, 0, 1, 1))
        xmin, xmax, ymin, ymax = spec.window
        ax.set_xlim(xmin, xmax)
        ax.set_ylim(ymin, ymax)
        ax.patch.set_visible(False)

        for item in spec.items:
            _draw_item(ax, item, spec)

        if spec.axes:
            _draw_axes(ax, spec)
        else:
            ax.set_axis_off()

        buf = io.BytesIO()
        fig.savefig(buf, **style.SAVE_KWARGS)
    return buf.getvalue()
