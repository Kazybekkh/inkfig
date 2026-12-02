"""3D figures: surfaces, space curves, vectors, points and labels.

The look follows the 2D style: an orthographic view, no box, panes or grid,
and three axis arrows through the origin. Surfaces are a mesh of black lines
over opaque light-grey faces, shaded by how much each face turns towards a
light, so hidden parts of the mesh stay hidden and the shape reads without
colour.

All surfaces in a figure go into a single polygon collection. matplotlib
sorts polygons by depth only within one collection, so this keeps
intersecting surfaces (a plane through a sphere, say) mostly right.
Curves, lines, axes, points and labels are drawn on top in a fixed order.
"""

from __future__ import annotations

import math

import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.patches import FancyArrowPatch
from matplotlib.text import Annotation
from matplotlib.transforms import Bbox
from mpl_toolkits.mplot3d import proj3d  # also registers the "3d" projection
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

from . import style
from .graph import align_for
from .render import finite, sample_parametric
from .spec import Arrow, Label, Line, Parametric, Point, Polygon, Spec, Surface

Z_SURFACE, Z_FACE, Z_CURVE, Z_AXES, Z_TOP = 1, 1.5, 2, 3, 4


class Arrow3D(FancyArrowPatch):
    """A 2D arrow between two 3D points, re-projected whenever the figure is drawn."""

    def __init__(self, p, q, **kwargs):
        kwargs.setdefault("clip_on", False)
        super().__init__((0, 0), (0, 0), **kwargs)
        self._ends = np.array([p, q], dtype=float).T

    def do_3d_projection(self, renderer=None):
        xs, ys, zs = proj3d.proj_transform(*self._ends, self.axes.M)
        self.set_positions((xs[0], ys[0]), (xs[1], ys[1]))
        return float(np.min(zs))


class Annotation3D(Annotation):
    """Text anchored at a 3D point, with an offset in points like a 2D label."""

    def __init__(self, text, xyz, **kwargs):
        kwargs.setdefault("xytext", (0, 0))
        kwargs.setdefault("textcoords", "offset points")
        kwargs.setdefault("clip_on", False)
        super().__init__(text, xy=(0, 0), **kwargs)
        self._xyz = tuple(float(v) for v in xyz)

    def draw(self, renderer):
        x, y, _ = proj3d.proj_transform(*self._xyz, self.axes.M)
        self.xy = (float(x), float(y))
        super().draw(renderer)


# --- Surfaces -------------------------------------------------------------


def surface_grid(item: Surface, window, zrange):
    """Sample a surface on a (mesh+1) x (mesh+1) grid: arrays X, Y, Z."""
    n = item.mesh + 1
    if item.fx is None:  # z = f(x, y)
        xmin, xmax, ymin, ymax = window
        (a, b), (c, d) = item.u or (xmin, xmax), item.v or (ymin, ymax)
        X, Y = np.meshgrid(np.linspace(a, b, n), np.linspace(c, d, n))
        return X, Y, finite(item.fz(X, Y))
    U, V = np.meshgrid(np.linspace(*item.u, n), np.linspace(*item.v, n))
    return finite(item.fx(U, V)), finite(item.fy(U, V)), finite(item.fz(U, V))


def _quads(X, Y, Z, bounds):
    """The grid's cells as quadrilaterals, dropping any that leave the window."""
    P = np.stack([X, Y, Z], axis=-1)
    quads = np.stack([P[:-1, :-1], P[:-1, 1:], P[1:, 1:], P[1:, :-1]], axis=2).reshape(-1, 4, 3)
    lo, hi = bounds[:, 0], bounds[:, 1]
    tol = 1e-9 * (hi - lo)
    keep = np.isfinite(quads).all(axis=(1, 2))
    keep &= ((quads >= lo - tol) & (quads <= hi + tol)).all(axis=(1, 2))
    return quads[keep]


def _greys(quads, box_scale, view):
    """A grey for each face from how directly it faces a light near the viewer."""
    q = quads * box_scale  # shade in the shape as it appears, not in data units
    normals = np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1])
    lengths = np.linalg.norm(normals, axis=1, keepdims=True)
    normals = np.divide(normals, lengths, out=np.zeros_like(normals), where=lengths > 0)
    elev, azim = map(math.radians, view)
    # The light sits above and to the left of the viewer.
    le, la = elev + math.radians(35), azim - math.radians(40)
    light = np.array([math.cos(le) * math.cos(la), math.cos(le) * math.sin(la), math.sin(le)])
    intensity = np.abs(normals @ light)
    dark, bright = style.SURFACE_GREY
    g = dark + (bright - dark) * intensity
    return np.column_stack([g, g, g, np.ones_like(g)])


# --- Drawing --------------------------------------------------------------


def _bounds(spec: Spec):
    xmin, xmax, ymin, ymax = spec.window
    return np.array([[xmin, xmax], [ymin, ymax], list(spec.zrange)], dtype=float)


def _box_aspect(spec: Spec):
    spans = _bounds(spec) @ np.array([-1.0, 1.0])
    return tuple(spans) if spec.equal_aspect else style.BOX_ASPECT_3D


def _draw_axes(ax, bounds) -> None:
    origin = np.clip(0.0, bounds[:, 0], bounds[:, 1])
    for k, name in enumerate("xyz"):
        lo, hi = bounds[k]
        span = hi - lo
        start, end, tip = origin.copy(), origin.copy(), origin.copy()
        start[k], end[k] = lo, hi + style.AXIS_OVERHANG_3D * span
        tip[k] = hi + (style.AXIS_OVERHANG_3D + 0.07) * span
        ax.add_artist(Arrow3D(start, end, shrinkA=0, shrinkB=0, zorder=Z_AXES,
                              **style.vector_kwargs(lw=style.AXES_LW)))
        ax.add_artist(Annotation3D(f"${name}$", tip, ha="center", va="center",
                                   color=style.INK, annotation_clip=False, zorder=Z_AXES))


def _draw_item(ax, item) -> None:
    if isinstance(item, Parametric):
        xs, ys, zs = sample_parametric(item)
        ax.plot(xs, ys, zs, zorder=Z_CURVE, clip_on=False,
                **style.line_kwargs(style.CURVE_LW, item.dashed))
    elif isinstance(item, Line):
        xs, ys, zs = np.array([item.p, item.q]).T
        ax.plot(xs, ys, zs, zorder=Z_CURVE, clip_on=False,
                **style.line_kwargs(style.CURVE_LW, item.dashed))
    elif isinstance(item, Arrow):
        ax.add_artist(Arrow3D(item.p, item.q, shrinkA=0, shrinkB=0, zorder=Z_CURVE,
                              **style.vector_kwargs(item.dashed)))
    elif isinstance(item, Polygon):
        face = (0, 0, 0, style.SHADE_ALPHA) if item.filled else (0, 0, 0, 0)
        poly = Poly3DCollection([item.points], facecolors=[face], edgecolors=style.INK,
                                linewidths=style.DASHED_LW if item.dashed else style.SHAPE_LW,
                                linestyles=(0, style.DASHES) if item.dashed else "solid",
                                zorder=Z_FACE)
        poly.set_clip_on(False)
        ax.add_collection3d(poly)
    elif isinstance(item, Point):
        face = style.PAPER if item.open else style.INK
        ax.plot(*([c] for c in item.p), marker="o", linestyle="none",
                markersize=2 * style.POINT_RADIUS, markerfacecolor=face,
                markeredgecolor=style.INK, markeredgewidth=style.POINT_EDGE_LW if item.open else 0,
                zorder=Z_TOP, clip_on=False)
    elif isinstance(item, Label):
        offset = style.label_offset(item.where)
        ha, va = align_for(*offset)
        ax.add_artist(Annotation3D(item.text, item.p, xytext=offset, textcoords="offset points",
                                   ha=ha, va=va, color=style.INK, annotation_clip=False,
                                   zorder=Z_TOP))
    elif not isinstance(item, Surface):  # pragma: no cover - rejected by the parser
        raise TypeError(f"{type(item).__name__} cannot be drawn in 3D")


def _content_bbox(fig, ax) -> Bbox:
    """The tight box around everything drawn, in inches, plus padding.

    matplotlib's own "tight" box would include the whole (invisible) 3D axes,
    which leaves wide margins, so measure the drawn artists instead.
    """
    canvas = FigureCanvasAgg(fig)
    canvas.draw()
    renderer = canvas.get_renderer()
    boxes = []
    for coll in ax.collections:
        tr = coll.get_transform()
        boxes.extend(tr.transform_path(p).get_extents() for p in coll.get_paths() if len(p.vertices))
    for artist in [*ax.lines, *ax.patches, *ax.texts]:
        if artist.get_visible():
            boxes.append(artist.get_window_extent(renderer))
    boxes = [b for b in boxes if np.isfinite(b.extents).all() and b.width + b.height > 0]
    box = Bbox.union(boxes).transformed(fig.dpi_scale_trans.inverted())
    return box.padded(style.SAVE_KWARGS["pad_inches"])


def draw_3d(spec: Spec):
    """Draw a 3D spec. Returns the figure and the box (inches) to save."""
    fig = Figure(figsize=spec.size)
    ax = fig.add_axes((0, 0, 1, 1), projection="3d", computed_zorder=False)
    bounds = _bounds(spec)
    ax.set_xlim(*bounds[0])
    ax.set_ylim(*bounds[1])
    ax.set_zlim(*bounds[2])
    ax.set_proj_type("ortho")
    ax.view_init(elev=spec.view[0], azim=spec.view[1])
    box_aspect = np.array(_box_aspect(spec), dtype=float)
    ax.set_box_aspect(box_aspect)
    ax.set_axis_off()
    ax.patch.set_visible(False)

    surfaces = [i for i in spec.items if isinstance(i, Surface)]
    if surfaces:
        quads = np.concatenate([_quads(*surface_grid(s, spec.window, spec.zrange), bounds)
                                for s in surfaces])
        if len(quads):
            box_scale = box_aspect / (bounds @ np.array([-1.0, 1.0]))
            mesh = Poly3DCollection(
                quads, facecolors=_greys(quads, box_scale, spec.view), edgecolors=style.INK,
                linewidths=style.SURFACE_LW, zorder=Z_SURFACE,
            )
            mesh.set_clip_on(False)
            ax.add_collection3d(mesh)

    for item in spec.items:
        _draw_item(ax, item)
    if spec.show_axes:
        _draw_axes(ax, bounds)
    return fig, _content_bbox(fig, ax)
