"""Scratch: first-shot accuracy - where does firing read the weapon's Precision(deg)? C1_2 + giveall, GunHardBaller
(Precision 0.6) drawn via quick key 4 x2; find float 0.6 in its ZITEMGROUPWEAPON object, then a read watch on it while
firing a few shots; print readers (HitmanDlc preferred-base addresses)."""
import os, sys, struct, threading, time, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, watch
import numpy as np
from test_quick_items import ASI
u32 = headless.u32
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[ASI])
try:
    g.advance(1.5)
    dlc = g.p.modules()["hitmandlc.dlc"]
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    grp = None
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        p = int(p)
        try:
            if g.p.cstr(g.p.u32(p + 0x34), 20) == "GunHardBaller" and g.p.u32(p) not in (dlc + 0x1f8be8 + 0, ) and g.p.u32(p) != 0x0feb8be8 - 0x0fcc0000 + dlc:
                b = g.p.read(p, 0x400)
                offs = [o for o in range(0, 0x3fc) if b[o:o + 4] == struct.pack("<f", 0.6000000238418579)]
                if offs: grp = p; print("object %08x vt %08x: 0.6 at %s" % (p, g.p.u32(p) - dlc + 0x0fcc0000, [hex(o) for o in offs]))
        except OSError: pass
    for k in ("4", "4"):
        g.press(k); end = time.time() + 1.5
        while time.time() < end: g.step(1); time.sleep(0.01)
    g.advance(2)
    b = g.p.read(grp, 0x400); off = [o for o in range(0, 0x3fc) if b[o:o + 4] == struct.pack("<f", 0.6000000238418579)][0]
    res = {}
    t = threading.Thread(target=lambda: res.update(watch.watch(g.pid, grp + off, size=4, kind="r", secs=3.0, stack=6)))
    t.start(); time.sleep(0.4)
    for _ in range(3):
        u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0)
        u32.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(8); u32.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320); g.step(20)
    t.join()
    for (eip, st), n in res.items():
        print("reader %08x x%d  stack %s" % (eip - dlc + 0x0fcc0000, n, " ".join("%08x" % (v - dlc + 0x0fcc0000) for v in st if dlc <= v < dlc + 0x300000)))
finally:
    g.close()
