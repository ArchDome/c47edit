"""Probe: mouse control off (hero+0x900 = 0, what ToggleMouseControl flips): mouse X in stock view and first person."""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from pe_util import Bin
from fp_probe import mouse, PL, find_cam

def main():
    asi = os.path.join(PL, "c47menu.asi"); b = Bin(asi)
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"], plugins=[os.path.join(PL, "c47turn.asi"), asi])
    try:
        g.advance(2); cam = find_cam(g); h = g.hero()
        print("hero+0x900 = %d, +0x8a1 = %d" % (g.p.read(h + 0x900, 1)[0], g.p.read(h + 0x8a1, 1)[0]))
        g.p.write(h + 0x900, b"\0")
        va = g.p.modules()["c47menu.asi"] + b.exports["c47menu_fpview"] - b.base
        vy = lambda: (lambda v: math.degrees(math.atan2(v[2], v[0])))(struct.unpack("<16f", g.p.read(va, 64)))
        def camyaw():
            c = struct.unpack("<3f", g.p.read(cam + 8, 12)); p = g.hero_pos(); return math.degrees(math.atan2(p[2] - c[2], p[0] - c[0]))
        for view in range(3):
            if view: g.press("v"); g.advance(1.5)
            h0 = g.hero_yaw(); c0 = camyaw() if view == 0 else vy()
            for _ in range(10): mouse(g, 200)
            g.step(5)
            c1 = camyaw() if view == 0 else vy()
            print("view %d mouse off: hero %+.1f, camera %+.1f" % (view, g.hero_yaw() - h0, c1 - c0))
    finally: g.close()
main()
