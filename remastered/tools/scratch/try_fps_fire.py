"""Scratch: first person (c47menu, V) with the Silverballer drawn: shots over a firing sequence. Does the gun or
47's arm ever come into view?"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from headless import u32, wintypes, ctypes
from PIL import Image
OUT = os.path.join(TOOLS, "test-results", "fps")
ASI = os.path.join(TOOLS, "..", "plugins", "c47menu", "target", "i686-pc-windows-gnu", "release", "c47menu.dll")
DROP = sys.argv[1] if len(sys.argv) > 1 else "20"
open(ASI[:-4] + ".ini", "w").write("[Menu]\nFirstPersonDrop=%s\n" % DROP)
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "giveall"], plugins=[ASI])
try:
    g.advance(2)
    r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); c = ((r.bottom // 2) << 16) | (r.right // 2)
    for _ in range(3): g.press("pagedown"); g.step(3)
    u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(2)
    g.press("v"); g.advance(2)
    shots = []
    u32.PostMessageW(g.hwnd, 0x0201, 1, c)
    for k in range(8):
        g.step(4); p = os.path.join(OUT, "fpfire%s_%d.png" % (DROP, k)); g.shot(p); shots.append(p)
    u32.PostMessageW(g.hwnd, 0x0202, 0, c)
    s = Image.new("RGB", (320 * 4, 240 * 2))
    for i, p in enumerate(shots): s.paste(Image.open(p).resize((320, 240)), (320 * (i % 4), 240 * (i // 4)))
    s.save(os.path.join(OUT, "fpfire%s_sheet.png" % DROP))
finally:
    g.close()
