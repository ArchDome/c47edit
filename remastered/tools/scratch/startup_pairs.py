"""startup-death-1224: old against new plugins, start by start in turn, in ONE held game slot - the same PC load for both.
    python tools/scratch/startup_pairs.py N OLD_DIR NEW_DIR [BURN]
BURN = that many busy-loop helper processes for the time of the run (a busy PC on purpose; they run at this process's
priority - below normal with C47_LOW_PRIO=1, like the test games - and are ended by this script, also when it fails).
OLD_DIR / NEW_DIR hold c47turn.asi, c47gfx.asi, c47menu.asi. Each start: the set goes into the TEST install's scripts
folder (the real ASI loader loads it, with h1w.asi and c47hud.asi), a menu game as test_saves_load_theme starts it
(own profile, sound, the set's c47menu passed as the test's plugin), 30 frames, close. Counts the deaths per set.
At the end the NEW set is left in the scripts folder."""
import os, shutil, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); W = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re"))
os.environ["C47_CRASHLOG"] = "1"
import headless
N = int(sys.argv[1]); SETS = {"old": os.path.abspath(sys.argv[2]), "new": os.path.abspath(sys.argv[3])}
SCRIPTS = os.path.join(headless.GAME, "scripts"); NAMES = ("c47turn.asi", "c47gfx.asi", "c47menu.asi")
res = {k: [0, 0, []] for k in SETS}; t_first = {k: [] for k in SETS}
BURN = int(sys.argv[4]) if len(sys.argv) > 4 else 0
place = headless._Slots.acquire(); os.environ["C47_NO_SLOTS"] = "1"; t_all = time.time()
burners = [subprocess.Popen([sys.executable, "-c", "while True: pass"]) for _ in range(BURN)]
if BURN: print("%d busy-loop helpers running" % BURN, flush=True)
try:
    for i in range(2 * N):
        k = ("old", "new")[i % 2]
        for n in NAMES: shutil.copy2(os.path.join(SETS[k], n), os.path.join(SCRIPTS, n))
        g = None; t0 = time.time()
        try:
            g = headless.Game(None, lock=True, timeout=120, own_profile=True, plugins=[os.path.join(SETS[k], "c47menu.asi")], sound=True)
            t_first[k].append(time.time() - g._t_resume); g.step(30); res[k][0] += 1
        except Exception as e:
            res[k][1] += 1; msg = "%s: %s" % (type(e).__name__, e); res[k][2].append(msg[:260])
            print("%3d %s DEAD after %.1f s: %s" % (i // 2, k, time.time() - t0, msg[:600]), flush=True)
        finally:
            if g is not None:
                try: g.close()
                except Exception as e: print("   close:", e, flush=True)
        if i % 20 == 19: print("after %d pairs: old %d ok %d dead, new %d ok %d dead" % (i // 2 + 1, res["old"][0], res["old"][1], res["new"][0], res["new"][1]), flush=True)
finally:
    for b in burners:
        try: b.kill()
        except Exception: pass
    for n in NAMES: shutil.copy2(os.path.join(SETS["new"], n), os.path.join(SCRIPTS, n))
    os.environ.pop("C47_NO_SLOTS", None); headless._Slots.release(place)
for k in ("old", "new"):
    t = sorted(t_first[k])
    print("SUMMARY %s: %d ok, %d dead of %d; first frame median %.1f s, max %.1f s" % (k, res[k][0], res[k][1], res[k][0] + res[k][1],
          t[len(t) // 2] if t else 0, t[-1] if t else 0), flush=True)
print("in %.0f s" % (time.time() - t_all))
