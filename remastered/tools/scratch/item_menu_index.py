"""Scratch: how does the item menu track its highlight? Inventory_Select position + InventoryList fields per PageDown."""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np

def objs(g):
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    return [int(p) for p in raw[(raw != 0) & (raw != 0xffffffff)]]

def named(g, name):
    out = []
    for p in objs(g):
        try:
            if g.p.cstr(g.p.u32(p + 0x34), 40) == name: out.append(p)
        except OSError: pass
    return out

g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"])
try:
    g.advance(1.5)
    lst = named(g, "InventoryList")[0]; sel = named(g, "Inventory_Select")[0]
    print("list %08x sel %08x" % (lst, sel))
    snaps = []
    for k in range(5):
        g.press("pagedown"); g.step(3)
        y = struct.unpack("<f", g.p.read(sel + 0xc, 4))[0]
        snaps.append(np.frombuffer(g.p.read(lst, 0x400), dtype="<u4").copy())
        print("press %d: select y %.1f  shown %d" % (k + 1, y, bool(g.p.u32(lst + 0x3c) & 0x100000)))
    S = np.array(snaps)
    for i in range(S.shape[1]):
        col = S[:, i]
        if len(set(col)) > 1: print("+%03x" % (4 * i), " ".join("%08x" % v for v in col))
    g.press("pageup"); g.step(3)
    print("after pageup: select y %.1f" % struct.unpack("<f", g.p.read(sel + 0xc, 4))[0])
finally:
    g.close()
