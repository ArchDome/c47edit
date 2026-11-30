"""Scratch: which plugin combination times out at load (h1w / c47gfx / c47hud / c47menu)?"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, test_menu_keys, gfx_common as G
for combo in sys.argv[1:]:
    pl = []
    for n in combo.split("+"):
        pl += test_menu_keys.wide_plugins() if n == "h1w" else [os.path.join(G.PLUGINS, n + ".asi")]
    try:
        g = headless.Game(None, lock=True, timeout=60, own_profile=True, unique_class=True, plugins=pl)
        g.advance(1); print(combo, "OK"); g.close()
    except Exception as e:
        print(combo, "ERROR", e)
