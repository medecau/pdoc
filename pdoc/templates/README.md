# 📑 pdoc templates

This directory contains pdoc's default templates, which you can extend in your own template directory. See
[the documentation](https://medecau.github.io/pdoc/pdoc.html#edit-pdocs-html-template) for an example.

For customization, the most important files are:

**Main HTML Templates**

 - `default/module.html.jinja2`: Template for documentation pages.
 - `default/index.html.jinja2`: Template for the top-level `index.html`.
 - `default/frame.html.jinja2`: The common page layout for `module.html.jinja2` and `index.html.jinja2`.

**CSS Stylesheets**

 - `custom.css`: Empty be default, add custom additional rules here.
 - `content.css`: All style definitions for documentation contents.
 - `layout.css`: All style definitions for the page layout (navigation, sidebar, ...).
 - `theme.css`: Color definitions, see below.
 - `syntax-highlighting.css`: Code snippet style, see below.

## Extending templates

pdoc will first check for `$template.jinja2` before checking `default/$template.jinja2`. This allows you to reuse the
macros from the main templates in `default/`. For example, you can create a `module.html.jinja2` file in your custom 
template directory that extends the default template as follows:

```html
{% extends "default/module.html.jinja2" %}
{% block title %}new page title{% endblock %}
```

## Light and Dark Mode

By default, pages follow the system's light or dark setting. To always show one of the two, add this to `custom.css`:

```css
:root {
    --pdoc-color-scheme: light; /* or dark */
}
```

Colors are written as `light-dark(<light>, <dark>)`. A custom `theme.css` that does not set `--pdoc-color-scheme`
always gets the light colors in the other stylesheets, so existing single-color themes keep working.
See [`examples/dark-mode`](../../examples/dark-mode) for one.

The icons of notes and warnings are drawn by a `::before` element in the text color. To use your own icon, hide it:

```css
.pdoc .alert.note::before {
    display: none;
}
```

If the docs are embedded in another page without `layout.css`, they use the `color-scheme` of that page.

The dark colors are derived from the light ones. In the OKLCH color space, hue stays the same and lightness is inverted,
so that the page background and the text color swap places. Colors that are too vivid for sRGB at their new lightness are
made less vivid. To get the dark equivalent of a color, run:

```shell
uv run test/test_theme.py "#3660a5"
```

The same file tests all hex color pairs in the stylesheets and lists the ones that were adjusted by hand.

## Syntax Highlighting

The `syntax-highlighting.css` file contains the CSS styles used for syntax highlighting.
Its light colors are generated as follows, the dark ones are derived as described above:

```
pygmentize -f html -a .pdoc-code -S <theme> > default/syntax-highlighting.css
```

If your own `syntax-highlighting.css` only has colors for one mode, also set `--pdoc-color-scheme` to that mode as
described above. Otherwise, the code is hard to read in the other one.

The default theme is `default`, with extended padding added to the `.linenos` class.
Alternative color schemes can be tested on [the Pygments website](https://pygments.org/demo/).
