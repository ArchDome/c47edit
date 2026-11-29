"""Scratch: which hero field says what is in 47's hand? Pick wire / Deagle-slot pistol / Uzi with the quick keys
(confirmed by the HUD), diff the hero object; then show what the changing pointers point at (object names)."""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import numpy as np
from test_quick_items import settle, ASI
g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[ASI])
try:
    g.advance(2)
    hero = g.hero(); N = 0x3400
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    names = {}
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        try: names[int(p)] = g.p.cstr(g.p.u32(int(p) + 0x34), 40)
        except OSError: pass
    snaps = []
    for k in ["3", "4", "6", "3", "4"]:
        g.press(k); settle(g, 1.5); g.advance(2.0)
        snaps.append((k, np.frombuffer(g.p.read(hero, N), dtype="<u1").copy()))
    # 4-byte fields (any alignment) equal for the two "3" picks and the two "4" picks, different between 3 / 4 / 6
    A = {k: [s for kk, s in snaps if kk == k] for k in "346"}
    for off in range(0, N - 4):
        v = lambda s: struct.unpack_from("<I", s, off)[0]
        a3, b3, a4, b4, c6 = v(A["3"][0]), v(A["3"][1]), v(A["4"][0]), v(A["4"][1]), v(A["6"][0])
        if a3 == b3 and a4 == b4 and len({a3, a4, c6}) == 3:
            nm = lambda x: names.get(x, "")
            print("+%04x  3:%08x %s | 4:%08x %s | 6:%08x %s" % (off, a3, nm(a3), a4, nm(a4), c6, nm(c6)))
finally:
    g.close()

g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[ASI])
try:
    g.advance(2); hero = g.hero()
    for k in ["3", "4", "6", "3"]:
        g.press(k); settle(g, 1.5); g.advance(2.0)
        p = g.p.u32(hero + 0x4c); chain = []
        for _ in range(4):
            try: chain.append("%s(vt %08x)" % (g.p.cstr(g.p.u32(p + 0x34), 40), g.p.u32(p)))
            except OSError: chain.append("?"); break
            p = g.p.u32(p + 0x44)
        print(k, " <- ".join(chain))
finally:
    g.close()
