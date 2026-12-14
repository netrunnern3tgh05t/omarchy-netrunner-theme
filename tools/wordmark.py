#!/usr/bin/env python3
"""NETRUNNER wordmark in the Omarchy logo letterform style.

The Omarchy logo (/usr/share/omarchy/logo.svg) is drawn on a 15px pixel grid:
letters are 9 cells wide, 2 cells apart, 3-cell stems and counters, ~16 cells tall
with stepped (notched) corners. R is lifted from it as-is; N, E, T, U are drawn
to match (N/U follow the logo's lowercase-style M arch and Y bowl).

Outputs (stdlib only):
  wordmark.py svg  [--cell 15] [--fill #fff]   -> SVG on stdout
  wordmark.py txt                              -> half-block text (like logo.txt)
  wordmark.py ascii                            -> plain-ASCII text (# body, " top / _ bottom halves)
"""
import sys

GLYPHS = {
    "N": [
        ".........",
        "..XXXXX..",
        ".XXXXXXX.",
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
        ".XX...XX.",
        "..X...X..",
    ],
    "E": [
        ".........",
        "..XXXXXXX",
        ".XXXXXXXX",
        "XXX......",
        "XXX......",
        "XXX......",
        "XXX......",
        "XXX...X..",
        "XXXXXXX..",
        "XXXXXXX..",
        "XXX...X..",
        "XXX......",
        "XXX......",
        "XXX......",
        ".XXXXXXXX",
        "..XXXXXXX",
    ],
    "T": [
        ".........",
        "..XXXXXXX",
        ".XXXXXXXX",
        "...XXX...",
        "...XXX...",
        "...XXX...",
        "...XXX...",
        "...XXX...",
        "...XXX...",
        "...XXX...",
        "...XXX...",
        "...XXX...",
        "...XXX...",
        "...XXX...",
        "...XXX...",
        "...XXX...",
        "...XX....",
    ],
    "R": [
        ".........",
        "..XXXXXXX",
        ".XXXXXXXX",
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
        "XXXXXXXX.",
        "XXXXXXX..",
        "XXX......",
        "XXXXXXXXX",
        "XXXXXXXXX",
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XX.",
        "XXX...X..",
    ],
    "U": [
        ".........",
        "..X...X..",
        ".XX...XX.",
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
        ".XXXXXXX.",
        "..XXXXX..",
    ],
}

WORD = "NETRUNNER"
GAP = 2
ROWS = 19


def grid(word=WORD):
    width = len(word) * 9 + (len(word) - 1) * GAP
    g = [[False] * width for _ in range(ROWS)]
    x = 0
    for ch in word:
        for r, line in enumerate(GLYPHS[ch]):
            for c, px in enumerate(line):
                if px == "X":
                    g[r][x + c] = True
        x += 9 + GAP
    return g


def to_svg(cell=15, fill="#ffffff"):
    g = grid()
    h, w = len(g), len(g[0])
    rects = []
    for r, row in enumerate(g):
        c = 0
        while c < w:
            if row[c]:
                s = c
                while c < w and row[c]:
                    c += 1
                rects.append(f'<rect x="{s*cell}" y="{r*cell}" width="{(c-s)*cell}" height="{cell}"/>')
            else:
                c += 1
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w*cell}" height="{h*cell}" '
        f'viewBox="0 0 {w*cell} {h*cell}" shape-rendering="crispEdges">'
        f'<g fill="{fill}">{"".join(rects)}</g></svg>\n'
    )


def to_txt():
    g = grid()
    w = len(g[0])
    rows = [[False] * w] + g  # text line k covers pixel rows (2k-1, 2k), like logo.txt
    if len(rows) % 2:
        rows.append([False] * w)
    out = []
    for k in range(0, len(rows), 2):
        line = ""
        for c in range(w):
            top, bot = rows[k][c], rows[k + 1][c]
            line += "█" if top and bot else "▀" if top else "▄" if bot else " "
        out.append(line.rstrip())
    while out and not out[0].strip():
        out.pop(0)
    return "\n".join(out) + "\n"


def to_ascii():
    """Same half-row layout as to_txt, drawn with plain ASCII: # for full cells,
    " for top halves, _ for bottom halves, and , . for the rounded corners."""
    g = grid()
    w = len(g[0])
    rows = [[False] * w] + g
    if len(rows) % 2:
        rows.append([False] * w)
    filled = lambda r, c: 0 <= r < len(rows) and 0 <= c < w and rows[r][c]
    out = []
    for k in range(0, len(rows), 2):
        line = ""
        for c in range(w):
            top, bot = rows[k][c], rows[k + 1][c]
            if top and bot:
                ch = "#"
            elif top:
                ch = '"'
            elif bot:
                if filled(k + 1, c + 1) and not filled(k + 1, c - 1):
                    ch = ","
                elif filled(k + 1, c - 1) and not filled(k + 1, c + 1):
                    ch = "."
                else:
                    ch = "_"
            else:
                ch = " "
            line += ch
        out.append(line.rstrip())
    while out and not out[0].strip():
        out.pop(0)
    while out and not out[-1].strip():
        out.pop()
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    args = sys.argv[1:]
    mode = args[0] if args else "txt"
    opts = dict(zip(args[1::2], args[2::2]))
    if mode == "svg":
        sys.stdout.write(to_svg(int(opts.get("--cell", 15)), opts.get("--fill", "#ffffff")))
    elif mode == "ascii":
        sys.stdout.write(to_ascii())
    else:
        sys.stdout.write(to_txt())
