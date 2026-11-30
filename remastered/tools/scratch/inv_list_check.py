"""Scratch: save system b - confirm the candidate inventory list from inv_drop_diff.py: hold the pistol, find where its
wrapper's object ref sits in memory next to a small count, resolve every ref of that run to objects (vtable, name,
+0x70 mesh name, ammo via 47 vfunc 0x7d8) - are they 47's items?"""
import os, sys, struct, time, ctypes
from ctypes import wintypes
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests")); sys.path.insert(0, HERE)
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
    h = g.hero(); W = g.p.u32(h + 0x4c); dlc = g.p.modules()["hitmandlc.dlc"]; R = lambda v: "%08x" % (v - dlc + 0x0fcc0000)
    tab = g.p.u32(g._sysmem() + 0xd); gen = g.p.u32(g._sysmem() + 0x9)
    raw = np.frombuffer(g.p.read(tab, 0x40000 * 4), dtype="<u4")
    i0 = int(np.where(raw == W)[0][0]); ref = int(g.p.u32(gen + 4 * i0)) << 18 | i0
    for base, size in regions(g.p.h):
        try: d = np.frombuffer(g.p.read(base, size), dtype="<u4")
        except OSError: continue
        for i in np.where(d == ref)[0]:
            # walk back to the count: the first small number (< 64) before a run of refs
            j = int(i)
            while j > 0 and 0x40000 <= d[j - 1] < 0x200000: j -= 1
            if j == 0 or not (0 < d[j - 1] < 64): continue
            n = int(d[j - 1]); refs = [int(x) for x in d[j:j + n]]
            print("list at %08x: count %d" % (base + 4 * (j - 1), n))
            for r in refs:
                o = g.obj(r)
                if not o: print("   ref %x stale" % r); continue
                vt = g.p.u32(o)
                try: nm = g.p.cstr(g.p.u32(o + 0x34), 30); mesh = g.p.cstr(g.p.u32(o + 0x70), 40)
                except Exception: nm = mesh = "?"
                am = g.remote.call(g.p.u32(g.p.u32(h) + 0x7d8), (o,), this=h) if vt == dlc + (0x0fec78fc - 0x0fcc0000) else "-"
                print("   ref %x -> %08x vt %s name %r mesh %r ammo %s" % (r, o, R(vt), nm, mesh, am))
finally:
    g.close()
