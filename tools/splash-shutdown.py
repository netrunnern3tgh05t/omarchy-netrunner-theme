#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pillow"]
# ///
"""The shutdown / reboot picture: the NETRUNNER wordmark in red with a lit top
edge, and "// JACKING OUT" under it in green, on a transparent background.
Omarchy's Plymouth theme draws it centred at its native size on the splash
background (see extras/splash).

  splash-shutdown.py [OUT]     default: extras/splash/shutdown.png
"""
import importlib.util
import os
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
RED, BRED, GREEN = (240, 82, 74), (255, 122, 114), (76, 194, 106)
CELL = 10
FONT = "/usr/share/fonts/TTF/JetBrainsMonoNerdFont-Regular.ttf"


def wordmark_grid():
    spec = importlib.util.spec_from_file_location("wordmark", os.path.join(HERE, "wordmark.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.grid()


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "extras", "splash", "shutdown.png")
    g = wordmark_grid()
    rows, cols = len(g), len(g[0])
    pad = 40
    w, h = cols * CELL + 2 * pad, rows * CELL + 2 * pad + 70
    marks = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(marks)
    for r in range(rows):
        for c in range(cols):
            if g[r][c]:
                top = r == 0 or not g[r - 1][c]
                x, y = pad + c * CELL, pad + r * CELL
                d.rectangle([x, y, x + CELL - 1, y + CELL - 1], fill=BRED if top else RED)
    font = ImageFont.truetype(FONT if os.path.exists(FONT) else "DejaVuSansMono.ttf", 26)
    label = "// JACKING OUT"
    tw = d.textlength(label, font=font)
    d.text(((w - tw) / 2, pad + rows * CELL + 28), label, font=font, fill=GREEN)
    # a soft glow under everything
    glow = marks.filter(ImageFilter.GaussianBlur(9))
    alpha = glow.getchannel("A").point(lambda a: a * 0.55)
    glow.putalpha(alpha)
    img = Image.alpha_composite(glow, marks)
    img.save(out, optimize=True)
    print(out, img.size)


if __name__ == "__main__":
    main()
