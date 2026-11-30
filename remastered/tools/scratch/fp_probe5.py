"""Probe: mouse X turn rate while standing / walking / running / sneaking, per view (lockstep)."""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from pe_util import Bin
from fp_probe import mouse, PL

def main():
    views = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    asi = os.path.join(PL, "c47menu.asi"); b = Bin(asi)
    SOUND = os.environ.get("SOUND") == "1"
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1"], sound=SOUND, plugins=[] if SOUND else [os.path.join(PL, "c47turn.asi"), asi])
    try:
        g.advance(2)
        import ctypes; from ctypes import wintypes; r = wintypes.RECT(); ctypes.windll.user32.GetClientRect(g.hwnd, ctypes.byref(r)); print('client', r.right, r.bottom)
        va = g.p.modules()["c47menu.asi"] + b.exports["c47menu_fpview"] - b.base
        vy = lambda: (lambda v: math.degrees(math.atan2(v[2], v[0])))(struct.unpack("<16f", g.p.read(va, 64)))
        for _ in range(views): g.press("v"); g.advance(1.5)
        for mode in ([], ["forward"], ["forward", "run"], ["left"], ["forward", "sneak"], ["back"]):
            for k in mode: g.key_down(k)
            g.step(10)
            h0 = g.hero_yaw(); v0 = vy(); p0 = g.hero_pos()
            for _ in range(10): mouse(g, 200)
            g.step(2)
            h1 = g.hero_yaw(); v1 = vy(); p1 = g.hero_pos()
            for k in mode: g.key_up(k)
            g.step(15)
            d = lambda a, b: (b - a + 180) % 360 - 180
            print("%-16s mouse +2000 px: hero %+.1f deg, view %+.1f deg, moved %.0f cm" % ("+".join(mode) or "standing", d(h0, h1), d(v0, v1), math.dist(p0, p1)))
    finally: g.close()
main()
