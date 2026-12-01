#!/usr/bin/env -S uv run --script
# /// script
# dependencies = ["numpy", "pillow"]
# ///
"""Render the NETRUNNER wallpapers: a dark board-formed concrete wall lit only by
the wordmark, which acts as the light source (like the doorways in the set).

  tools/make-wallpaper.py red  out.jpg   # A: blood-red, matches the set
  tools/make-wallpaper.py glow out.jpg   # C: red core, orange rim, teal ambient,
                                         #    chromatic offset + scanlines
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, str(Path(__file__).parent))
import wordmark  # noqa: E402

W, H = 3168, 1344
CELL = 17  # 97 cols * 17 = 1649 px wide: well inside the centred 16:10 crop (~2150 px)
rng = np.random.default_rng(2077)


def srgb_to_lin(c):
    c = np.asarray(c, dtype=np.float32) / 255
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def lin_to_srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - 0.055)


def hexc(h):
    return srgb_to_lin([int(h[i:i + 2], 16) for i in (1, 3, 5)])


def noise(scale_x, scale_y, octaves=5, persistence=0.55):
    """Fractal value noise via upscaled random grids."""
    out = np.zeros((H, W), np.float32)
    amp, total = 1.0, 0.0
    for o in range(octaves):
        gw = max(2, int(W / scale_x * 2 ** o))
        gh = max(2, int(H / scale_y * 2 ** o))
        g = rng.random((gh, gw)).astype(np.float32)
        img = Image.fromarray((g * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
        out += amp * (np.asarray(img, np.float32) / 255)
        total += amp
        amp *= persistence
    return out / total


def blur(a, r):
    img = Image.fromarray(np.clip(a * 255 / max(a.max(), 1e-6), 0, 255).astype(np.uint8))
    return np.asarray(img.filter(ImageFilter.GaussianBlur(r)), np.float32) / 255 * max(a.max(), 1e-6)


def concrete():
    """Albedo of a board-formed concrete wall, 0..1."""
    base = 0.24 + 0.22 * noise(500, 500, 6)
    streaks = noise(60, 900, 4)  # vertical water staining
    base *= 0.78 + 0.35 * streaks
    pores = rng.random((H, W)).astype(np.float32)
    base *= 1 - 0.25 * (pores > 0.985)
    base *= 0.92 + 0.08 * rng.random((H, W)).astype(np.float32)
    # formwork panel seams + tie holes
    pw, ph = 396, 336
    yy, xx = np.mgrid[0:H, 0:W]
    seam_v = ((xx + 18) % pw) < 3
    seam_h = ((yy + 40) % ph) < 3
    base *= np.where(seam_v | seam_h, 0.55, 1.0)
    for cx in range(-18 + pw // 4, W, pw // 2):
        for cy in range(-40 + ph // 4, H, ph // 2):
            m = (xx[cy - 8:cy + 8, cx - 8:cx + 8] - cx) ** 2 + (yy[cy - 8:cy + 8, cx - 8:cx + 8] - cy) ** 2 < 12 if 8 <= cx < W - 8 and 8 <= cy < H - 8 else None
            if m is not None:
                base[cy - 8:cy + 8, cx - 8:cx + 8] *= np.where(m, 0.7, 1.0)
    return np.clip(base, 0, 1)


def text_mask():
    g = np.array(wordmark.grid(), dtype=np.float32)
    img = Image.fromarray((g * 255).astype(np.uint8)).resize((g.shape[1] * CELL, g.shape[0] * CELL), Image.NEAREST)
    m = np.zeros((H, W), np.float32)
    th, tw = img.size[1], img.size[0]
    y0, x0 = (H - th) // 2 - CELL, (W - tw) // 2
    m[y0:y0 + th, x0:x0 + tw] = np.asarray(img, np.float32) / 255
    return m


def render(variant):
    albedo = concrete()
    mask = text_mask()
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

    # light the text throws onto the wall
    spill = (0.7 * blur(mask, 18) + 1.0 * blur(mask, 70) + 0.8 * blur(mask, 220) + 0.3 * blur(mask, 600))
    spill = spill / spill.max()

    red = hexc("#ff2a22")
    if variant == "red":
        light = spill[..., None] ** 1.1 * red * 4.0
        ambient = np.zeros(3, np.float32) + 0.004
        img = albedo[..., None] * (light + ambient)
        core = hexc("#ff2418") * 1.0
        hot = hexc("#ffd2c8")
        inner = blur(mask, 2.5)
        emissive = mask[..., None] * (core * 0.9 + hot * 0.12 * inner[..., None])
        bloom = (blur(mask, 6) * 0.6 + blur(mask, 25) * 0.35)[..., None] * red * 1.4
    else:  # glow: red core, orange rim, teal ambient from the frame edges
        orange = hexc("#ff8c1a")
        teal = hexc("#2f9e78")
        light = spill[..., None] ** 1.1 * (0.85 * red + 0.15 * orange) * 4.0
        edge = np.clip(np.abs(xx - W / 2) / (W / 2), 0, 1)
        teal_amb = (np.clip((edge - 0.55) / 0.45, 0, 1) ** 1.6)[..., None] * teal * 0.3
        img = albedo[..., None] * (light + teal_amb + 0.004)
        er = Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(7))
        eroded = np.asarray(er, np.float32) / 255
        rim = np.clip(mask - eroded, 0, 1)
        core = hexc("#ff2418") * 1.0
        emissive = mask[..., None] * core * 0.9 + rim[..., None] * orange * 1.6
        bloom = (blur(mask, 6) * 0.5 + blur(mask, 25) * 0.35)[..., None] * red * 1.3 + blur(rim, 8)[..., None] * orange * 0.9
        # subtle teal chromatic ghost, offset down-right of the letters
        ghost = np.clip(np.roll(np.roll(mask, 7, axis=1), 4, axis=0) - mask, 0, 1)
        emissive = emissive + ghost[..., None] * hexc("#4cb88f") * 0.55

    img = img + emissive + bloom

    # vignette
    d = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    img *= (1 - 0.55 * np.clip(d - 0.35, 0, 1) ** 1.3)[..., None]

    # tonemap, then grain
    img = 1 - np.exp(-img * 1.25)
    out = lin_to_srgb(img)
    out += (rng.normal(0, 0.012, (H, W)).astype(np.float32))[..., None]

    if variant == "glow":
        # light scanlines
        out *= (1 - 0.07 * ((np.arange(H) % 4) < 1))[:, None, None]

    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8))


if __name__ == "__main__":
    variant, dest = sys.argv[1], sys.argv[2]
    render(variant).save(dest, quality=93, subsampling=0)
    print(dest)
