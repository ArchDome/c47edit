"""Automated headless test: the vignette / CRT follow the frame's viewport after AO is switched off (c47gfx post.rs;
gfx-fix 2026-12-22, bughunt-gfx #10).

post.rs fits the vignette and the CRT curve / scanlines to the 3D view's viewport (uniform vp = VPT, fractions of the
window): a letterboxed intro cutscene draws its 3D view in a band. VPT used to be refreshed only by read_proj, which
runs only while AO or depth haze is on: switch AO off during a letterboxed scene and the vignette and CRT kept the
letterbox rectangle for the rest of the session. Now every pass reads the frame's viewport.

C4_1 loaded directly (an intro cutscene, ~30 s, letterboxed), c47gfx with AO + vignette (env C47GFX_POST=0x110), muted:
1. during the cutscene the pass uses a letterbox: the viewport post.rs used (c47gfx_post_count 18..21, x 10000) is
   less than 9500 high (the test needs a letterboxed frame to mean anything; it fails if it never sees one);
2. AO off, the vignette + CRT 1 (Clean) on (c47gfx_post_crt(1): mask 0x900), still inside the cutscene;
3. once 47 can walk (the cutscene is over: the 3D view is the whole window), the viewport used is the whole window
   ([0, 0, 10000, 10000]) and the last noted viewport (22..25, pixels) is the window size.
VP_OLD (tests/mutate.py) = c47gfx_post_vpfix(0), the old refresh-only-with-AO: step 3 keeps the letterbox -> FAIL.
`--stock`: VP_OLD as well (expected FAIL).   exit 0 = pass
"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import gfx_common as G

RUN_ALONE = False
LEVEL = "C4_ColombianRainForest/C4_1.zip"
VP_OLD = "--stock" in sys.argv     # tests/mutate.py: True = the old behaviour (the viewport refreshed only with AO / haze)
MUTATE = [("const", "VP_OLD", True)]
OUT = os.path.join(TOOLS, "test-results", "post_viewport")

def wait_control(g):
    """Until 47 walks (the intro cutscene is over)."""
    for _ in range(40):
        g._hero = 0
        try: p0 = np.array(g.hero_pos()); g.hold("forward", 0.4); g.step(5); p1 = np.array(g.hero_pos())
        except Exception: p0 = p1 = np.zeros(3)
        if np.linalg.norm((p1 - p0)[[0, 2]]) > 5: return True
        g.advance(2.0)
    return False

def main():
    os.makedirs(OUT, exist_ok=True)
    os.environ["C47GFX_POST"] = str(0x110)                 # AO + vignette
    try: g = headless.Game(LEVEL, lock=True, cmds=["god 1", "invisible 1"], plugins=[G.GFX], timeout=240)
    finally: os.environ.pop("C47GFX_POST", None)
    call = lambda fn, *a: g.plugin_call(G.GFX, fn, a)
    vp = lambda: [call("c47gfx_post_count", i) for i in range(18, 22)]
    px = lambda: [call("c47gfx_post_count", i) for i in range(22, 26)]
    r = {}
    try:
        if VP_OLD: call("c47gfx_post_vpfix", 0)
        box = None
        for t in range(20):                                   # 1. a letterboxed frame with AO on
            g.advance(0.5)
            v = vp()
            if 0 < v[3] < 9500: box = v; break
        g.shot(os.path.join(OUT, "cutscene_ao.png"))
        print("1. cutscene with AO: viewport used %s (x10000), noted %s px" % (box or vp(), px()))
        r["1 letterboxed cutscene seen"] = box is not None
        if box is None: raise RuntimeError("no letterboxed frame seen in 10 s (FAIL)")
        call("c47gfx_post_crt", 1); call("c47gfx_post_set", 0x900)   # 2. AO off; vignette + CRT 1
        g.advance(0.5)
        print("2. AO off, vignette + CRT, still in the cutscene: viewport %s, noted %s px" % (vp(), px()))
        ctl = wait_control(g)                                 # 3. the cutscene ends
        g.step(10)
        v, p, si = vp(), px(), g.sysinterface()
        win = [g.p.u32(si + 0x21), g.p.u32(si + 0x25)]
        g.shot(os.path.join(OUT, "after.png"))
        print("3. 47 can walk %s: viewport used %s (x10000), noted %s px, window %s" % (ctl, v, p, win))
        r["3 47 got control"] = ctl
        r["3 vignette / CRT viewport = the whole window"] = v == [0, 0, 10000, 10000]
        r["3 noted viewport = the window size"] = p[2:] == win
        r["alive"] = g.alive()
    except RuntimeError as e:
        print(e)
    finally:
        g.close()
    for k, v in r.items(): print("%-46s %s" % (k, "ok" if v else "FAIL"))
    ok = len(r) == 5 and all(r.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
