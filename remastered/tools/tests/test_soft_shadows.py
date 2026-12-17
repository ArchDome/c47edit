"""Automated headless test: soft shadows, step 1 + 2 (texrep.rs SoftTextures, post.rs AOContact).

Part A, soft blob shadows: lockstep C1_4 (the restaurant), c47gfx in a temp folder with env C47GFX_SOFT=shadow and
C47GFX_TEXLOG=1: every texture whose name contains the test word (default "compass": the engine has NO shadow texture, character shadows are untextured polygons; SoftTextures only reaches the 0xfb83700 uploads = HUD) is feathered (box blur, radius 2) when the engine uploads it.
  pass = the hook is installed and softened >= 1 texture (c47gfx_texrep(5)); the log lists them ("softened <name> w h r") and
         the picture differs from the same frozen warm-up without the env (mean |diff| > 0.03 (the HUD compass is small)); the game is alive.
  If no texture name contains "shadow" the test says so and FAILS: read c47gfx_textures.log for the real name and pass it with
  C47GFX_SOFT / [Render] SoftTextures (the engine's shadow texture name is not known yet).
Part B, contact shadows: the same level with AO on, AOContact 0 vs 100 (c47gfx_post_param 8): mean luminance with contact
  at least 0.3 % lower, and only darker (under 0.5 % of pixels brighter by > 3).
Shots: test-results/soft_shadows/*.png. `--stock`: no plugin (expected to FAIL).
"""
import os, shutil, sys, tempfile
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from gfx_common import GFX, start_early, SCRIPTS
from post_common import shots, lum, plumbing_ok

RUN_ALONE = False
OUT = os.path.join(TOOLS, "test-results", "soft_shadows")
LEVEL = "C1_HongKong/C1_4.zip"

def run(soft, plug, stock, tag):
    if soft: os.environ["C47GFX_SOFT"] = os.environ.get("C47_SOFTWORD", "compass"); os.environ["C47GFX_TEXLOG"] = "1"
    try: g = start_early(LEVEL, plug, stock, lock=True, cmds=["god 1"], timeout=240)
    finally: os.environ.pop("C47GFX_SOFT", None); os.environ.pop("C47GFX_TEXLOG", None)
    try:
        g.step(40)
        p = os.path.join(OUT, tag + ".png"); g.shot(p)
        n = g.plugin_call(plug, "c47gfx_texrep", (5,)) if (soft and not stock) else 0
        return np.asarray(Image.open(p).convert("RGB")).astype(np.float32), n, g.alive()
    finally:
        g.close()

def main():
    stock = "--stock" in sys.argv
    os.makedirs(OUT, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="c47_soft_"); plug = os.path.join(tmp, "c47gfx.asi"); shutil.copy2(GFX, plug)
    with open(os.path.join(tmp, "c47gfx.ini"), "w") as f: f.write("[Render]\nTextureReplace=0\n")
    plain, _, _ = run(False, plug, stock, "plain")
    soft, n, alive = run(True, plug, stock, "soft")
    if stock: print("stock: no hook"); print("FAIL"); sys.exit(1)
    log = os.path.join(SCRIPTS, "c47gfx_textures.log")
    lines = open(log, errors="replace").read().splitlines() if os.path.exists(log) else []
    sl = [l for l in lines if l.startswith("softened")]; names = sorted({l.split()[1] for l in lines if len(l.split()) > 1})
    diff = float(np.abs(soft - plain).mean())
    print("part A: softened %d textures; log has %d softened lines %s; %d distinct names; mean |diff| %.2f; alive %s"
          % (n, len(sl), [l.split()[1] for l in sl[:5]], len(names), diff, alive))
    if n == 0: print("  no texture name contains 'shadow'; some names:", names[:25])
    a_ok = n >= 1 and len(sl) >= 1 and diff > 0.03 and alive
    s, st = shots(LEVEL, [("ao", 16, [(8, 0)]), ("contact", 16, [(8, 100)])], "contact", False)
    ao, ct = s["ao"], s["contact"]
    la, lc = lum(ao), lum(ct)
    ratio = float(lc.mean() / max(la.mean(), 1e-3)); brighter = float((lc > la + 3).mean())
    print("part B: contact vs plain AO: brightness x%.4f, brighter pixels %.3f %%" % (ratio, 100 * brighter))
    b_ok = plumbing_ok(st) and st["ao"] == 1 and ratio <= 0.997 and brighter < 0.005
    ok = a_ok and b_ok
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
