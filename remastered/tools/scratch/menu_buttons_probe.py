"""Probe (saves, the menu-route restart for laptop-less missions): the shown buttons on each screen from the intro to
the level list (c47menu_ck_buttons), with a screenshot of each."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import test_checkpoint as tc
out = os.path.join(TOOLS, "test-results"); os.makedirs(out, exist_ok=True)
g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[tc.ASI])
def dump(tag):
    buf = g.remote.alloc(bytes(8192))
    n = g.plugin_call(tc.ASI, "c47menu_ck_buttons", (buf, 8192))
    print("== %s: %d buttons" % (tag, n)); print(g.p.read(buf, 8192).split(b"\0")[0].decode("latin-1"))
    g.shot(os.path.join(out, "menubtn_%s.png" % tag))
try:
    g.capture_log()
    steps = g.MENU_TO_LEVEL_LIST.split(",")
    k = 0
    for s in steps:
        if s.startswith("w"): g.advance(float(s[1:]))
        else:
            g.press(s); g.advance(0.4)
            if s == "enter" or k >= 3: dump("after_%d_%s" % (k, s))
            k += 1
    dump("level_list")
finally:
    g.close()
