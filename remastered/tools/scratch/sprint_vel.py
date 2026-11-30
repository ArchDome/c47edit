"""Probe: 47's velocity field (+0x2eda.. floats) vs his actual displacement per frame, run + left / right (sprint mod)."""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from fp_probe import PL

def main():
    plugins = [os.path.join(PL, "c47turn.asi"), os.path.join(PL, "c47menu.asi")]
    for mode in [c.split("+") for c in (sys.argv[1] if len(sys.argv) > 1 else "left+run,right+run,left").split(",")]:
        g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=plugins)
        try:
            g.advance(2); h = g.hero(); y = math.radians(g.hero_yaw() + 180)
            f = (math.cos(y), math.sin(y))
            for k in mode: g.key_down(k); g.step(1)
            g.step(20); p = g.hero_pos()
            out = []
            for i in range(30):
                g.step(1); q = g.hero_pos()
                v = struct.unpack("<3f", g.p.read(h + 0x2eda, 12))
                d = (q[0] - p[0], q[2] - p[2]); p = q
                fw = lambda a, b: a * f[0] + b * f[1]; sd = lambda a, b: -a * f[1] + b * f[0]
                out.append("step fwd %+5.1f side %+5.1f | vel fwd %+6.1f side %+6.1f" % (fw(*d), sd(*d), fw(v[0], v[2]), sd(v[0], v[2])))
            print("+".join(mode)); print("\n".join(out[::3]))
        finally: g.close()
main()
