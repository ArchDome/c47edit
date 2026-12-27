"""Automated headless test (install rebuilt first): c47gfx TextureFilterAll (texrep.rs filter_original, env C47GFX_FILTERALL=1): trilinear + anisotropy on every original world
texture that has a second mip level. Lockstep C1_4, c47gfx via the install's ASI loader (gfx_common.start_early), no texture replacement.
pass = filtered > 100 textures (c47gfx_texrep(6)), world textures seen (13) > 100, the picture is not blank (luminance > 15) and differs from the plain one
       (mean |diff| < 12: not broken textures), the game is alive. Pictures test-results/filter_all/{plain,filter}.png.
(2026-12-05: the lower bound (was > 0.3) is gone: at 1280x720 (the install's h1w.asi, loaded by the ASI loader) plain vs filter
 measured 0.03-0.12 while plain vs plain again already differs 0.21, so a lower bound only tests run-to-run noise; the counters
 above are what prove the filter ran.)"""
import os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from gfx_common import GFX, start_early
RUN_ALONE = True    # loads the install's plugins; with other games running the camera started turned (2026-12-14: 33 mean diff in parallel, 0.3 alone)
OUT = os.path.join(TOOLS, "test-results", "filter_all")
STOCK = "--stock" in sys.argv   # the "filter" game without C47GFX_FILTERALL=1 (expected FAIL). The env itself is no sabotage:
                                # run() sets and pops it, and c47gfx comes in through the ASI loader (no ini / no_plugin)
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (batch 4 proofs: tasks/notes/test-audit-antigravity.md)

def run(name, on):
    if on: os.environ["C47GFX_FILTERALL"] = "1"
    try: g = start_early("C1_HongKong/C1_4.zip", GFX, False, lock=True, cmds=["god 1"], timeout=240)
    finally: os.environ.pop("C47GFX_FILTERALL", None)
    try:
        g.step(40); p = os.path.join(OUT, name + ".png"); g.shot(p)
        info = [g.plugin_call(GFX, "c47gfx_texrep", (i,)) for i in (6, 13, 15)]
        return np.asarray(Image.open(p).convert("RGB")).astype(np.float32), info, g.alive()
    finally: g.close()

def main():
    os.makedirs(OUT, exist_ok=True)
    plain, _, a0 = run("plain", False)
    img, info, alive = run("filter", not STOCK)
    d = float(np.abs(img - plain).mean()); lum = float(img.mean())
    print("filtered %d, world seen %d, on %d; mean |diff| %.2f, luminance %.1f, alive %s" % (info[0], info[1], info[2], d, lum, alive and a0))
    ok = alive and a0 and info[0] > 100 and info[1] > 100 and info[2] == 1 and lum > 15 and d < 12
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
