"""Scratch: checkpoint clip ammo - where is the magazine count? C1_2, giveall, pistol in hand (quick key 4); snapshot
ALL committed private RW memory before / after 1 and 2 shots; report int32 / int16 / byte / float values that drop
by exactly 1 per shot, with the object (table entry) they belong to if any."""
import os, sys, struct, time, ctypes
from ctypes import wintypes
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from test_quick_items import ASI
import numpy as np
k32 = ctypes.WinDLL("kernel32", use_last_error=True); u32 = headless.u32
class MBI(ctypes.Structure):
    _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p), ("AllocationProtect", wintypes.DWORD),
                ("PartitionId", wintypes.WORD), ("RegionSize", ctypes.c_size_t), ("State", wintypes.DWORD),
                ("Protect", wintypes.DWORD), ("Type", wintypes.DWORD)]
def regions(h):
    a = 0; m = MBI(); out = []
    while a < 0x7fff0000 and k32.VirtualQueryEx(h, ctypes.c_void_p(a), ctypes.byref(m), ctypes.sizeof(m)):
        base = m.BaseAddress or 0; size = m.RegionSize
        if m.State == 0x1000 and m.Type in (0x20000, 0x1000000) and m.Protect in (0x04, 0x40, 0x08): out.append((base, size))
        a = base + size
    return out
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[ASI])
try:
    g.advance(2); g.press("esc"); g.advance(1)
    g.press("4"); end = time.time() + 1.5
    while time.time() < end: g.step(1); time.sleep(0.01)
    g.advance(1.5)
    regs = regions(g.p.h)
    def snap():
        out = {}
        for b, s in regs:
            try: out[b] = g.p.read(b, s)
            except OSError: pass
        return out
    snaps = [snap()]
    for k in range(3):
        u32.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(4); u32.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320)
        g.advance(1.2); snaps.append(snap())
    W = g.p.u32(g.hero() + 0x4c)
    tab = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    objs = np.sort(tab[(tab > 0x10000) & (tab < 0x7fff0000)])
    def owner(addr):
        i = np.searchsorted(objs, addr, side="right") - 1
        if i < 0: return "-"
        o = int(objs[i]); d = addr - o
        if d > 0x4000: return "-"
        try: nm = g.p.cstr(g.p.u32(o + 0x34), 30)
        except OSError: nm = "?"
        return "%08x+0x%x %r%s" % (o, d, nm, " (IN-HAND WRAPPER)" if o == W else "")
    hits = 0
    for b in snaps[0]:
        if any(b not in x for x in snaps): continue
        for dt, sz in (("<i4", 4), ("<i2", 2), ("<f4", 4)):
            n = len(snaps[0][b]) // sz * sz
            a, c, e, f = (np.frombuffer(s[b][:n], dtype=dt).astype(np.float64) for s in snaps)
            m = (a - c == 1) & (c - e == 1) & (e - f == 1) & (a >= 4) & (a <= 30)
            for i in np.where(m)[0]:
                addr = b + int(i) * sz; hits += 1
                if hits <= 40: print("%s %08x: %g -> %g -> %g -> %g   %s" % (dt, addr, a[i], c[i], e[i], f[i], owner(addr)))
    print("%d candidates" % hits)
finally:
    g.close()
