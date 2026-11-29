"""Scratch: item menu rows in order (button object names) for a level with giveall."""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np
lvl = sys.argv[1] if len(sys.argv) > 1 else "C1_HongKong/C1_4.zip"
g = headless.Game(lvl, lock=True, cmds=["god 1", "invisible 1"] + (["giveall"] if "--all" in sys.argv else []))
try:
    g.advance(1.5); g.press("pagedown"); g.step(3)
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    names = {}
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        p = int(p)
        try: names[p] = (g.p.cstr(g.p.u32(p + 0x34), 40), g.p.u32(p), g.p.u32(p + 0x44), g.p.u32(p + 0x3c))
        except OSError: pass
    lst = [p for p, v in names.items() if v[0] == "InventoryList" and v[1] == 0x0feb41c8 - 0x0fcc0000 + g.p.modules()["hitmandlc.dlc"]][0]
    rows = sorted((struct.unpack("<f", g.p.read(p + 0xc, 4))[0], v[0], v[3] & 0x100000 != 0)
                  for p, v in names.items() if v[2] == lst and v[1] == 0x0feb8be8 - 0x0fcc0000 + g.p.modules()["hitmandlc.dlc"])
    print("highlight", struct.unpack("<f", g.p.read(lst + 0xd4, 4))[0])
    for y, n, s in rows: print("%6.1f %-34s %s" % (y, n, "shown" if s else "-"))
finally:
    g.close()
