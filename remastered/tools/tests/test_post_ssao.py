"""Automated headless test: c47gfx ambient occlusion (post.rs SSAO from the depth buffer, c47gfx.ini [Post]
AmbientOcclusion=1) - creases and contact areas darken, open surfaces and the HUD don't.

Lockstep C1_1 (640x480: walls meeting the pavement, ledges, window recesses, 47), c47gfx patched with every effect
off (env C47GFX_POST=0), the shipped default strengths (AOStrength 70, AORadius 100 = 64 units). Screenshots
(post_common's g.shot()) of one frozen frame: off -> AO on (mask 16) -> the AO buffer alone (mask 0x50, debug view)
-> off again.
pass = the plumbing works (patched, programs built, BeginView hooked, FBOs, pass before the HUD) and the pass read the
       3D view's depth + projection (c47gfx_post_count(5) = 1);
       the two "off" shots agree (mean |diff| < 1);
       AO only darkens: brightness down 0.5..15 %, under 0.5 % of pixels brighter by > 3;
       it is local, not a global dimming: in the AO buffer view (scene area below the HUD) at least 30 % of pixels
       stay nearly white (> 230) and at least 3 % are clearly occluded (< 200);
       the HUD (drawn after the pass) is unchanged (mean |diff| over its ink < 2);
       golden pictures (tools/re/golden.py): the first "off" shot still shows the scene the fixed AO-buffer rows
       (y >= 60) and HUD boxes were set on, and the AO shot and the AO buffer view look like their blessed goldens.
       Bless once per machine: this test with --bless.
Shots: test-results/post_fx/ssao_off.png vs ssao_on.png, ssao_buffer.png = the occlusion alone.
`--stock`: no plugin (expected to FAIL).
"""
import sys
import numpy as np
from post_common import shots, lum, hud_change, plumbing_ok
import golden

RUN_ALONE = False
AO = 16                                 # the effect mask bit for SSAO (c47gfx_post_set); 0 = AO off
MUTATE = [("const", "AO", 0)]           # tests/mutate.py: AO never switched on -> red (verdict + golden)
LEVEL = "C1_HongKong/C1_1.zip"
AO = 16                         # the AO bit the test switches on (c47gfx_post_set)
MUTATE = [("const", "AO", 0)]   # tests/mutate.py (audit batch 9): the pass runs, AO is never drawn

def main():
    stock = "--stock" in sys.argv
    s, st = shots(LEVEL, [("off", 0, None), ("on", AO, None), ("buffer", AO | 0x40, None), ("off2", 0, None)], "ssao", stock)
    off, on, buf, off2 = s["off"], s["on"], s["buffer"], s["off2"]
    base = float(np.abs(off - off2).mean())
    lo, ln = lum(off), lum(on)
    br = ln.mean() / max(lo.mean(), 1e-3)
    brighter = float((ln > lo + 3).mean())
    b = lum(buf)[60:, :]
    white, occluded = float((b > 230).mean()), float((b < 200).mean())
    hud = hud_change(on, off)
    print("off vs off again %.2f; AO drawn %d; brightness x%.4f, brighter pixels %.3f %%; AO buffer: %.1f %% white, "
          "%.1f %% occluded; HUD %.2f" % (base, st["ao"], br, 100 * brighter, 100 * white, 100 * occluded, hud))
    gold = ([golden.check("post_ssao", "scene", off), golden.check("post_ssao", "on", on),
             golden.check("post_ssao", "buffer", buf)] if not stock else [False])
    ok = (all(gold) and plumbing_ok(st) and st["ao"] == 1 and base < 1.0 and 0.85 <= br <= 0.995 and brighter < 0.005
          and white >= 0.30 and occluded >= 0.03 and hud < 2.0)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
