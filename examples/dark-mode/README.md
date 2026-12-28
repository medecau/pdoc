# 🌒 pdoc dark mode

[**Demo**](https://pdoc.dev/docs/dark-mode/demo.html)

This is an example showing how to style pdoc in dark mode using custom stylesheets. It is always dark, whereas pdoc's
default template [follows the system setting](../../pdoc/templates/README.md#light-and-dark-mode).
pdoc defines all colors as CSS variables, so we only need to adjust pdoc's color scheme (`theme.css`)
and pygments' syntax highlighting theme (`syntax-highlighting.css`).

Run `cd examples/dark-mode && pdoc -t . pdoc` to see it in action!
