"""Scratch: save system milestone b - where is ammo kept? C1_2, giveall, pistol in hand; snapshot the first 0x300 bytes
of EVERY object in the engine's object table, fire, snapshot, fire, snapshot: report dword fields that drop by exactly
1 per shot (rounds in the magazine / total ammo), with the object's name and vtable (HitmanDlc preferred base)."""
import os, sys, struct, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from test_quick_items import ASI
import numpy as np
u32 = headless.u32
N = 0x300
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["invisible 1", "giveall"], plugins=[ASI])
try:
    g.advance(2); g.press("esc"); g.advance(1)
    g.press("4"); end = time.time() + 1.5
    while time.time() < end: g.step(1); time.sleep(0.01)
    g.advance(1.5)
    dlc = g.p.modules()["hitmandlc.dlc"]; R = lambda v: "%08x" % (v - dlc + 0x0fcc0000) if dlc <= v < dlc + 0x300000 else hex(v)
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    objs = [int(p) for p in raw[(raw != 0) & (raw != 0xffffffff)]]
    def snap():
        out = {}
        for p in objs:
            try: out[p] = np.frombuffer(g.p.read(p, N), dtype="<i4").copy()
            except OSError: pass
        return out
    hero = g.hero(); HN = 0x3400
    hsnap = lambda: np.frombuffer(g.p.read(hero, HN), dtype="<i4").copy()
    h0 = hsnap()
    t0 = time.time(); s0 = snap(); print("%d objects listed, %d read, snapshot %.1f s" % (len(objs), len(s0), time.time() - t0))
    shots = []
    for k in range(2):
        u32.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(4); u32.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320)
        g.advance(1.2); shots.append(snap()); globals().setdefault('hs', []).append(hsnap())
    s1, s2 = shots
    h1, h2 = hs
    for i in np.where((h0 - h1 == 1) & (h1 - h2 == 1))[0]: print("  HERO +0x%04x: %d -> %d -> %d" % (4 * i, h0[i], h1[i], h2[i]))
    for i in np.where((h0 != h1) & (h1 != h2) & (np.abs(h0) < 1000) & (np.abs(h1) < 1000))[0][:20]: print("  hero changes +0x%04x: %d -> %d -> %d" % (4 * i, h0[i], h1[i], h2[i]))
    for p, a in s0.items():
        if p not in s1 or p not in s2: continue
        b, c = s1[p], s2[p]
        hit = list(np.where((a - b == 1) & (b - c == 1) & (a > 0) & (a < 500))[0])
        a16, b16, c16 = a.view("<i2"), b.view("<i2"), c.view("<i2")
        for j in np.where((a16 - b16 == 1) & (b16 - c16 == 1) & (a16 > 0) & (a16 < 500))[0]: print("  16-bit obj %08x +0x%03x: %d -> %d -> %d" % (p, 2 * j, a16[j], b16[j], c16[j]))
        af, bf, cf = a.view("<f4"), b.view("<f4"), c.view("<f4")
        for j in np.where((np.abs(af - bf - 1) < 1e-3) & (np.abs(bf - cf - 1) < 1e-3) & (af > 0) & (af < 500))[0]: print("  float obj %08x +0x%03x: %g -> %g -> %g" % (p, 4 * j, af[j], bf[j], cf[j]))
        for i in hit:
            try: nm = g.p.cstr(g.p.u32(p + 0x34), 40)
            except Exception: nm = "?"
            print("  obj %08x vt %s name %r +0x%03x: %d -> %d -> %d" % (p, R(g.p.u32(p)), nm, 4 * i, a[i], b[i], c[i]))
    print("first-shot counter", g.plugin_call(ASI, "c47menu_firstshots"))
finally:
    g.close()
