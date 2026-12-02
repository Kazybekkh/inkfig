import numpy as np
import pytest

from inkfig.cli import main
from inkfig.expr import Expr, ExprError, number

UNSAFE = [
    "__import__('os')",
    "x.__class__",
    "open('f')",
    "(lambda: 1)()",
    "[1,2]",
    "x if x else 1",
    "sin(x=1)",
    "sin(*[x])",
    "True",
    "'abc'",
    "x < 1",
    "x // 2",
    "x % 2",
    "f(x)",
    "sin",
]


@pytest.mark.parametrize("text", UNSAFE)
def test_unsafe_expressions_are_rejected(text):
    with pytest.raises(ExprError):
        Expr(text)


@pytest.mark.parametrize("text", UNSAFE[:6])
def test_unsafe_expression_in_spec_writes_no_svg(tmp_path, capsys, text):
    spec = tmp_path / "bad.ink"
    spec.write_text(f"window x 0..1 y 0..1\ncurve y = {text}\n")
    assert main(["build", str(spec)]) == 1
    assert not (tmp_path / "bad.svg").exists()
    assert "bad.ink:2" in capsys.readouterr().err


def test_allowed_expression_matches_numpy():
    f = Expr("2*sin(x)^2 + sqrt(abs(x))")
    xs = np.array([-3.0, -0.5, 0.0, 0.7, 1.0, 2.5, 10.0])
    expected = 2 * np.sin(xs) ** 2 + np.sqrt(np.abs(xs))
    np.testing.assert_allclose(f(xs), expected, rtol=0, atol=1e-15)
    for x in xs:
        assert f(x) == pytest.approx(2 * np.sin(x) ** 2 + np.sqrt(abs(x)))


def test_constants_and_unary_minus():
    assert number("2*pi") == pytest.approx(2 * np.pi)
    assert number("-pi/2") == pytest.approx(-np.pi / 2)
    assert number("e^2") == pytest.approx(np.e**2)


def test_constant_expression_broadcasts_over_arrays():
    assert Expr("3")(np.zeros(5)).shape == (5,)


def test_number_must_not_depend_on_x():
    with pytest.raises(ExprError):
        number("x + 1")
