"""Scratch: pick a level in the menu's level list by clicking, Enter, and see which level loads (engine log)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless
from try_menu_cursor import run_seq
OUT = os.path.join(TOOLS, "test-results")
y = int(sys.argv[1]) if len(sys.argv) > 1 else 226
g = headless.Game(None, lock=True, timeout=120)
try:
    g.capture_log()
    run_seq(g)
    g.menu_click(120, y); g.step(10); g.shot(os.path.join(OUT, "menu_level_0.png"))
    g.press("enter"); g.advance(8); g.shot(os.path.join(OUT, "menu_level_1.png"))
    lines = g.take_log()
    for l in lines:
        if any(k in l for k in ("C1_", "C0_", ".zip", "Scene", "scene", "Load")): print(l[-110:])
finally:
    g.close()
