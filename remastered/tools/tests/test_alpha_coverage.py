"""Automated headless test: c47gfx alpha-to-coverage on alpha-tested polygons (rast.rs A2C, [Post] AlphaCoverage=1).

Playtest 022 (owner): C1_4's street trees outside the restaurant flicker "even standing still". The camera sway
(ScreenSway) moves the view by sub-pixel amounts, so cut-out leaf texels flip on / off; AlphaDepth (023) took the draw
order part. With MSAA, alpha-to-coverage turns the hard cut into partial coverage at the edges.

C1_4, c47gfx loaded the real way (ASI loader, start_early: MSAA needs the pixel format), MSAA=4, AO on, ScreenSway on,
47 at the restaurant entrance turned to the tree left of his head (the owner's spot). 40 shots 0.1 s apart, standing
still; count pixels whose brightness jumps > 30 between neighbouring shots inside the tree's box, once with
alpha-to-coverage off (env C47GFX_A2C=0) and once on (the default).
  pass = A2C drew polygons (c47gfx_rast(920) > 0); tree flicker on <= half of off (and off > 20: the scene shows it);
         no new noise elsewhere: the median frame-pair change over the whole frame on <= off x 1.5 + 100 (a lowered
         alpha cut, 10 %, drew a texture's faint fringe as a dark band; the median, not the largest pair: now and then
         the view shifts for a shot and a dark quad shows behind the gate - with A2C off as well, not this feature);
         the game is alive.
  `--stock` (A2C off both times, expected FAIL).
Uses the INSTALL's scripts/c47gfx.asi (build first). Shots: test-results/alpha_coverage/{off,on}_tN.png
"""
import os, sys, math, struct, time
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from gfx_common import GFX, start_early, baseline_ini

MUTATE = [("env", "C47GFX_A2C", "0")]   # tests/mutate.py (batch 1 proofs: tasks/notes/test-audit-antigravity.md)
RUN_ALONE = True
OUT = os.path.join(TOOLS, "test-results", "alpha_coverage")
POS, YAW = (-883.7, 54.6, 412.2), 25.0          # restaurant entrance, the tree left of 47's head
TREE_BOX = (490, 150, 600, 380)                 # x0, y0, x1, y1: its box in the 1280x720 shot, picked at BOX_PROJ
# The box was picked (2026-12-20) on frames drawn with the projection the harness gave before the System.dll start gate
# (6796222). Since the gate the plugins load before the renderer, as in the real game: h1w's Hor+ view (wider), MSAA and
# BetterDepth are really on, and the fixed box pointed at other things (off 4 / on 0, "off shows flicker" FAIL). As in
# test_ao_shimmer, box() maps it through the projection c47gfx measures, so it covers the same view directions.
BOX_PROJ = (1.4994, 2.6657)
# 40 shots 0.1 s apart (~4 s): the sway's flicker comes in bursts (2026-12-20 probe, A2C off: per-pair tree counts
# like 64, 64, 67, 0, 67, ... then 8+ pairs of 0); the old 10 shots 0.05 s apart (0.45 s) could fall in a still stretch
# and see 0 with A2C off and on (the 12-20 rerun fail). 40 x 0.1 s: off 978 / 1165, on 14.
SHOTS, GAP = 40, 0.1

def box(b, proj, w=1280, h=720):
    """b (picked at BOX_PROJ) in a frame drawn with proj = (P0, P5), as (rows, columns) slices: same view directions."""
    sx, sy = proj[0] / BOX_PROJ[0], proj[1] / BOX_PROJ[1]
    x0, y0, x1, y1 = b
    return (slice(int(round(h / 2 + (y0 - h / 2) * sy)), int(round(h / 2 + (y1 - h / 2) * sy))),
            slice(int(round(w / 2 + (x0 - w / 2) * sx)), int(round(w / 2 + (x1 - w / 2) * sx))))

def proj(g):
    """(P0, P5) of the 3D view c47gfx's post pass last drew (test_ao_shimmer.proj)."""
    f = lambda i: struct.unpack("<f", struct.pack("<I", g.plugin_call(GFX, "c47gfx_post_count", (i,)) & 0xffffffff))[0]
    p = (f(6), f(7))
    if not (0.3 < p[0] < 5 and 0.3 < p[1] < 9): raise RuntimeError("no 3D projection from c47gfx: %r" % (p,))
    return p

def run(g, secs):
    end = time.time() + secs
    while time.time() < end: g.step(1); time.sleep(0.02)

def burst(a2c, tag):
    # the caller's own C47GFX_A2C (tests/mutate.py's env sabotage) is put back after each game, not dropped: popping it
    # let the "on" game run with A2C on whatever the sabotage said (batch 1 audit, 2026-12-21)
    keep = {k: os.environ.get(k) for k in ("C47GFX_MSAA", "C47GFX_A2C")}
    os.environ["C47GFX_MSAA"] = "4"
    if not a2c: os.environ["C47GFX_A2C"] = "0"
    try: g = start_early("C1_HongKong/C1_4.zip", GFX, False, lock=True, timeout=240, cmds=["god 1", "invisible 1"])
    finally:
        for k, v in keep.items():
            if v is None: os.environ.pop(k, None)
            else: os.environ[k] = v
    try:
        run(g, 3.0)
        h = g.hero(); c, s = math.cos(math.radians(YAW)), math.sin(math.radians(YAW))
        bm = g.remote.alloc(struct.pack("<9f", c, 0, s, 0, 1, 0, s, 0, -c) + bytes(16))
        bp = g.remote.alloc(struct.pack("<3f", *POS) + bytes(4))
        g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (bm, bp), this=h)
        run(g, 6.0)
        fr = []
        for k in range(SHOTS):
            p = os.path.join(OUT, "%s_t%d.png" % (tag, k)); g.shot(p)
            fr.append(np.asarray(Image.open(p).convert("L"), dtype=float)); run(g, GAP)
        n = g.plugin_call(GFX, "c47gfx_rast", (920,)); pr = proj(g)
        print("  %s: 3D projection P0 %.4f P5 %.4f (horizontal FOV %.1f deg)" % (tag, pr[0], pr[1], 2 * math.degrees(math.atan(1 / pr[0]))))
        return fr, n, g.alive(), pr
    finally: g.close()

def flicker(fr, pr):
    d = [np.abs(fr[k + 1] - fr[k]) > 30 for k in range(1, len(fr) - 1)]   # (the first shot's step can carry the place-in)
    tree = box(TREE_BOX, pr)
    return sum(int(x[tree].sum()) for x in d), int(np.median([int(x.sum()) for x in d])), fr[0].shape, tree

def main():
    stock = "--stock" in sys.argv
    os.makedirs(OUT, exist_ok=True)
    with baseline_ini(MSAA="4", AmbientOcclusion="1"):
        off, n_off, a1, p_off = burst(False, "off")
        on, n_on, a2, p_on = burst(not stock, "on")
    (t0, m0, shape, b0), (t1, m1, _, b1) = flicker(off, p_off), flicker(on, p_on)
    print("frame %s; A2C polygons off %d on %d; tree box rows %d-%d columns %d-%d (off) / %d-%d, %d-%d (on)" % (
        shape[::-1], n_off, n_on, b0[0].start, b0[0].stop, b0[1].start, b0[1].stop, b1[0].start, b1[0].stop, b1[1].start, b1[1].stop))
    print("tree box flicker: off %d  on %d; median frame-pair change (whole frame): off %d  on %d" % (t0, t1, m0, m1))
    res = {"a2c drew": n_on > 0, "1280x720": shape == (720, 1280), "off shows flicker (> 20)": t0 > 20,
           "on <= half of off": t1 * 2 <= t0, "no new noise (median)": m1 <= m0 * 1.5 + 100, "alive": a1 and a2}
    for k, v in res.items(): print("  %-26s %s" % (k, "ok" if v else "FAIL"))
    ok = all(res.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
