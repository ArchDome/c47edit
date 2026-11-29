"""Scratch: who READS the CrossHair object's position (+8) while 47 fires? (aim code). Silverballer drawn, watch in a
background thread while the main thread holds fire and steps frames; print readers + HitmanDlc stack."""
import os, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, watch, pe_util
from headless import u32, wintypes, ctypes
import numpy as np
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "giveall"])
try:
    g.advance(2)
    r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); c = ((r.bottom // 2) << 16) | (r.right // 2)
    for _ in range(3): g.press("pagedown"); g.step(3)
    u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(2)
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    ch = None
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        try:
            if g.p.cstr(g.p.u32(int(p) + 0x34), 16) == "CrossHair" and any(struct_v != 0 for struct_v in g.p.read(int(p) + 8, 12)):
                ch = int(p); break
        except OSError: pass
    mods = g.p.modules(); dlc = mods["hitmandlc.dlc"]
    b = pe_util.Bin(os.path.join(headless.GAME, "HitmanDlc.dlc")); rel = lambda a: a - dlc + b.base
    print("CrossHair %x" % ch)
    res = {}
    t = threading.Thread(target=lambda: res.update(watch.watch(g.pid, ch + 8, size=4, kind="rw", secs=3.0, stack=40)))
    t.start(); time.sleep(1.0)
    u32.PostMessageW(g.hwnd, 0x0201, 1, c)
    for _ in range(30): g.step(2)
    u32.PostMessageW(g.hwnd, 0x0202, 0, c)
    t.join()
    for (eip, stk), n in sorted(res.items(), key=lambda kv: -kv[1])[:8]:
        owner = max(((nm, bs) for nm, bs in mods.items() if bs <= eip), key=lambda x: x[1])
        rets = [hex(rel(v)) for v in stk if dlc <= v < dlc + 0x300000]
        print("%s+%x x%d  HitmanDlc on stack: %s" % (owner[0], eip - owner[1], n, rets[:8]))
finally:
    g.close()
