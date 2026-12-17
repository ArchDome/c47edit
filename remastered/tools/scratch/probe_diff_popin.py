"""Probe: how long after Esc the pause hub's Difficulty row is made and its label drawn, vs a stock button's label."""
import os, sys, struct, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, text=True, plugins=[ASI])
p = g.p
def ours():
    buf = g.remote.alloc(b"\0" * 12); b = g.plugin_call(ASI, "c47menu_pause_diff", (buf,))
    return b, list(struct.unpack("<3I", p.read(buf, 12)))
def lit(img, y0, y1):
    a = np.asarray(img.convert("L"), dtype=int); W, H = img.size
    ya, yb = int(y0 * H / 480), int(y1 * H / 480); c = a[ya:yb, int(W * .3):int(W * .7)]
    return int(((c > 110) & (c < 235)).sum())
try:
    for s in "w3,esc,w3,esc,w4,esc,w4,esc,w4".split(","):
        if s.startswith("w"): g.advance(float(s[1:]))
        else: g.press(s)
    g.menu_start_level("C1_2"); g.menu_click(503, 413); g.advance(10)
    for rnd in range(2):
        g.press("esc"); t = 0.0
        while t < 4.0:
            img = g.shot(os.path.join(TOOLS, "test-results", "popin_%d_%02d.png" % (rnd, int(t * 4))))
            b, st = ours()
            print("round %d t %.2f made %d dbg %#x  ours lit %4d  stock(Mouse&Kb) lit %4d  exit lit %4d"
                  % (rnd, t, st[0] & 0xff, st[2] >> 8, lit(img, 285, 315), lit(img, 240, 270), lit(img, 320, 350)))
            g.advance(0.25); t += 0.25
        g.press("esc"); g.advance(3)
finally:
    g.close()
