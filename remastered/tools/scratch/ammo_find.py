"""Scratch: save system b - the HUD showed Clip 7 / Total 1006 -> Clip 4 / Total 1003 after 3 shots (ammo_hud.py).
Find every int32 == 1006 in the game's committed private writable memory, fire 3 shots, keep those that became 1003;
same for the clip (7 -> 4) within +-0x40 of a hit. Prints owners (an object in the engine table containing the address)."""
import os, sys, time, ctypes
from ctypes import wintypes
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from test_quick_items import ASI
import numpy as np
u32 = headless.u32; k32 = ctypes.WinDLL("kernel32", use_last_error=True)   # own handle: no shared argtypes

class MBI(ctypes.Structure):
    _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p), ("AllocationProtect", wintypes.DWORD),
                ("PartitionId", wintypes.WORD), ("RegionSize", ctypes.c_size_t), ("State", wintypes.DWORD),
                ("Protect", wintypes.DWORD), ("Type", wintypes.DWORD)]

def regions(h):
    a = 0; m = MBI(); out = []
    while a < 0x7fff0000 and k32.VirtualQueryEx(h, ctypes.c_void_p(a), ctypes.byref(m), ctypes.sizeof(m)):
        base = m.BaseAddress or 0; size = m.RegionSize
        if m.State == 0x1000 and m.Type == 0x20000 and m.Protect in (0x04, 0x40):      # committed private RW / RWX
            out.append((base, size))
        a = base + size
    return out

g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["invisible 1", "giveall"], plugins=[ASI])
try:
    g.advance(2); g.press("esc"); g.advance(1)
    g.press("4"); end = time.time() + 1.5
    while time.time() < end: g.step(1); time.sleep(0.01)
    g.advance(1.5)
    regs = regions(g.p.h)
    def find(val):
        hits = []
        for base, size in regs:
            try: d = np.frombuffer(g.p.read(base, size), dtype="<i4")
            except OSError: continue
            hits += [base + 4 * int(i) for i in np.where(d == val)[0]]
        return hits
    c1006 = find(7); print("%d places hold 7 (%d regions)" % (len(c1006), len(regs)))
    for k in range(3):
        u32.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(4); u32.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320)
        g.advance(1.0)
    total = [a for a in c1006 if g.p.u32(a) == 4]
    total = [a for a in total if g.p.u32(a) == 4]
    for k in range(2):
        g.advance(1.5)
        u32.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(6); u32.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320)
        g.advance(1.5)
    print("after 2 more shots those read:", sorted({g.p.u32(a) for a in total}))
    total = [a for a in total if g.p.u32(a) == 2]
    print("7 -> 4 -> 2:", [hex(a) for a in total])
    dlc = g.p.modules()["hitmandlc.dlc"]
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    objs = sorted(int(p) for p in raw[(raw != 0) & (raw != 0xffffffff)])
    import bisect
    for a in total:
        i = bisect.bisect_right(objs, a) - 1; o = objs[i] if i >= 0 else 0
        try: nm = g.p.cstr(g.p.u32(o + 0x34), 40); vt = g.p.u32(o)
        except Exception: nm, vt = "?", 0
        near = [(hex(a + d), g.p.u32(a + d)) for d in range(-0x40, 0x44, 4) if g.p.u32(a + d) in (999, 1003, 1006)]
        print("  total at %08x = object %08x +0x%x (vt %08x, %r); reserve-like 999/1003 nearby: %s" % (a, o, a - o, vt - dlc + 0x0fcc0000, nm, near))
finally:
    g.close()
