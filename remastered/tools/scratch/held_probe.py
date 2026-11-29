import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from test_quick_items import settle, ASI
import numpy as np
g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[ASI])
try:
    g.advance(2); hero = g.hero()
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    objs = {}
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        try: objs[int(p)] = (g.p.u32(int(p)), g.p.cstr(g.p.u32(int(p) + 0x34), 40), g.p.u32(int(p) + 0x44))
        except OSError: pass
    lst = [p for p, v in objs.items() if v[1] == "InventoryList" and v[0] == 0x0feb41c8][0]
    rows = sorted((struct.unpack("<f", g.p.read(p + 0xc, 4))[0], v[1]) for p, v in objs.items() if v[2] == lst and v[0] == 0x0feb8be8)
    def state(tag):
        ctl = g.plugin_call(ASI, "c47menu_selobj")
        n50 = objs.get(g.p.u32(ctl + 0x50), (0, "?"))[1] if ctl else "-"
        bar = struct.unpack("<f", g.p.read(lst + 0xd4, 4))[0] - 4
        nb = min(rows, key=lambda r: abs(r[0] - bar))[1]
        print("%-22s +0x50 %-28s bar %-28s hero+0x4c %08x" % (tag, n50, nb, g.p.u32(hero + 0x4c)))
    state("start (holster)")
    for k in ["3", "3", "4", "holster", "6"]:
        g.press(k); settle(g, 1.0)
        state("%s +1 s wall" % k)
        g.advance(3.0); state("%s +3 s game" % k)
finally:
    g.close()
