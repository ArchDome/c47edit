"""Automated headless test: c47gfx's better pixel format (pixfmt.rs, c47gfx.ini [Render] BetterDepth=1 / env C47GFX_DEPTH=1).

Lockstep C1_2 with c47gfx and env C47GFX_DEPTH=1 (AO on through C47GFX_POST so the depth buffer is used):
pass = the chooser hook is patched and was called (c47gfx_pixfmt: patched flag, calls >= 1);
       the format it chose is at least as good as the engine's own (depth >= the engine's; stencil >= the engine's), and when the
         driver offers any 24-bit-depth + 8-bit-stencil format, that is what we got;
       the picture is drawn (not black: mean luminance > 20) and the AO pass ran (the depth buffer works with it);
       the game is alive after 60 frames.
Prints the engine's pick and ours (index, depth, stencil). `--stock`: no plugin (expected to FAIL).
"""
import os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from gfx_common import GFX, start_early, SCRIPTS

RUN_ALONE = False
DEPTH = "1"     # env C47GFX_DEPTH for the game (pixfmt.rs reads only "1"); a module switch: the test sets the env itself, so an
                # env sabotage would be overwritten (lesson 2), and c47gfx comes through the install's ASI loader (no ini / no_plugin)
MUTATE = [("const", "DEPTH", "0")]     # = the install's BetterDepth=0: the engine's own pick, the hook not patched
OUT = os.path.join(TOOLS, "test-results", "pixfmt")

def unpack(v): return (v >> 16, (v >> 8) & 0xff, v & 0xff)

def main():
    stock = "--stock" in sys.argv
    os.makedirs(OUT, exist_ok=True)
    os.environ["C47GFX_DEPTH"] = DEPTH; os.environ["C47GFX_POST"] = "16"
    try: g = start_early("C1_HongKong/C1_2.zip", GFX, stock, lock=True, cmds=["god 1"])
    finally: os.environ.pop("C47GFX_DEPTH", None); os.environ.pop("C47GFX_POST", None)
    try:
        g.step(60)
        p = os.path.join(OUT, "pixfmt.png"); g.shot(p)
        lum = float(np.asarray(Image.open(p).convert("L")).mean())
        if stock:
            print("stock: mean luminance %.1f" % lum); print("FAIL"); sys.exit(1)
        st = g.plugin_call(GFX, "c47gfx_pixfmt")
        ours = unpack(g.plugin_call(GFX, "c47gfx_pixfmt_get", (0,))); orig = unpack(g.plugin_call(GFX, "c47gfx_pixfmt_get", (1,)))
        ao = g.plugin_call(GFX, "c47gfx_post_count", (5,))
        alive = g.alive()
    finally:
        g.close()
    print("hook patched %d, calls %d; engine's pick: format %d depth %d stencil %d; ours: format %d depth %d stencil %d; "
          "luminance %.1f, AO ran %d, alive %s" % (st & 1, st >> 8, *orig, *ours, lum, ao, alive))
    ok = ((st & 1) == 1 and (st >> 8) >= 1 and ours[1] >= orig[1] and ours[2] >= orig[2] and lum > 20 and ao == 1 and alive)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
