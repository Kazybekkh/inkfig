# inkfig

Plain, textbook-style maths figures from a few lines of text.

```
window  x 0..2.2  y 0..4.6
ticks   x 0 1 2
shade   under x^2 from 0 to 2
curve   y = x^2  from 0 to 2.1
label   "$A$" at 1.45,0.7
label   "$y = x^2$" at 1.86,3.8 left
```

![Area under y = x^2](examples/area.svg)

`inkfig build area.ink` writes `area.svg`: black ink on a transparent background, which inverts cleanly to white in dark mode. The output is a plain SVG file (glyphs are drawn as paths, so no fonts are needed), and it works anywhere: Obsidian, Quartz, GitHub.

## Install

inkfig needs Python 3.10+ and [uv](https://docs.astral.sh/uv/). Its only dependencies are matplotlib and numpy. No LaTeX install is needed: maths text uses matplotlib's built-in Computer Modern fonts.

```bash
git clone https://github.com/Kazybekkh/inkfig && cd inkfig
```

```bash
uv sync
```

## Usage

```bash
uv run inkfig build figures/parabola.ink
```

```bash
uv run inkfig build figures/ --out public/figures
```

Pass spec files, folders (searched for `*.ink`, including subfolders), or both. Without `--out`, each SVG is written next to its spec with the same name. With `--out DIR`, all SVGs go into `DIR`.

If a spec has an error, inkfig prints the file, line number and problem, writes no SVG for that spec, and exits with status 1. For example:

```
inkfig: error: figures/parabola.ink:4: unknown command 'plot' (expected one of: size, window, axes, ticks, curve, shade, riemann, line, point, label)
```

Building the same spec twice gives byte-identical files, so rebuilding does not create noisy diffs.

## The spec language

A spec is a text file with the extension `.ink`, one command per line. `#` starts a comment, and blank lines are ignored. Wherever a number is expected you can write an expression such as `2*pi` or `pi/2`, as long as it has no spaces.

Lines are drawn in a fixed order, whatever order you write them in: shading and rectangles, then curves and lines, then axes, then points and labels.

### `window`: the visible region (required)

```
window x 0..2.2 y 0..4.6
```

### `size`: figure size in inches (default 4.5 × 2.8)

```
size 2.0 2.2
```

### `axes`: textbook axes (default) or none

```
axes none
```

Axes are two lines that cross at the origin (or at the nearest window edge if the origin is outside the window), with arrowheads and the names $x$ and $y$.

### `ticks`: tick marks with labels

```
ticks x 0 1 2
ticks y -1 1
ticks x pi/2:"$\frac{\pi}{2}$" pi:"$\pi$" 3*pi/2:"$\frac{3\pi}{2}$" 2*pi:"$2\pi$"
```

A value can carry its own label after a colon. Without a label, the value itself is shown. Ticks appear only when asked for. If a tick label would overlap a curve or a shaded region, it is nudged sideways or moved to the other side of the axis.

### `curve`: the graph of a function of `x`

```
curve y = x^2
curve y = x^2 from 0 to 2.1
curve y = sin(x) dashed
```

Without `from A to B`, the curve spans the window.

### `shade under`: the region between a curve and the x-axis

```
shade under x^2 from 0 to 2
shade under sin(x) from 0 to 2*pi signed
```

With `signed`, the parts below the axis are also hatched, so negative area reads without colour.

### `shade between`: the region between two curves

```
shade between x and x^2 from 0 to 1
```

### `riemann`: Riemann-sum rectangles

```
riemann left n=4 of x^2 on 0..2
riemann right n=8 of x^2 on 0..2
riemann mid n=4 of x^2 on 0..2
```

`n` equal-width rectangles, with heights taken at the left end, right end or midpoint of each one.

### `line`: a straight segment

```
line 2,0 to 2,4 dashed
```

### `point`: a filled dot, or a hollow one

```
point 1,1
point 1,2 open
```

### `label`: text, with mathtext

```
label "$A$" at 1.45,0.7
label "$y = x^2$" at 1.86,3.8 left
```

The text is anchored at the point and placed `above` it (the default), `below`, `left` or `right`. Text between `$...$` is maths, in the same syntax as LaTeX (`$\frac{\pi}{2}$`, `$\int_0^2 x^2\,dx$`).

### Expressions

Expressions may use `x`, numbers, `+ - * / ^` (`^` is power), parentheses, the constants `pi` and `e`, and the functions `sin cos tan exp log sqrt abs`. Nothing else is allowed. Expressions are checked node by node and are never passed to Python's `eval`, so a spec file cannot run code.

## Examples

The [`examples/`](examples) folder has the specs and rendered figures:

| Spec | Figure |
|---|---|
| [`area.ink`](examples/area.ink) | ![](examples/area.svg) |
| [`left-n4.ink`](examples/left-n4.ink) | ![](examples/left-n4.svg) |
| [`convergence-n4.ink`](examples/convergence-n4.ink), [`-n8`](examples/convergence-n8.ink), [`-n32`](examples/convergence-n32.ink) | ![](examples/convergence-n4.svg) ![](examples/convergence-n8.svg) ![](examples/convergence-n32.svg) |
| [`signed-sin.ink`](examples/signed-sin.ink) | ![](examples/signed-sin.svg) |

Rebuild them with `uv run inkfig build examples`.

## Embedding a figure in a note

Commit the SVG next to your notes and link it like any image. In Obsidian:

```markdown
![[figures/parabola.svg]]
```

or in standard Markdown, which Quartz and GitHub also understand:

```markdown
![](figures/parabola.svg)
```

## Dark mode

The figures are black ink on a transparent background, so inverting them turns them into white ink that blends into a dark page.

**Quartz.** Quartz switches themes by setting `saved-theme="dark"` on the `<html>` element. Add this rule to `quartz/styles/custom.scss`:

```scss
:root[saved-theme="dark"] article img[src$=".svg"] { filter: invert(1); }
```

**Obsidian.** Save this as a CSS snippet (Settings → Appearance → CSS snippets) and enable it:

```css
.theme-dark img[src$=".svg"] { filter: invert(1); }
```

One detail: an `open` point is filled with white so a curve does not show through it. In dark mode it inverts to black, which is close to, but not exactly, the page colour.

## Development

```bash
uv run pytest
```

The code is one module per concern, in `src/inkfig/`: `style.py` (every colour, line width and font setting), `expr.py` (safe expressions), `spec.py` (parsing), `render.py` (drawing) and `cli.py`.
