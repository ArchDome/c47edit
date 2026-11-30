"""Scratch: run C (real loader) step shots, stock (c47gfx hidden) or not."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, test_menu_keys, gfx_common as G
OUT = os.path.join(TOOLS, "test-results", "gfx_exp")
stock = "--stock" in sys.argv
asi = os.path.join(headless.GAME, "scripts", "c47gfx.asi"); hidden = asi + ".off"
if stock: os.replace(asi, hidden)
try: g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, res="640x480", sound=True)
finally:
    if os.path.exists(hidden): os.replace(hidden, asi)
try:
    G.boot(g); g.shot(os.path.join(OUT, "c_0.png"))
    test_menu_keys.keys(g, "arrowright,arrowright,arrowright"); g.shot(os.path.join(OUT, "c_1.png"))
    test_menu_keys.keys(g, "enter,w1.5"); g.shot(os.path.join(OUT, "c_2.png"))
finally: g.close()
