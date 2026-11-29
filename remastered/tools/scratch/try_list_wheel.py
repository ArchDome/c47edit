"""Scratch: does the level list react to WM_MOUSEWHEEL (cursor over the list) or to keys? Screens before/after."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from test_menu_click import TO_LEVEL_LIST, ROW_Y
OUT = os.path.join(TOOLS, "test-results")
g = headless.Game(None, lock=True, timeout=120)
try:
    for s in TO_LEVEL_LIST.split(","):
        if s.startswith("w"): g.advance(float(s[1:]))
        else: g.press(s)
    g.menu_point(120, ROW_Y(5)); g.step(6); g.shot(os.path.join(OUT, "wheel_0.png"))
    r = headless.wintypes.RECT(); headless.u32.GetClientRect(g.hwnd, headless.ctypes.byref(r))
    for d in (-120, -120):                                        # wheel down x2 (screen coords lParam)
        headless.u32.PostMessageW(g.hwnd, 0x020A, (d & 0xFFFF) << 16, 0); g.step(6)
    g.shot(os.path.join(OUT, "wheel_1.png"))
    for k in ("arrowdown", "arrowdown", "pagedown"): g.press(k); g.step(4)
    g.shot(os.path.join(OUT, "wheel_2.png"))
finally:
    g.close()
