"""Scratch: trace the scene raycast (the one the camera uses: [[sys+0x59]+0x10a] vfunc 0x3c0) while 47 fires the
Silverballer: callers + ray start/end, next to 47's and the camera's positions. Which call is the shot?"""
import os, sys, struct, threading, time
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
    si = g.sysinterface(); scene = g.p.u32(g.p.u32(si + 0x59) + 0x10a); fn = g.p.u32(g.p.u32(scene) + 0x3c0)
    mods = g.p.modules(); dlc = mods["hitmandlc.dlc"]
    owner = max(((nm, bs) for nm, bs in mods.items() if bs <= fn), key=lambda x: x[1])
    print("raycast fn %x (%s+%x)" % (fn, owner[0], fn - owner[1]))
    b = pe_util.Bin(os.path.join(headless.GAME, "HitmanDlc.dlc")); rel = lambda a: a - dlc + b.base
    print("47 at", np.round(g.hero_pos()))
    res = []
    def go(): res.extend(watch.trace_calls(g.pid, fn, nargs=3, secs=3.0, deref=(0, 24)))
    t = threading.Thread(target=go); t.start(); time.sleep(1.0)
    u32.PostMessageW(g.hwnd, 0x0201, 1, c)
    for _ in range(20): g.step(2)
    u32.PostMessageW(g.hwnd, 0x0202, 0, c)
    t.join()
    byret = {}
    for ret, args, ecx, ray in res:
        byret.setdefault(ret, []).append((args, np.round(struct.unpack("<6f", ray), 1)))
    for ret, lst in byret.items():
        tag = ("dlc+%x" % rel(ret)) if dlc <= ret < dlc + 0x300000 else hex(ret)
        print("%s x%d  args %s  ray %s" % (tag, len(lst), [hex(a) for a in lst[0][0]], lst[0][1]))
finally:
    g.close()
