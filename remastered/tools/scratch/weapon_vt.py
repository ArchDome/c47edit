"""Scratch: the held weapon's vtable slot 0x4e0 (damage for a distance, called by the hit handler 0xfddf800) for a
pistol and the R93 (C1_2, giveall), printed at HitmanDlc's preferred base."""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from test_quick_items import ASI
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[ASI])
try:
    g.advance(1.5); dlc = g.p.modules()["hitmandlc.dlc"]; R = lambda v: "%08x" % (v - dlc + 0x0fcc0000)
    for key in ("4", "6", "6", "6"):
        g.press(key); end = time.time() + 1.2
        while time.time() < end: g.step(1); time.sleep(0.01)
        g.advance(1.0)
        it = g.p.u32(g.hero() + 0x4c)
        if not it: print(key, "nothing in hand"); continue
        vt = g.p.u32(it)
        print("key %s: item %08x vtable %s slot 0x4e0 -> %s, +0x140 %r" % (key, it, R(vt), R(g.p.u32(vt + 0x4e0)), g.p.read(it + 0x13c, 12).hex()))
finally:
    g.close()
