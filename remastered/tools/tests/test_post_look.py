"""Automated headless test (WRITTEN, NOT RUN: no game slots yet): c47gfx depth haze and tonemap, the opt-in "look decision" switches
(post.rs: DepthHaze mask 0x200 / HazeStrength = post_param 9, Tonemap mask 0x400 / TonemapStrength = post_param 10).

Lockstep C1_2 (640x480), c47gfx patched with every effect off (env C47GFX_POST=0), one frozen frame: off -> haze (strength 100) ->
tonemap (strength 100) -> both off again.
pass = the plumbing works (no shader error: both programs compile), switching off returns the plain picture (mean |diff| < 1);
       haze: the picture changes (mean |diff| > 0.5) but the HUD ink does not, the near-black pixels do not get brighter than the haze colour
       floor allows (mean of the darkest 10 % up by at most 60 levels) and the brightest 10 % lose contrast or colour (their mean drops or stays);
       tonemap: the brightest 10 % are darker by >= 2 levels, the picture mean changes, the HUD does not change.
Shots: test-results/post_fx/look_*.png. `--stock`: no plugin (expected to FAIL).
"""
import sys
import numpy as np
from post_common import shots, lum, hud_change, plumbing_ok

RUN_ALONE = False
LEVEL = "C1_HongKong/C1_2.zip"
HAZE, TONE = 0x200, 0x400       # the effect bits the test switches on (c47gfx_post_set)
MUTATE = [("const", "HAZE", 0), ("const", "TONE", 0)]   # tests/mutate.py (audit batch 9): that effect never drawn

def main():
    stock = "--stock" in sys.argv
    modes = [("off", 0, None), ("haze", HAZE, [(9, 100)]), ("tone", TONE, [(10, 100)]), ("off2", 0, None)]
    s, st = shots(LEVEL, modes, "look", stock)
    off = s["off"]; lo = lum(off)
    base = float(np.abs(s["off2"] - off).mean())
    def top(a, f): l = lum(a); return float(l[l >= np.quantile(lum(off), 1 - f)].mean())
    def bottom(a, f): l = lum(a); return float(l[l <= np.quantile(lum(off), f)].mean())
    dh = float(np.abs(s["haze"] - off).mean()); hh = hud_change(s["haze"], off)
    dt = float(np.abs(s["tone"] - off).mean()); ht = hud_change(s["tone"], off)
    print("off again vs off %.2f; haze: mean change %.2f, HUD %.2f, darkest-10%% %.1f -> %.1f, brightest-10%% %.1f -> %.1f; tonemap: mean change %.2f, HUD %.2f, brightest-10%% %.1f -> %.1f"
          % (base, dh, hh, bottom(off, .1), bottom(s["haze"], .1), top(off, .1), top(s["haze"], .1), dt, ht, top(off, .1), top(s["tone"], .1)))
    ok = (plumbing_ok(st) and base < 1.0 and dh > 0.5 and hh < 5.0 and bottom(s["haze"], .1) - bottom(off, .1) <= 60 and top(s["haze"], .1) <= top(off, .1) + 1
          and dt > 0.3 and ht < 5.0 and top(s["tone"], .1) <= top(off, .1) - 2)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
