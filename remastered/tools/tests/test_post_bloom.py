"""Automated headless test: c47gfx bloom (post.rs, c47gfx.ini [Post] Bloom=1) - bright parts glow, nothing else changes.

Lockstep C1_1 (640x480, the street with the car's tail lights), c47gfx patched with every effect off (env
C47GFX_POST=0). Screenshots (post_common's g.shot()) of one frozen frame: off -> Bloom at the shipped defaults
(BloomStrength 60, BloomThreshold 50: the before/after pair) -> strong Bloom (strength 100, threshold 30: the
measurements) -> off again.
pass = the plumbing works (patched, programs built, BeginView hooked, FBOs, pass before the HUD);
       the two "off" shots agree (mean |diff| < 1);
       defaults: brightness not down; strong bloom only adds light: mean brightness up 0.1..15 %, under 0.5 % of
       pixels darker by > 3;
       it glows around the bright parts: the mean gain in a 2..12 px ring around the brightest pixels is >= 4x the
       gain far from them;
       the HUD (drawn after the pass) is unchanged (mean |diff| over its ink < 2);
       golden pictures (tools/re/golden.py): the first "off" shot still shows the scene the ring/far masks and the
       HUD boxes were set on (a camera/FOV/load change fails here with a diff picture, not as odd numbers), and the
       strong-bloom shot looks like its blessed golden. Bless once per machine: this test with --bless.
Shots: test-results/post_fx/bloom_off.png vs bloom_on.png (bloom_strong.png exaggerated).
`--stock`: no plugin (expected to FAIL).
"""
import sys
import numpy as np
from post_common import shots, lum, hud_change, plumbing_ok
import golden

RUN_ALONE = False
BLOOM = 4                               # the effect mask bit for bloom (c47gfx_post_set); 0 = bloom off
MUTATE = [("const", "BLOOM", 0)]        # tests/mutate.py: bloom never switched on -> red (verdict + golden)
LEVEL = "C1_HongKong/C1_1.zip"
BLOOM = 4                       # the bloom bit the test switches on (c47gfx_post_set)
MUTATE = [("const", "BLOOM", 0)]   # tests/mutate.py (audit batch 9): the pass runs, bloom is never drawn

def dilate(m, r):
    out = m.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            out |= np.roll(np.roll(m, dy, 0), dx, 1)
    return out

def main():
    stock = "--stock" in sys.argv
    s, st = shots(LEVEL, [("off", 0, None), ("on", BLOOM, None), ("strong", BLOOM, [(2, 100), (3, 30)]), ("off2", 0, None)],
                  "bloom", stock)
    off, dflt, on, off2 = s["off"], s["on"], s["strong"], s["off2"]
    br_dflt = lum(dflt).mean() / max(lum(off).mean(), 1e-3)
    base = float(np.abs(off - off2).mean())
    lo, ln = lum(off), lum(on)
    br = ln.mean() / max(lo.mean(), 1e-3)
    darker = float((ln < lo - 3).mean())
    # Bloom sources = the brightest 0.5 % at least 16 px from the frame edge (glow there spills off screen), "far" = 40 px from
    # anything in the top 2 %. Before: one global top 0.5 % for both, so a sub-pixel camera change (seen with smooth_head on; cause
    # not traced) put a strip of white sky at the right edge into the bright set, and the glow round 47's head and the
    # window sills then counted as "far" (gain ring 1.72 / far 0.63, FAIL; with these masks 1.79 / 0.07; stock head 1.55 / 0.07).
    H, W = lo.shape
    inner = np.zeros_like(lo, bool); inner[16:H - 16, 16:W - 16] = True
    bright = (lo > np.percentile(lo[inner], 99.5)) & inner
    ring = dilate(bright, 12) & ~dilate(bright, 2) & inner
    far = ~dilate(bright | (lo > np.percentile(lo, 98)), 40)
    gain = ln - lo
    g_ring, g_far = float(gain[ring].mean()), float(gain[far].mean())
    hud = max(hud_change(on, off), hud_change(dflt, off))
    print("defaults: brightness x%.4f" % br_dflt)
    print("off vs off again %.2f; strong bloom: brightness x%.4f, darker pixels %.3f %%, gain ring %.2f / far %.2f, HUD %.2f"
          % (base, br, 100 * darker, g_ring, g_far, hud))
    gold = [golden.check("post_bloom", "scene", off), golden.check("post_bloom", "strong", on)] if not stock else [False]
    ok = (all(gold) and plumbing_ok(st) and base < 1.0 and br_dflt >= 1.0 and 1.001 <= br <= 1.15 and darker < 0.005
          and g_ring >= 4 * max(g_far, 0.05) and hud < 2.0)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
