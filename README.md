# inkfig

Plain, textbook-style maths figures from a few lines of text: graphs of functions, geometry, graph-theory diagrams, and 3D surfaces and curves.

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

| | | |
|---|---|---|
| ![](examples/signed-sin.svg) | ![](examples/graph-weighted.svg) | ![](examples/paraboloid.svg) |
| ![](examples/unit-circle.svg) | ![](examples/commutative-square.svg) | ![](examples/sphere.svg) |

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
inkfig: error: figures/parabola.ink:4: unknown command 'plot' (expected one of: size, window, axes, aspect, view, ticks, curve, shade, riemann, line, arrow, point, label, circle, polygon, angle, node, nodes, edge, edges, surface)
```

Building the same spec twice gives byte-identical files, so rebuilding does not create noisy diffs.

## The spec language

A spec is a text file with the extension `.ink`, one command per line. `#` starts a comment, and blank lines are ignored. Wherever a number is expected you can write an expression such as `2*pi` or `pi/2`, as long as it has no spaces. Points are written `X,Y` in 2D and `X,Y,Z` in 3D.

Lines are drawn in a fixed order, whatever order you write them in: shading and rectangles, then curves and lines, then axes, then points and labels.

A spec makes one of three kinds of figure:

- **A graph of functions** has a `window`, and gets textbook axes by default.
- **A diagram** (geometry, nodes and edges) can leave out the `window`. The figure then fits its content, keeps circles round (`aspect equal`), and draws no axes unless you add `axes`.
- **A 3D figure** has a `window` with a `z` range.

### Figure settings

#### `window`: the visible region

```
window x 0..2.2 y 0..4.6
window x -2..2 y -2..2 z 0..5
```

Giving a `z` range makes the figure 3D.

#### `size`: figure size in inches (default 4.5 × 2.8)

```
size 2.0 2.2
```

#### `axes`: textbook axes, or none

```
axes
axes none
```

In 2D, the axes are two lines that cross at the origin (or at the nearest window edge if the origin is outside the window), with arrowheads and the names $x$ and $y$. In 3D there are three such axes, which run a little past the window.

#### `aspect`: equal scales, or fill the figure

```
aspect equal
```

`aspect equal` makes one unit the same length on every axis, so circles stay round. It is the default for diagrams without a window. `aspect auto` stretches the window to fill the figure, which is the default when you give a window.

#### `ticks`: tick marks with labels (2D)

```
ticks x 0 1 2
ticks y -1 1
ticks x pi/2:"$\frac{\pi}{2}$" pi:"$\pi$" 3*pi/2:"$\frac{3\pi}{2}$" 2*pi:"$2\pi$"
```

A value can carry its own label after a colon. Without a label, the value itself is shown. Ticks appear only when asked for. If a tick label would overlap a curve or a shaded region, it is nudged sideways or moved to the other side of the axis.

#### `view`: the 3D viewpoint

```
view elev=20 azim=35
```

`elev` is the height of the eye above the x–y plane, and `azim` is its angle around the z-axis, both in degrees. The default is `elev=22 azim=35`. The projection is orthographic, as in most textbooks.

### Graphs of functions

#### `curve`: graphs, polar curves and parametric curves

```
curve y = x^2
curve y = x^2 from 0 to 2.1
curve y = sin(x) dashed
curve r = 1 + cos(t) for t 0..2*pi
curve x = t - sin(t), y = 1 - cos(t) for t 0..4*pi
curve x = cos(t), y = sin(t), z = t/(2*pi) for t 0..4*pi
```

`y = f(x)` spans the window unless you give `from A to B`. `r = f(t)` is a polar curve, where `t` is the angle. `x = ..., y = ...` is a parametric curve, and adding `z = ...` makes it a space curve in a 3D figure.

#### `shade under`: the region between a curve and the x-axis

```
shade under x^2 from 0 to 2
shade under sin(x) from 0 to 2*pi signed
```

With `signed`, the parts below the axis are also hatched, so negative area reads without colour.

#### `shade between`: the region between two curves

```
shade between x and x^2 from 0 to 1
```

#### `riemann`: Riemann-sum rectangles

```
riemann left n=4 of x^2 on 0..2
riemann right n=8 of x^2 on 0..2
riemann mid n=4 of x^2 on 0..2
```

`n` equal-width rectangles, with heights taken at the left end, right end or midpoint of each one.

### Lines, points and labels (2D and 3D)

#### `line` and `arrow`: segments and vectors

```
line 2,0 to 2,4 dashed
arrow 0,0 to 1,2
arrow 0,0,0 to 1.6,0.3,0
```

#### `point`: a filled dot, or a hollow one

```
point 1,1
point 1,2 open
```

#### `label`: text, with mathtext

```
label "$A$" at 1.45,0.7
label "$y = x^2$" at 1.86,3.8 left
```

The text is anchored at the point and placed `above` it (the default), `below`, `left` or `right`. Text between `$...$` is maths, in the same syntax as LaTeX (`$\frac{\pi}{2}$`, `$\int_0^2 x^2\,dx$`, `$\mathbf{u} \times \mathbf{v}$`).

### Geometry (2D, except `polygon`, which also works in 3D)

#### `circle`

```
circle 0,0 r=1
circle 1.2,0 r=1 filled
circle 2,1 r=1 dashed
```

`filled` adds the light shading. Where two filled shapes overlap, the shading doubles, which is handy for Venn diagrams.

#### `polygon`

```
polygon 0,0 3,0 3,2 filled
polygon 0,0,0 1.6,0.3,0 1.9,1.8,0 0.3,1.5,0 filled dashed
```

At least three corners. The polygon is closed for you.

#### `angle`: an angle mark

```
angle at 0,0 from 1,0 to cos(pi/3),sin(pi/3) "$\theta$"
angle at 1,0 from 1,1 to 0,0 right
```

The mark is drawn at the vertex `at`, turning anticlockwise from the direction of the first point to the direction of the second. `right` draws the small square used for right angles. The radius is 12 pt; change it with `r=PT`.

### Graph theory: nodes and edges (2D)

#### `node`: a named node

```
node A at 0,0
node v1 at 2,0
node r at 0,1 "$8$"
node s at 3,0 dot below
node X at 0,1.4 plain
```

The default shape is a circle with the label inside. All circles are drawn the same size, large enough for the widest label. `dot` draws a small dot with the label beside it (`above`, `below`, `left` or `right`). `plain` draws just the label, as in commutative diagrams. The label is the node's name set as maths (`v1` becomes $v_1$), unless you give one in quotes, and `nolabel` hides it.

#### `nodes`: several nodes evenly spaced around a circle

```
nodes a b c d e around 0,0 r=2 dot nolabel
```

The first node is at the top (`start=90` degrees), and the rest follow anticlockwise.

#### `edge`: an edge between two nodes

```
edge A -- B
edge s -> a "$4$"
edge a -> b "$3$" bend=25
edge A -> C "$g$" swap
edge A -> D dashed
edge t -> t "$1$" right
```

`--` is undirected, and `->`, `<-` and `<->` are directed. Edges stop just outside their nodes. A quoted label sits beside the edge's midpoint, on its left (or on the outside of a bend); `swap` moves it to the other side. `bend=DEGREES` curves the edge to the left (negative values curve it to the right), so two opposite edges `a -> b` and `b -> a` with the same bend don't overlap. An edge from a node to itself is a loop, drawn `above` the node unless you say `below`, `left` or `right`.

#### `edges`: several plain edges on one line

```
edges a--b b--c c--a a->d
```

### 3D surfaces

#### `surface`

```
surface z = x^2 - y^2
surface z = x^2 - y^2 over x -1.5..1.5 y -1.5..1.5 mesh=20
surface x = u*cos(v), y = u*sin(v), z = u^2 for u 0..2 v 0..2*pi
surface x = sin(u)*cos(v), y = sin(u)*sin(v), z = cos(u) for u 0..pi v 0..2*pi
```

`z = f(x, y)` is drawn over the window's x and y ranges, or over the ranges after `over`. The second form is a parametric surface in `u` and `v`, for spheres, cylinders, discs and so on. `mesh=N` sets how many cells there are along each side (24 by default). Surfaces are drawn as a mesh of black lines over light-grey faces, shaded by how much each face turns towards a light, so hidden parts of the mesh stay hidden. Parts of a surface outside the window are left out, so make the window larger than the surface if you want the axes to stick out past it.

**Hidden lines in 3D.** Curves, lines, points and axes are drawn on top of surfaces. For a curve that passes behind a surface, the textbook convention is to dash the hidden part: split it into two `curve` lines and add `dashed` to the hidden one. See [`sphere.ink`](examples/sphere.ink).

### Expressions

Expressions may use numbers, `+ - * / ^` (`^` is power), parentheses, the constants `pi` and `e`, and the functions `sin cos tan exp log sqrt abs`. The variables depend on where the expression appears:

- `x` in `curve y = ...`, `shade` and `riemann`;
- `t` in polar and parametric curves;
- `x` and `y` in `surface z = ...`;
- `u` and `v` in parametric surfaces;
- no variables in numbers and coordinates.

Nothing else is allowed. Expressions are checked node by node and are never passed to Python's `eval`, so a spec file cannot run code.

## Examples

The [`examples/`](examples) folder has 20 specs with their rendered figures. Rebuild them with `uv run inkfig build examples`.

| Calculus | | |
|---|---|---|
| [`area`](examples/area.ink) ![](examples/area.svg) | [`left-n4`](examples/left-n4.ink) ![](examples/left-n4.svg) | [`signed-sin`](examples/signed-sin.ink) ![](examples/signed-sin.svg) |
| [`convergence-n4`](examples/convergence-n4.ink) ![](examples/convergence-n4.svg) | [`convergence-n8`](examples/convergence-n8.ink) ![](examples/convergence-n8.svg) | [`convergence-n32`](examples/convergence-n32.ink) ![](examples/convergence-n32.svg) |
| [`polar-cardioid`](examples/polar-cardioid.ink) ![](examples/polar-cardioid.svg) | [`cycloid`](examples/cycloid.ink) ![](examples/cycloid.svg) | |

| Geometry and sets | | |
|---|---|---|
| [`unit-circle`](examples/unit-circle.ink) ![](examples/unit-circle.svg) | [`inscribed-hexagon`](examples/inscribed-hexagon.ink) ![](examples/inscribed-hexagon.svg) | [`venn`](examples/venn.ink) ![](examples/venn.svg) |

| Graph theory and diagrams | | |
|---|---|---|
| [`graph-petersen`](examples/graph-petersen.ink) ![](examples/graph-petersen.svg) | [`graph-weighted`](examples/graph-weighted.ink) ![](examples/graph-weighted.svg) | [`graph-tree`](examples/graph-tree.ink) ![](examples/graph-tree.svg) |
| [`commutative-square`](examples/commutative-square.ink) ![](examples/commutative-square.svg) | | |

| 3D | | |
|---|---|---|
| [`paraboloid`](examples/paraboloid.ink) ![](examples/paraboloid.svg) | [`saddle`](examples/saddle.ink) ![](examples/saddle.svg) | [`sphere`](examples/sphere.ink) ![](examples/sphere.svg) |
| [`helix`](examples/helix.ink) ![](examples/helix.svg) | [`cross-product`](examples/cross-product.ink) ![](examples/cross-product.svg) | |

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

One detail: a few things are filled with white or light grey so they hide what is behind them: `open` points, circle nodes, and the faces of 3D surfaces. In dark mode they invert to black and dark grey, which is close to, but not exactly, the page colour.

## Development

```bash
uv run pytest
```

The code is one module per concern, in `src/inkfig/`: `style.py` (every colour, line width and font setting), `expr.py` (safe expressions), `spec.py` (parsing), `render.py` (2D drawing), `graph.py` (nodes and edges), `render3d.py` (3D drawing) and `cli.py`.
