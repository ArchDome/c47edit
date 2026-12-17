"""Probe (saves): what the level list shows at rows 10..12 (screenshots), and the scene the last row starts."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import test_checkpoint as tc
out = os.path.join(TOOLS, "test-results"); os.makedirs(out, exist_ok=True)
g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[tc.ASI])
try:
    g.capture_log()
    for s in g.MENU_TO_LEVEL_LIST.split(","):
        if s.startswith("w"): g.advance(float(s[1:]))
        else: g.press(s); g.advance(0.4)
    g.shot(os.path.join(out, "levellist_0.png"))
    for k in range(1, 14):
        g.press("arrowdown"); g.advance(0.6)
        if k >= 10: g.shot(os.path.join(out, "levellist_%d.png" % k)); print("down", k, "alive", g.alive())
finally:
    g.close()
