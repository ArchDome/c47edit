"""Scratch: does a headless game stay off-screen (and never become the foreground window)? Wide (h1w + 1280x720,
menu route) and C1_2 with the real ASI loader (sound=True): window rect + foreground check over a few seconds."""
import os, sys, ctypes
from ctypes import wintypes
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import test_menu_keys as T
u = ctypes.windll.user32
def rect(h):
    r = wintypes.RECT(); u.GetWindowRect(h, ctypes.byref(r)); return (r.left, r.top, r.right, r.bottom)
for tag, kw in (("wide menu", dict(level=None, plugins=T.wide_plugins() + [T.ASI], res="1280x720", own_profile=True)),
                ("real loader C1_2", dict(level="C1_HongKong/C1_2.zip", sound=True))):
    lvl = kw.pop("level")
    g = headless.Game(lvl, lock=True, timeout=120, **kw)
    try:
        fg = 0
        for i in range(6):
            g.advance(1.0)
            if u.GetForegroundWindow() == g.hwnd: fg += 1
        if lvl is None: T.keys(g, "w3,esc,w3,esc,arrowright,arrowright")
        print("%-17s window %s, foreground %d/6" % (tag, rect(g.hwnd), fg))
    finally:
        g.close()
