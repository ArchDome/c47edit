"""Scratch: save system b - where does 47's inventory keep its items? Hold the pistol (quick key 4), note the in-hand
wrapper W (hero+0x4c) and its object-table ref; find every dword in committed private RW memory equal to W or the ref;
drop the item (G); report which of those places changed (= removed from the inventory list), with neighbours."""
import os, sys, struct, time, ctypes
from ctypes import wintypes
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from test_quick_items import ASI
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
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[ASI])
try:
    g.advance(2); g.press("esc"); g.advance(1)
    g.press("4"); end = time.time() + 1.5
    while time.time() < end: g.step(1); time.sleep(0.01)
    g.advance(1.5)
    h = g.hero(); W = g.p.u32(h + 0x4c)
    tab = g.p.u32(g._sysmem() + 0xd); gen = g.p.u32(g._sysmem() + 0x9)
    raw = np.frombuffer(g.p.read(tab, 0x40000 * 4), dtype="<u4")
    idx = np.where(raw == W)[0]
    ref = (int(g.p.u32(gen + 4 * int(idx[0]))) << 18 | int(idx[0])) if len(idx) else None
    print("in hand: wrapper %08x, ref %s" % (W, hex(ref) if ref else None))
    def places():
        out = {}
        for base, size in regions(g.p.h):
            try: d = np.frombuffer(g.p.read(base, size), dtype="<u4")
            except OSError: continue
            for v in [x for x in (W, ref) if x]:
                for i in np.where(d == v)[0]: out[base + 4 * int(i)] = v
        return out
    before = places(); print("%d places hold W/ref before the drop" % len(before))
    g.press("drop"); g.advance(2.0)
    print("in hand after drop: %08x" % g.p.u32(h + 0x4c))
    for a, v in before.items():
        now = g.p.u32(a)
        if now != v:
            ctx = struct.unpack("<8I", g.p.read(a - 16, 32))
            print("  %08x held %s -> %08x   context %s" % (a, "W" if v == W else "ref", now, " ".join("%08x" % x for x in ctx)))
finally:
    g.close()
