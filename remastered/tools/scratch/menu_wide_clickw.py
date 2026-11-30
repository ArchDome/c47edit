"""Scratch: wide main menu - who writes the root cursor (+0xd6) when Enter posts the click."""
import os, sys, time, struct, threading
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, watch
import test_menu_keys as T
import numpy as np
wide = "--stock" not in sys.argv
g = headless.Game(None, lock=True, timeout=120, own_profile=True, plugins=(T.wide_plugins() if wide else []) + [T.ASI], **({"res": "1280x720"} if wide else {}))
try:
    T.keys(g, "w3,esc,w3,esc,w4,esc,w4,esc,w4")
    T.keys(g, "arrowright,arrowright,arrowright")
    dlc = g.p.modules()["hitmandlc.dlc"]; rb = dlc - 0x0fcc0000
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    roots = [int(p) for p in raw[(raw != 0) & (raw != 0xffffffff)] if (lambda q: (lambda: g.p.u32(q))())  and False] or []
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        try:
            if g.p.u32(int(p)) == 0x0feb86e8 + rb and struct.unpack("<d", g.p.read(int(p) + 0xd6, 8))[0] > 1: roots.append(int(p))
        except OSError: pass
    r = roots[0]; print("root", hex(r), struct.unpack("<2d", g.p.read(r + 0xd6, 16)), "pointer", T.pointer(g))
    res = {}
    t = threading.Thread(target=lambda: res.update(watch.watch(g.pid, r + 0xd6, size=8, kind="w", secs=2.5)))
    t.start(); time.sleep(0.3)
    T.keys(g, "enter")
    t.join()
    print("after", struct.unpack("<2d", g.p.read(r + 0xd6, 16)), "pointer", T.pointer(g))
    mods = g.p.modules()
    def where(e):
        for n, b in mods.items():
            if b <= e < b + 0x400000: return "%s+%x" % (n, e - b)
        return hex(e)
    print("writers", {where(e): n for e, n in res.items()})
finally:
    g.close()
