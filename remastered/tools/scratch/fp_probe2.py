"""Probe: stock view, camera yaw (camera -> 47) vs 47's yaw per frame while mouse X moves, then after it stops."""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from fp_probe import find_cam, mouse, PL

def main():
    view = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    dx = int(sys.argv[2]) if len(sys.argv) > 2 else 40
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"], plugins=[os.path.join(PL, "c47turn.asi"), os.path.join(PL, "c47menu.asi")])
    try:
        g.advance(2); cam = find_cam(g)
        for _ in range(view): g.press("v"); g.advance(2.0)
        def st():
            c = struct.unpack("<3f", g.p.read(cam + 8, 12)); h = g.hero_pos()
            return math.degrees(math.atan2(h[2] - c[2], h[0] - c[0])), g.hero_yaw() + 180, math.hypot(h[0]-c[0], h[2]-c[2])
        print("start cam %.1f hero %.1f dist %.0f" % st())
        for f in range(40):
            if f < 10: mouse(g, dx)
            else: g.step(1)
            print("f%02d cam %.1f hero %.1f dist %.0f" % ((f,) + st()))
    finally: g.close()
main()
