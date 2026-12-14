#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "pillow"]
# ///
"""Netrunner block-ASCII wallpapers: hacker-collage style in the theme palette.

Everything is drawn on a grid of character cells (13 x 25 px) with block
elements (full, half, quarter and eighth blocks, shades), box-drawing lines and
katakana / hex "data" glyphs. Red and green lead, orange is the accent. A soft
bloom and faint scanlines finish the image.

  ascii-wallpaper.py <scene|all> [--size 2560x1600] [--out DIR] [--seed N]

Scenes: wordmark tower chip killchain servers globe camera deck
Fonts: JetBrains Mono (Nerd Font) for text, Noto Sans CJK JP for katakana.
"""
import math
import os
import random
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))


# ---------------------------------------------------------------- palette
def hx(s):
    s = s.lstrip("#")
    return np.array([int(s[i : i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)

BG = hx("1a1d20")
RED, GREEN, ORANGE = hx("f0524a"), hx("4cc26a"), hx("ff8c1a")
BRED, BGREEN, BORANGE = hx("ff7a72"), hx("82dd97"), hx("ffb454")
FG, DIM, MUTED = hx("dfe4e6"), hx("8a959b"), hx("3a4146")


def shade(c, k):
    return BG + (np.asarray(c) - BG) * float(np.clip(k, 0, 1))


CW, CH = 13, 25
KATA = "ｱｲｳｴｵｶｷｸｹｺｻｼｽｾｿﾀﾁﾂﾃﾄﾅﾆﾇﾈﾉﾊﾋﾌﾍﾎﾏﾐﾑﾒﾓﾔﾕﾖﾗﾘﾙﾚﾛﾜﾝ"
HEX = "0123456789ABCDEF"
EIGHTHS = " ▁▂▃▄▅▆▇█"

# block glyph -> rectangles in cell fractions; drawn exactly, so blocks tile seamlessly
BLOCKS = {
    "█": [(0, 0, 1, 1)], "▀": [(0, 0, 1, .5)], "▄": [(0, .5, 1, 1)], "▌": [(0, 0, .5, 1)], "▐": [(.5, 0, 1, 1)],
    "▘": [(0, 0, .5, .5)], "▝": [(.5, 0, 1, .5)], "▖": [(0, .5, .5, 1)], "▗": [(.5, .5, 1, 1)],
    "▚": [(0, 0, .5, .5), (.5, .5, 1, 1)], "▞": [(.5, 0, 1, .5), (0, .5, .5, 1)],
    "▙": [(0, 0, .5, 1), (.5, .5, 1, 1)], "▛": [(0, 0, 1, .5), (0, .5, .5, 1)],
    "▜": [(0, 0, 1, .5), (.5, .5, 1, 1)], "▟": [(.5, 0, 1, 1), (0, .5, .5, 1)],
    "▔": [(0, 0, 1, .125)], "▏": [(0, 0, .125, 1)], "▕": [(.875, 0, 1, 1)],
}
# segment glyphs most mono fonts lack: drawn as shapes too
BLOCKS["▰"] = [(.12, .3, .88, .7)]
BLOCKS["▬"] = [(0, .4, 1, .6)]
BLOCKS["▱"] = [(.12, .3, .88, .36), (.12, .64, .88, .7), (.12, .3, .2, .7), (.8, .3, .88, .7)]
BLOCKS["▣"] = [(.1, .3, .9, .36), (.1, .64, .9, .7), (.1, .3, .18, .7), (.82, .3, .9, .7), (.3, .42, .7, .58)]
for _k in range(1, 8):
    BLOCKS[EIGHTHS[_k]] = [(0, 1 - _k / 8, 1, 1)]
QUAD = {0: " ", 1: "▘", 2: "▝", 3: "▀", 4: "▖", 5: "▌", 6: "▞", 7: "▛",
        8: "▗", 9: "▚", 10: "▐", 11: "▜", 12: "▄", 13: "▙", 14: "▟", 15: "█"}


def font_path(pattern):
    out = subprocess.run(["fc-match", "-f", "%{file}\t%{index}", pattern],
                         capture_output=True, text=True).stdout.split("\t")
    return out[0], int(out[1] or 0)


# ---------------------------------------------------------------- cell canvas
class Cells:
    def __init__(self, cols, rows, rng):
        self.cols, self.rows, self.rng = cols, rows, rng
        self.ch = np.full((rows, cols), " ", dtype=object)
        self.fg = np.zeros((rows, cols, 3), np.float32)
        self.bg = np.zeros((rows, cols, 3), np.float32)
        self.has_bg = np.zeros((rows, cols), bool)

    def ok(self, r, c):
        return 0 <= r < self.rows and 0 <= c < self.cols

    def put(self, r, c, ch, col, bg=None):
        r, c = int(r), int(c)
        if self.ok(r, c):
            self.ch[r, c] = ch
            self.fg[r, c] = col
            if bg is not None:
                self.bg[r, c] = bg
                self.has_bg[r, c] = True

    def text(self, r, c, s, col, bg=None):
        for i, ch in enumerate(s):
            if ch != " " or bg is not None:
                self.put(r, c + i, ch, col, bg)

    def center(self, r, s, col, bg=None):
        self.text(r, (self.cols - len(s)) // 2, s, col, bg)

    def clear(self, r0, c0, r1, c1):
        for r in range(max(0, int(r0)), min(self.rows, int(r1) + 1)):
            for c in range(max(0, int(c0)), min(self.cols, int(c1) + 1)):
                self.ch[r, c] = " "
                self.has_bg[r, c] = False

    def tag(self, r, c, label, col):
        """Inverted label: dark text on a solid colour bar (sticker style)."""
        self.text(r, c, f" {label} ", BG, bg=col)

    def panel(self, r0, c0, r1, c1, col, title=None):
        self.clear(r0, c0, r1, c1)
        for c in range(c0 + 1, c1):
            self.put(r0, c, "─", col); self.put(r1, c, "─", col)
        for r in range(r0 + 1, r1):
            self.put(r, c0, "│", col); self.put(r, c1, "│", col)
        self.put(r0, c0, "┌", col); self.put(r0, c1, "┐", col)
        self.put(r1, c0, "└", col); self.put(r1, c1, "┘", col)
        if title:
            self.tag(r0, c0 + 2, title, col)

    def line(self, r0, c0, r1, c1, col, ch=None):
        dr, dc = r1 - r0, c1 - c0
        n = max(abs(dr), abs(dc), 1)
        if ch is None:
            if abs(dc) > 3 * abs(dr):
                ch = "─"
            elif abs(dc) < 0.7 * abs(dr):
                ch = "│"
            else:
                ch = "╲" if dr * dc > 0 else "╱"
        for i in range(n + 1):
            self.put(round(r0 + dr * i / n), round(c0 + dc * i / n), ch, col)

    def data(self, r, c, col):
        self.put(r, c, self.rng.choice(KATA) if self.rng.random() < 0.6 else self.rng.choice(HEX), col)

    def halftone(self, r0, c0, r1, c1, col, k0, k1, axis="r"):
        """Dot gradient (· • ●) from strength k0 to k1 across the box."""
        for r in range(int(r0), int(r1) + 1):
            for c in range(int(c0), int(c1) + 1):
                if (r + c) % 2 or self.ok(r, c) and self.ch[r, c] != " ":
                    continue
                t = (r - r0) / max(1, r1 - r0) if axis == "r" else (c - c0) / max(1, c1 - c0)
                k = k0 + (k1 - k0) * t
                if k > 0.66:
                    self.put(r, c, "●", shade(col, 0.5))
                elif k > 0.33:
                    self.put(r, c, "•", shade(col, 0.42))
                elif k > 0.08:
                    self.put(r, c, "·", shade(col, 0.38))

    def rain(self, density, col, k=0.5):
        for c in range(0, self.cols, 2):
            if self.rng.random() > density:
                continue
            head = self.rng.randrange(self.rows + 20)
            n = self.rng.randrange(4, max(5, self.rows // 2))
            for i in range(n):
                r = head - i
                if self.ok(r, c) and self.ch[r, c] == " ":
                    self.data(r, c, shade(col, k * (1 - i / n) + 0.08))

    def glitch_rows(self, rows, max_shift):
        for r in rows:
            if not 0 <= r < self.rows:
                continue
            s = self.rng.choice([-1, 1]) * self.rng.randint(2, max_shift)
            self.ch[r] = np.roll(self.ch[r], s)
            self.fg[r] = np.roll(self.fg[r], s, axis=0)
            self.bg[r] = np.roll(self.bg[r], s, axis=0)
            self.has_bg[r] = np.roll(self.has_bg[r], s)

    def barcode(self, r, c, w, h, col):
        for x in range(c, c + w):
            if self.rng.random() < 0.55:
                g = self.rng.choice("█▌▐")
                for rr in range(r, r + h):
                    self.put(rr, x, g, col)
        self.text(r + h, c, "".join(self.rng.choice(HEX) for _ in range(w)), shade(col, 0.7))



# ---------------------------------------------------------------- vector -> quarter blocks
def raster(rows, cols, draw_fn):
    """Draw with PIL at pixel size of rows x cols cells; return a quarter-cell bool mask."""
    W, H = cols * CW, rows * CH
    im = Image.new("L", (W, H), 0)
    draw_fn(ImageDraw.Draw(im), W, H)
    q = im.resize((cols * 2, rows * 2), Image.BOX)
    return np.asarray(q) > 110


def heavy(path, index=0):
    return lambda size: ImageFont.truetype(path, size, index=index)

LATIN_BLACK = heavy("/usr/share/fonts/noto/NotoSans-Black.ttf")
MONO_BLACK = heavy("/usr/share/fonts/noto/NotoSansMono-Black.ttf")
CJK_BLACK = heavy("/usr/share/fonts/noto-cjk/NotoSansCJK-Black.ttc", 0)


def text_mask(text, font, cols=None, rows=None, vertical=False):
    """Mask of text in a heavy font, sized to fit cols (and/or rows) cells."""
    probe = font(400)
    chars = list(text) if vertical else [text]
    boxes = [probe.getbbox(t) for t in chars]
    tw = max(b[2] - b[0] for b in boxes)
    th = sum(b[3] - b[1] for b in boxes) + (len(chars) - 1) * 60 if vertical else boxes[0][3] - boxes[0][1]
    k = []
    if cols: k.append(cols * CW / tw)
    if rows: k.append(rows * CH / th)
    k = min(k)
    f = font(max(8, int(400 * k)))
    bs = [f.getbbox(t) for t in chars]
    W = max(b[2] - b[0] for b in bs)
    gap = int(60 * k)
    H = sum(b[3] - b[1] for b in bs) + (len(chars) - 1) * gap if vertical else bs[0][3] - bs[0][1]
    nc, nr = W // CW + 2, H // CH + 2
    def fn(d, w, h):
        y = (h - H) // 2
        for t, b in zip(chars, bs):
            d.text(((w - (b[2] - b[0])) // 2 - b[0], y - b[1]), t, font=f, fill=255)
            y += b[3] - b[1] + gap
    return raster(nr, nc, fn)


def blit(cv, r0, c0, q, col, data_k=0.0, data_col=None, edge=None, outline=False, shade_fn=None):
    """Stamp a quarter mask: solid blocks, optional data glyphs, bright top/edge, or outline only."""
    rows, cols = q.shape[0] // 2, q.shape[1] // 2
    def m(y, x):
        return 0 <= y < q.shape[0] and 0 <= x < q.shape[1] and q[y, x]
    for r in range(rows):
        for c in range(cols):
            bits = [q[2*r, 2*c], q[2*r, 2*c+1], q[2*r+1, 2*c], q[2*r+1, 2*c+1]]
            v = int(bits[0]) + 2*int(bits[1]) + 4*int(bits[2]) + 8*int(bits[3])
            if not v:
                continue
            inner = v == 15 and all(m(2*r+dy, 2*c+dx) for dy, dx in ((-1, 0), (2, 0), (0, -1), (0, 2), (-1, 1), (2, 1), (1, -1), (1, 2)))
            cc = col if shade_fn is None else shade_fn(r / max(1, rows - 1), c / max(1, cols - 1))
            if outline and inner:
                if cv.rng.random() < data_k:
                    cv.data(r0 + r, c0 + c, data_col if data_col is not None else shade(col, 0.4))
                continue
            if inner and data_k and not outline and cv.rng.random() < data_k:
                cv.data(r0 + r, c0 + c, data_col if data_col is not None else BRED)
                continue
            top = not m(2*r-1, 2*c) and not m(2*r-1, 2*c+1)
            cv.put(r0 + r, c0 + c, QUAD[v], edge if (edge is not None and (top or not inner)) else cc)
    return rows, cols


def slice_glitch(cv, r0, r1, c0, c1, n, max_shift):
    """Shift a few horizontal bands inside a box sideways (cut-and-slide glitch)."""
    for _ in range(n):
        a = cv.rng.randrange(r0, max(r0 + 1, r1 - 1))
        b = min(r1, a + cv.rng.randint(1, 3))
        s = cv.rng.choice([-1, 1]) * cv.rng.randint(2, max_shift)
        for r in range(a, b):
            if not 0 <= r < cv.rows:
                continue
            lo, hi = max(0, c0), min(cv.cols, c1)
            for arr in (cv.ch, cv.fg, cv.bg, cv.has_bg):
                arr[r, lo:hi] = np.roll(arr[r, lo:hi], s, axis=0)



# ---------------------------------------------------------------- shared pieces
def wordmark_grid():
    import importlib.util
    spec = importlib.util.spec_from_file_location("wm", os.path.join(HERE, "wordmark.py"))
    wm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(wm)
    return wm.grid()


def draw_wordmark(cv, r_mid, width_cols, col=RED, data_k=0.16, glitch=True):
    """NETRUNNER in the Omarchy letterforms, rendered with quarter blocks."""
    g = wordmark_grid()
    gh, gw = len(g), len(g[0])
    sx = width_cols * 2 / gw            # quarter-cell samples per logo pixel, x
    sy = sx * (CW / 2) / (CH / 2)       # keep logo pixels square on screen
    hrows, hcols = int(gh * sy) // 2 + 1, int(gw * sx) // 2 + 1
    mask = np.zeros((hrows * 2, hcols * 2), bool)
    for y in range(mask.shape[0]):
        for x in range(mask.shape[1]):
            gy, gx = int(y / sy), int(x / sx)
            if gy < gh and gx < gw and g[gy][gx]:
                mask[y, x] = True
    r0, c0 = r_mid - hrows // 2, (cv.cols - hcols) // 2
    for r in range(hrows):
        for c in range(hcols):
            q = int(mask[2 * r, 2 * c]) + 2 * int(mask[2 * r, 2 * c + 1]) + 4 * int(mask[2 * r + 1, 2 * c]) + 8 * int(mask[2 * r + 1, 2 * c + 1])
            if not q:
                continue
            top = r == 0 or not mask[2 * r - 1, 2 * c]
            if q == 15 and cv.rng.random() < data_k:
                cv.data(r0 + r, c0 + c, BRED)
            else:
                cv.put(r0 + r, c0 + c, QUAD[q], BRED if top else col)
    if glitch:
        cv.glitch_rows(cv.rng.sample(range(r0, r0 + hrows), max(1, hrows // 6)), 4)
    return r0, c0, hrows, hcols


def frame_ticks(cv, col):
    """Corner brackets and bottom ticks: the HUD frame every wallpaper shares."""
    R, C = cv.rows - 1, cv.cols - 1
    for r, c, a, b, v in ((0, 1, "┏", 1, 1), (0, C - 1, "┓", -1, 1), (R, 1, "┗", 1, -1), (R, C - 1, "┛", -1, -1)):
        cv.put(r, c, a, col)
        for k in range(1, 6):
            cv.put(r, c + b * k, "━", col)
        for k in range(1, 3):
            cv.put(r + v * k, c, "┃", col)


# ---------------------------------------------------------------- scenes
def scene_wordmark(cv):
    cv.rain(0.35, GREEN, 0.35)
    width = min(int(cv.cols * 0.74), 150)
    r0, c0, h, w = draw_wordmark(cv, int(cv.rows * 0.42), width)
    # dictionary entry under the logo (the screensaver's wordmark scene types the same)
    head, pron = "net·run·ner", "/NET-run-er/   noun"
    defs = ["1. one who jacks into the net and moves through it by hand, past the ICE.",
            "2. a ghost in someone else's machine: there, and then never there."]
    width = max(len(head) + 3 + len(pron), *(len(d) for d in defs))
    tr = r0 + h + 2
    tc = (cv.cols - width) // 2
    cv.clear(tr, tc - 1, tr + 3, tc + width + 1)
    cv.tag(tr, tc, head, RED)
    cv.text(tr, tc + len(head) + 3, pron, DIM)
    for i, d in enumerate(defs):
        cv.text(tr + 2 + i, tc, d, GREEN if i == 0 else shade(GREEN, 0.8))
    cv.clear(r0 - 3, c0, r0 - 3, c0 + w)
    cv.tag(r0 - 3, c0, "NODE 07 // SECTOR 9", RED)
    cv.text(r0 - 3, c0 + w - 17, "SIGNAL ▂▃▅▆▇ 98%", shade(GREEN, 0.9))
    cv.halftone(cv.rows * 0.74, 0, cv.rows - 1, cv.cols - 1, GREEN, 0.0, 0.9)
    frame_ticks(cv, shade(GREEN, 0.7))


def skyline_back(cv, base_row, k=0.18):
    """Faint background city blocks with sparse lit windows."""
    rng = cv.rng
    c = 0
    while c < cv.cols:
        w = rng.randint(6, 16)
        h = rng.randint(base_row // 4, int(base_row * 0.7))
        for r in range(base_row - h, base_row):
            for x in range(c, min(cv.cols, c + w)):
                lit = (r % 2 == 0) and (x % 2 == 0) and rng.random() < 0.18
                cv.put(r, x, "▪" if lit else "█", shade(rng.choice([RED, GREEN, ORANGE]), 0.5) if lit else shade(MUTED, k * 3))
        c += w + rng.randint(0, 3)


def scene_tower(cv):
    rng = cv.rng
    R, C = cv.rows, cv.cols
    cv.rain(0.25, GREEN, 0.3)
    skyline_back(cv, R)
    # Size the tower from the height, not the width: on a 32:9 screen a
    # width-based tower comes out twice as wide and swamps the picture.
    Wf = min(C, int(R * 3.1))
    tw = int(Wf * 0.26)
    tc = int(C * 0.40) - tw // 2
    top = 6 if C <= R * 3.1 else int(R * 0.22)
    floors = (R - top - 2) // 2
    breached = int(floors * 0.58)
    for f in range(floors):
        r = R - 2 - f * 2
        inset = 0 if f < floors * 0.6 else (4 if f < floors * 0.85 else 8)
        c0, c1 = tc + inset, tc + tw - inset
        state = "own" if f < breached else ("hot" if f == breached else "ice")
        for rr in (r, r + 1):
            for x in range(c0, c1):
                cv.put(rr, x, "█", shade(MUTED, 0.9 if x in (c0, c1 - 1) else 0.55))
        for x in range(c0 + 2, c1 - 2, 3):
            if state == "own":
                if rng.random() < 0.3:
                    cv.data(r, x, BGREEN); cv.data(r, x + 1, BGREEN)
                else:
                    cv.put(r, x, "█", GREEN); cv.put(r, x + 1, "█", GREEN)
            elif state == "hot":
                cv.put(r, x, "█", ORANGE); cv.put(r, x + 1, "█", BORANGE)
            else:
                k = 0.85 if rng.random() < 0.7 else 0.35
                cv.put(r, x, "▀", shade(RED, k)); cv.put(r, x + 1, "▀", shade(RED, k))
        if state == "hot":
            for x in range(c0 - 6, c1 + 6):
                if cv.ch[r + 1, x] == " " or x < c0 or x >= c1:
                    cv.put(r + 1, x, "▔", ORANGE)
    # crown + antenna
    cr = R - 2 - floors * 2
    for x in range(tc + 10, tc + tw - 10):
        cv.put(cr + 1, x, "▄", RED)
    for r in range(1, cr + 1):
        cv.put(r, tc + tw // 2, "│", shade(RED, 0.8))
    cv.put(1, tc + tw // 2, "●", BRED)
    cv.tag(cr + 3, tc + tw // 2 - 7, "KESTREL-VOSS", RED)
    # floor list panel
    pc = tc + tw + 10
    pw = min(46, C - pc - 6)
    pr0, pr1 = 6, R - 8
    cv.panel(pr0, pc, pr1, pc + pw, GREEN, "TAKEOVER // KV ARCOLOGY")
    rows = min(pr1 - pr0 - 3, floors)
    for i in range(rows):
        fl = floors - 1 - int(i * floors / rows)
        r = pr0 + 2 + i
        if fl > breached:
            cv.text(r, pc + 2, f"FL {fl+1:03d}", shade(RED, 0.8)); cv.text(r, pc + 11, "▒▒▒▒▒▒▒▒▒▒ ICE", shade(RED, 0.6))
        elif fl == breached:
            cv.text(r, pc + 2, f"FL {fl+1:03d}", BORANGE); cv.text(r, pc + 11, "██████▒▒▒▒ 63% ◀", ORANGE)
        else:
            cv.text(r, pc + 2, f"FL {fl+1:03d}", GREEN); cv.text(r, pc + 11, "██████████ OWNED", shade(GREEN, 0.8))
    cv.tag(pr1 + 2, pc, f"{breached}/{floors} FLOORS", GREEN)
    big = text_mask("58%", LATIN_BLACK, cols=int(Wf * 0.16))
    bh = big.shape[0] // 2
    cv.clear(R // 2 - bh // 2, 4, R // 2 + bh // 2 + 1, 4 + big.shape[1] // 2)
    blit(cv, R // 2 - bh // 2, 6, big, GREEN, data_k=0.12, data_col=BGREEN, edge=BGREEN)
    cv.text(R // 2 + bh // 2 + 2, 6, "OF THE BUILDING IS OURS", DIM)
    frame_ticks(cv, shade(GREEN, 0.7))


def scene_chip(cv):
    rng = cv.rng
    R, C = cv.rows, cv.cols
    for r in range(0, R, 2):
        for c in range(0, C, 4):
            cv.put(r, c, "·", shade(MUTED, 1.0))
    dh = int(R * 0.56)
    dw = int(dh * CH / CW)
    dr, dc = (R - dh) // 2, (C - dw) // 2
    # traces from pins out to the edges
    for side in range(4):
        n = 14 if side % 2 == 0 else 9
        for i in range(n):
            hot = rng.random() < 0.22
            col = BGREEN if hot else shade(RED, 0.55)
            if side in (0, 1):                      # top / bottom pins
                x = dc + 4 + i * (dw - 8) // (n - 1)
                y0 = dr - 1 if side == 0 else dr + dh
                step = -1 if side == 0 else 1
                bend = rng.randint(2, 8)
                y = y0
                for _ in range(bend):
                    cv.put(y, x, "│", col); y += step
                dx = rng.choice([-1, 1]) * rng.randint(4, 30)
                cv.put(y, x, "┘" if (step < 0) == (dx < 0) else "└", col)
                for k in range(1, abs(dx)):
                    cv.put(y, x + k * (1 if dx > 0 else -1), "─", col)
                x2 = x + dx
                while 0 <= y < R:
                    cv.put(y, x2, "│", col); y += step
                if hot:
                    cv.put(y0 + step * bend // 2, x, "■", BGREEN)
            else:                                   # left / right pins
                y = dr + 2 + i * (dh - 4) // (n - 1)
                x0 = dc - 1 if side == 2 else dc + dw
                step = -1 if side == 2 else 1
                L = rng.randint(4, 20)
                x = x0
                for _ in range(L):
                    cv.put(y, x, "─", col); x += step
                dy = rng.choice([-1, 1]) * rng.randint(1, 6)
                for k in range(abs(dy)):
                    cv.put(y + k * (1 if dy > 0 else -1), x, "│", col)
                y2 = y + dy
                while 0 <= x < C:
                    cv.put(y2, x, "─", col); x += step
                if hot:
                    cv.put(y, x0 + step * 2, "■", BGREEN)
    # die body
    for r in range(dr, dr + dh):
        for c in range(dc, dc + dw):
            edge = r in (dr, dr + dh - 1) or c in (dc, dc + 1, dc + dw - 2, dc + dw - 1)
            cv.put(r, c, "█" if edge else "▓", shade(RED, 0.75) if edge else shade(RED, 0.18))
    # cores 4x3 grid
    gr, gc = 3, 4
    ch_, cw_ = (dh - 8) // gr, (dw - 10) // gc
    owned = (1, 2)
    for i in range(gr):
        for j in range(gc):
            r0, c0 = dr + 3 + i * ch_, dc + 4 + j * cw_
            mine = (i, j) == owned
            for r in range(r0, r0 + ch_ - 1):
                for c in range(c0, c0 + cw_ - 2):
                    if mine:
                        if rng.random() < 0.35: cv.data(r, c, BGREEN)
                        else: cv.put(r, c, "█", GREEN)
                    else:
                        cv.put(r, c, "▒" if (r + c) % 3 else "░", shade(RED, 0.45))
            cv.text(r0, c0 + 1, f"C{i*gc+j:02d}", BG if mine else shade(RED, 0.8), bg=BGREEN if mine else None)
    # label
    lab = text_mask("HEX-7", LATIN_BLACK, cols=int(dw * 0.4))
    lh, lw = lab.shape[0] // 2, lab.shape[1] // 2
    cv.clear(dr + dh - lh - 2, dc + 3, dr + dh - 2, dc + 4 + lw)
    blit(cv, dr + dh - lh - 2, dc + 4, lab, BRED, edge=BRED)
    slice_glitch(cv, dr + 3 + 2 * ((dh - 8) // 3) - 2, dr + 3 + 2 * ((dh - 8) // 3) + 1, dc - 10, dc + dw + 10, 2, 8)
    cv.tag(dr - 3, dc, "CORE 06 // ROOTED", GREEN)
    cv.tag(dr - 3, dc + dw - 22, "THERMAL 97C", RED)
    frame_ticks(cv, shade(RED, 0.8))


def scene_servers(cv):
    rng = cv.rng
    R, C = cv.rows, cv.cols
    cv.rain(0.2, GREEN, 0.25)
    n = 6 if C < 230 else 8
    rw = (C - 12) // n - 3
    top, bot = 7, R - 7
    bad = n // 2 - 1
    x0 = (C - (n * (rw + 3) - 3)) // 2
    for k in range(n):
        c0 = x0 + k * (rw + 3)
        evil = k == bad
        frame = RED if evil else shade(MUTED, 1.6)
        for r in range(top, bot):
            cv.put(r, c0, "█", frame); cv.put(r, c0 + rw - 1, "█", frame)
        for x in range(c0, c0 + rw):
            cv.put(top, x, "▀", frame); cv.put(bot - 1, x, "▄", frame)
        for r in range(top + 2, bot - 2):
            if (r - top) % 5 == 0:
                continue
            for x in range(c0 + 2, c0 + rw - 2):
                cv.put(r, x, "▔" if (r - top) % 5 == 1 else " ", shade(MUTED, 1.2))
            cv.text(r, c0 + 3, "░░░░", shade(MUTED, 1.4))
            for i in range(5):
                x = c0 + rw - 4 - i * 2
                if evil:
                    cv.put(r, x, "▪", BRED if rng.random() < 0.7 else ORANGE)
                else:
                    cv.put(r, x, "▪", GREEN if rng.random() < 0.6 else (shade(GREEN, 0.3) if rng.random() < 0.8 else ORANGE))
            if evil and rng.random() < 0.3:
                for x in range(c0 + 8, c0 + rw - 14):
                    if rng.random() < 0.5: cv.data(r, x, shade(RED, 0.9))
        cv.text(top - 2, c0 + 1, f"RACK {chr(65+k)}{k+1}", BRED if evil else DIM)
    # cables from the bad rack
    c0 = x0 + bad * (rw + 3) + rw // 2
    for i, col in enumerate((ORANGE, RED, GREEN)):
        x = c0 - 4 + i * 4
        for r in range(bot, R):
            cv.put(r, x, "┃", col)
    ev = x0 + bad * (rw + 3)
    cv.slice = None
    slice_glitch(cv, top + 4, bot - 4, ev - 2, ev + rw + 2, 5, 4)
    cv.clear(R // 2 - 1, ev - 3, R // 2 + 1, ev + rw + 3)
    cv.tag(R // 2, ev - 2, " COMPROMISED ".center(rw + 2), RED)
    cv.tag(2, 4, "DATACENTER 4 // COLD AISLE", GREEN)
    cv.tag(2, C - 28, "PERSISTENCE: ON", ORANGE)
    cv.halftone(R - 6, 0, R - 1, C - 1, GREEN, 0.0, 0.7)
    frame_ticks(cv, shade(GREEN, 0.7))


def scene_globe(cv):
    """Dot-matrix globe: lit halftone continents, fine graticule, 3D orbit ring with relay sat, three uplink arcs."""
    rng = cv.rng
    R, C = cv.rows, cv.cols
    cv.rain(0.18, GREEN, 0.2)
    rad = int(R * 0.37)
    cy, cx = R * 0.50, C / 2
    asp = CH / CW
    rot, tilt = 0.9, 0.38
    ct, st = math.cos(tilt), math.sin(tilt)
    Ln = np.array([-0.55, 0.55, 0.63]); Ln /= np.linalg.norm(Ln)

    def proj(v):
        x, y, z = v
        x, z = x * math.cos(rot) + z * math.sin(rot), -x * math.sin(rot) + z * math.cos(rot)
        y, z = y * ct - z * st, y * st + z * ct
        return cy - y * rad, cx + x * rad * asp, z, x * x + y * y

    def unit(lat, lon):
        return np.array((math.cos(lat) * math.sin(lon), math.sin(lat), math.cos(lat) * math.cos(lon)))

    def land(lat, lon):
        v = (math.sin(lon * 1.7 + 0.4) * math.cos(lat * 2.6) + 0.55 * math.sin(lon * 3.9 + lat * 3.1)
             + 0.35 * math.cos(lat * 7.3 - lon * 2.2) + 0.25 * math.sin(lon * 11 + lat * 7))
        return v > 0.38 and abs(lat) < 1.3

    def qmask():
        return np.zeros((R * 2, C * 2), bool)

    def qput(q, rr, cc):
        y, x = int(rr * 2), int(cc * 2)
        if 0 <= y < q.shape[0] and 0 <= x < q.shape[1]:
            q[y, x] = True

    # graticule (fine quarter-block curves, front side only)
    g = qmask()
    for lon_d in range(0, 360, 30):
        for k in range(0, 720):
            rr, cc, z, _ = proj(unit(math.radians(k / 4 - 90), math.radians(lon_d)))
            if z > 0:
                qput(g, rr, cc)
    for lat_d in range(-60, 61, 30):
        for k in range(1440):
            rr, cc, z, _ = proj(unit(math.radians(lat_d), math.radians(k / 4)))
            if z > 0:
                qput(g, rr, cc)
    blit(cv, 0, 0, g, shade(RED, 0.45))
    # continents as lit halftone dots
    for r in range(int(cy - rad), int(cy + rad) + 1):
        for c in range(int(cx - rad * asp), int(cx + rad * asp) + 1):
            y = (cy - r) / rad
            x = (c - cx) / (rad * asp)
            if x * x + y * y > 0.985:
                continue
            z = math.sqrt(1 - x * x - y * y)
            lam = max(0.0, float(np.dot([x, y, z], Ln)))
            yy, zz = y * ct + z * st, -y * st + z * ct
            xx, zz = x * math.cos(rot) - zz * math.sin(rot), x * math.sin(rot) + zz * math.cos(rot)
            lat, lon = math.asin(max(-1, min(1, yy))), math.atan2(xx, zz)
            if land(lat, lon):
                ch = "●" if lam > 0.45 else "•" if lam > 0.2 else "·"
                cv.put(r, c, ch, BGREEN if lam > 0.75 else shade(GREEN, 0.35 + 0.65 * lam))
            elif lam > 0.35 and (r + c) % 4 == 0 and cv.ch[r, c] == " ":
                cv.put(r, c, "·", shade(GREEN, 0.25))
    # rim
    rim = qmask()
    for k in range(6000):
        a = k / 6000 * 2 * math.pi
        for d in (1.0, 1.012):
            qput(rim, cy + rad * d * math.sin(a), cx + rad * d * asp * math.cos(a))
    blit(cv, 0, 0, rim, shade(RED, 0.85))
    # orbit ring in 3D, hidden behind the globe
    ring_f, ring_b = qmask(), qmask()
    sat = None
    for k in range(4000):
        a = k / 4000 * 2 * math.pi
        v = np.array((1.6 * math.cos(a), 0.0, 1.6 * math.sin(a)))
        rz = math.radians(-18)
        v = np.array((v[0] * math.cos(rz) - v[1] * math.sin(rz), v[0] * math.sin(rz) + v[1] * math.cos(rz), v[2]))
        rr, cc, z, r2 = proj(v)
        if z < 0 and r2 < 1:
            continue
        qput(ring_f if z > 0 else ring_b, rr, cc)
        if sat is None and z > 0.9:
            sat = (int(rr), int(cc))
    blit(cv, 0, 0, ring_b, shade(ORANGE, 0.4))
    blit(cv, 0, 0, ring_f, ORANGE)
    # three uplink arcs from front-side sources into the target
    def front(min_z):
        while True:
            v = unit(rng.uniform(-1.0, 1.0), rng.uniform(-math.pi, math.pi))
            if proj(v)[2] > min_z:
                return v
    tgt = front(0.8)
    trr, tcc, _, _ = proj(tgt)
    srcs = []
    while len(srcs) < 3:
        v = front(0.3)
        if float(np.dot(v, tgt)) < 0.5 and all(float(np.dot(v, w)) < 0.6 for w in srcs):
            srcs.append(v)
    for src, col in zip(srcs, (ORANGE, BRED, BRED)):
        q = qmask()
        om = math.acos(float(np.clip(np.dot(src, tgt), -1, 1)))
        beads = []
        for k in range(600):
            t = k / 599
            v = (math.sin((1 - t) * om) * src + math.sin(t * om) * tgt) / math.sin(om)
            v = v * (1 + 0.25 * math.sin(math.pi * t))
            rr, cc, z, r2 = proj(v)
            if z > 0 or r2 > 1:
                qput(q, rr, cc)
                if k % 90 == 45:
                    beads.append((int(rr), int(cc)))
        blit(cv, 0, 0, q, col)
        for rr, cc in beads:
            cv.put(rr, cc, "●", col)
        sr, sc, _, _ = proj(src)
        cv.put(int(sr), int(sc), "◆", col)
    # target lock
    for k in range(64):
        a = k / 64 * 2 * math.pi
        for d in (1.6, 2.8):
            cv.put(round(trr + d * 0.5 * math.sin(a)), round(tcc + d * 1.1 * math.cos(a)), "·", BGREEN)
    cv.put(int(trr), int(tcc), "◉", BGREEN)
    cv.clear(int(trr) - 4, int(tcc) + 5, int(trr) - 4, int(tcc) + 26)
    cv.tag(int(trr) - 4, int(tcc) + 5, "SECTOR 9 // UPLINK", GREEN)
    if sat:
        r_, c_ = sat
        cv.clear(r_ - 1, c_ - 7, r_ + 3, c_ + 9)
        cv.text(r_, c_ - 6, "━━━", shade(ORANGE, 0.9)); cv.text(r_, c_ - 2, "▐█▌", BORANGE); cv.text(r_, c_ + 2, "━━━", shade(ORANGE, 0.9))
        cv.tag(r_ + 2, c_ - 7, "SAT-7 // RELAY", ORANGE)
    # ping strip
    sr = R - 4
    cv.text(sr - 2, 6, "PING ms", DIM)
    for c in range(6, C - 6):
        v = 0.25 + 0.2 * math.sin(c * 0.19) + 0.25 * rng.random() ** 3
        h = int(v * 16)
        cv.put(sr, c, EIGHTHS[min(8, h)], shade(GREEN, 0.8))
        if h > 8:
            cv.put(sr - 1, c, EIGHTHS[min(8, h - 8)], shade(GREEN, 0.8))
    cv.tag(2, 4, "3 UPLINKS CONVERGING", RED)
    cv.text(4, 4, "LATENCY 12ms  //  HOPS 31  //  RELAY SAT-7", DIM)
    frame_ticks(cv, shade(RED, 0.8))


def camera_mask(rows, cols):
    """Side view CCTV camera: wall plate right, arm, housing tilted down to the left, sun hood."""
    def fn(d, W, H):
        P = lambda pts: [(x * W, y * H) for x, y in pts]
        d.rectangle(P([(0.90, 0.02), (0.98, 0.34)])[0] + P([(0.98, 0.34)])[0], fill=255)
        d.polygon(P([(0.90, 0.13), (0.90, 0.19), (0.62, 0.19), (0.56, 0.36), (0.50, 0.36), (0.57, 0.13)]), fill=255)
        d.polygon(P([(0.80, 0.28), (0.80, 0.58), (0.16, 0.84), (0.16, 0.54)]), fill=255)
        d.polygon(P([(0.84, 0.20), (0.84, 0.26), (0.04, 0.54), (0.04, 0.47)]), fill=255)
        d.polygon(P([(0.16, 0.56), (0.16, 0.82), (0.09, 0.80), (0.09, 0.60)]), fill=255)
        for i in range(4):
            x = 0.62 - i * 0.07
            d.line(P([(x, 0.40 + i * 0.028), (x, 0.62 + i * 0.028)]), fill=0, width=max(2, int(W * 0.008)))
    return raster(rows, cols, fn)


def scene_camera(cv):
    rng = cv.rng
    R, C = cv.rows, cv.cols
    cv.rain(0.3, GREEN, 0.3)
    cv.halftone(0, 0, R - 1, C // 3, RED, 0.5, 0.0, axis="c")
    ch_ = int(R * 0.62)
    cw_ = int(C * 0.52)
    m = camera_mask(ch_, cw_)
    r0, c0 = int(R * 0.06), C - cw_ - 6
    cv.clear(r0, c0, r0 + ch_, c0 + cw_)
    blit(cv, r0, c0 + 3, m, shade(GREEN, 0.5))
    blit(cv, r0, c0, m, RED, data_k=0.04, edge=BRED, shade_fn=lambda y, x: shade(RED, 0.55 + 0.45 * (1 - y)))
    # lens: glowing ring on the front face
    ly, lx = r0 + int(ch_ * 0.70), c0 + int(cw_ * 0.085)
    rr = max(3, ch_ // 10)
    for r in range(ly - rr, ly + rr + 1):
        for c in range(lx - rr * 2, lx + rr * 2 + 1):
            d = math.hypot((r - ly), (c - lx) / 2)
            if d < rr * 0.4:
                cv.put(r, c, "█", BG)
            elif d < rr * 0.7:
                cv.data(r, c, BGREEN)
            elif d < rr:
                cv.put(r, c, "█", GREEN)
    slice_glitch(cv, r0 + ch_ // 3, r0 + ch_ // 3 + 5, c0 - 4, c0 + cw_, 3, 6)
    # film strip of looped frames
    fw, fh = 26, 9
    fr = R - fh - 5
    for i in range(4):
        x0 = 6 + i * (fw + 3)
        cv.panel(fr, x0, fr + fh, x0 + fw, shade(GREEN, 0.9) if i < 3 else ORANGE, f"T-0{7-i*0}s" if False else f"LOOP {i+1}")
        for k in range(1, fh):
            t = k / fh
            cv.put(fr + k, x0 + 2 + int(t * 6), "╲", shade(GREEN, 0.5))
            cv.put(fr + k, x0 + fw - 2 - int(t * 6), "╱", shade(GREEN, 0.5))
        cv.text(fr + fh // 2, x0 + fw // 2 - 1, "▐█▌", shade(GREEN, 0.6))
        cv.text(fr + fh - 1, x0 + 2, "00:00:07", DIM)
    cv.text(fr - 2, 6, "↻ SAME 7 SECONDS. FOREVER.", BGREEN)
    cv.tag(4, 6, "CAM 14 // LOBBY", RED)
    cv.text(4, 26, "● REC", BRED)
    cv.tag(7, 6, "FEED LOOPED", GREEN)
    frame_ticks(cv, shade(RED, 0.8))


def deck_mask(rows, cols):
    def fn(d, W, H):
        d.rounded_rectangle([0, H * 0.42, W * 0.92, H], radius=int(W * 0.03), fill=255)
        d.rounded_rectangle([W * 0.04, 0, W * 0.88, H * 0.40], radius=int(W * 0.02), fill=255)
        d.rectangle([W * 0.08, H * 0.04, W * 0.84, H * 0.36], fill=0)       # screen hole
        kw, kh = W * 0.92 / 16, H * 0.5 / 5
        for i in range(5):
            for j in range(15):
                x, y = W * 0.03 + j * kw + (i % 2) * kw * 0.3, H * 0.47 + i * kh
                d.rectangle([x + kw * 0.12, y + kh * 0.15, x + kw * 0.88, y + kh * 0.78], fill=0)
        d.rectangle([W * 0.90, H * 0.62, W * 0.96, H * 0.72], fill=255)    # port
    return raster(rows, cols, fn)


def scene_deck(cv):
    rng = cv.rng
    R, C = cv.rows, cv.cols
    cv.rain(0.3, GREEN, 0.3)
    dh = int(R * 0.74)
    dw = min(int(C * 0.62), int(dh * CH / CW * 1.15))
    r0, c0 = (R - dh) // 2 + 1, (C - dw) // 2 - 10
    m = deck_mask(dh, dw)
    cv.clear(r0, c0, r0 + dh, c0 + dw)
    blit(cv, r0, c0 + 3, m, shade(GREEN, 0.4))
    blit(cv, r0, c0, m, RED, edge=BRED, shade_fn=lambda y, x: shade(RED, 0.9 - 0.4 * y))
    # screen contents
    sr0, sr1 = r0 + int(dh * 0.04) + 1, r0 + int(dh * 0.36) - 1
    sc0, sc1 = c0 + int(dw * 0.08) + 2, c0 + int(dw * 0.84) - 2
    lines = ["$ jack --deck hex7 --target kv.arcology", "[ok] neural link 98%  latency 4ms",
             "[..] breaking ICE  ▓▓▓▓▓▓▓▓░░░░ 66%", "[ok] root shell on kv-core-06",
             "[!!] trace detected  // spoofing", "$ exfil --wipe-logs ./vault/*", "  ▌"]
    for i, l in enumerate(lines):
        if sr0 + i > sr1:
            break
        col = BGREEN if l.startswith("[ok]") else (ORANGE if "!!" in l else GREEN)
        cv.text(sr0 + i, sc0, l[: sc1 - sc0], col)
    for r in range(sr0 + len(lines), sr1 + 1):
        for c in range(sc0, sc1):
            if rng.random() < 0.12:
                cv.data(r, c, shade(GREEN, 0.4))
    # cable: fat orange curve from the port to the bottom right corner
    py, px = r0 + int(dh * 0.67), c0 + int(dw * 0.96)
    for k in range(80):
        t = k / 79
        y = py + (R - py) * t * t
        x = px + (C - px) * math.sin(t * math.pi / 2) * 0.9
        for w in range(3):
            cv.put(round(y) - 1 + w, round(x), "█", ORANGE if w != 1 else BORANGE)
    cv.tag(2, 4, "HEX-7 CYBERDECK // JACKED IN", GREEN)
    cv.tag(R - 3, 4, "NEURAL LINK 98%", RED)
    frame_ticks(cv, shade(GREEN, 0.7))


def icon_mask(kind, rows, cols):
    """Block-art stage icons for the kill chain."""
    def fn(d, W, H):
        cx, cy, m = W / 2, H / 2, min(W, H) / 2
        if kind == "recon":                      # radar: rings + sweep wedge + blips
            for k, w in ((0.95, 0.07), (0.62, 0.06), (0.30, 0.06)):
                d.ellipse([cx - m * k, cy - m * k, cx + m * k, cy + m * k], outline=255, width=int(m * w))
            d.pieslice([cx - m * 0.95, cy - m * 0.95, cx + m * 0.95, cy + m * 0.95], 290, 340, fill=255)
            d.line([cx - m, cy, cx + m, cy], fill=255, width=int(m * 0.04))
            d.line([cx, cy - m, cx, cy + m], fill=255, width=int(m * 0.04))
        elif kind == "ice":                      # brick wall with a breach hole
            bw, bh = W / 4, H / 6
            for i in range(6):
                off = 0 if i % 2 == 0 else bw / 2
                for j in range(-1, 5):
                    x = j * bw + off
                    if x + bw * 0.94 <= 0 or x + bw * 0.06 >= W:
                        continue
                    d.rectangle([max(0, x + bw * 0.06), i * bh + bh * 0.1, min(W, x + bw * 0.94), i * bh + bh * 0.9], fill=255)
            d.polygon([(W * .38, H * .22), (W * .55, H * .18), (W * .7, H * .38), (W * .62, H * .7),
                       (W * .45, H * .8), (W * .3, H * .6)], fill=0)
        elif kind == "root":                     # key
            r = m * 0.42
            d.ellipse([W * 0.06, cy - r, W * 0.06 + 2 * r, cy + r], fill=255)
            d.ellipse([W * 0.06 + r * 0.55, cy - r * 0.45, W * 0.06 + r * 1.45, cy + r * 0.45], fill=0)
            d.rectangle([W * 0.06 + 2 * r - 2, cy - H * 0.07, W * 0.95, cy + H * 0.07], fill=255)
            for x in (0.72, 0.86):
                d.rectangle([W * x, cy, W * x + W * 0.07, cy + H * 0.28], fill=255)
        elif kind == "exfil":                    # vault door + arrow out
            r = m * 0.9
            vx = cx - W * 0.12
            d.ellipse([vx - r, cy - r, vx + r, cy + r], outline=255, width=int(m * 0.12))
            d.ellipse([vx - r * 0.3, cy - r * 0.3, vx + r * 0.3, cy + r * 0.3], outline=255, width=int(m * 0.1))
            for k in range(6):
                a = k * math.pi / 3
                d.line([vx + r * 0.3 * math.cos(a), cy + r * 0.3 * math.sin(a), vx + r * 0.75 * math.cos(a), cy + r * 0.75 * math.sin(a)],
                       fill=255, width=int(m * 0.08))
            d.rectangle([vx + r * 0.6, cy - H * 0.06, W * 0.82, cy + H * 0.06], fill=255)
            d.polygon([(W * 0.80, cy - H * 0.2), (W, cy), (W * 0.80, cy + H * 0.2)], fill=255)
    return raster(rows, cols, fn)


def scene_killchain(cv):
    """Four-stage pipeline: icon per stage, a lit lane, a payload riding into the active stage."""
    rng = cv.rng
    R, C = cv.rows, cv.cols
    cv.rain(0.3, GREEN, 0.28)
    stages = [("recon", "RECON", "DONE", GREEN, "47 hosts mapped"),
              ("ice", "BREAK ICE", "DONE", GREEN, "black ICE v9 down"),
              ("root", "ROOT", "ACTIVE", ORANGE, "uid=0 kv-core-06"),
              ("exfil", "EXFIL", "PENDING", RED, "vault 2.1TB queued")]
    n = len(stages)
    span = (C - 16) // n
    lane = int(R * 0.67)
    # Smaller icons on 32:9, where the long lane already fills the width.
    ih = int(R * (0.34 if C <= R * 3.1 else 0.24))
    iw = min(span - 10, int(ih * CH / CW * 1.0))
    xs = [8 + span * i + span // 2 for i in range(n)]
    # lane: done green, active stretch orange, pending dim red dashes
    for c in range(4, C - 4):
        if c < xs[1]:
            col, ch1 = GREEN, "█"
        elif c < xs[2]:
            col, ch1 = ORANGE, "█"
        else:
            col, ch1 = shade(RED, 0.5), "█" if (c // 3) % 2 else " "
        cv.put(lane - 1, c, "▄", col)
        cv.put(lane + 1, c, "▀", col)
        if c < xs[2] and c % 4 == 0:
            cv.put(lane, c, "›", BG, bg=col)
        elif c < xs[2]:
            cv.put(lane, c, " ", col, bg=shade(col, 0.5))
        elif ch1 != " ":
            cv.put(lane, c, "─", col)
    # payload riding the lane into ROOT, with a trail
    px = xs[2] - iw // 2 - 8
    for k, g in enumerate("░▒▓"):
        cv.text(lane, px - 9 + k * 3, g * 3, BORANGE)
    cv.text(lane - 1, px, "▗██▖", BORANGE); cv.text(lane, px, "████", BORANGE); cv.text(lane + 1, px, "▝██▘", BORANGE)
    cv.text(lane - 3, px - 4, "PAYLOAD 4.2MB", BORANGE)
    for i, (kind, name, st, col, log) in enumerate(stages):
        x = xs[i]
        pend = st == "PENDING"
        m = icon_mask(kind, ih, iw)
        r0 = lane - 4 - ih
        c0 = x - iw // 2
        cv.clear(r0 - 1, c0 - 2, r0 + ih, c0 + iw + 3)
        edge = {0: BGREEN, 1: BGREEN, 2: BORANGE}.get(i, BRED)
        if pend:
            blit(cv, r0, c0, m, shade(RED, 0.75), outline=True, data_k=0.15, data_col=shade(RED, 0.35))
        else:
            blit(cv, r0, c0 + 2, m, shade(GREEN if i != 2 else RED, 0.4))
            blit(cv, r0, c0, m, col, data_k=0.08, data_col=shade(col, 0.7), edge=edge)
        # node on the lane
        for dr in (-2, -1, 0, 1, 2):
            for dc in range(-3, 4):
                if abs(dr) == 2 or abs(dc) == 3:
                    cv.put(lane + dr, x + dc, "█", col if not pend else shade(RED, 0.6))
        cv.put(lane, x, "◆", BG if not pend else shade(RED, 0.8))
        lr = lane + 4
        cv.clear(lr, x - 12, lr + 3, x + 12)
        cv.text(lr, x - 6, f"0{i + 1}", DIM)
        cv.tag(lr, x - 3, name, col if not pend else shade(RED, 0.7))
        mark = "✓ " if st == "DONE" else "▶ " if st == "ACTIVE" else "· "
        cv.text(lr + 2, x - len(log) // 2, log, shade(col, 0.85) if not pend else DIM)
        cv.text(lr + 3, x - 4, mark + st, col if not pend else shade(RED, 0.7))
    cv.tag(2, 4, "KILL CHAIN // OP NIGHTGLASS", RED)
    cv.text(2, 34, "STAGE 3/4  ▰▰▰▱", ORANGE)
    cv.halftone(R - 7, 0, R - 1, C - 1, RED, 0.0, 0.7)
    frame_ticks(cv, shade(RED, 0.8))


SCENES = {"wordmark": scene_wordmark, "tower": scene_tower, "chip": scene_chip,
          "killchain": scene_killchain, "servers": scene_servers, "globe": scene_globe,
          "camera": scene_camera, "deck": scene_deck}
FILES = {"wordmark": "1-netrunner", "tower": "2-tower", "chip": "3-chip", "killchain": "4-killchain",
         "servers": "5-servers", "globe": "6-globe", "camera": "7-camera", "deck": "8-deck"}


# ---------------------------------------------------------------- render
def render(cv, size, bloom=0.5):
    W, H = size
    ox, oy = (W - cv.cols * CW) // 2, (H - cv.rows * CH) // 2
    base = Image.new("RGB", (W, H), tuple(int(v * 255) for v in BG))
    glyphs = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(glyphs)
    mono_f, mono_i = font_path("JetBrainsMono Nerd Font:style=Regular")
    cjk_f, cjk_i = font_path("Noto Sans CJK JP:style=Regular")
    mono = ImageFont.truetype(mono_f, 21, index=mono_i)
    cjk = ImageFont.truetype(cjk_f, 20, index=cjk_i)
    to8 = lambda c: tuple(int(np.clip(v, 0, 1) * 255) for v in c)
    for r in range(cv.rows):
        for c in range(cv.cols):
            x, y = ox + c * CW, oy + r * CH
            if cv.has_bg[r, c]:
                d.rectangle([x, y, x + CW - 1, y + CH - 1], fill=to8(cv.bg[r, c]))
            ch = cv.ch[r, c]
            if ch == " ":
                continue
            col = to8(cv.fg[r, c])
            if ch in BLOCKS:
                for x0, y0, x1, y1 in BLOCKS[ch]:
                    d.rectangle([x + round(x0 * CW), y + round(y0 * CH),
                                 x + round(x1 * CW) - 1, y + round(y1 * CH) - 1], fill=col)
            elif ch in KATA:
                d.text((x + CW / 2, y + CH / 2), ch, font=cjk, fill=col, anchor="mm")
            else:
                d.text((x + CW / 2, y + CH / 2), ch, font=mono, fill=col, anchor="mm")
    g = np.asarray(glyphs, np.float32) / 255
    b = np.asarray(base, np.float32) / 255
    b1 = np.asarray(glyphs.filter(ImageFilter.GaussianBlur(6)), np.float32) / 255
    b2 = np.asarray(glyphs.filter(ImageFilter.GaussianBlur(24)), np.float32) / 255
    halo = np.clip(b1 * 0.7 + b2 * 1.1, 0, 1) * bloom
    lit = g.sum(-1, keepdims=True) > 0.02
    out = np.where(lit, g, b + halo)
    sl = (np.arange(H) % 3 == 2)[:, None, None]
    out = out * np.where(sl, 0.92, 1.0)
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8))


def build(scene, size, seed):
    W, H = size
    cv = Cells(W // CW, H // CH, random.Random(seed))
    SCENES[scene](cv)
    return render(cv, size)


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        sys.exit(1)
    which = args[0]
    opts = dict(zip(args[1::2], args[2::2]))
    size = tuple(int(v) for v in opts.get("--size", "2560x1600").split("x"))
    # Wide renders live outside backgrounds/ so the wallpaper picker doesn't
    # list every scene twice; INSTALL.md says how to swap them in.
    #   ratio <= 2      -> backgrounds/        (16:10 default set)
    #   2 < ratio < 3   -> extras/ultrawide/   uw-*  (21:9, e.g. 3440x1440)
    #   ratio >= 3      -> extras/superwide/   sw-*  (32:9, e.g. 5120x1440)
    ratio = size[0] / size[1]
    if ratio >= 3:
        folder, prefix = os.path.join("extras", "superwide"), "sw-"
    elif ratio > 2:
        folder, prefix = os.path.join("extras", "ultrawide"), "uw-"
    else:
        folder, prefix = "backgrounds", ""
    out = opts.get("--out", os.path.normpath(os.path.join(HERE, "..", folder)))
    seed = int(opts.get("--seed", 77))
    os.makedirs(out, exist_ok=True)
    names = list(SCENES) if which == "all" else [which]
    for n in names:
        img = build(n, size, seed)
        path = os.path.join(out, f"{prefix}{FILES[n]}.png")
        img.save(path, optimize=True)
        print(path)


if __name__ == "__main__":
    main()
