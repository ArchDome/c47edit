"""Scratch: first-person screenshots (c47menu, V twice, after skipping any intro with Esc) for some levels."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from PIL import Image, ImageDraw
ASI = os.path.join(TOOLS, "..", "mod", "assets", "plugins", "c47menu.asi")
OUT = os.path.join(TOOLS, "test-results", "fps")
tiles = []
for rel in sys.argv[1:]:
    g = headless.Game(rel, lock=True, cmds=["god 1"], plugins=[ASI])
    try:
        g.advance(2); g.press("esc"); g.advance(3)
        g.press("v"); g.advance(1); g.press("v"); g.advance(2); g.hold("forward", 1.0)
        p = os.path.join(OUT, "lvl_%s.png" % os.path.basename(rel)[:-4]); g.shot(p)
        im = Image.open(p).resize((320, 240)); ImageDraw.Draw(im).text((6, 222), rel, fill=(255, 255, 0)); tiles.append(im)
    finally:
        g.close()
s = Image.new("RGB", (320 * min(3, len(tiles)), 240 * ((len(tiles) + 2) // 3)))
for i, im in enumerate(tiles): s.paste(im, (320 * (i % 3), 240 * (i // 3)))
s.save(os.path.join(OUT, "levels_fps.png"))
