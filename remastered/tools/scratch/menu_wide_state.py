"""Scratch: MenuKeys under the widescreen fix - root cursor doubles (+0xd6/+0xde), ZSysInterface size fields
(+0x19/+0x1d, +0x21/+0x25), the shown MousePointer objects, before / after an arrow; who writes the cursor x."""
import os, sys, time, struct, threading
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, watch
import test_menu_keys as T
import numpy as np
wide = "--stock" not in sys.argv
plugins = (T.wide_plugins() if wide else []) + [T.ASI]
g = headless.Game(None, lock=True, timeout=120, own_profile=True, plugins=plugins, **({"res": "1280x720"} if wide else {}))
try:
    T.keys(g, "w3,esc,w3,esc,w4,esc,w4,esc,w4")
    dlc = g.p.modules()["hitmandlc.dlc"]; rb = dlc - 0x0fcc0000
    si = g.sysinterface()
    print("sysinterface sizes +0x19/+0x1d %s, +0x21/+0x25 %s" % (struct.unpack("<2i", g.p.read(si + 0x19, 8)), struct.unpack("<2i", g.p.read(si + 0x21, 8))))
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    roots, ptrs = [], []
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        p = int(p)
        try:
            vt = g.p.u32(p)
            if vt == 0x0feb86e8 + rb: roots.append(p)
            if vt == 0x0feb3ce0 + rb and g.p.cstr(g.p.u32(p + 0x34), 16).startswith("MousePointer"):
                ptrs.append((p, g.p.cstr(g.p.u32(p + 0x34), 20), hex(g.p.u32(p + 0x3c)), struct.unpack("<2f", g.p.read(p + 8, 8))))
        except OSError: pass
    print("roots:", [(hex(r), struct.unpack("<2d", g.p.read(r + 0xd6, 16))) for r in roots])
    print("pointers:", ptrs)
    res = {}
    if roots:
        t = threading.Thread(target=lambda: res.update(watch.watch(g.pid, roots[0] + 0xd6, size=8, kind="w", secs=2.0)))
        t.start(); time.sleep(0.3)
        T.keys(g, "arrowright")
        t.join()
        print("after Right: roots:", [(hex(r), struct.unpack("<2d", g.p.read(r + 0xd6, 16))) for r in roots])
        print("writers of root+0xd6:", {("%08x" % (e - rb) if dlc <= e < dlc + 0x300000 else hex(e)): n for e, n in res.items()})
    print("c47menu state", g.plugin_call(T.ASI, "c47menu_state"))
finally:
    g.close()
