import os, sys, struct, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from test_quick_items import settle, ASI
import numpy as np
g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[ASI])
try:
    g.advance(2)
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    objs = {}
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        try: objs[int(p)] = (g.p.u32(int(p)), g.p.cstr(g.p.u32(int(p) + 0x34), 40), g.p.u32(int(p) + 0x44))
        except OSError: pass
    lst = [p for p, v in objs.items() if v[1] == "InventoryList" and v[0] == 0x0feb41c8][0]
    rows = sorted((struct.unpack("<f", g.p.read(p + 0xc, 4))[0], v[1]) for p, v in objs.items() if v[2] == lst and v[0] == 0x0feb8be8)
    def name(bar): return min(rows, key=lambda r: abs(r[0] - (bar - 4)))[1]
    for n in range(1, 3):
        g.press("3"); t0 = time.time(); seq = []
        while time.time() - t0 < 1.5:
            g.step(1); time.sleep(0.01)
            shown = bool(g.p.u32(lst + 0x3c) & 0x100000); bar = struct.unpack("<f", g.p.read(lst + 0xd4, 4))[0]
            item = (shown, name(bar))
            if not seq or seq[-1][0] != item: seq.append([item, 1])
            else: seq[-1][1] += 1
        print("press", n, " -> ".join("%s%s x%d" % ("OPEN " if s else "closed ", nm, c) for (s, nm), c in seq))
        g.advance(3.0)
        if os.environ.get('DISTURB') == 'shot': g.shot()
        if os.environ.get('DISTURB') == 'call': g.plugin_call(ASI, 'c47menu_quick')
finally:
    g.close()
