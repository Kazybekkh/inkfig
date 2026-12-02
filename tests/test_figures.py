"""Graph-theory, geometry, parametric and 3D figures."""

import numpy as np
import pytest

from inkfig.cli import main
from inkfig.expr import Expr, ExprError
from inkfig.graph import node_text
from inkfig.render import fit_window, render
from inkfig.spec import Edge, Node, Parametric, Polygon, SpecError, Surface, parse

# --- Expressions in other variables ----------------------------------------


def test_two_variable_expression():
    f = Expr("x^2 - y^2", ("x", "y"))
    X, Y = np.meshgrid([0.0, 1.0, 2.0], [0.0, 3.0])
    np.testing.assert_allclose(f(X, Y), X**2 - Y**2)


@pytest.mark.parametrize("text, variables", [("y", ("x",)), ("x", ("t",)), ("t", ("u", "v"))])
def test_variables_are_limited_to_the_context(text, variables):
    with pytest.raises(ExprError, match="unknown name"):
        Expr(text, variables)


def test_unsafe_expressions_still_rejected_with_more_variables():
    for text in ["__import__('os')", "u.__class__", "(lambda: 1)()"]:
        with pytest.raises(ExprError):
            Expr(text, ("u", "v"))


# --- Graph theory ------------------------------------------------------------


def test_nodes_and_edges_parse():
    spec = parse(
        """
        node A at 0,0
        node v1 at 1,0 dot below
        node X at 2,0 "$X \\times Y$" plain
        edge A -> v1 "$3$" bend=20 swap
        edge v1 <-> X dashed
        edge A -- A "loop" right
        edges A--X X->A
        """
    )
    nodes = [i for i in spec.items if isinstance(i, Node)]
    edges = [i for i in spec.items if isinstance(i, Edge)]
    assert [n.shape for n in nodes] == ["circle", "dot", "plain"]
    assert nodes[1].where == "below"
    assert edges[0] == Edge("A", "v1", "->", "$3$", 20.0, swap=True)
    assert edges[1].kind == "<->" and edges[1].dashed
    assert edges[2].loop == "right"
    assert [(e.a, e.kind, e.b) for e in edges[3:]] == [("A", "--", "X"), ("X", "->", "A")]
    assert not spec.show_axes and spec.equal_aspect  # no window: fitted, no axes


def test_nodes_around_a_circle():
    spec = parse("nodes a b c d around 1,1 r=2 dot")
    points = [n.p for n in spec.items]
    np.testing.assert_allclose(points, [(1, 3), (-1, 1), (1, -1), (3, 1)], atol=1e-12)


def test_edge_to_unknown_node_reports_its_line():
    with pytest.raises(SpecError) as info:
        parse("node A at 0,0\n\nedge A -> B\n", "g.ink")
    assert info.value.lineno == 3 and "'B'" in str(info.value)


def test_duplicate_node_is_rejected():
    with pytest.raises(SpecError, match="already defined on line 1"):
        parse("node A at 0,0\nnode A at 1,1\n")


@pytest.mark.parametrize("name, text", [("A", "$A$"), ("v1", "$v_{1}$"), ("x12'", "$x_{12}'$")])
def test_node_names_become_maths(name, text):
    assert node_text(Node(name, (0, 0))) == text


# --- Geometry and parametric curves ----------------------------------------


def test_polar_and_parametric_curves():
    spec = parse(
        "curve r = 1 + cos(t) for t 0..2*pi\n"
        "curve x = cos(t), y = sin(t) for t 0..pi dashed\n"
    )
    polar, circle = spec.items
    assert isinstance(polar, Parametric) and isinstance(circle, Parametric)
    assert circle.dashed and circle.fz is None
    t = np.array([0.0, np.pi / 2, np.pi])
    np.testing.assert_allclose(polar.fx(t), (1 + np.cos(t)) * np.cos(t), atol=1e-12)


def test_fitted_window_covers_shapes():
    spec = parse("circle 0,0 r=1\npolygon 0,0 3,0 3,2\n")
    xmin, xmax, ymin, ymax = fit_window(spec)
    assert xmin < -1 and xmax > 3 and ymin < -1 and ymax > 1


def test_polygon_needs_three_points():
    with pytest.raises(SpecError, match="polygon"):
        parse("polygon 0,0 1,1\n")


def test_curve_without_window_needs_a_range():
    with pytest.raises(SpecError) as info:
        parse("point 0,0\ncurve y = x\n")
    assert info.value.lineno == 2 and "from A to B" in str(info.value)


# --- 3D ---------------------------------------------------------------------


def test_a_z_range_makes_a_3d_figure():
    spec = parse(
        """
        window x -1..1 y -1..1 z 0..2
        view elev=30 azim=-45
        surface z = x^2 + y^2 mesh=10
        surface x = cos(u), y = sin(u), z = v for u 0..2*pi v 0..1
        curve x = cos(t), y = sin(t), z = t for t 0..1
        polygon 0,0,0 1,0,0 0,1,0 filled
        point 0,0,1
        """
    )
    assert spec.is3d and spec.view == (30, -45) and spec.show_axes
    graph_surface, cylinder = spec.items[:2]
    assert isinstance(graph_surface, Surface) and graph_surface.fx is None
    assert graph_surface.mesh == 10
    assert cylinder.u == pytest.approx((0, 2 * np.pi))
    assert isinstance(spec.items[3], Polygon)


@pytest.mark.parametrize(
    "line, message",
    [
        ("riemann left n=4 of x on 0..1", "only available in 2D"),
        ("node A at 0,0,0", "only available in 2D"),
        ("point 1,2", "need 3 coordinates"),
        ("curve x = t, y = t for t 0..1", "needs x, y and z"),
    ],
)
def test_2d_commands_are_rejected_in_3d(line, message):
    with pytest.raises(SpecError, match=message) as info:
        parse(f"window x 0..1 y 0..1 z 0..1\n{line}\n")
    assert info.value.lineno == 2


def test_3d_commands_are_rejected_in_2d():
    with pytest.raises(SpecError, match="needs a 3D figure") as info:
        parse("window x 0..1 y 0..1\nsurface z = x*y\n")
    assert info.value.lineno == 2


def test_surface_expression_cannot_use_t():
    with pytest.raises(SpecError, match="unknown name 't'"):
        parse("window x 0..1 y 0..1 z 0..1\nsurface z = t\n")


def test_3d_render_is_deterministic_and_has_no_text():
    spec = parse("window x -1..1 y -1..1 z -1..1\nsurface z = x*y mesh=6\nlabel \"$P$\" at 0,0,0\n")
    first, second = render(spec), render(spec)
    assert first == second
    assert b"<text" not in first


def test_bad_3d_spec_writes_no_svg(tmp_path):
    spec = tmp_path / "bad.ink"
    spec.write_text("window x 0..1 y 0..1 z 0..1\nsurface z = open('f')\n")
    assert main(["build", str(spec)]) == 1
    assert not (tmp_path / "bad.svg").exists()
