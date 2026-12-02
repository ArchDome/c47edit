"""RE probe 4 (fire mode): the weapon's property block (ProjectilesPerMagazine, ENUM Operation={Manual,Semiauto,
Fullauto,Fullauto3}, ZGEOMREF Ammo, LONG MuzzleVelocity). C1_2, giveall, UZI (32 rounds, starts automatic): scan the
private heap for dword 32, then Operation 1..3, then any dword, then 100..2000; press X; print the candidates whose
Operation changed, and which of the item's pointers (2 levels) lead near them."""
import os, sys, time, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, mem
import numpy as np

ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
for k, v in {"three": (0x33, 0x04), "x": (0x58, 0x2d)}.items(): headless.Game.KEYS.setdefault(k, v)
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[ASI])
try:
    g.advance(1.5)
    g.press("three")
    end = time.time() + 2.0
    while time.time() < end: g.step(1); time.sleep(0.01)
    g.advance(1.0)
    headless.u32.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(2)
    headless.u32.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320); g.advance(2.0)
    cands = []
    for base, size, typ in mem.regions(g.p):
        if typ != 0x20000 or size > 0x4000000: continue
        try: raw = g.p.read(base, size)
        except OSError: continue
        a = np.frombuffer(raw[: size // 4 * 4], dtype="<u4")
        idx = np.nonzero(a[:-3] == 32)[0]
        for i in idx:
            if 1 <= a[i + 1] <= 3 and 100 <= a[i + 3] <= 2000: cands.append((base + 4 * int(i), int(a[i + 1]), int(a[i + 3])))
    print("candidates", len(cands))
    before = [(c, g.p.u32(c[0] + 4)) for c in cands]
    g.press("x"); g.advance(1.0)
    it = g.p.u32(g.hero() + 0x4c)
    for (addr, op, mv), _ in before:
        now = g.p.u32(addr + 4)
        if now != op:
            print("  mag @%#x: Operation %d -> %d, muzzle %d; item %#x (delta %#x)" % (addr, op, now, mv, it, addr - it))
            g.press("x"); g.advance(1.0); print("     again X: %d" % g.p.u32(addr + 4))
            for k in range(0, 0x200, 4):
                q = g.p.u32(it + k)
                if 0 <= addr - q < 0x400: print("     item+%#x -> %#x (+%#x)" % (k, q, addr - q))
finally:
    g.close()
