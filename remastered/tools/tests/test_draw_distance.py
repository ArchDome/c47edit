"""Automated headless test: the draw distance is pushed out (c47menu DrawDistance=250 since 2026-12-07, was 150; 007 notes: "outside Lee Hong's
restaurant, distant grey objects pop in and out down the street").

The gameplay camera (the "MouseConCam" ZCAMERA) carries the level's Far plane (double at +0x186; C1_2 / C1_4: 6000 cm)
and the distance fog follows it (scratch/mv_drawdist.py: Far 1500 fogs the street grey and drops what lies beyond).
C1_2 and C1_4 with c47menu: the camera's Far must become DrawDistance/100 (2.5) x the level's (c47menu_drawdist reports camera, level
Far, Far set) and stay so; the frame time (same spot, 60 lockstep frames, best of 3) must not grow more than 50 % or 2 ms over
the same level without the plugin. Screens test-results/drawdist/<level>_{game,mod}.png.
`--stock`: without the plugin (expected to FAIL: Far stays 6000).   exit 0 = pass
"""
import os, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np

RUN_ALONE = True      # frame timing
MUTATE = [("ini", "c47menu", "Menu", "DrawDistance", "100")]   # 100 = the level's own Far ([Menu], lib.rs)
FAR_X = 2.5           # c47menu DrawDistance default 250 (lib.rs, build_mod.py; owner 2026-12-07)
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
OUT = os.path.join(TOOLS, "test-results", "drawdist")

def find_cam(g):
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        try:
            if g.p.cstr(g.p.u32(int(p) + 0x34), 16) == "MouseConCam": return int(p)
        except OSError: pass

def one(level, stock):
    g = headless.Game(level, lock=True, cmds=["god 1", "invisible 1"], plugins=[] if stock else [ASI])
    try:
        g.advance(2.5)
        cam = find_cam(g); far = lambda: struct.unpack("<d", g.p.read(cam + 0x186, 8))[0]
        rep = None
        if not stock:
            from pe_util import Bin
            b = Bin(ASI); va = g.p.modules()["c47menu.asi"] + b.exports["c47menu_drawdist"] - b.base
            d = struct.unpack("<4I", g.p.read(va, 16))
            rep = (d[0] == cam, struct.unpack("<f", struct.pack("<I", d[1]))[0], struct.unpack("<f", struct.pack("<I", d[2]))[0], d[3])
        got = far()
        def timed():
            best = 1e9
            for _ in range(3):
                t0 = time.perf_counter(); g.step(60); best = min(best, (time.perf_counter() - t0) / 60 * 1000)
            return best
        tag = os.path.basename(level)[:4]
        ms = timed(); g.shot(os.path.join(OUT, "%s_%s.png" % (tag, "game" if stock else "mod")))
        print("%s %s: camera Far %.0f - plugin report %s; frame %.2f ms" % (tag, "without c47menu" if stock else "with c47menu", got, rep, ms))
        return got, rep, ms
    finally:
        g.close()

def main():
    os.makedirs(OUT, exist_ok=True)
    stock = "--stock" in sys.argv
    ok = True
    for lvl in ("C1_HongKong/C1_2.zip", "C1_HongKong/C1_4.zip"):
        far, rep, ms = one(lvl, stock)
        _, _, ms0 = one(lvl, True) if not stock else (None, None, ms)
        # (rep[1] = 0: the plugin left the camera alone, e.g. DrawDistance=100 - a FAIL, not a ZeroDivisionError)
        good = rep is not None and rep[0] and rep[1] > 0 and abs(far - FAR_X * rep[1]) < 1 and (ms < ms0 * 1.5 or ms - ms0 < 2.0)
        print("  %s: Far x%.2f, frame %.2f ms vs %.2f ms without the plugin: %s" % (lvl, far / (rep[1] if rep and rep[1] else far), ms, ms0, "ok" if good else "BAD"))
        ok = ok and good
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
