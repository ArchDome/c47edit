"""Probe: straight walk / run in first person - per frame view yaw vs 47's yaw, and the camera's / 47's sideways
offset from the straight line (C1_4 open street, lockstep)."""
import math, os, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from pe_util import Bin
from fp_probe import PL

def main():
    keys = sys.argv[1].split("+") if len(sys.argv) > 1 else ["forward"]
    asi = os.path.join(PL, "c47menu.asi"); b = Bin(asi)
    SOUND = os.environ.get("SOUND") == "1"
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1"], sound=SOUND, plugins=[] if SOUND else [os.path.join(PL, "c47turn.asi"), asi])
    try:
        g.advance(2)
        va = g.p.modules()["c47menu.asi"] + b.exports["c47menu_fpview"] - b.base
        g.press("v"); g.advance(1); g.press("v"); g.advance(1.5)
        rows = []
        for k in keys: g.key_down(k)
        for f in range(75):
            g.step(1); v = struct.unpack("<16f", g.p.read(va, 64))
            rows.append((math.degrees(math.atan2(v[2], v[0])), g.hero_yaw() + 180, v[9], v[11]) + tuple(g.hero_pos()))
        for k in keys: g.key_up(k)
        a = np.array(rows[15:])
        hp = a[:, [4, 6]]; cp = a[:, [2, 3]]
        d = hp[-1] - hp[0]; d /= np.linalg.norm(d); n = np.array([-d[1], d[0]])
        walk = math.degrees(math.atan2(d[1], d[0]))
        lat_h = (hp - hp[0]) @ n; lat_c = (cp - cp[0]) @ n
        vyaw = (a[:, 0] - walk + 180) % 360 - 180; hyaw = (a[:, 1] - walk + 180) % 360 - 180
        print("%s: walk dir %.1f; view yaw - walk dir: mean %+.2f min %+.2f max %+.2f; hero yaw - walk: mean %+.2f range %.2f"
              % ("+".join(keys), walk, vyaw.mean(), vyaw.min(), vyaw.max(), hyaw.mean(), np.ptp(hyaw)))
        print("   sideways sway: 47 %.1f cm p-p, camera %.1f cm p-p; speed %.0f cm/s" % (np.ptp(lat_h), np.ptp(lat_c), np.linalg.norm(hp[-1] - hp[0]) / (len(a) - 1) * 30))
        print("   view yaw per frame:", " ".join("%+.1f" % x for x in vyaw[:40]))
    finally: g.close()
main()
