"""Where does HitmanDlc load, and do c47turn's hooks report in? python tools/scratch/mv_dlc_base.py (env C47_CRASHLOG=0/1)"""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from pe_util import Bin
PL = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins")
TURN = os.path.join(PL, "c47turn.asi")
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"], plugins=[TURN, os.path.join(PL, "c47menu.asi")])
try:
    g.advance(1.0)
    m = g.p.modules()
    print("hitmandlc.dlc at %#x (preferred 0xfcc0000)" % m["hitmandlc.dlc"])
    for k in ("c47turn.asi", "c47menu.asi"): print(k, hex(m.get(k, 0)))
    for e in ("c47turn_state", "c47turn_sprint_state", "c47turn_disguise_state"): print(e, g.plugin_call(TURN, e))
    b = Bin(TURN)
    for e, n in (("c47turn_garrote", 2), ("c47turn_garrote_end", 1)):
        print(e, struct.unpack("<%di" % n, g.p.read(m["c47turn.asi"] + b.exports[e] - b.base, 4 * n)))
finally:
    g.close()
