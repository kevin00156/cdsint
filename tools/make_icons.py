# -*- coding: utf-8 -*-
"""Draw stub/icons/*.ico, the pictures on the three toolbar buttons.

Kept so the icons can be redrawn rather than hand-edited: an .ico is a binary
nobody can review in a diff. Each picture is drawn on a 64-unit grid at four
times the target size and scaled down, which keeps the 16-pixel toolbar size
legible without drawing each size by hand.

Needs Pillow, which nothing else in cdsint does; this is a developer tool.
    python tools/make_icons.py
"""
from __future__ import print_function

import os

from PIL import Image, ImageDraw

SIZES = (16, 24, 32, 48)
OVERSAMPLE = 4
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, os.pardir, "stub", "icons")

INK = (40, 44, 52, 255)
SCREEN = (30, 34, 42, 255)
PROMPT = (120, 220, 120, 255)
EXPORT = (37, 110, 210, 255)
IMPORT = (30, 150, 80, 255)


def _canvas(size):
    return Image.new("RGBA", (size * OVERSAMPLE,) * 2, (0, 0, 0, 0))


def _scale(size):
    unit = size * OVERSAMPLE / 64.0
    return lambda *xy: [round(v * unit) for v in xy]


def terminal(size):
    image = _canvas(size)
    draw, s = ImageDraw.Draw(image), _scale(size)
    draw.rounded_rectangle(s(2, 6, 62, 58), radius=s(8)[0], fill=SCREEN)
    width = s(7)[0]
    draw.line(s(14, 20, 28, 32, 14, 44), fill=PROMPT, width=width,
              joint="curve")
    draw.line(s(32, 46, 50, 46), fill=PROMPT, width=width)
    return image


def _tray(draw, s):
    width = s(7)[0]
    draw.line(s(6, 38, 6, 58, 58, 58, 58, 38), fill=INK, width=width,
              joint="curve")
    return width


def export(size):
    """Out of the project: an arrow leaving the tray."""
    image = _canvas(size)
    draw, s = ImageDraw.Draw(image), _scale(size)
    width = _tray(draw, s)
    draw.line(s(32, 46, 32, 14), fill=EXPORT, width=width)
    draw.polygon(s(16, 22, 32, 4, 48, 22), fill=EXPORT)
    return image


def import_(size):
    """Into the project: an arrow landing in the tray."""
    image = _canvas(size)
    draw, s = ImageDraw.Draw(image), _scale(size)
    width = _tray(draw, s)
    draw.line(s(32, 4, 32, 34), fill=IMPORT, width=width)
    draw.polygon(s(16, 30, 32, 48, 48, 30), fill=IMPORT)
    return image


def save(name, draw):
    frames = [draw(size).resize((size, size), Image.LANCZOS)
              for size in SIZES]
    frames[-1].save(os.path.join(OUT, name), format="ICO",
                    sizes=[(size, size) for size in SIZES],
                    append_images=frames[:-1])


def main():
    os.makedirs(OUT, exist_ok=True)
    save("watch.ico", terminal)
    save("export.ico", export)
    save("import.ico", import_)


if __name__ == "__main__":
    main()
