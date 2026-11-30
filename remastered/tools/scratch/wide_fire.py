"""Scratch: does a posted left click (window centre) fire the gun with the widescreen fix at 1280x720? (controller RT
uses that path) - C1_2, giveall, quick key 4, click, read c47menu's first-shot counter. python scratch/wide_fire.py [--normal]"""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, test_menu_keys as T
from test_quick_items import ASI
import ctypes
from ctypes import wintypes
wide = "--normal" not in sys.argv
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"],
                  plugins=(T.wide_plugins() if wide else []) + [ASI], **({"res": "1280x720"} if wide else {}))
try:
    g.advance(2); g.press("esc"); g.advance(1)
    g.press("4"); end = time.time() + 1.5
    while time.time() < end: g.step(1); time.sleep(0.01)
    g.advance(1.5)
    r = wintypes.RECT(); headless.u32.GetClientRect(g.hwnd, ctypes.byref(r)); c = ((r.bottom // 2) << 16) | (r.right // 2)
    for k in range(3):
        headless.u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(4); headless.u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(1.0)
    print("wide" if wide else "normal", "client", r.right, r.bottom, "shots", g.plugin_call(ASI, "c47menu_firstshots"))
finally:
    g.close()
