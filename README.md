# inkfig

Plain, textbook-style maths figures from a few lines of text.

```
window  x 0..2.2  y 0..4.6
curve   y = x^2  from 0 to 2.1
riemann left n=4 of x^2 on 0..2
label   "$y = x^2$" at 1.6,3.7
```

`inkfig build parabola.ink` writes `parabola.svg`: black ink on a transparent background, which inverts cleanly to white in dark mode. The output is a plain SVG file, so it works anywhere: Obsidian, Quartz, GitHub.

**Status:** not built yet. The full specification is in [AGENT_TASK.md](AGENT_TASK.md).
