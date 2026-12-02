import shutil
import xml.etree.ElementTree as ET

import pytest

from inkfig.cli import main

SVG_NS = "{http://www.w3.org/2000/svg}"
EXAMPLES = [
    "area", "left-n4", "convergence-n4", "convergence-n8", "convergence-n32", "signed-sin",
]


@pytest.fixture
def built(tmp_path, examples_dir):
    """Build every example twice, into two separate folders."""
    for run in ("a", "b"):
        assert main(["build", str(examples_dir), "--out", str(tmp_path / run)]) == 0
    return tmp_path


def test_all_examples_exist(examples_dir):
    for name in EXAMPLES:
        assert (examples_dir / f"{name}.ink").is_file()
        assert (examples_dir / f"{name}.svg").is_file()


def test_builds_are_byte_identical(built):
    for name in EXAMPLES:
        a = (built / "a" / f"{name}.svg").read_bytes()
        b = (built / "b" / f"{name}.svg").read_bytes()
        assert a == b, f"{name}.svg differs between builds"


def test_committed_examples_are_up_to_date(built, examples_dir):
    for name in EXAMPLES:
        assert (built / "a" / f"{name}.svg").read_bytes() == (examples_dir / f"{name}.svg").read_bytes()


@pytest.mark.parametrize("name", EXAMPLES)
def test_svg_sanity(built, name):
    root = ET.parse(built / "a" / f"{name}.svg").getroot()
    assert root.tag == f"{SVG_NS}svg"
    assert not list(root.iter(f"{SVG_NS}text")), "glyphs must be paths, not <text>"
    assert not list(root.iter("text"))


def test_default_output_is_next_to_spec(tmp_path, examples_dir):
    spec = tmp_path / "parabola.ink"
    shutil.copy(examples_dir / "area.ink", spec)
    assert main(["build", str(spec)]) == 0
    assert (tmp_path / "parabola.svg").is_file()
