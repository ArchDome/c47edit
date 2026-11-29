"""Scratch: after picking the knife (quick key), open the menu with PageDown and log, per frame: list +0xd4 (bar),
and the selection object's +0x50 (row) / +0xd4 / +0xd8 (floats) - which one knows the destination at once?"""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from test_quick_items import settle, ASI, menu
import numpy as np
g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[ASI])
try:
    g.advance(2)
    g.press("3"); settle(g, 1.5); g.advance(2)
    lst = None
    import test_quick_items as T
    g.press("pagedown"); g.step(2); lst, rows = menu(g); ys = {n: y for y, n in rows}
    print("rows: wire %.0f, InvNothing %.0f" % (ys["CloseCombatPianoWire"], ys["InvNothing"]))
    u = headless.u32; u.PostMessageW(g.hwnd, 0x0201, 1, 0); g.step(2); u.PostMessageW(g.hwnd, 0x0202, 0, 0); g.advance(2)
    g.key_down("pagedown")
    for f in range(12):
        g.step(1)
        bar = struct.unpack("<f", g.p.read(lst + 0xd4, 4))[0]
        print("frame %2d bar %.1f" % (f, bar))
        if f == 3: g.key_up("pagedown")
finally:
    g.close()
