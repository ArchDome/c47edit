"""Automated headless test: saves through a REAL play of one level (re/walks/<LEVEL>.ini driven by re/walklib.py:
real input, no cheats).

For each step N of the walk: N is played, F5, step N+1 is played, F9 -> every check of step N must hold again (the
level ini's check lines: scene ints, objectives, inventory, who is dead, outfit, script states). Then N+1 is played
again from the loaded state and the loop goes on, so every save is made from a state the game reached by playing.
A check that already failed before the save is reported but is no load bug.
python tests/test_saves_walkthrough.py LEVEL [--until STEP] [--from STEP]
  --from STEP   start from re/headless_runs/walk_<level>/<STEP>.* (made by re/walk.py LEVEL --keep-saves)
Real menu route, Easy (unlimited saves), c47menu loaded. RUN_ALONE. Per-level wrappers: test_saves_walkthrough_<lvl>.py.
These live in tests/walkthrough/, outside run_all's tests/test_*.py glob, until each level's walk is calibrated in the
game (then move that level's wrapper up into tests/ so ship runs it).
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import walklib as W

RUN_ALONE = True


def run(level, argv=None):
    a = sys.argv if argv is None else argv
    opt = lambda k: a[a.index(k) + 1] if k in a else None
    until = opt("--until"); frm = opt("--from")
    lv = W.Level(level)
    g, call = W.start_game(lv.name)
    w = W.Walk(g, call, lv.zip)
    results = {}; ok = True
    try:
        if frm: W.restore(w, call, lv.out, frm)
        steps = lv.steps[lv.steps.index(frm) + 1 if frm else 1:]
        for i, s in enumerate(steps):
            W.play(w, lv, s)
            before = W.checks(w, lv, s)
            nxt = steps[i + 1] if i + 1 < len(steps) else None
            W.save(w, call)
            if nxt:
                try: W.play(w, lv, nxt)
                except W.Fail as e: print("   (%s after the save failed: %s - loading anyway)" % (nxt, e))
            W.load(w, call)
            after = W.checks(w, lv, s)
            for k, v in after.items():
                results[k] = v or not before.get(k, False)
                if before.get(k) and not v: print("   LOST after the load: %s" % k)
                if not before.get(k): print("   (did not hold before the save either: %s)" % k)
            results["%s: game alive" % s] = g.alive()
            if s == until or not nxt: break
    except W.Fail as e:
        print("walk failed:", e); ok = False
    finally:
        g.close()
    for k, v in results.items(): print("   %-70s %s" % (k, "ok" if v else "FAIL"))
    passed = ok and results and all(results.values())
    print("PASS" if passed else "FAIL")
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    if len(sys.argv) < 2: raise SystemExit(__doc__)
    run(sys.argv[1].upper())
