"""A2: the owner's save bugs "frozen patrol guard + Madam after a load" and "bodies gone after a load", reproduced headless.

Per level (default C4_1 = the brothel level of the owner's report, then C1_2): the real route in, 10 s settle, then
  1. who MOVES: every living character's spot 6 s apart; > 1 m = a mover (patrol guards, walkers, the Madam).
  2. the two characters nearest 47 are killed (bodies), 4 s; their body spots recorded.
  3. F5; 47 walked off; F9 through the restart (test_saves_all_levels.wait_load).
  4. After the load: 8 s settle, spots again, 8 s later again. A mover of step 1 that is alive and moved < 20 cm in those 8 s
     is FROZEN (the owner's bug); a body that is not dead again, has no skeleton or lies > 1.5 m from its saved spot is GONE.
Checks: no frozen mover; every body back where it was; the game alive. Prints every mover's name + how far it walked
before the save and after the load, so a half-frozen group shows. Report-only for the saves session.
  --levels C4_1,C1_2   which levels   --row LEVEL=N   (as test_saves_all_levels)
Real menu route, Easy, c47menu loaded, god mode. RUN_ALONE. About 3-4 min a level. NOT RUN YET."""
import glob, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import numpy as np
import test_checkpoint as tc
import test_saves as ts
import test_saves_alert as ta
import test_saves_all_levels as A

RUN_ALONE = True
MOVE_CM = 100.0
FROZEN_CM = 20.0
BODY_CM = 150.0


def living(g):
    return {nm: t for nm, t in tc.chars(g).items() if A.skeleton(g, t) and A.dead(g, t) is False}


def spots(g, cs):
    return {nm: A.pos(g, t) for nm, t in cs.items()}


def dist(a, b):
    return float(np.linalg.norm(a - b)) if a is not None and b is not None else None


def one(level, row):
    print("== %s (row %d)" % (level, row)); sys.stdout.flush()
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    laptop = A.has_laptop(level)
    g = headless.Game(None, cmds=["god 1"], lock=True, timeout=240, own_profile=True, plugins=[A.ASI])
    call = lambda name, *a: g.plugin_call(A.ASI, name, a)
    checks = {}; manual = [0]
    try:
        A.to_level(g, row, laptop)
        call("c47menu_sv_set_difficulty", 0)
        for i in range(6):
            if not (call("c47menu_sv_state") >> 1) & 1: break
            g.press("esc"); tc.run(g, 5.0)
        tc.run(g, 10.0)
        cs = living(g)
        a0 = spots(g, cs); tc.run(g, 6.0); a1 = spots(g, cs)
        walked = {nm: dist(a0[nm], a1[nm]) for nm in cs if dist(a0[nm], a1[nm]) is not None}
        movers = sorted(nm for nm, d in walked.items() if d > MOVE_CM)
        print("  %d living, %d movers: %s" % (len(cs), len(movers), [(nm[:34], round(walked[nm])) for nm in movers]))
        hp = np.array(g.hero_pos())
        near = sorted((nm for nm in cs if a1[nm] is not None and nm not in movers), key=lambda nm: np.linalg.norm(a1[nm] - hp))
        victims = near[:2]
        for nm in victims: A.kill(g, cs[nm])
        tc.run(g, 4.0)
        body_at = {nm: A.pos(g, cs[nm]) for nm in victims}
        checks["bodies made before the save"] = bool(victims) and all(A.dead(g, cs[nm]) for nm in victims)
        print("  killed %s" % victims)
        st_save = {nm: ta.state(g, cs[nm]) for nm in movers if nm in cs}
        for _try in range(12):   # C1_2: F5 is refused while the passengers still wait for the arrival sequence (sLeaveCar, ~30 s)
            g.press("f5"); tc.run(g, 1.5)
            if glob.glob(os.path.join(ts.SAVES, "**", "*_99.sav"), recursive=True): break
            tc.run(g, 3.0)
        checks["saved"] = len(glob.glob(os.path.join(ts.SAVES, "**", "*_99.sav"), recursive=True)) >= 1
        save_pos = np.array(g.hero_pos())
        for k in ("forward", "back", "left", "right"):
            g.hold(k, 2.5); tc.run(g, 0.5)
            if np.linalg.norm(np.array(g.hero_pos()) - save_pos) > 100: break
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
        g.take_log(); g.press("f9"); tc.run(g, 0.3)
        checks["load done"] = A.wait_load(g, call, loads0, level, laptop, manual)
        checks["game alive"] = g.alive()
        if not checks["game alive"]: raise RuntimeError("the game died during the load")
        tc.run(g, 1.0); g._hero = 0
        tc.run(g, 8.0)
        cs2 = tc.chars(g)
        q1 = spots(g, cs2); tc.run(g, 8.0); q2 = spots(g, cs2)
        frozen = []
        for nm in movers:
            t = cs2.get(nm)
            if t is None or A.dead(g, t) is not False: continue
            d = dist(q1.get(nm), q2.get(nm))
            print("    mover %-36s walked %5.0f cm in 6 s before the save, %5s cm in 8 s after the load" % (nm[:36], walked[nm], "?" if d is None else "%.0f" % d))
            if d is not None and d < FROZEN_CM: frozen.append(nm)
        print("  FROZEN after the load (%d of %d movers): %s" % (len(frozen), len(movers), frozen))
        for nm in frozen: print("    frozen %-30s state at the save %s, now %s" % (nm, st_save.get(nm), ta.state(g, cs2[nm])))
        if frozen and "--late" in sys.argv:       # idle at 8-16 s may only be a leg waiting for its officer: look again 25 s on
            tc.run(g, 45.0); l1 = spots(g, cs2); tc.run(g, 12.0); l2 = spots(g, cs2)
            still = [nm for nm in frozen if (dist(l1.get(nm), l2.get(nm)) or 0.0) < FROZEN_CM]
            print("  STILL frozen 70-82 s after the load (%d of %d): %s" % (len(still), len(frozen), still))
            for nm in still: print("    still %-30s now %s" % (nm, ta.state(g, cs2[nm])))
            frozen = still
        checks["no mover frozen after the load"] = not frozen
        gone = []
        for nm in victims:
            t = cs2.get(nm)
            ok = t is not None and A.skeleton(g, t) and A.dead(g, t) is True
            d = dist(A.pos(g, t), body_at[nm]) if t is not None else None
            if not ok or d is None or d > BODY_CM: gone.append((nm, "present" if ok else "missing / alive", None if d is None else round(d)))
        print("  bodies GONE / moved after the load: %s" % gone)
        checks["bodies back where they were"] = bool(victims) and not gone
        checks["game alive at the end"] = g.alive()
    except (OSError, RuntimeError, TimeoutError, IndexError) as e:
        import traceback; traceback.print_exc()
        print("  stopped early:", e, "- game alive:", g.alive()); checks["ran to the end"] = False
    finally:
        try: g.close()
        except Exception: pass
        shutil.rmtree(ts.SAVES, ignore_errors=True)
    for k, v in checks.items(): print("    %-36s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(checks) and all(checks.values())
    print("  %s: %s" % (level, "PASS" if ok else "FAIL")); sys.stdout.flush()
    return ok


def main():
    want = ["C4_1", "C1_2"]
    if "--levels" in sys.argv: want = sys.argv[sys.argv.index("--levels") + 1].split(",")
    if "--row" in sys.argv:
        lv, r = sys.argv[sys.argv.index("--row") + 1].split("="); A.ROW[lv] = int(r)
    res = {lv: one(lv, A.ROW[lv]) for lv in want}
    print("summary:", " ".join("%s %s" % (lv, "ok" if ok else "FAIL") for lv, ok in res.items()))
    ok = all(res.values()); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
