"""Automated headless test: c47gfx sharpen, vignette and the "Modern" preset with its per-chapter grade
(post.rs: Sharpen / Vignette / LevelGrade / Preset, exports c47gfx_preset and c47gfx_post_level).

Lockstep C1_2 (640x480), c47gfx patched with every effect off (env C47GFX_POST=0), one frozen frame:
  off -> sharpen (mask 0x20, strength 100) -> vignette (mask 0x100, strength 60) -> Modern preset, chapter 1 ->
  chapter 2 -> Original preset (back to the plain picture).
pass = the plumbing works; Original == off again (mean |diff| < 1);
       sharpen: fine detail up >= 10 %, brightness within 1 %, HUD ink unchanged;
       vignette: the outer ring of the picture >= 10 % darker, the centre within 2 %;
       Modern: the picture changes (mean |diff| > 1) and chapter 1 vs chapter 2 grade differently (mean |diff| > 1).
Shots: test-results/post_fx/modern_*.png. `--stock`: no plugin (expected to FAIL).
"""
import sys
import numpy as np
from post_common import shots, lum, detail, hud_change, plumbing_ok

RUN_ALONE = False
LEVEL = "C1_HongKong/C1_2.zip"
SHARP, VIG, PRESET = 0x20, 0x100, 1   # the effect bits / the preset (1 Modern) the test switches on
MUTATE = [("const", "SHARP", 0), ("const", "VIG", 0), ("const", "PRESET", 0)]   # tests/mutate.py (audit batch 9)

def ring(a):
    h, w = a.shape[:2]
    m = np.ones((h, w), bool); m[int(h * 0.15):int(h * 0.85), int(w * 0.15):int(w * 0.85)] = False
    return m
def centre(a):
    h, w = a.shape[:2]
    m = np.zeros((h, w), bool); m[int(h * 0.3):int(h * 0.7), int(w * 0.3):int(w * 0.7)] = True
    return m

def main():
    stock = "--stock" in sys.argv
    modes = [("off", 0, None), ("sharp", SHARP, [(6, 100)]), ("vig", VIG, [(7, 60)]),
             ("modern1", 0, None, [("c47gfx_preset", (PRESET,)), ("c47gfx_post_level", (1,))]),
             ("modern2", 0, None, [("c47gfx_post_level", (2,))]),
             ("orig", 0, None, [("c47gfx_preset", (0,))])]
    s, st = shots(LEVEL, modes, "modern", stock)
    off = s["off"]; lo = lum(off)
    base = float(np.abs(s["orig"] - off).mean())
    det = detail(s["sharp"]) / max(detail(off), 1e-3)
    br = lum(s["sharp"]).mean() / max(lo.mean(), 1e-3)
    hud = hud_change(s["sharp"], off)
    r, c = ring(off), centre(off)
    vr = float(lum(s["vig"])[r].mean() / max(lo[r].mean(), 1e-3)); vc = float(lum(s["vig"])[c].mean() / max(lo[c].mean(), 1e-3))
    m1 = float(np.abs(s["modern1"] - off).mean()); m12 = float(np.abs(s["modern1"] - s["modern2"]).mean())
    print("Original again vs off %.2f; sharpen: detail x%.3f, brightness x%.4f, HUD %.2f; vignette: ring x%.3f, centre x%.3f; "
          "Modern vs off %.2f, chapter 1 vs 2 %.2f" % (base, det, br, hud, vr, vc, m1, m12))
    ok = (plumbing_ok(st) and base < 1.0 and det >= 1.10 and 0.99 <= br <= 1.01 and hud < 2.0
          and vr <= 0.90 and 0.98 <= vc <= 1.02 and m1 > 1.0 and m12 > 1.0)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
