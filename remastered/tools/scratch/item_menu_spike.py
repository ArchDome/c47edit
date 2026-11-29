"""Scratch: open the in-mission item menu (PageDown) and list the shown windows (name, vtable, parent, flags)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np

def windows(g):
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    out = {}
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        p = int(p)
        try:
            vt = g.p.u32(p); fl = g.p.u32(p + 0x3c); nm = g.p.cstr(g.p.u32(p + 0x34), 40)
            par = g.p.u32(p + 0x44)
        except OSError:
            continue
        out[p] = (vt, fl, nm, par)
    return out

g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"])
try:
    g.advance(1.5)
    before = windows(g)
    g.press("pagedown"); g.step(3)
    after = windows(g)
    shown = {p: v for p, v in after.items() if v[1] & 0x100000 and not (p in before and before[p][1] & 0x100000)}
    print("newly shown:", len(shown))
    for p, (vt, fl, nm, par) in sorted(shown.items(), key=lambda kv: kv[1][2]):
        pn = after.get(par, (0, 0, "?", 0))[2]
        print("%08x vt=%08x fl=%08x %-28s parent=%s" % (p, vt, fl, nm, pn))
    for k in range(3): g.press("pagedown"); g.step(3)
    g.shot(os.path.join(TOOLS, "test-results", "item_menu.png"))
finally:
    g.close()
