#!/usr/bin/env python3
"""
Check that the dark colors in pdoc's stylesheets are the equivalents of the light ones.

Run `uv run test/test_theme.py "#3660a5"` to get the dark equivalent of a color.
"""

from __future__ import annotations

import math
from pathlib import Path
import re
import sys

import pytest

import pdoc

templates = Path(pdoc.__file__).parent / "templates"
PAGE = "#212529"
"""Background color of the dark page. This is the text color of the light page."""

ADJUSTED = {
    # sRGB has no light blue that is vivid enough to tell link hover and link apart, so it is darker instead.
    "#1659c5": "#70a6ff",
    # Slightly lighter to be readable on all backgrounds.
    "#aa22ff": "#bc70ff",
    "#757575": "#a0a5aa",
}

stylesheets = [
    *templates.glob("*.css"),
    templates / "resources/bootstrap-reboot.min.css",
]
PAIR = re.compile(r"light-dark\((#\w+), ?(#\w+)\)")


def six_digits(color: str) -> str:
    color = color.lower()
    return color if len(color) == 7 else "#" + "".join(2 * x for x in color[1:])


pairs = sorted(
    {
        (file.name, six_digits(light), six_digits(dark))
        for file in stylesheets
        for light, dark in PAIR.findall(file.read_text("utf8"))
    }
)


def linear_rgb(color: str) -> list[float]:
    channels = [int(color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    return [
        x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in channels
    ]


def contrast(a: str, b: str) -> float:
    """WCAG 2 contrast ratio."""
    lo, hi = sorted(
        sum(x * y for x, y in zip((0.2126, 0.7152, 0.0722), linear_rgb(color)))
        for color in (a, b)
    )
    return (hi + 0.05) / (lo + 0.05)


def to_oklch(color: str) -> tuple[float, float, float]:
    """Convert to lightness, chroma, and hue (in radians), see https://bottosson.github.io/posts/oklab/."""
    r, g, b = linear_rgb(color)
    long = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    medium = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    short = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    x = 1.9779984951 * long - 2.4285922050 * medium + 0.4505937099 * short
    y = 0.0259040371 * long + 0.7827717662 * medium - 0.8086757660 * short
    return (
        0.2104542553 * long + 0.7936177850 * medium - 0.0040720468 * short,
        math.hypot(x, y),
        math.atan2(y, x),
    )


def from_oklch(lightness: float, chroma: float, hue: float) -> str:
    """Convert to sRGB. Chroma is reduced until the color can be displayed."""
    while True:
        x, y = chroma * math.cos(hue), chroma * math.sin(hue)
        long = (lightness + 0.3963377774 * x + 0.2158037573 * y) ** 3
        medium = (lightness - 0.1055613458 * x - 0.0638541728 * y) ** 3
        short = (lightness - 0.0894841775 * x - 1.2914855480 * y) ** 3
        rgb = (
            4.0767416621 * long - 3.3077115913 * medium + 0.2309699292 * short,
            -1.2684380046 * long + 2.6097574011 * medium - 0.3413193965 * short,
            -0.0041960863 * long - 0.7034186147 * medium + 1.7076147010 * short,
        )
        if chroma <= 0 or all(-0.0001 <= c <= 1.0001 for c in rgb):
            break
        chroma -= 0.0005
    channels = (min(max(c, 0), 1) for c in rgb)
    return "#" + "".join(
        f"{round(255 * (c * 12.92 if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055)):02x}"
        for c in channels
    )


def dark_equivalent(color: str) -> str:
    """Invert the lightness so that white becomes `PAGE`. Keep the hue, and as much chroma as possible."""
    lightness, chroma, hue = to_oklch(color)
    page_lightness, page_chroma, page_hue = to_oklch(PAGE)
    if chroma < 0.001:
        # The dark page is not a neutral gray, so grays take on its tint.
        chroma, hue = page_chroma, page_hue
    return from_oklch(min(1 + page_lightness - lightness, 1), chroma, hue)


@pytest.mark.parametrize("file,light,dark", pairs)
def test_dark_colors(file: str, light: str, dark: str):
    expected = ADJUSTED.get(light) or dark_equivalent(light)
    assert dark == expected, f"Wrong dark equivalent of {light} in {file}."

    if file == "syntax-highlighting.css" and light not in ("#f8f8f8", "#ffffcc"):
        # code block, signature, highlighted line
        for background in ("#f8f8f8", "#eeeeee", "#fff598"):
            assert contrast(dark, dark_equivalent(background)) >= min(
                contrast(light, background) * 0.95, 4.5
            )


@pytest.mark.parametrize("file", stylesheets, ids=lambda x: x.name)
def test_no_single_colors(file: Path):
    """All colors should be a light-dark() pair, for example after merging changes from upstream."""
    rest = PAIR.sub("", file.read_text("utf8"))
    if file.name == "bootstrap-reboot.min.css":
        # only the parts that pdoc's own stylesheets do not override
        rest = "".join(re.findall(r"(?:body|kbd){.*?}", rest))
    assert not re.findall(r"#[0-9a-fA-F]{3,8}\b", rest)


if __name__ == "__main__":
    for color in sys.argv[1:]:
        print(color, "->", dark_equivalent(six_digits(color)))
