"""Probe: direction and speed of every key combo relative to 47's facing / the view (lockstep, C1_4)."""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from pe_util import Bin
from fp_probe import PL

def main():
    views = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    asi = os.path.join(PL, "c47menu.asi"); b = Bin(asi)
    plugins = [os.path.join(PL, "c47turn.asi"), asi] if "--stock" not in sys.argv else []
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=plugins)
    try:
        g.advance(2)
        va = g.p.modules()["c47menu.asi"] + b.exports["c47menu_fpview"] - b.base if plugins else 0
        vy = lambda: (lambda v: math.degrees(math.atan2(v[2], v[0])))(struct.unpack("<16f", g.p.read(va, 64))) if va else float("nan")
        for _ in range(views): g.press("v"); g.advance(1.5)
        d = lambda a, b: (b - a + 180) % 360 - 180
        for mode in (["forward"], ["back"], ["left"], ["right"], ["run"], ["forward", "run"], ["left", "run"], ["right", "run"], ["back", "run"], ["forward", "left"]):
            h0 = g.hero_yaw() + 180; v0 = vy(); p0 = g.hero_pos()
            for k in mode: g.key_down(k)
            g.step(30); pa = g.hero_pos(); g.step(30); pb = g.hero_pos()
            for k in mode: g.key_up(k)
            h1 = g.hero_yaw() + 180
            g.step(30)
            mv = math.degrees(math.atan2(pb[2] - pa[2], pb[0] - pa[0]))
            sp = math.dist((pa[0], pa[2]), (pb[0], pb[2]))
            print("%-14s move dir %+6.1f deg from facing (view-facing %+.1f), speed %4.0f cm/s, facing turned %+.1f" % (
                "+".join(mode), d(h0, mv), d(h0, v0), sp, d(h0, h1)))
    finally: g.close()
main()
