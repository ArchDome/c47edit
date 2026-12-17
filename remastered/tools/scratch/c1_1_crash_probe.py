"""Probe (saves): where does starting C1_1 from the level list kill the game? C47_CRASHLOG=1 for the report.
args: --stock (no plugins), --row N (default 1)."""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
os.environ["C47_CRASHLOG"] = "1"
import headless
import test_checkpoint as tc
plug = [] if "--stock" in sys.argv else [tc.ASI]
row = int(sys.argv[sys.argv.index("--row") + 1]) if "--row" in sys.argv else 1
OUT = os.path.join(TOOLS, "test-results")
g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=plug)
t0 = time.time()
try:
    g.capture_log()
    for s in g.MENU_TO_LEVEL_LIST.split(","):
        if s.startswith("w"): g.advance(float(s[1:]))
        else: g.press(s); g.advance(0.4)
    for k in ["arrowdown"] * (row + 1): g.press(k); g.advance(0.6)
    g.shot(os.path.join(OUT, "c1_1_probe_row.png"))
    g.press("enter"); g.advance(0.6); g.shot(os.path.join(OUT, "c1_1_probe_enter1.png"))
    g.press("enter")
    for i in range(120):
        g.advance(0.25)
        if i % 8 == 0: g.shot(os.path.join(OUT, "c1_1_probe_%03d.png" % i))
        for l in g.take_log(): print("  log %5.1f %s" % (time.time() - t0, l.rstrip()[-110:]))
    print("alive after 30 s game time; 47 at", g.hero_pos())
except Exception as e:
    import traceback; traceback.print_exc(); print("EXC %r alive %s" % (e, g.alive()))
finally:
    g.close()
