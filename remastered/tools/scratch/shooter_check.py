"""Scratch: in the shot code (HitmanDlc 0xfdb0220), is ebx the shooter? Trace the call at 0xfdb07cb (ecx = ebx) while
47 fires (C1_2, giveall, pistol): compare ecx with 47's object."""
import os, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, watch
from test_quick_items import ASI
u32 = headless.u32
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[ASI])
try:
    g.advance(1.5); hero = g.hero(); dlc = g.p.modules()["hitmandlc.dlc"]
    g.press("4"); end = time.time() + 1.5
    while time.time() < end: g.step(1); time.sleep(0.01)
    g.advance(2)
    site = dlc + (0x0fdb07fc - 0x0fcc0000)
    calls = []
    t = threading.Thread(target=lambda: calls.extend(watch.trace_calls(g.pid, site, nargs=1, secs=3.0, deref=(-1, 0x90), regs=True)))
    t.start(); time.sleep(0.4)
    for _ in range(2):
        u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0)
        u32.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(8); u32.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320); g.step(25)
    t.join()
    import struct
    for c in calls:
        r = c[4]
        def info(v):
            try: return "%08x vt %08x name %s" % (v, g.p.u32(v) - dlc + 0x0fcc0000, g.p.cstr(g.p.u32(v + 0x34), 24))
            except OSError: return "%08x" % v
        print("hero %08x" % hero)
        for k in ("ebx", "esi", "edi", "ebp"): print("  %s = %s%s" % (k, info(r[k]), "  <-- 47" if r[k] == hero else ""))
        # shooter one step away? fields of ebx / esi that hold 47
        for k in ("ebx", "esi"):
            try: b = g.p.read(r[k], 0x400)
            except OSError: continue
            offs = [hex(o) for o in range(0, 0x3fc) if struct.unpack_from("<I", b, o)[0] == hero]
            if offs: print("  %s fields = 47 at %s" % (k, offs))
finally:
    g.close()
