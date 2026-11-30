"""Scratch: where does menu_point put the cursor in a 1280x720 widescreen-fix run? (shots with the cursor)"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, test_menu_keys
from PIL import Image
OUT = os.path.join(TOOLS, "test-results", "gfx_exp")
g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, plugins=test_menu_keys.wide_plugins(), res="1280x720")
try:
    test_menu_keys.keys(g, "w3,esc,w3,esc,w4,esc,w4,esc,w4")
    for (x, y) in [(0, 0), (100, 100), (400, 300)]:
        g.menu_point(x, y); g.advance(0.3)
        p = os.path.join(OUT, "wide_cur_%d_%d.png" % (x, y)); g.shot(p); print(x, y, Image.open(p).size, g.menu_cursor())
finally:
    g.close()
