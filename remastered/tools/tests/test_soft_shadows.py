"""Automated headless test: soft shadows, step 1 + 2 (texrep.rs SoftTextures, post.rs AOContact).

Part A, soft blob shadows: lockstep C1_4 (the restaurant), c47gfx in a temp folder with env C47GFX_SOFT=shadow and
C47GFX_TEXLOG=1: every texture whose name contains the test word (default "healthtitle", the HUD's "HEALTH" label - it was "compass", which is not on screen: Q15; the engine has NO shadow texture, character shadows are untextured polygons; SoftTextures only reaches the 0xfb83700 uploads = HUD) is feathered (box blur, radius 2) when the engine uploads it.
  pass = the hook is installed and softened >= 1 texture (c47gfx_texrep(5)), and
         the top-left HUD box (where the label is drawn) differs from the same frozen warm-up without the env: mean |diff| > 0.3 and
         > 3x the rest of the frame's (run-to-run noise); the game is alive.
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
# module switches for tests/mutate.py (c47gfx comes in through the install's ASI loader here: ini / no_plugin sabotages
# do not reach it, and the test sets the env / the contact strength itself - lesson 34). SOFT False = part A's game
# without C47GFX_SOFT (no SoftTextures); CONTACT 0 = part B's "contact" shot with AOContact off.
SOFT = True
CONTACT = 100
MUTATE = [("const", "SOFT", False), ("const", "CONTACT", 0)]
# Q15 (sw-gfx, 12-22): the word was "compass" (Compass_01 / 01a), but no compass is on screen in this shot: the old
# whole-picture mean |diff| > 0.03 only ever measured run-to-run noise (12-22 10:11 PC run: 0.042 spread over the whole
# frame, LESS in the HUD corners than elsewhere; the laptop's nightly run gave two identical pictures: 0.00 -> FAIL).
# HealthTitle_01 (the "HEALTH" label, 64x16) is on screen at the top left in every C1_4 shot: soften that and judge the
# top-left HUD box against the rest of the frame (the noise floor).
SOFTWORD = "healthtitle"
HUD_BOX = (0.15, 0.15)            # top-left box: this fraction of the height, of the width

def run(soft, plug, stock, tag):
    if soft:
        if SOFT: os.environ["C47GFX_SOFT"] = os.environ.get("C47_SOFTWORD", SOFTWORD)
        os.environ["C47GFX_TEXLOG"] = "1"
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
    # plug is only a key for plugin_call (start_early maps it to the loader's copy); the folder was the C: temp folder and was never
    # removed (lesson 20): now under test-results, removed at the end
    tmp = tempfile.mkdtemp(prefix="c47_soft_", dir=OUT); plug = os.path.join(tmp, "c47gfx.asi"); shutil.copy2(GFX, plug)
    with open(os.path.join(tmp, "c47gfx.ini"), "w") as f: f.write("[Render]\nTextureReplace=0\n")
    try:
        plain, _, _ = run(False, plug, stock, "plain")
        soft, n, alive = run(True, plug, stock, "soft")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if stock: print("stock: no hook"); print("FAIL"); sys.exit(1)
    log = os.path.join(SCRIPTS, "c47gfx_textures.log")
    lines = open(log, errors="replace").read().splitlines() if os.path.exists(log) else []
    sl = [l for l in lines if l.startswith("softened")]; names = sorted({l.split()[1] for l in lines if len(l.split()) > 1})
    d = np.abs(soft - plain).mean(axis=2); hh, ww = d.shape
    by, bx = int(hh * HUD_BOX[0]), int(ww * HUD_BOX[1])
    hud = float(d[:by, :bx].mean()); rest = float(d[int(hh * 0.2):, :].mean())
    print("part A: softened %d textures; log has %d softened lines %s; %d distinct names; mean |diff| in the top-left "
          "HUD box %.3f, rest of the frame (noise) %.3f; alive %s"
          % (n, len(sl), [l.split()[1] for l in sl[:5]], len(names), hud, rest, alive))
    if n == 0: print("  no texture name contains the word; some names:", names[:25])
    # the log's "softened <name> w h r" lines are shown, not judged: scripts/c47gfx_textures.log is the test install's one
    # file (CREATE_ALWAYS), which test_texrep / test_squid_head games beside this one rewrite (full run 12-24: the plugin
    # counted 1 softened, the HUD box changed 0.766 vs noise 0.023, and the log held another game's 463 names). The
    # plugin's own count n is the judged fact.
    if not sl: print("  (no softened line in the shared log: another test game rewrote it; not judged)")
    # the label is blurred where it is drawn: clearly more change there than the noise of the rest of the picture
    a_ok = n >= 1 and hud > 0.3 and hud > 3 * rest and alive
    s, st = shots(LEVEL, [("ao", 16, [(8, 0)]), ("contact", 16, [(8, CONTACT)])], "contact", False)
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
