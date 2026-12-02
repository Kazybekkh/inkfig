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


def line_kwargs(kind: str = "curve", dashed: bool = False) -> dict:
    lw = {"curve": CURVE_LW, "line": CURVE_LW}[kind]
    kw = {"color": INK, "linewidth": lw, "solid_capstyle": "round"}
    if dashed:
        kw.update(linewidth=DASHED_LW, linestyle=(0, DASHES), dash_capstyle="butt")
    return kw
