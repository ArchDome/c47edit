"""Scratch: save system milestone b - where is a weapon's ammo? C1_2, giveall, pistol (quick key 4), snapshot the held
item object (hero+0x4c) before / after 1 and 2 shots: dword fields that drop by 1 per shot = rounds in the magazine."""
import os, sys, struct, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from test_quick_items import ASI
import numpy as np
u32 = headless.u32
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[ASI])
try:
    g.advance(2); g.press("esc"); g.advance(1)
    g.press("4"); end = time.time() + 1.5
    while time.time() < end: g.step(1); time.sleep(0.01)
    g.advance(1.5)
    it = g.p.u32(g.hero() + 0x4c); N = 0x400
    print("held item %08x name %r" % (it, g.p.cstr(g.p.u32(it + 0x34), 40)))
    snaps = [np.frombuffer(g.p.read(it, N), dtype="<i4").copy()]
    for k in range(2):
        u32.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(4); u32.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320)
        g.advance(1.2); snaps.append(np.frombuffer(g.p.read(it, N), dtype="<i4").copy())
    a, b, c = snaps
    for i in range(N // 4):
        if a[i] - b[i] == 1 and b[i] - c[i] == 1: print("  +0x%03x: %d -> %d -> %d (one per shot)" % (4 * i, a[i], b[i], c[i]))
    print("first-shot counter", g.plugin_call(ASI, "c47menu_firstshots"))
finally:
    g.close()
