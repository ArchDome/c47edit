"""Scratch: save-system spike - which buttons does the in-mission Esc menu show? (names of shown ZBUTTONs) +
screenshot."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"])
try:
    g.advance(2); g.press("esc"); g.advance(2)
    g.press("esc"); g.advance(2)
    g.shot(os.path.join(TOOLS, "test-results", "esc_menu.png"))
    vt = g.p.modules()["hitmandlc.dlc"] + (0x0feb8be8 - 0x0fcc0000)
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    names = []
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        p = int(p)
        try:
            if g.p.u32(p) == vt and g.p.u32(p + 0x3c) & 0x100000:
                names.append((g.p.cstr(g.p.u32(p + 0x34), 40), g.p.cstr(g.p.u32(g.p.u32(p + 0x44) + 0x34), 30)))
        except OSError: pass
    print("shown buttons:", names)
finally:
    g.close()
