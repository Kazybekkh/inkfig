import pytest

from inkfig.expr import Expr
from inkfig.render import riemann_heights, riemann_sum

SQUARE = Expr("x^2")


@pytest.mark.parametrize(
    "rule, n, expected",
    [
        ("left", 4, 1.75),
        ("right", 4, 3.75),
        ("mid", 4, 2.625),
        ("left", 32, 2.54296875),
        ("left", 1000, 2.662668),
    ],
)
def test_riemann_sums_of_x_squared(rule, n, expected):
    assert riemann_sum(SQUARE, 0, 2, n, rule) == pytest.approx(expected, abs=1e-12)


def test_riemann_heights_are_sample_values():
    lefts, width, heights = riemann_heights(SQUARE, 0, 2, 4, "left")
    assert width == 0.5
    assert list(lefts) == [0, 0.5, 1, 1.5]
    assert list(heights) == [0, 0.25, 1, 2.25]
