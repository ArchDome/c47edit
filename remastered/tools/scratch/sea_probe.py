"""Scratch: why sea_wide_check renders nothing. One shot of C1_4 unplaced, one placed on the pier. No args."""
import os, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, testcopy
from PIL import Image
src = os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"); ims = []
for place in (-540.0, -420.0):
    path, rel = headless.private_level("C1_HongKong"); shutil.copy2(src, path)
    testcopy.place_hero(path, (-1266.0, place, 11453.0))
    try:
        g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1"])
        try:
            g.advance(1.5); ims.append(g.shot().resize((400, 300))); print(place, "alive", g.alive())
        finally: g.close()
    finally: os.remove(path)
s = Image.new("RGB", (800, 300)); [s.paste(im, (400 * i, 0)) for i, im in enumerate(ims)]
s.save(os.path.join(TOOLS, "test-results", "sea_probe.png"))
