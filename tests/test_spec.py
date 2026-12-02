import pytest

from inkfig.cli import main
from inkfig.spec import Curve, Label, Riemann, ShadeUnder, SpecError, parse


def test_unknown_command_reports_line_number():
    text = "# comment\n\nwindow x 0..1 y 0..1\nplot y = x\n"
    with pytest.raises(SpecError) as info:
        parse(text, "demo.ink")
    assert info.value.lineno == 4
    assert str(info.value).startswith("demo.ink:4:")
    assert "plot" in str(info.value)


def test_unknown_command_writes_no_svg(tmp_path, capsys):
    spec = tmp_path / "demo.ink"
    spec.write_text("window x 0..1 y 0..1\ncurve y = x\nwibble 3\n")
    assert main(["build", str(spec)]) == 1
    assert not (tmp_path / "demo.svg").exists()
    assert "demo.ink:3" in capsys.readouterr().err


@pytest.mark.parametrize(
    "line",
    [
        "window x 0..1",
        "window x 1..0 y 0..1",
        "size 3",
        "riemann left n=0 of x on 0..1",
        "riemann sideways n=4 of x on 0..1",
        'label "A" at 1',
        'label "A at 1,1',
        'label "A" at 1,1 diagonal',
        "curve y = ",
        "shade under x from 1 to 0",
        "axes maybe",
        "point 1,2 closed",
    ],
)
def test_bad_lines_report_their_line(line):
    with pytest.raises(SpecError) as info:
        parse(f"window x 0..1 y 0..1\n{line}\n" if not line.startswith("window") else line)
    assert info.value.lineno in (1, 2)


def test_window_is_required():
    with pytest.raises(SpecError, match="window"):
        parse("curve y = x\n")


def test_full_spec_parses():
    spec = parse(
        """
        size 3 2   # inches
        window  x 0..2*pi  y -1.2..1.2
        ticks   x pi/2:"$\\frac{\\pi}{2}$" pi 2*pi:"$2\\pi$"
        curve   y = sin(x) from 0 to 2*pi dashed
        shade   under sin(x) from 0 to 2*pi signed
        shade   between x and x^2 from 0 to 1
        riemann mid n=8 of x^2 on 0..2
        line    0,0 to 1,1 dashed
        point   1,1 open
        label   "$y = x^2$ # not a comment" at 1.6,3.7 right
        """
    )
    assert spec.size == (3, 2)
    assert spec.window[1] == pytest.approx(6.283185307179586)
    assert spec.xticks[0][1] == "$\\frac{\\pi}{2}$"
    assert spec.xticks[1][1] is None
    curve = spec.items[0]
    assert isinstance(curve, Curve) and curve.dashed and curve.b == pytest.approx(6.2831853)
    assert isinstance(spec.items[1], ShadeUnder) and spec.items[1].signed
    assert isinstance(spec.items[3], Riemann) and spec.items[3].rule == "mid"
    label = spec.items[-1]
    assert isinstance(label, Label)
    assert label.text == "$y = x^2$ # not a comment"
    assert label.where == "right"
