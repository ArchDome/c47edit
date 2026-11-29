"""Scratch: first person pressed against walls - does the camera (30 cm ahead of the eye point) see through them?
C1_4 street and C1_2: V twice, then walk forward 4 s in a few directions (turning between), screenshot each."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from test_quick_items import ASI
from PIL import Image, ImageDraw
tiles = []
for lvl in ["C1_HongKong/C1_4.zip", "C1_HongKong/C1_2.zip", "C3_BudapestHotel/C3_1.zip"]:
    g = headless.Game(lvl, lock=True, cmds=["god 1", "invisible 1"], plugins=[ASI])
    try:
        g.advance(2); g.press("esc"); g.advance(1)
        g.press("v"); g.advance(0.5); g.press("v"); g.advance(1.5)
        for k in range(4):
            g.hold("forward", 4.0)
            im = g.shot().resize((320, 240)); ImageDraw.Draw(im).text((4, 226), "%s dir %d" % (os.path.basename(lvl), k), fill=(255, 255, 0))
            tiles.append(im)
            headless.u32.PostMessageW(g.hwnd, 0x001C, 1, 0); headless.u32.PostMessageW(g.hwnd, 0x0006, 1, 0)
            g.turn(900, 0); g.step(10)
    finally:
        g.close()
s = Image.new("RGB", (320 * 4, 240 * 3))
for i, im in enumerate(tiles): s.paste(im, (320 * (i % 4), 240 * (i // 4)))
s.save(os.path.join(TOOLS, "test-results", "fps_wall.png"))
