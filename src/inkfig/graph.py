"""Graph-theory diagrams: nodes and edges.

Edges are matplotlib FancyArrowPatches between node centres, shortened in
points so they stop just outside each node. Because the shortening is in
points, it does not depend on the window or the figure size.
"""

from __future__ import annotations

import math
import re

import numpy as np
from matplotlib.patches import FancyArrowPatch
from matplotlib.path import Path as MPath
from matplotlib.transforms import Affine2D, ScaledTranslation

from . import style
from .spec import Edge, Node

Z_EDGE, Z_NODE, Z_NODE_TEXT = 2, 4, 4.5

LOOP_ANGLES = {"above": 90, "below": 270, "left": 180, "right": 0}


def points_transform(ax, x: float, y: float):
    """A transform from points to display space, with its origin at data (x, y)."""
    fig = ax.figure
    return Affine2D().scale(1 / 72) + fig.dpi_scale_trans + ScaledTranslation(x, y, ax.transData)


def align_for(dx: float, dy: float) -> tuple[str, str]:
    """Text alignment for a label placed in direction (dx, dy) from its anchor."""
    n = math.hypot(dx, dy) or 1.0
    dx, dy = dx / n, dy / n
    ha = "left" if dx > 0.35 else "right" if dx < -0.35 else "center"
    va = "bottom" if dy > 0.35 else "top" if dy < -0.35 else "center"
    return ha, va


def node_text(node: Node) -> str:
    """The label shown for a node: its text, or its name set as maths (v1 -> v_1)."""
    if node.text is not None:
        return node.text
    if m := re.fullmatch(r"([A-Za-z]+)(\d+)('*)", node.name):
        return f"${m[1]}_{{{m[2]}}}{m[3]}$"
    return f"${node.name}$"


class _Shape:
    """How far an edge must stop from a node centre, in points, by direction."""

    def __init__(self, shape: str, radius: float, half_w: float, half_h: float):
        self.shape, self.radius, self.half_w, self.half_h = shape, radius, half_w, half_h

    def reach(self, ux: float, uy: float) -> float:
        if self.shape == "plain":  # stop at the edge of the text's box
            tx = self.half_w / abs(ux) if abs(ux) > 1e-9 else math.inf
            ty = self.half_h / abs(uy) if abs(uy) > 1e-9 else math.inf
            return min(tx, ty) + style.EDGE_GAP
        return self.radius + style.EDGE_GAP


def draw(ax, renderer, nodes: list[Node], edges: list[Edge]) -> None:
    if not nodes:
        return
    px_to_pt = 72 / ax.figure.dpi

    # Draw labels first, so they can be measured and circles sized to fit.
    texts = {}
    for node in nodes:
        if node.shape == "dot":
            continue
        texts[node.name] = ax.text(*node.p, node_text(node), ha="center", va="center",
                                   color=style.INK, zorder=Z_NODE_TEXT, clip_on=False)
    sizes = {name: t.get_window_extent(renderer) for name, t in texts.items()}
    circle_r = style.NODE_RADIUS
    for node in nodes:
        if node.shape == "circle":
            box = sizes[node.name]
            circle_r = max(circle_r, math.hypot(box.width, box.height) * px_to_pt / 2 + 1.5)

    shapes = {}
    for node in nodes:
        if node.shape == "circle":
            ax.plot(*node.p, marker="o", markersize=2 * circle_r, markerfacecolor=style.PAPER,
                    markeredgecolor=style.INK, markeredgewidth=style.NODE_LW,
                    linestyle="none", clip_on=False, zorder=Z_NODE)
            shapes[node.name] = _Shape("circle", circle_r, 0, 0)
        elif node.shape == "dot":
            r = style.NODE_DOT_RADIUS
            ax.plot(*node.p, marker="o", markersize=2 * r, color=style.INK, markeredgewidth=0,
                    linestyle="none", clip_on=False, zorder=Z_NODE)
            shapes[node.name] = _Shape("dot", r, 0, 0)
            if node_text(node) == "":
                continue
            dx, dy = style.label_offset(node.where, r + style.LABEL_OFFSET)
            ha, va = align_for(dx, dy)
            ax.annotate(node_text(node), node.p, xytext=(dx, dy), textcoords="offset points",
                        ha=ha, va=va, color=style.INK, annotation_clip=False, zorder=Z_NODE_TEXT)
        else:
            box = sizes[node.name]
            shapes[node.name] = _Shape("plain", 0, box.width * px_to_pt / 2 + 1,
                                       box.height * px_to_pt / 2 + 1)

    where = {node.name: node for node in nodes}
    for edge in edges:
        a, b = where[edge.a], where[edge.b]
        if edge.a == edge.b:
            _draw_loop(ax, edge, a, shapes[a.name])
        else:
            _draw_edge(ax, edge, a, b, shapes[a.name], shapes[b.name])


def _edge_kwargs(edge: Edge) -> dict:
    kw = dict(arrowstyle=style.arrowstyle(edge.kind), mutation_scale=style.HEAD_LENGTH,
              color=style.INK, linewidth=style.EDGE_LW, zorder=Z_EDGE, clip_on=False,
              joinstyle="miter", capstyle="butt")
    if edge.dashed:
        kw["linestyle"] = (0, style.DASHES)
    return kw


def _draw_edge(ax, edge: Edge, a: Node, b: Node, sa: _Shape, sb: _Shape) -> None:
    to_display = ax.transData.transform
    p0, p2 = to_display(a.p), to_display(b.p)
    d = p2 - p0
    # matplotlib's arc3 puts the Bezier control point at mid + rad * (dy, -dx),
    # which is to the right of a -> b for rad > 0; positive bend means left.
    rad = -math.tan(math.radians(edge.bend)) / 2
    c = (p0 + p2) / 2 + rad * np.array([d[1], -d[0]])

    def unit(v):
        n = np.hypot(*v)
        return v / n if n else np.array([1.0, 0.0])

    ua, ub = unit(c - p0), unit(c - p2)
    ax.add_patch(FancyArrowPatch(
        a.p, b.p, connectionstyle=f"arc3,rad={rad:.6f}",
        shrinkA=sa.reach(*ua), shrinkB=sb.reach(*ub), **_edge_kwargs(edge),
    ))

    if edge.text is not None:
        mid = (p0 + 2 * c + p2) / 4  # the curve's midpoint
        left = unit(np.array([-d[1], d[0]]))
        side = left if rad <= 0 else -left  # the side the edge bulges to
        if edge.swap:
            side = -side
        offset = side * style.EDGE_LABEL_OFFSET
        ha, va = align_for(*side)
        anchor = ax.transData.inverted().transform(mid)
        ax.annotate(edge.text, anchor, xytext=tuple(offset), textcoords="offset points",
                    ha=ha, va=va, color=style.INK, annotation_clip=False, zorder=Z_NODE_TEXT)


def _draw_loop(ax, edge: Edge, node: Node, shape: _Shape) -> None:
    """A self-loop: a teardrop leaving and re-entering the node on one side."""
    angle = math.radians(LOOP_ANGLES[edge.loop])

    def at(radius, theta):
        return (radius * math.cos(theta), radius * math.sin(theta))

    spread, flare = math.radians(28), math.radians(42)
    r0 = shape.reach(math.cos(angle), math.sin(angle)) - style.EDGE_GAP + 0.5
    r1 = r0 + style.LOOP_SIZE * 1.35
    verts = [at(r0, angle - spread), at(r1, angle - flare), at(r1, angle + flare),
             at(r0, angle + spread)]
    path = MPath(verts, [MPath.MOVETO, MPath.CURVE4, MPath.CURVE4, MPath.CURVE4])
    ax.add_patch(FancyArrowPatch(path=path, transform=points_transform(ax, *node.p),
                                 **_edge_kwargs(edge)))

    if edge.text is not None:
        tip = (np.array(verts[0]) + 3 * np.array(verts[1]) + 3 * np.array(verts[2])
               + np.array(verts[3])) / 8
        ux, uy = math.cos(angle), math.sin(angle)
        offset = tip + style.EDGE_LABEL_OFFSET * np.array([ux, uy])
        ha, va = align_for(ux, uy)
        ax.annotate(edge.text, node.p, xytext=tuple(offset), textcoords="offset points",
                    ha=ha, va=va, color=style.INK, annotation_clip=False, zorder=Z_NODE_TEXT)
