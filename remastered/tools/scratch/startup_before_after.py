"""startup-death-1224: the same start-up death (tests/test_startup_death.py: WM_CLOSE before the first frame) against the
old harness + old c47gfx and the new ones, N times each, in ONE game slot taken once (so the queue is waited for once).
    python tools/scratch/startup_before_after.py N [LOOP]
needs tools/re/headless_old.py (git show <old>:tools/re/headless.py > it; never committed) and
tools/test-results/startup_death/old/c47gfx_old.asi (the plugin built from <old>).
LOOP > 0: after that, LOOP plain menu starts with the install's ASI loader (startup_loop's "theme" shape), counted."""
import importlib.util, os, shutil, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); W = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
os.environ.pop("C47_CRASHLOG", None)
import headless, test_startup_death as T
N = int(sys.argv[1]); LOOP = int(sys.argv[2]) if len(sys.argv) > 2 else 0
OLD = os.path.join(TOOLS, "test-results", "startup_death", "old")
place = headless._Slots.acquire()                    # one place, held for the whole script; the games below take none
os.environ["C47_NO_SLOTS"] = "1"
try:
    spec = importlib.util.spec_from_file_location("headless_old", os.path.join(TOOLS, "re", "headless_old.py"))
    old = importlib.util.module_from_spec(spec); sys.modules["headless_old"] = old; spec.loader.exec_module(old)
    new_plug = os.path.join(T.OUT, "c47gfx.asi"); os.makedirs(T.OUT, exist_ok=True)
    shutil.copy2(os.path.join(W, "mod", "assets", "plugins", "c47gfx.asi"), new_plug)
    for name, mod, plug in (("OLD", old, os.path.join(OLD, "c47gfx_old.asi")), ("NEW", headless, new_plug)):
        for i in range(N):
            err, text, secs, posted = T.run(mod, plug, os.path.join(T.OUT, name.lower()))
            msg, checks = T.judge(err, text, posted)
            print("%s %d (%.1f s, WM_CLOSE posted at %s): %s" % (name, i, secs, posted, msg[:900]), flush=True)
            print("   checks failed: %s" % ([k for k, v in checks.items() if not v] or "none"), flush=True)
            if i == 0: print("   record:\n      " + "\n      ".join(text.rstrip().splitlines()[-9:]), flush=True)
    ok = bad = 0; PL = os.path.join(W, "mod", "assets", "plugins"); os.environ["C47_CRASHLOG"] = "1"
    for i in range(LOOP):
        g = None; t0 = time.time()
        try:
            g = headless.Game(None, lock=True, timeout=120, own_profile=True, plugins=[os.path.join(PL, "c47menu.asi")], sound=True)
            t1 = time.time() - g._t_resume; g.step(30); ok += 1
            print("loop %3d ok   first frame %.1f s" % (i, t1), flush=True)
        except Exception as e:
            bad += 1; print("loop %3d DEAD after %.1f s: %s: %s" % (i, time.time() - t0, type(e).__name__, e), flush=True)
        finally:
            if g is not None:
                try: g.close()
                except Exception as e: print("   close:", e, flush=True)
    if LOOP: print("LOOP: %d ok, %d dead of %d" % (ok, bad, LOOP), flush=True)
finally:
    os.environ.pop("C47_NO_SLOTS", None)
    headless._Slots.release(place)
