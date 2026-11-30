"""Scratch: MenuKeys + widescreen fix - root cursor (+0xd6/+0xde doubles) vs MousePointer position after each arrow,
to see the cursor-to-layout scale and whether something rewrites the cursor between frames."""
import os, sys, time, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import test_menu_keys as T
import numpy as np
wide = "--stock" not in sys.argv
plugins = (T.wide_plugins() if wide else []) + [T.ASI]
g = headless.Game(None, lock=True, timeout=120, own_profile=True, plugins=plugins, **({"res": "1280x720"} if wide else {}))
try:
    T.keys(g, "w3,esc,w3,esc,w4,esc,w4,esc,w4")
    dlc = g.p.modules()["hitmandlc.dlc"]; rb = dlc - 0x0fcc0000
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    roots = []
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        p = int(p)
        try:
            if g.p.u32(p) == 0x0feb86e8 + rb: roots.append(p)
        except OSError: pass
    def cur(): return [tuple(round(v, 1) for v in struct.unpack("<2d", g.p.read(r + 0xd6, 16))) for r in roots]
    print("start cursor", cur(), "pointer", T.pointer(g))
    for k in range(3):
        g.press("arrowright")
        for f in range(6):
            g.step(1); print("  right", k + 1, "frame", f, "cursor", cur(), "pointer", T.pointer(g))
        g.advance(0.4)
        print("right", k + 1, "settled cursor", cur(), "pointer", T.pointer(g))
finally:
    g.close()
