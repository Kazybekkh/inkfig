# Task: build `inkfig`, a tiny text-to-SVG maker for textbook-style maths figures

## Goal
Build a small command-line tool that turns a short text file describing a maths figure into a plain, minimal SVG image, in the style of a printed calculus textbook. The SVGs will be embedded in Markdown notes that are published as a static website with Quartz (https://github.com/jackyzha0/quartz). The tool must not depend on Obsidian or any editor plugin: its only output is ordinary `.svg` files committed to the repository.

Repository: https://github.com/Kazybekkh/inkfig (this repo). Work on a new branch named `build-inkfig`, and open a pull request into `main` when done. Do not push to `main`, do not merge, and do not commit secrets or generated caches (`__pycache__`, `.venv`, `.pytest_cache`); add a `.gitignore` for them.

## Deliverables
1. A Python package with a `src/` layout (`src/inkfig/`), plus `pyproject.toml` at the repo root with the console script `inkfig = "inkfig.cli:main"`, runnable as
   `uv run inkfig build <spec files or folders> [--out DIR]`.
   Without `--out`, each SVG is written next to its spec, with the same name and a `.svg` extension.
   Declare dependencies in `pyproject.toml`: matplotlib >= 3.8 and numpy only. `pytest` is a dev dependency.
2. Example specs in `examples/`, with their rendered SVGs, reproducing the four figures listed under "Acceptance examples".
3. Tests in `tests/` (pytest).
4. Replace the root `README.md` with one covering: install, the spec language with one example per command, how to embed a figure in a note (`![[figures/parabola.svg]]` or `![](figures/parabola.svg)`), and the Quartz dark-mode CSS snippet below.

## Visual style (fixed; keep it all in one module, `src/inkfig/style.py`)
Minimal black ink on a transparent background, like a textbook page. No colour.
- Ink colour `#000000` for curves, axes, text, points and rectangle outlines.
- Shading: fill `#000000` at opacity 0.12. A second, "negative" shading uses the same light fill **plus** diagonal hatching (`////`, black, line width 0.4 pt), so it reads without colour.
- Line widths: curve 1.4 pt, axes 0.8 pt, rectangle edges 0.6 pt, dashed lines 0.8 pt with dash pattern (4, 3).
- Default figure size 4.5 × 2.8 in; the `size` command overrides it.
- Font: serif Computer Modern via matplotlib's bundled fonts. Set `font.family: serif`, `font.serif: [cmr10]`, `mathtext.fontset: cm`, `axes.formatter.use_mathtext: True` (gives correct minus signs with cmr10). Font size 11 pt. Do not require a LaTeX install, so leave `text.usetex` off.
- Axes are textbook style: two lines through the origin (or at the window edge if the origin is outside it), small arrowheads at the positive ends, and the axis names `$x$` and `$y$` next to the arrowheads. No box, no grid, no title. Ticks appear only when the spec asks for them.
- SVG output requirements:
  - `svg.fonttype: path`, so glyphs are drawn as paths and render without fonts installed;
  - a transparent background (`savefig.transparent: True`), so the inverted figure blends into a dark page;
  - `bbox_inches="tight"` with `pad_inches=0.05`;
  - deterministic bytes: set `svg.hashsalt` to a fixed string and pass `metadata={"Date": None}`. Building the same spec twice must give byte-identical files.

## Spec language (`.ink` files)
One command per line. `#` starts a comment. Blank lines are ignored. Numbers may be expressions (`2*pi`, `pi/2`). Unknown commands or bad syntax must fail with an error that names the file, line number and problem, and no SVG is written. Keep the parser simple: hand-written line parsing, with no parser-generator dependency.

| Command | Meaning |
|---|---|
| `size W H` | Figure size in inches. |
| `window x A..B y C..D` | Visible region. Required. |
| `axes` / `axes none` | Draw textbook axes (the default) or none. |
| `ticks x V1 V2 ...` / `ticks y ...` | Tick marks with labels at these values. A value may carry a label: `pi/2:"$\frac{\pi}{2}$"`. |
| `curve y = EXPR [from A to B] [dashed]` | Graph of a function of `x`. The range defaults to the window. |
| `shade under EXPR from A to B [signed]` | Fill between the curve and the x-axis. With `signed`, parts below the axis use the hatched negative shading. |
| `shade between EXPR1 and EXPR2 from A to B` | Fill between two curves. |
| `riemann left\|right\|mid n=N of EXPR on A..B` | N equal-width rectangles with light fill and black outline, sample point as stated. |
| `line X1,Y1 to X2,Y2 [dashed]` | Straight segment. |
| `point X,Y [open]` | Filled dot (radius 2.2 pt), or hollow with `open`. |
| `label "TEXT" at X,Y [above\|below\|left\|right]` | Text, mathtext allowed (`$A$`, `$y = x^2$`). Anchored at the point; default `above`. |

Draw in this order, whatever the order of the lines: shading and rectangles, then curves and lines, then axes, then points and labels.

### Expressions (security-critical)
Expressions use the variable `x`, numbers, `+ - * / ^` (where `^` means power), parentheses, the constants `pi` and `e`, and the functions `sin cos tan exp log sqrt abs`. Implement them with Python's `ast` module: replace `^` with `**`, parse with `ast.parse(..., mode="eval")`, and walk the tree, allowing **only** these node types: `Expression`, `BinOp`, `UnaryOp`, `Constant` (int/float only), `Name` (only `x`, `pi`, `e`), `Call` to the whitelisted names with positional arguments only, and the operators Add, Sub, Mult, Div, Pow, USub, UAdd. Evaluate with numpy so it works on arrays. **Never** call `eval` or `exec` on user text. Reject everything else with a clear error.

## Acceptance examples (in `examples/`)
1. `area.ink`: `y = x^2` on window x 0..2.2, y 0..4.6, shaded under from 0 to 2, label `$A$` inside the region, label `$y = x^2$` near the curve, ticks x 0 1 2.
2. `left-n4.ink`: same curve, `riemann left n=4 of x^2 on 0..2`.
3. `convergence-n4.ink`, `convergence-n8.ink`, `convergence-n32.ink`: one figure each for n = 4, 8, 32, each sized 2.0 × 2.2 in so they can sit side by side.
4. `signed-sin.ink`: `y = sin(x)` on 0..2*pi, `shade under sin(x) from 0 to 2*pi signed`, and ticks at π/2, π, 3π/2, 2π with labels `$\frac{\pi}{2}$`, `$\pi$`, `$\frac{3\pi}{2}$`, `$2\pi$`.

Look at each rendered SVG (convert it to PNG if your environment needs that) and check it reads like a clean textbook figure. Check that labels don't overlap curves and nothing is clipped.

## Tests that must pass (`uv run pytest`)
- **Riemann sums** for `x^2` on [0, 2]. The function that computes the rectangle heights must give, to 1e-12:
  - left n=4: 1.75, right n=4: 3.75, midpoint n=4: 2.625;
  - left n=32: 2.54296875;
  - left n=1000: 2.662668.
- **Expression safety:** `__import__('os')`, `x.__class__`, `open('f')`, `(lambda: 1)()`, `[1,2]` and `x if x else 1` are all rejected, with an error and no SVG written. `2*sin(x)^2 + sqrt(abs(x))` is accepted and equals the numpy result at several points.
- **Parser errors:** a spec with an unknown command reports the right line number.
- **Determinism:** building every example twice gives byte-identical SVG files.
- **SVG sanity:** every output file parses as XML, has an `<svg>` root, and has no `<text>` elements, since glyphs must be paths.

## Quartz dark mode (document this in the README; do not modify Quartz)
Quartz switches themes by setting `saved-theme="dark"` on the `<html>` element (quartz/components/scripts/darkmode.inline.ts), and site CSS goes in `quartz/styles/custom.scss`. Because the figures are black ink on a transparent background, this rule turns them into white ink in dark mode:

```scss
:root[saved-theme="dark"] article img[src$=".svg"] { filter: invert(1); }
```

For local viewing in Obsidian, the same rule is `.theme-dark img[src$=".svg"] { filter: invert(1); }`, saved as a CSS snippet.

## Out of scope (do not build)
A graphical editor, an Obsidian plugin, colour themes, 3D, parametric or polar curves, animation, or LaTeX installation. Keep the code small and readable. Prefer one clear module per concern: `style.py`, `expr.py`, `spec.py` (parsing), `render.py` and `cli.py`.

## When you finish
Reply with:
- the PR link;
- the list of files;
- the `pytest` summary line;
- a PNG preview of each example figure;
- anything you could not do, or did differently from this brief, and why.
