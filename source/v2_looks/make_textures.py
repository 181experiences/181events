#!/usr/bin/env python3
"""The surfaces for the version 2.0 looks, made here so nothing is borrowed:
limestone, pale marble, dark marble and brushed steel. Every one repeats
without a seam. Run: python make_textures.py -> tex/*.jpg
"""
import os
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "tex")
rng = np.random.default_rng(181)


def layer(n_x, n_y, w, h):
    """Smooth noise on an n_x by n_y grid, stretched to w by h, repeating."""
    g = rng.random((n_y, n_x)).astype(np.float32)
    pad = 3
    g = np.pad(g, pad, mode="wrap")
    sx, sy = w / n_x, h / n_y
    im = Image.fromarray(g, mode="F").resize((round(g.shape[1] * sx), round(g.shape[0] * sy)), Image.BICUBIC)
    a = np.asarray(im)
    x0, y0 = round(pad * sx), round(pad * sy)
    return a[y0:y0 + h, x0:x0 + w]


def cloud(w, h, base=4, octaves=6, fall=0.5, sx=1.0, sy=1.0):
    out = np.zeros((h, w), np.float32); amp = 1.0; tot = 0.0
    for o in range(octaves):
        n = base * 2 ** o
        out += amp * layer(max(2, round(n * sx)), max(2, round(n * sy)), w, h)
        tot += amp; amp *= fall
    out /= tot
    return (out - out.min()) / (out.max() - out.min())


def veins(w, h, turns, warp, width, drift):
    """Lines where a slow wave crosses zero. The wave runs one way across the
    slab and is only nudged off course, so the veins travel together the way
    they do in a block, and never close into rings. turns must be whole
    numbers so the wave meets itself at the edges."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    a, b = turns
    phase = (a * xx / w + b * yy / h) * 2 * np.pi
    bend = cloud(w, h, 2, 3, 0.4) - 0.5            # the long wander
    shake = cloud(w, h, 14, 3, 0.5) - 0.5          # the small tremor of a crack
    f = np.sin(phase + 2 * np.pi * (warp * bend + drift * shake))
    return np.exp(-(f / width) ** 2)


def save(name, rgb, q=86):
    Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB").save(os.path.join(OUT, name), quality=q, optimize=True, progressive=True)
    print(name, rgb.shape[1], "x", rgb.shape[0], os.path.getsize(os.path.join(OUT, name)) // 1024, "KB")


def mix(c0, c1, t):
    c0 = np.array(c0, np.float32); c1 = np.array(c1, np.float32)
    return c0 + (c1 - c0) * t[..., None]


def limestone(w=1200, h=1200):
    # soft beds laid flat, a little cloud, and the small pits a honed block keeps
    beds = cloud(w, h, 3, 6, 0.55, sx=0.35, sy=3.0)
    fog = cloud(w, h, 3, 5)
    grain = cloud(w, h, 96, 2)
    t = 0.55 * beds + 0.35 * fog + 0.10 * grain
    rgb = mix((226, 217, 201), (246, 241, 231), t)
    pits = cloud(w, h, 60, 3, 0.6, sx=2.2, sy=0.9)
    rgb -= (np.clip(pits - 0.76, 0, 1) * 70)[..., None] * np.array([1.0, 1.02, 1.08], np.float32)
    save("limestone.jpg", rgb)


def marble_pale(w=1400, h=1400):
    fog = cloud(w, h, 2, 6)
    rgb = mix((231, 228, 222), (250, 249, 246), fog)
    smoke = veins(w, h, (1, 2), 0.55, 0.55, 0.02) * cloud(w, h, 3, 4)
    v1 = veins(w, h, (1, 2), 0.55, 0.045, 0.03) * (0.25 + 0.75 * cloud(w, h, 3, 3))
    v2 = veins(w, h, (2, 3), 0.50, 0.020, 0.04) * cloud(w, h, 4, 3) ** 1.4
    v3 = veins(w, h, (3, 5), 0.45, 0.010, 0.05) * cloud(w, h, 6, 3) ** 2
    rgb = mix_px(rgb, (186, 183, 180), 0.34 * smoke)
    rgb = mix_px(rgb, (138, 136, 136), 0.50 * v1)
    rgb = mix_px(rgb, (178, 150, 104), 0.50 * v2)   # the warm thread
    rgb = mix_px(rgb, (112, 112, 118), 0.42 * v3)
    save("marble-pale.jpg", rgb)


def mix_px(rgb, colour, t):
    c = np.array(colour, np.float32)
    return rgb + (c - rgb) * np.clip(t, 0, 1)[..., None]


def marble_dark(w=1400, h=1400):
    fog = cloud(w, h, 2, 6)
    rgb = mix((12, 11, 12), (31, 28, 28), fog)
    smoke = veins(w, h, (1, 2), 0.60, 0.50, 0.02) * cloud(w, h, 3, 4)
    v1 = veins(w, h, (1, 2), 0.60, 0.018, 0.03) * (0.2 + 0.8 * cloud(w, h, 3, 3))
    v2 = veins(w, h, (2, 3), 0.50, 0.014, 0.04) * cloud(w, h, 4, 3) ** 1.3
    v3 = veins(w, h, (3, 5), 0.45, 0.008, 0.05) * cloud(w, h, 6, 3) ** 2
    rgb = mix_px(rgb, (70, 64, 60), 0.30 * smoke)
    rgb = mix_px(rgb, (206, 200, 190), 0.34 * v1 ** 1.6)
    rgb = mix_px(rgb, (196, 154, 88), 0.62 * v2)    # brass in the stone
    rgb = mix_px(rgb, (226, 222, 214), 0.34 * v3)
    save("marble-dark.jpg", rgb)


def steel(w=1200, h=600):
    # brushed along its length: long streaks, each row its own shade
    rows = layer(2, h // 1, 8, h)[:, :1]
    rows = np.repeat(rows, w, axis=1)
    streak = cloud(w, h, 2, 5, 0.6, sx=0.25, sy=60.0)
    fine = cloud(w, h, 2, 3, 0.7, sx=1.0, sy=150.0)
    t = 0.45 * streak + 0.35 * fine + 0.20 * rows
    t = (t - t.min()) / (t.max() - t.min())
    rgb = mix((104, 110, 118), (188, 194, 202), t)
    save("steel.jpg", rgb, q=84)
    dark = mix((24, 28, 34), (62, 68, 77), t)
    save("steel-dark.jpg", dark, q=84)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    limestone(); marble_pale(); marble_dark(); steel()
