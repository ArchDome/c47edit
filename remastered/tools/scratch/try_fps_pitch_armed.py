"""Scratch: first person (c47menu dev DLL, V twice) with the Silverballer drawn: does vertical mouse tilt the view?"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from headless import u32, wintypes, ctypes
from PIL import Image, ImageDraw
OUT = os.path.join(TOOLS, "test-results", "fps")
DLL = os.path.join(TOOLS, "..", "plugins", "c47menu", "target", "i686-pc-windows-gnu", "release", "c47menu.dll")
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "giveall"], plugins=[DLL])
try:
    g.advance(2)
    r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); c = ((r.bottom // 2) << 16) | (r.right // 2)
    for _ in range(3): g.press("pagedown"); g.step(3)
    u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(2)
    g.press("v"); g.advance(1); g.press("v"); g.advance(2)
    tiles = []
    for tag, dy in (("level", 0), ("up", -800), ("down", 1600)):
        if dy: g.turn(0, dy); g.step(20)
        p = os.path.join(OUT, "armed_%s.png" % tag); g.shot(p)
        im = Image.open(p).resize((320, 240)); ImageDraw.Draw(im).text((6, 222), tag, fill=(255, 255, 0)); tiles.append(im)
    s = Image.new("RGB", (960, 240))
    for i, im in enumerate(tiles): s.paste(im, (320 * i, 0))
    s.save(os.path.join(OUT, "armed_pitch.png"))
finally:
    g.close()
