"""Scratch: does a posted fire click shoot? C1_2, giveall, pistol via quick key 4 or PageDown x3, hold fire, HUD crops."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from headless import u32, wintypes, ctypes
from PIL import Image
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
crops = []
for mode in ["pagedown", "quick", "quick_fp"]:
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "giveall", "invisible 1"], plugins=[ASI])
    try:
        g.advance(2)
        r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); c = ((r.bottom // 2) << 16) | (r.right // 2)
        act = lambda: (u32.PostMessageW(g.hwnd, 0x001C, 1, 0), u32.PostMessageW(g.hwnd, 0x0006, 1, 0), g.step(2))
        if mode == "pagedown":
            for _ in range(3): g.press("pagedown"); g.step(3)
            u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(2)
        else:
            g.press("4"); g.advance(2)
        if mode == "quick_fp": g.press("v"); g.advance(1); g.press("v"); g.advance(2)
        crops.append(g.shot().crop((440, 0, 640, 40)))
        act(); u32.PostMessageW(g.hwnd, 0x0201, 1, c)
        for _ in range(12): g.step(2)
        u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(1)
        crops.append(g.shot().crop((440, 0, 640, 40)))
    finally:
        g.close()
s = Image.new("RGB", (400, 40 * len(crops) // 2))
for i, im in enumerate(crops): s.paste(im, (200 * (i % 2), 40 * (i // 2)))
s.resize((800, 80 * len(crops) // 2)).save(os.path.join(TOOLS, "test-results", "fire_check.png"))
