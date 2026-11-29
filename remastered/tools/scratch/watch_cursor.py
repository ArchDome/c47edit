"""Scratch: which code writes MousePointer_03's x (+8)? Watch it (hardware breakpoint, background thread) while
posting mouse moves in the main menu; print the writer and the HitmanDlc return addresses on its stack, then
disassemble the first caller around the call."""
import os, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, watch, pe_util
from headless import u32, wintypes, ctypes
import numpy as np

PTR_VT = 0x1f3ce0
g = headless.Game(None, lock=True, timeout=120, own_profile=True)
try:
    for s in "w3,esc,w3,esc,w4,esc,w4,esc,w4".split(","):
        g.advance(float(s[1:])) if s.startswith("w") else g.press(s)
    mods = g.p.modules(); dlc = mods["hitmandlc.dlc"]; vt = dlc + PTR_VT
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    cur = next(int(p) for p in raw[(raw != 0) & (raw != 0xffffffff)]
               if g.p.u32(int(p)) == vt and g.p.cstr(g.p.u32(int(p) + 0x34), 32).startswith("MousePointer"))
    print("cursor object %x" % cur)
    res = {}
    t = threading.Thread(target=lambda: res.update(watch.watch(g.pid, cur + 8, size=4, kind="w", secs=4.0, stack=40)))
    t.start(); time.sleep(1.0)
    r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); cx, cy = r.right // 2, r.bottom // 2
    for k in range(10):
        u32.PostMessageW(g.hwnd, 0x0200, 0, ((cy & 0xFFFF) << 16) | ((cx + 30) & 0xFFFF)); g.step(3)
    t.join()
    b = pe_util.Bin(os.path.join(headless.GAME, "HitmanDlc.dlc"))
    rel = lambda a: a - dlc + b.base
    callers = []
    for (eip, stk), n in res.items():
        rets = [rel(v) for v in stk if dlc <= v < dlc + 0x300000]
        print("writer %x x%d, HitmanDlc values on stack: %s" % (rel(eip), n, [hex(v) for v in rets[:10]]))
        callers += rets
    seen = set()
    for ra in callers[:4]:
        if ra in seen: continue
        seen.add(ra)
        f = b.func_start(ra)
        print("== return address %x in func %x" % (ra, f))
        for l in b.dis(max(f, ra - 0x60), 60):
            a = int(l.split()[0], 16)
            if a >= ra - 0x60: print("  ", l)
            if a > ra + 0x10: break
finally:
    g.close()
