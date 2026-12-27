r"""Finer grain for a tiny ground texture that a level stretches over many metres (owner playtests 016 / 017: dirt strips at the C1 restaurant).
  python tools/c47_tex_self_detail.py OUTDIR [NAME ...]       (default name Soil_01; OUTDIR is required, nothing is written into a pack by default)
Soil_01 is 32 px and one copy covers 4 to 16 m of ground in C1_2, so any upscale is a blur or (Real-ESRGAN twice) invented brick ruins. This adds no
new motif: the texture's own grain, drawn 4, 8 and 16 times smaller in randomly placed soft patches, goes on top of a softened copy of the original.
1024 px, seamless, the mean colour is kept, same picture each run (fixed seed). Opaque textures only."""
import os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
SIZE = 1024
LAYERS = ((4, 0.55), (8, 0.60), (16, 0.45))      # (times smaller, strength)
KEEP = 0.45                                      # contrast left of the original's large blotches

def wrap_up(a, n):
    """a tiling picture (h, w, 3) enlarged to n x n without a seam."""
    w = a.shape[1]; big = Image.fromarray(np.tile(a, (3, 3, 1))).resize((3 * n, 3 * n), Image.BICUBIC)
    return np.asarray(big.crop((n, n, 2 * n, 2 * n)), np.float32)

def grain(src, cell, rng):
    """SIZE x SIZE of the source's grain with one copy = cell px: soft round patches from random places and turns, wrapped at the edges."""
    up = wrap_up(src, cell); mean = up.mean((0, 1)); tiled = Image.fromarray(np.tile(up, (3, 3, 1)).clip(0, 255).astype(np.uint8))
    p = cell; t = (np.arange(p) + 0.5) / p; w1 = np.sin(np.pi * t) ** 2; w = (w1[:, None] * w1[None, :])[..., None]
    out = np.zeros((SIZE, SIZE, 3), np.float32); ww = np.zeros((SIZE, SIZE, 1), np.float32); step = p // 2
    for y in range(0, SIZE, step):
        for x in range(0, SIZE, step):
            c = p * 1.5 + rng.uniform(-p / 3, p / 3, 2)          # any angle: only right angles look like woven cloth
            q = tiled.rotate(float(rng.uniform(0, 360)), Image.BICUBIC, center=tuple(c)).crop((int(c[0]) - p // 2, int(c[1]) - p // 2, int(c[0]) - p // 2 + p, int(c[1]) - p // 2 + p))
            q = np.asarray(q, np.float32) - mean
            iy = (y + np.arange(p)) % SIZE; ix = (x + np.arange(p)) % SIZE
            out[np.ix_(iy, ix)] += q * w; ww[np.ix_(iy, ix)] += w * w
    return out / np.sqrt(ww)                     # keeps the grain's contrast where patches overlap

def build(src):
    rng = np.random.default_rng(47); base = wrap_up(src, SIZE); mean = src.astype(np.float32).mean((0, 1))
    out = mean + (base - mean) * KEEP
    for k, s in LAYERS: out += grain(src, SIZE // k, rng) * s
    out += mean - out.mean((0, 1))
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))

if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0].startswith("-"): print(__doc__); sys.exit(2)
    from c47_tex_upscale import SRC
    os.makedirs(a[0], exist_ok=True)
    for n in a[1:] or ["Soil_01"]:
        im = Image.open(os.path.join(SRC, n + ".png"))
        if im.mode == "RGBA" and im.getextrema()[3][0] < 255: print(n, "has alpha: skipped"); continue
        build(np.asarray(im.convert("RGB"))).save(os.path.join(a[0], n + ".png")); print(n, "ok", SIZE)
