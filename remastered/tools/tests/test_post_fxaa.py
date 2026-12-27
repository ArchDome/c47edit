"""Automated headless test: c47gfx antialiasing (post.rs FXAA, c47gfx.ini [Post] Antialias=1) - smooths the jagged
edges without blurring the picture or the HUD.

Lockstep C1_2 (640x480: building edges, window frames, 47's outline), c47gfx patched with every effect off (env
C47GFX_POST=0). Screenshots (post_common's g.shot()) of one frozen frame: off -> FXAA on (mask 8) -> off again.
pass = the plumbing works (patched, programs built, BeginView hooked, FBOs, pass before the HUD);
       the two "off" shots agree (mean |diff| < 1);
       edges get smoother: fine detail (mean |pixel - 3x3 mean|) down >= 10 %, and on the strongest edges (top 5 %
       of the off shot's horizontal + vertical gradient) the 1-pixel step shrinks >= 15 %;
       but it isn't a blur: mean |diff| < 4, brightness within 1 %, flat areas (bottom 50 % of gradient) change < 1;
       the HUD (drawn after the pass) stays sharp: mean |diff| over its ink < 2;
       golden pictures (tools/re/golden.py): the first "off" shot still shows the scene the HUD boxes were set on,
       and the FXAA shot looks like its blessed golden. Bless once per machine: this test with --bless.
Shots: test-results/post_fx/fxaa_off.png vs fxaa_on.png (zoom in on the building edges).
`--stock`: no plugin (expected to FAIL).
"""
import sys
import numpy as np
from post_common import shots, lum, detail, hud_change, plumbing_ok
import golden

RUN_ALONE = False
FXAA = 8                                # the effect mask bit for FXAA (c47gfx_post_set); 0 = FXAA off
MUTATE = [("const", "FXAA", 0)]         # tests/mutate.py: FXAA never switched on -> red (verdict + golden)
LEVEL = "C1_HongKong/C1_2.zip"
FXAA = 8                        # the FXAA bit the test switches on (c47gfx_post_set)
MUTATE = [("const", "FXAA", 0)]   # tests/mutate.py (audit batch 9): the pass runs, FXAA is never drawn

def grad(l):
    gx = np.abs(np.diff(l, axis=1))[:-1, :]; gy = np.abs(np.diff(l, axis=0))[:, :-1]
    return gx + gy

def main():
    stock = "--stock" in sys.argv
    s, st = shots(LEVEL, [("off", 0, None), ("on", FXAA, None), ("off2", 0, None)], "fxaa", stock)
    off, on, off2 = s["off"], s["on"], s["off2"]
    base = float(np.abs(off - off2).mean())
    det = detail(on) / max(detail(off), 1e-3)
    go, gn = grad(lum(off)), grad(lum(on))
    edges = go > np.percentile(go, 95)
    flat = go < np.percentile(go, 50)
    step = float(gn[edges].mean() / max(go[edges].mean(), 1e-3))
    d = np.abs(on - off).mean(axis=2)[:-1, :-1]
    flat_d = float(d[flat].mean())
    diff = float(np.abs(on - off).mean())
    br = lum(on).mean() / max(lum(off).mean(), 1e-3)
    hud = hud_change(on, off)
    print("off vs off again %.2f; FXAA: detail x%.3f, edge step x%.3f, mean |diff| %.2f (flat areas %.2f), "
          "brightness x%.4f, HUD %.2f" % (base, det, step, diff, flat_d, br, hud))
    gold = [golden.check("post_fxaa", "scene", off), golden.check("post_fxaa", "on", on)] if not stock else [False]
    ok = (all(gold) and plumbing_ok(st) and base < 1.0 and det <= 0.90 and step <= 0.85 and diff < 4.0 and flat_d < 1.0
          and 0.99 <= br <= 1.01 and hud < 2.0)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
