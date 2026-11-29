"""Automated headless test: first-person toggle (feature first_person, scripts\\c47menu.asi, key V).

C1_2 with c47menu loaded. The gameplay camera (MouseConCam, found by name in the engine's object table, world
position at +8) normally sits ~1.5 m behind 47 (horizontal distance). V -> first person: the camera eases to 47
(horizontal distance < 40 cm, eye height above his feet); V again -> back behind him. 47 still walks in first person.
`--stock`: without the plugin (expected to FAIL: V does nothing).
"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np

ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")

def main():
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
        def gap():
            c = np.array(struct.unpack("<3f", g.p.read(cam + 8, 12))); h = np.array(g.hero_pos())
            return float(np.linalg.norm((c - h)[[0, 2]])), float(c[1] - h[1])
        third = gap()
        g.press("v"); g.advance(2.0); first = gap()
        p0 = np.array(g.hero_pos()); g.hold("forward", 1.0); walked = float(np.linalg.norm(np.array(g.hero_pos()) - p0))
        g.press("v"); g.advance(2.0); back = gap()
        print("camera behind 47 (horizontal, height): third %s, first %s, back %s; walked %.0f cm in first person"
              % (tuple(round(v) for v in third), tuple(round(v) for v in first), tuple(round(v) for v in back), walked))
        ok = third[0] > 100 and first[0] < 40 and 120 < first[1] < 220 and back[0] > 100 and walked > 50
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
