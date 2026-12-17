"""Probe (playtest 007: items and bodies stop at the harbour water): C2_1 / C2_2, giveall, drop the Beretta92, move it above a given
(x, z) at height y, and print its height every 0.5 s for 6 s (does it fall through the water level, y about -415 in C2_1?).
usage: python water_drop_probe.py <C2_1|C2_2> x,y,z [x,y,z ...]   (positions in cm, the level's own coordinates)"""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests")); sys.path.insert(0, HERE)
import headless, numpy as np
import test_checkpoint as tc
from test_quick_items import ASI
from item_msg_probe import send, inv
from item_rb_probe import getpos

def main():
    lv = sys.argv[1]; spots = [tuple(float(v) for v in a.split(",")) for a in sys.argv[2:]]
    g = headless.Game("C2_RotterdamHarbor/%s.zip" % lv, lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[ASI])
    try:
        g.advance(2); g.press("esc"); g.advance(1)
        print("47 at", [round(v) for v in g.hero_pos()])
        ber = [w for w, m in inv(g) if m == "Beretta92"][0]
        send(g, "MSG_DROPITEM", g.p.u32(ber - 4)); g.advance(2.0)
        w = ber; m, p = getpos(g, w)
        act = tc._msg(g, "Activate")
        for s in spots:
            q = g.remote.alloc(struct.pack("<4f", *s, 0.0))
            g.remote.call(tc._vf(g, w, 0x160), (m, q), this=w)
            ys = []
            for _ in range(int(os.environ.get("SECS", "3"))):
                g.advance(1.0)
                if not g.alive(): print("DIED", flush=True); return
                ys.append(round(float(getpos(g, w)[1][1])))
            print("%s from %s: heights each s %s" % (lv, [round(v) for v in s], ys), flush=True)
    finally:
        g.close()

if __name__ == "__main__":
    main()
