"""Probe: each key combo in a fresh game (C1_4 start, lockstep): move direction vs facing, speed, facing change."""
import math, os, struct, sys
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from fp_probe import PL

COMBOS = [c.split("+") for c in os.environ["COMBOS"].split(",")] if os.environ.get("COMBOS") else [["forward"], ["back"], ["left"], ["right"], ["run"], ["forward", "run"], ["back", "run"], ["left", "run"], ["right", "run"], ["forward", "left", "run"]]
def one(mode, views, plugins, level):
    g = headless.Game(level, lock=True, cmds=["god 1", "invisible 1"], plugins=plugins)
    try:
        g.advance(2)
        for _ in range(views): g.press("v"); g.advance(1.5)
        d = lambda a, b: (b - a + 180) % 360 - 180
        from fp_probe import mouse
        if os.environ.get("TURNKEY"): g.key_down("turnleft"); g.step(int(os.environ["TURNKEY"])); g.key_up("turnleft")
        g.step(10)
        h0 = g.hero_yaw() + 180
        for k in mode: g.key_down(k); g.step(1)
        g.step(int(os.environ.get("F0", "20"))); pa = g.hero_pos(); g.step(30); pb = g.hero_pos()
        h1 = g.hero_yaw() + 180
        try:
            from pe_util import Bin
            bt = Bin(os.path.join(PL, "c47turn.asi")); va = g.p.modules()["c47turn.asi"] + bt.exports["c47turn_sprint"] - bt.base
            sp4 = struct.unpack("<4I", g.p.read(va, 16)); extra = " state %08x -> %08x side %d" % sp4[:3]
        except Exception as e: extra = " (%s)" % e
        mv = math.degrees(math.atan2(pb[2] - pa[2], pb[0] - pa[0]))
        sp = math.dist((pa[0], pa[2]), (pb[0], pb[2]))
        return "%-20s move dir %+6.1f deg from start facing, speed %4.0f cm/s, facing turned %+.1f%s" % ("+".join(mode), d(h0, mv), sp, d(h0, h1), extra)
    finally: g.close()

def main():
    views = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    level = os.environ.get("LEVEL", "C1_HongKong/C1_4.zip")
    plugins = [os.path.join(PL, "c47turn.asi"), os.path.join(PL, "c47menu.asi")] if "--stock" not in sys.argv else []
    with ThreadPoolExecutor(3) as ex:
        for r in ex.map(lambda m: one(m, views, plugins, level), COMBOS): print(r)
main()
