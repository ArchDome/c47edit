"""Scratch: save system b - the ammo API found from the "lAmmoLeft" message (HitmanDlc ~0xfdaxxxx, decompile line
181070): character vfunc 0x7d8(item) = ammo left, vfunc 0x7dc(item, n) = set it. On the pistol in hand (hero+0x4c):
read, fire 2, read; set 50, read; screenshot the HUD."""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from test_quick_items import ASI
u32 = headless.u32
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["invisible 1", "giveall"], plugins=[ASI])
try:
    g.advance(2); g.press("esc"); g.advance(1)
    g.press("4"); end = time.time() + 1.5
    while time.time() < end: g.step(1); time.sleep(0.01)
    g.advance(1.5)
    h = g.hero(); it = g.p.u32(h + 0x4c)
    get = lambda: g.remote.call(g.p.u32(g.p.u32(h) + 0x7d8), (it,), this=h)
    print("ammo of the held item:", get())
    for k in range(2):
        g.advance(1.5)
        u32.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(6); u32.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320)
        g.advance(1.5)
    print("after 2 shots:", get())
    g.remote.call(g.p.u32(g.p.u32(h) + 0x7dc), (it, 50), this=h); g.advance(0.5)
    print("after set 50:", get())
    g.shot(os.path.join(TOOLS, "test-results", "ammo_api.png"))
finally:
    g.close()
