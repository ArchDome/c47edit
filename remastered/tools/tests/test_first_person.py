"""Automated headless test: camera views (features first_person / over-the-shoulder, scripts\\c47menu.asi, key V).

C1_2 with c47menu loaded. The gameplay camera (MouseConCam, found by name in the engine's object table, world
position at +8) normally sits ~1.5 m behind 47. V cycles: over the shoulder (camera 80-140 cm behind, 20-50 cm to
his right; V typed into the in-game console does nothing) -> first person (camera within 40 cm of 47 horizontally, 120-170 cm up; 47 still walks) -> stock again.
Screens: test-results/fps/view_<n>.png. `--stock`: without the plugin (expected to FAIL: V does nothing).
"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np

ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
OUT = os.path.join(TOOLS, "test-results", "fps")

def main():
    os.makedirs(OUT, exist_ok=True)
    stock = "--stock" in sys.argv
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"], plugins=[] if stock else [ASI])
    ok = False
    try:
        g.advance(2)
        raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
        cam = None
        for p in raw[(raw != 0) & (raw != 0xffffffff)]:
            try:
                if g.p.cstr(g.p.u32(int(p) + 0x34), 16) == "MouseConCam": cam = int(p); break
            except OSError: pass
        # 47's facing: walk a moment first, then measure the camera in his walking frame (behind, right, up)
        h0 = np.array(g.hero_pos()); g.hold("forward", 0.5); h1 = np.array(g.hero_pos())
        f = (h1 - h0)[[0, 2]]; f /= np.linalg.norm(f) + 1e-9
        right = np.array([f[1], -f[0]])                   # left-handed, Y up: right of the walking direction
        def where(tag):
            c = np.array(struct.unpack("<3f", g.p.read(cam + 8, 12))); h = np.array(g.hero_pos())
            o = (c - h)[[0, 2]]
            g.shot(os.path.join(OUT, "view_%s.png" % tag))
            return float(-(o @ f)), float(o @ right), float(c[1] - h[1])
        stock_v = where("0_stock")
        # typing V into the in-game console must not switch the camera
        g.press("tilde"); g.advance(0.3); g.press("v"); g.advance(0.3); g.press("tilde"); g.advance(2.0)
        console = where("0_console")
        g.press("v"); g.advance(2.0); shoulder = where("1_shoulder")
        g.press("v"); g.advance(2.0); first = where("2_first")
        p0 = np.array(g.hero_pos()); g.hold("forward", 1.0); walked = float(np.linalg.norm(np.array(g.hero_pos()) - p0))
        g.press("v"); g.advance(2.0); back = where("3_back")
        fmt = lambda v: "(behind %.0f, right %.0f, up %.0f)" % v
        print("stock %s, after V in the console %s, shoulder %s, first %s, back %s; walked %.0f cm in first person"
              % (fmt(stock_v), fmt(console), fmt(shoulder), fmt(first), fmt(back), walked))
        ok = (stock_v[0] > 100 and console[0] > 100 and 80 < shoulder[0] < 140 and 20 < shoulder[1] < 50 and 110 < shoulder[2] < 170
              and abs(first[0]) < 40 and 120 < first[2] < 170 and back[0] > 100 and walked > 50)
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
