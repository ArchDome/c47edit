import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import numpy as np
from test_quick_items import settle, ASI
g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[ASI])
try:
    g.advance(2); hero = g.hero()
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    objs = {}
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        try: objs[int(p)] = (g.p.u32(int(p)), g.p.cstr(g.p.u32(int(p) + 0x34), 40))
        except OSError: pass
    for k in ["3", "4", "6"]:
        g.press(k); settle(g, 1.5); g.advance(2.0)
        it = g.p.u32(hero + 0x4c); pat = struct.pack("<I", it)
        for p, (vt, nm) in objs.items():
            if vt == 0x0feb8be8: continue
            try: b = g.p.read(p, 0x300)
            except OSError: continue
            i = b.find(pat)
            if i >= 0 and nm not in ("Hero",): print(k, "%s (vt %08x) +%03x -> held Item" % (nm, vt, i))
finally:
    g.close()
