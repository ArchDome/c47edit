"""Probe (saves): does entering C1_1 from the level list crash the game without plugins too (test profile)?"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import test_checkpoint as tc
plug = [] if "--stock" in sys.argv else [tc.ASI]
g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=plug)
try:
    g.capture_log()
    for s in g.MENU_TO_LEVEL_LIST.split(","):
        if s.startswith("w"): g.advance(float(s[1:]))
        else: g.press(s); g.advance(0.4)
    for k in ["arrowdown"] * 2 + ["enter"]: g.press(k); g.advance(0.6)
    g.shot(os.path.join(TOOLS, "test-results", "c1_1_entry_selected.png"))
    try:
        g.press("enter"); g.advance(0.6); g.advance(4); g.press("esc"); g.advance(10)
        print("plugins %s: in C1_1, 47 at %s" % (bool(plug), g.hero_pos()))
    except Exception as e:
        print("plugins %s: %s; alive %s; scenes %s" % (bool(plug), e, g.alive(), [l.strip()[-40:] for l in g.take_log() if "cene" in l][-4:]))
finally:
    g.close()
