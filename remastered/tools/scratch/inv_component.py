"""Scratch: save system b - 47's inventory component (CUI Inventory.cpp, constructor HitmanDlc 0xfcf3560: this+8 =
owner, this+0x14 = item list from 0xfe7e040(0x20, 0)). Find committed private memory dwords equal to the hero pointer
at offset +8 of something whose +0x14 points to a list; dump the list's first words and, for pointer entries, the
pointed object's vtable / name (with giveall the list should hold ~25 items)."""
import os, sys, struct, ctypes
from ctypes import wintypes
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import numpy as np
k32 = ctypes.WinDLL("kernel32", use_last_error=True)
class MBI(ctypes.Structure):
    _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p), ("AllocationProtect", wintypes.DWORD),
                ("PartitionId", wintypes.WORD), ("RegionSize", ctypes.c_size_t), ("State", wintypes.DWORD),
                ("Protect", wintypes.DWORD), ("Type", wintypes.DWORD)]
def regions(h):
    a = 0; m = MBI(); out = []
    while a < 0x7fff0000 and k32.VirtualQueryEx(h, ctypes.c_void_p(a), ctypes.byref(m), ctypes.sizeof(m)):
        base = m.BaseAddress or 0; size = m.RegionSize
        if m.State == 0x1000 and m.Type == 0x20000 and m.Protect in (0x04, 0x40): out.append((base, size))
        a = base + size
    return out
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"])
try:
    g.advance(2)
    h = g.hero(); dlc = g.p.modules()["hitmandlc.dlc"]; R = lambda v: "%08x" % (v - dlc + 0x0fcc0000)
    hits = []
    for base, size in regions(g.p.h):
        try: d = np.frombuffer(g.p.read(base, size), dtype="<u4")
        except OSError: continue
        for i in np.where(d == h)[0]: hits.append(base + 4 * int(i))
    print("%d places point at 47" % len(hits))
    for a in hits:
        comp = a - 8
        try:
            vt = g.p.u32(comp); lst = g.p.u32(comp + 0x14)
            if not (dlc <= vt < dlc + 0x300000) or lst < 0x10000: continue
            w = struct.unpack("<8I", g.p.read(lst, 32))
            print("  component %08x vt %s list %08x: %s" % (comp, R(vt), lst, " ".join("%08x" % x for x in w)))
            n = w[2]
            if 0 < n < 200:
                for k in range(n):
                    ref = g.p.u32(lst + 12 + 4 * k); o = g.obj(ref)
                    print("     [%d] ref %x -> %s" % (k, ref, ("%08x vt %s name %r" % (o, R(g.p.u32(o)), g.p.cstr(g.p.u32(o + 0x34), 40))) if o else "stale"))
        except OSError: pass
finally:
    g.close()
