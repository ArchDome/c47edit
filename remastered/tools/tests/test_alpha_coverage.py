"""Automated headless test: c47gfx alpha-to-coverage on alpha-tested polygons (rast.rs A2C, [Post] AlphaCoverage=1).

Playtest 022 (owner): C1_4's street trees outside the restaurant flicker "even standing still". The camera sway
(ScreenSway) moves the view by sub-pixel amounts, so cut-out leaf texels flip on / off; AlphaDepth (023) took the draw
order part. With MSAA, alpha-to-coverage turns the hard cut into partial coverage at the edges.

C1_4, c47gfx loaded the real way (ASI loader, start_early: MSAA needs the pixel format), MSAA=4, AO on, ScreenSway on,
47 at the restaurant entrance turned to the tree left of his head (the owner's spot). 10 shots 0.05 s apart, standing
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

RUN_ALONE = True
OUT = os.path.join(TOOLS, "test-results", "alpha_coverage")
POS, YAW = (-883.7, 54.6, 412.2), 25.0          # restaurant entrance, the tree left of 47's head
TREE = (slice(150, 380), slice(490, 600))       # its box in the 1280x720 shot (rows, columns)
SHOTS, GAP = 10, 0.05

def run(g, secs):
    end = time.time() + secs
    while time.time() < end: g.step(1); time.sleep(0.02)

def burst(a2c, tag):
    os.environ["C47GFX_MSAA"] = "4"
    if not a2c: os.environ["C47GFX_A2C"] = "0"
    try: g = start_early("C1_HongKong/C1_4.zip", GFX, False, lock=True, timeout=240, cmds=["god 1", "invisible 1"])
    finally:
        os.environ.pop("C47GFX_MSAA", None); os.environ.pop("C47GFX_A2C", None)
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
        n = g.plugin_call(GFX, "c47gfx_rast", (920,))
        return fr, n, g.alive()
    finally: g.close()

def flicker(fr):
    d = [np.abs(fr[k + 1] - fr[k]) > 30 for k in range(1, len(fr) - 1)]   # (the first shot's step can carry the place-in)
    return sum(int(x[TREE].sum()) for x in d), int(np.median([int(x.sum()) for x in d])), fr[0].shape

def main():
    stock = "--stock" in sys.argv
    os.makedirs(OUT, exist_ok=True)
    with baseline_ini(MSAA="4", AmbientOcclusion="1"):
        off, n_off, a1 = burst(False, "off")
        on, n_on, a2 = burst(not stock, "on")
    (t0, m0, shape), (t1, m1, _) = flicker(off), flicker(on)
    print("frame %s; A2C polygons off %d on %d" % (shape[::-1], n_off, n_on))
    print("tree box flicker: off %d  on %d; median frame-pair change (whole frame): off %d  on %d" % (t0, t1, m0, m1))
    res = {"a2c drew": n_on > 0, "1280x720": shape == (720, 1280), "off shows flicker (> 20)": t0 > 20,
           "on <= half of off": t1 * 2 <= t0, "no new noise (median)": m1 <= m0 * 1.5 + 100, "alive": a1 and a2}
    for k, v in res.items(): print("  %-26s %s" % (k, "ok" if v else "FAIL"))
    ok = all(res.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
