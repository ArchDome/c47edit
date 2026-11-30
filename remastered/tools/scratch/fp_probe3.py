"""Probe: in first person, the view matrix the camera gets (c47menu_fpview export, read from memory) vs 47's facing,
while mouse X moves; early (2 s after V) and after a long wait (FP distance easing to 0)."""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from pe_util import Bin
from fp_probe import mouse, PL

def main():
    wait = float(sys.argv[1]) if len(sys.argv) > 1 else 2
    asi = os.path.join(PL, "c47menu.asi"); b = Bin(asi)
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"], plugins=[os.path.join(PL, "c47turn.asi"), asi])
    try:
        g.advance(2)
        va = g.p.modules()["c47menu.asi"] + b.exports["c47menu_fpview"] - b.base
        def view():
            v = struct.unpack("<16f", g.p.read(va, 64))
            return math.degrees(math.atan2(v[2], v[0])), v
        g.press("v"); g.advance(1); g.press("v"); g.advance(wait)
        for f in range(30):
            if f < 10: mouse(g, 200)
            else: g.step(1)
            vy, v = view()
            print("f%02d view yaw %.1f hero %.1f  row0 (%.2f %.2f %.2f) n %d" % (f, vy, g.hero_yaw() + 180, v[0], v[1], v[2], v[12]))
        p0 = g.hero_pos(); g.hold("forward", 1.0); p1 = g.hero_pos()
        print("walk yaw %.1f view yaw %.1f hero %.1f" % (math.degrees(math.atan2(p1[2] - p0[2], p1[0] - p0[0])), view()[0], g.hero_yaw() + 180))
    finally: g.close()
main()
