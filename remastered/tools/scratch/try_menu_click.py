"""Scratch: click a level in the level list with Game.menu_click, then Enter; screenshots before/after."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless
from try_menu_cursor import run_seq
OUT = os.path.join(TOOLS, "test-results")
x, y = (int(v) for v in (sys.argv[1:3] if len(sys.argv) > 2 else ("120", "248")))
g = headless.Game(None, lock=True, timeout=120)
try:
    run_seq(g); g.shot(os.path.join(OUT, "menu_click_0.png"))
    g.menu_point(x, y); g.shot(os.path.join(OUT, "menu_click_1point.png"))
    g.menu_click(x, y); g.step(10); g.shot(os.path.join(OUT, "menu_click_2clicked.png"))
finally:
    g.close()
