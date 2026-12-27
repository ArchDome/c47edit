"""Automated headless test: a load keeps every patrol walking the way he was (owner, playtest after 040: "guard patrol
orientation isn't properly restored - in C2_2 a guard that walks around a building is suddenly facing backwards and
spots 47 on a load").

Cause (tasks/notes/saves-patrol-facing.md): C2_2's Enemy.sPatrol starts with nCurPointIx++; the load restores the
index of the point he walked to and re-enters the state, which stepped it once more - on a two-point route that is the
point behind him. saves.rs steps such an entry counter back first ([Saves] PatrolResume, default 1).

C2_2 (level list row 10), Easy, god 1, real route. 20 s in, LOADS times: every character in Enemy.sPatrol (29) is
tracked for 2 s (travel direction, x/z), F5, F9 through the restart, then tracked again for the first 2 s after the
load. A walker counts when he went >= MIN_CM (60 cm) in both windows; turned = his direction differs by more than TURN_DEG.
Measured (tools/scratch/patrol_face_probe.py, before the fix): 19 of 29 and 20 of 29 turned 154-180 degrees; the
others 0-99 (a walker that reaches his point inside the 4 s around the save turns there on his own route - corners).
Checks per load: >= 10 walkers judged, at most MAX_TURNED_FRAC of them turned; c47menu_sv_rewinds counted the
re-entries it stepped back (>= 10 per load). Prints every walker's numbers.
"""
import glob, math, os, shutil, sys, time
HERE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tests'); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import numpy as np
import test_checkpoint as tc
import test_saves as ts
import test_saves_alert as ta
import test_saves_all_levels as al

RUN_ALONE = True
_MUT = [("ini", "c47menu", "Saves", "PatrolResume", "0")]   # tests/mutate.py: the fix off -> FAIL
ASI = tc.ASI
LOADS = 2
LV = os.environ.get("LV", "C2_2")
TURN_DEG = 135.0          # a reversal; corners of the routes in C2_2 are 90 degrees
MAX_TURNED_FRAC = 0.15    # walkers reaching their point inside the window may turn back on their own route (2-point routes)
MIN_CM = 60.0            # cm in a 2 s window to judge his direction (a walker starting off after the load: ~80 cm)

def walkers(g):
    return {nm: t for nm, t in tc.chars(g).items() if (ta.state(g, t) or "").split(".")[-1] in ("sPatrol", "Patrol", "Patrolling", "WalkToWayPoint") and al.dead(g, t) is False}

def track(g, ws, secs, dt=0.25):
    out = {nm: [] for nm in ws}
    for _ in range(int(round(secs / dt)) + 1):
        for nm, t in ws.items(): out[nm].append(al.pos(g, t))
        tc.run(g, dt)
    return out

def heading(ps):
    ps = [p for p in ps if p is not None]
    if len(ps) < 2: return None, 0.0
    d = ps[-1] - ps[0]
    return math.degrees(math.atan2(d[2], d[0])), float(np.linalg.norm(d[[0, 2]]))

def main():
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, cmds=["god 1"], lock=True, timeout=240, own_profile=True, plugins=[ASI])
    call = lambda name, *a: g.plugin_call(ASI, name, a)
    checks = {}
    try:
        al.to_level(g, al.ROW[LV], al.has_laptop(LV))
        call("c47menu_sv_set_difficulty", 0)
        for i in range(6):
            if not (call("c47menu_sv_state") >> 1) & 1: break
            g.press("esc"); tc.run(g, 5.0)
        tc.run(g, 15.0)
        for rnd in range(LOADS):
            ws = walkers(g)
            print("load %d: %d walkers %s" % (rnd + 1, len(ws), sorted({ta.state(g, t) for t in ws.values()})))
            pre = track(g, ws, 2.0)
            mt0 = max([os.path.getmtime(p) for p in glob.glob(os.path.join(ts.SAVES, "**", "*_99.sav"), recursive=True)] or [0])
            g.press("f5"); tc.run(g, 1.5)
            checks["load %d: saved" % (rnd + 1)] = max([os.path.getmtime(p) for p in glob.glob(os.path.join(ts.SAVES, "**", "*_99.sav"), recursive=True)] or [0]) > mt0
            loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
            rew0 = call("c47menu_sv_rewinds")
            g.take_log(); g.press("f9"); tc.run(g, 0.3)
            checks["load %d: load done" % (rnd + 1)] = al.wait_load(g, call, loads0, LV, al.has_laptop(LV), [0])
            if not g.alive(): raise RuntimeError("the game died during the load")
            ws2 = {nm: t for nm, t in tc.chars(g).items() if nm in ws}
            post = track(g, ws2, 2.0)
            rew = call("c47menu_sv_rewinds") - rew0
            judged = turned = 0
            for nm in sorted(ws):
                h0, d0 = heading(pre[nm]); h1, d1 = heading(post.get(nm, []))
                dd = None if h0 is None or h1 is None else (h1 - h0 + 180) % 360 - 180
                use = dd is not None and d0 >= MIN_CM and d1 >= MIN_CM
                bad = use and abs(dd) > TURN_DEG
                judged += use; turned += bad
                print("  %-22s before %5s deg %4.0f cm, after %5s deg %4.0f cm: %s%s" % (nm, None if h0 is None else round(h0), d0,
                      None if h1 is None else round(h1), d1, "not judged" if not use else "%+.0f deg" % dd, "  TURNED" if bad else ""))
            print("  load %d: %d judged, %d turned more than %.0f deg; entry counters stepped back: %d" % (rnd + 1, judged, turned, TURN_DEG, rew))
            checks["load %d: >= 10 walkers judged" % (rnd + 1)] = judged >= 10
            checks["load %d: <= %.0f %% turned back" % (rnd + 1, 100 * MAX_TURNED_FRAC)] = judged > 0 and turned <= MAX_TURNED_FRAC * judged
            checks["load %d: patrol indexes stepped back (>= 10)" % (rnd + 1)] = rew >= 10
            tc.run(g, 6.0)
        checks["game alive at the end"] = g.alive()
    except (OSError, RuntimeError, TimeoutError) as e:
        import traceback; traceback.print_exc(); checks["ran to the end"] = False
    finally:
        try: g.close()
        except Exception: pass
        shutil.rmtree(ts.SAVES, ignore_errors=True)
    for k, v in checks.items(): print("  %-48s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(checks) and all(checks.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
