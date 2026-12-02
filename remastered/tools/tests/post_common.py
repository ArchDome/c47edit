"""Shared helpers for the c47gfx post-processing tests (test_post_bloom / test_post_fxaa / test_post_ssao).

shots(level, modes): one lockstep game with c47gfx patched (env C47GFX_POST=0) and every effect off; for each
(name, mask, params) the effect mask is set (c47gfx_post_set) and strengths too (c47gfx_post_param(i, v)), then one
screenshot of the same frozen frame (shot() runs frames at dt 0). The shots go to test-results/post_fx/<tag>_<name>.png
(a before/after pair for the eye: "<tag>_off" vs "<tag>_<effect>"). stock=True: no plugin (expected to FAIL).
Returns (shots {name: float RGB array}, state {flags, pre_hud, fbo, ao}).
"""
import os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from gfx_common import GFX

OUT = os.path.join(TOOLS, "test-results", "post_fx")

def load(p): return np.asarray(Image.open(p).convert("RGB")).astype(np.float32)
def lum(a): return a @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
def detail(a):
    """Fine detail / edge contrast: mean |luminance - its 3x3 mean|."""
    l = lum(a); p = np.pad(l, 1, mode="edge")
    m = sum(p[1 + dy:1 + dy + l.shape[0], 1 + dx:1 + dx + l.shape[1]] for dy in (-1, 0, 1) for dx in (-1, 0, 1)) / 9
    return float(np.abs(l - m).mean())

HUD = [(10, 10, 112, 54), (464, 8, 632, 44)]     # health panel top left, weapon panel top right (640x480)
def hud_change(a, off):
    """Mean |diff| over the HUD's green ink (text, frames, icons) - drawn after the pass, it should not change."""
    o = np.concatenate([off[y0:y1, x0:x1].reshape(-1, 3) for x0, y0, x1, y1 in HUD])
    b = np.concatenate([a[y0:y1, x0:x1].reshape(-1, 3) for x0, y0, x1, y1 in HUD])
    ink = (o[:, 1] > 110) & (o[:, 1] > o[:, 0] + 30)
    return float(np.abs(b - o)[ink].mean()) if ink.sum() > 50 else 99.0

def shots(level, modes, tag, stock=False, warm=20):
    if not stock: os.environ["C47GFX_POST"] = "0"
    try: g = headless.Game(level, lock=True, cmds=["god 1"], plugins=[] if stock else [GFX])
    finally: os.environ.pop("C47GFX_POST", None)
    os.makedirs(OUT, exist_ok=True)
    out, st = {}, {"flags": 0, "pre_hud": 0, "fbo": 0, "ao": 0}
    try:
        g.step(warm)
        for m in modes:
            name, mask, params = m[:3]
            extra = m[3] if len(m) > 3 else ()       # optional 4th item: [(export name, args)] called after the mask is set
            if not stock:
                for i, v in params or ():
                    g.plugin_call(GFX, "c47gfx_post_param", (i, v))
                g.plugin_call(GFX, "c47gfx_post_set", (mask,))
                for fn, args in extra:
                    g.plugin_call(GFX, fn, args)
            p = os.path.join(OUT, ("stock_" if stock else "") + tag + "_" + name + ".png")
            g.shot(p); out[name] = load(p)
            if not stock and mask & 16:
                st["ao"] = g.plugin_call(GFX, "c47gfx_post_count", (5,))
        if not stock:
            st["flags"] = g.plugin_call(GFX, "c47gfx_post")
            st["pre_hud"] = g.plugin_call(GFX, "c47gfx_post_count", (2,))
            st["fbo"] = g.plugin_call(GFX, "c47gfx_post_count", (4,))
        f = st["flags"]
        print("c47gfx_post = 0x%x: patched %d, programs %s, BeginView hooked %d, FBOs %d, frames before the HUD %d"
              % (f & 0xff, f & 1, "built" if f & 2 else ("FAILED" if f & 4 else "not built"), (f >> 4) & 1, st["fbo"],
                 st["pre_hud"]))
        return out, st
    finally:
        g.close()

def plumbing_ok(st):
    """Patched, programs built, BeginView hooked, FBOs usable, the pass ran before the HUD."""
    return (st["flags"] & 0x13) == 0x13 and st["fbo"] == 1 and st["pre_hud"] > 0
