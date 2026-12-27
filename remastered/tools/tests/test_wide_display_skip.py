"""Static test (no game): the resolution tests SKIP, never FAIL, when the owner's wide main monitor is asleep (Q22).
12-22 ~05:00-11:00 Windows saw only DISPLAY2 (1080x1920 portrait): Options > Graphics listed portrait sizes only and
test_graphics_menu failed "all sizes incl. widescreen" overnight. gfx_common.no_wide_display() is checked with the
display state faked:
  - portrait only (DISPLAY2 1080x1920, its modes HxW): a reason naming the display (-> "SKIP: ..." in the tests);
  - the owner's normal desk (DISPLAY1 2560x1440 primary + DISPLAY2): None (the tests run);
  - a wide display without 1920x1080 when that size is asked for (test_graphics_resolution part B): a reason;
and both graphics tests print "SKIP: " and exit 0 before starting a game (run as subprocesses with the fake display
state injected through a sitecustomize on PYTHONPATH - no game is started on the skip path).
--stock: no_wide_display ignored (the old tests): expected FAIL."""
import os, subprocess, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(TOOLS, "re"))
import gfx_common as G

PORTRAIT = {(h, w) for w, h in ((640, 480), (800, 600), (1024, 768), (1280, 720), (1920, 1080))} | {(1080, 1920)}
DESK = {(640, 480), (800, 600), (1024, 768), (1280, 720), (1920, 1080), (2560, 1440)}
stock = "--stock" in sys.argv

def fake(modes, disp):
    G.display_modes = lambda: set(modes); G.displays = lambda: list(disp)
    return (lambda sizes=(): None) if stock else G.no_wide_display

checks = {}
r = fake(PORTRAIT, [("\\\\.\\DISPLAY2", 1080, 1920, True)])()
print("  portrait only: %r" % r)
checks["portrait only -> reason"] = bool(r) and "DISPLAY2 1080x1920" in r
r = fake(DESK, [("\\\\.\\DISPLAY1", 2560, 1440, True), ("\\\\.\\DISPLAY2", 1080, 1920, False)])()
checks["owner's desk -> runs"] = r is None
r = fake(DESK - {(1920, 1080)}, [("\\\\.\\DISPLAY1", 2560, 1440, True)])([(1280, 720), (1920, 1080)])
print("  no 1920x1080: %r" % r)
checks["missing size -> reason"] = bool(r) and "1920x1080" in r

# the tests themselves, with the portrait-only state injected (sitecustomize patches gfx_common on import)
W = os.path.join(TOOLS, "test-results", "tmp_wide_display_skip"); shutil.rmtree(W, ignore_errors=True); os.makedirs(W)
open(os.path.join(W, "sitecustomize.py"), "w").write(
    "import builtins\n_imp = builtins.__import__\n"
    "def _hook(name, *a, **k):\n    m = _imp(name, *a, **k)\n"
    "    if name == 'gfx_common' and not getattr(m, '_faked', False):\n"
    "        m._faked = True\n"
    "        m.display_modes = lambda: %r\n" % PORTRAIT +
    "        m.displays = lambda: [('DISPLAY2', 1080, 1920, True)]\n"
    "    return m\nbuiltins.__import__ = _hook\n")
# C47_GAME = an empty folder: should the fake ever not take, the test fails fast instead of starting a game
env = dict(os.environ, C47_GAME=os.path.join(W, "no_game"), PYTHONPATH=os.pathsep.join([W] + [p for p in (os.environ.get("PYTHONPATH"),) if p]))
for t in ("test_graphics_menu", "test_graphics_resolution"):
    if stock: checks[t + " SKIPs"] = False; continue
    p = subprocess.run([sys.executable, os.path.join(HERE, t + ".py")], env=env, capture_output=True, text=True, timeout=60)
    first = (p.stdout.strip().splitlines() or [""])[0]
    print("  %s: exit %d, %r" % (t, p.returncode, first[:150]))
    checks[t + " SKIPs"] = p.returncode == 0 and first.startswith("SKIP: no wide display")
shutil.rmtree(W, ignore_errors=True)
for k, v in checks.items(): print("  %-34s %s" % (k, "ok" if v else "FAIL"))
ok = all(checks.values())
print("PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
