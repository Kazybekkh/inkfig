"""The fixed visual style: black ink on a transparent background.

Everything that controls how a figure looks lives here, so the rest of the
code never hard-codes a colour, a line width or a font.
"""

INK = "#000000"

# Shading: a light wash of ink. The "negative" variant adds diagonal hatching
# so it reads without colour.
SHADE_ALPHA = 0.12
HATCH = "////"
HATCH_LINEWIDTH = 0.4  # pt

# Line widths (pt) and dash pattern.
CURVE_LW = 1.4
AXES_LW = 0.8
RECT_LW = 0.6
DASHED_LW = 0.8
DASHES = (4, 3)

POINT_RADIUS = 2.2  # pt
POINT_EDGE_LW = 1.0  # outline of an open point
# An open point is filled with paper colour so a curve through it is hidden.
PAPER = "#ffffff"
FONT_SIZE = 11  # pt
DEFAULT_SIZE = (4.5, 2.8)  # inches

# Axes arrowheads, in points.
ARROW_LENGTH = 6.0
ARROW_WIDTH = 4.0

# Distance (pt) between a label and its anchor point.
LABEL_OFFSET = 4.0

# Ticks: mark length, gap from the mark's end to its label, sideways shift
# when a label steps aside from a curve, and the clearance a label needs.
TICK_LENGTH = 4.0
TICK_LABEL_GAP = 2.0
TICK_LABEL_SHIFT = 2.5
TICK_LABEL_MARGIN = 1.0

# Padding around the content when a 2D spec has no window, as a fraction of
# the content's larger side.
FIT_PADDING = 0.06

# Geometry: angle marks (pt).
ANGLE_RADIUS = 12.0
RIGHT_ANGLE_SIZE = 7.0
SHAPE_LW = 1.1  # circles and polygons

# Vectors (the `arrow` command) and graph edges: arrowhead size in pt.
VECTOR_LW = 1.1
HEAD_LENGTH = 6.0
HEAD_WIDTH = 4.0

# Graph theory diagrams.
NODE_RADIUS = 8.0  # pt; grows to fit the widest label
NODE_LW = 0.9
NODE_DOT_RADIUS = 2.4
EDGE_LW = 0.9
EDGE_GAP = 1.5  # pt between an edge's end and its node
LOOP_SIZE = 26.0  # pt that a self-loop reaches out from its node
EDGE_LABEL_OFFSET = 3.0

# 3D figures: default view (elevation, azimuth in degrees), surface mesh
# (cells per side), mesh line width, and the grey range of the shading.
VIEW_3D = (22.0, 35.0)
SURFACE_MESH = 24
SURFACE_LW = 0.35
SURFACE_GREY = (0.70, 0.97)  # darkest and lightest face
BOX_ASPECT_3D = (1.0, 1.0, 0.8)  # unless `aspect equal`
AXIS_OVERHANG_3D = 0.18  # axis arrows run this far past the window (fraction of span)

SAVE_KWARGS = {
    "format": "svg",
    "bbox_inches": "tight",
    "pad_inches": 0.05,
    "transparent": True,
    "metadata": {"Date": None},
}

RCPARAMS = {
    "font.family": "serif",
    "font.serif": ["cmr10"],
    "mathtext.fontset": "cm",
    "axes.formatter.use_mathtext": True,
    "axes.unicode_minus": True,
    "font.size": FONT_SIZE,
    "text.usetex": False,
    "text.color": INK,
    "axes.edgecolor": INK,
    "axes.labelcolor": INK,
    "xtick.color": INK,
    "ytick.color": INK,
    "xtick.labelsize": FONT_SIZE,
    "ytick.labelsize": FONT_SIZE,
    "lines.scale_dashes": False,  # dash lengths in pt, not multiples of line width
    "hatch.color": INK,
    "hatch.linewidth": HATCH_LINEWIDTH,
    "svg.fonttype": "path",
    "svg.hashsalt": "inkfig",
    "savefig.transparent": True,
    "figure.facecolor": "none",
    "axes.facecolor": "none",
}


def shade_kwargs() -> dict:
    """Keyword arguments for a light shaded region (fill_between)."""
    return {"facecolor": INK, "alpha": SHADE_ALPHA, "linewidth": 0, "edgecolor": "none"}


def hatch_kwargs() -> dict:
    """The hatching layer of negative shading.

    Drawn as a separate, fully opaque layer on top of the light fill, because
    alpha on the fill would fade the hatch lines too.
    """
    return {"facecolor": "none", "edgecolor": INK, "hatch": HATCH, "linewidth": 0}


def rect_kwargs() -> dict:
    return {"facecolor": (0, 0, 0, SHADE_ALPHA), "edgecolor": INK, "linewidth": RECT_LW}


def line_kwargs(lw: float = CURVE_LW, dashed: bool = False) -> dict:
    """Keyword arguments for a drawn line (Line2D)."""
    kw = {"color": INK, "linewidth": lw, "solid_capstyle": "round"}
    if dashed:
        kw.update(linewidth=DASHED_LW, linestyle=(0, DASHES), dash_capstyle="butt")
    return kw


def outline_kwargs(lw: float, dashed: bool = False, filled: bool = False) -> dict:
    """Keyword arguments for an outlined patch (circle, polygon, arrow)."""
    face = (0, 0, 0, SHADE_ALPHA) if filled else "none"
    kw = {"edgecolor": INK, "facecolor": face, "linewidth": lw, "joinstyle": "round"}
    if dashed:
        kw.update(linewidth=DASHED_LW, linestyle=(0, DASHES))
    return kw


def arrowstyle(kind: str = "->") -> str:
    """A matplotlib arrowstyle for an edge kind: --, ->, <- or <->.

    Use with ``mutation_scale=HEAD_LENGTH``, so the head length is HEAD_LENGTH pt.
    """
    base = {"--": "-", "->": "-|>", "<-": "<|-", "<->": "<|-|>"}[kind]
    if base == "-":
        return base
    return f"{base},head_length=1,head_width={HEAD_WIDTH / 2 / HEAD_LENGTH:.4f}"


def vector_kwargs(dashed: bool = False, lw: float = VECTOR_LW) -> dict:
    """Keyword arguments for a FancyArrowPatch drawn as a vector."""
    kw = {"arrowstyle": arrowstyle("->"), "mutation_scale": HEAD_LENGTH, "color": INK,
          "linewidth": lw, "joinstyle": "miter", "capstyle": "butt"}
    if dashed:
        kw.update(linewidth=DASHED_LW, linestyle=(0, DASHES))
    return kw


def label_offset(where: str, distance: float = LABEL_OFFSET) -> tuple[float, float]:
    """Offset in points for a label placed above, below, left or right of its anchor."""
    return {"above": (0, distance), "below": (0, -distance),
            "left": (-distance, 0), "right": (distance, 0)}[where]
