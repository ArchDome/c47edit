"""Automated headless test: the rating + statistics screen at the end of a mission (stage 3; rating.rs, death.rs hold,
tasks/SPEC_RATING.md).

Real route into C1_2 (like test_rating_saves), own c47menu.ini (Rating=1, RatingScreen=1, the target table).
  1. one guard (RedDragonMember, not a target) dies, 3 s of play.
  2. the mission ends well: the plugin's own hook function is called with a fake LevelControl in the "done" state
     (c47menu_rating_end_test: no real mission can be won headless in a few seconds). Expected: the end is HELD (death hold), the screen is up with the rating
     "Professional" (index 1: Silent Assassin lost, penalty 4) and the kill in the snapshot; the screenshot
     test-results/rating_screen.png is for looking at.
  3. Enter: the screen closes and the hold is released (the fake object is not live, so the original is not called).
`--stock`: no plugin -> expected FAIL.
"""
import os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import headless
import test_checkpoint as tc
import rating_targets

RUN_ALONE = True
PLUG = os.path.join(TOOLS, "test-results", "rating_screen_plugin")
os.makedirs(PLUG, exist_ok=True); shutil.copy2(tc.ASI, os.path.join(PLUG, "c47menu.asi"))
with open(os.path.join(PLUG, "c47menu.ini"), "w") as f:
    f.write("[Menu]\nRating=1\nRatingCircle=1\nRatingScreen=1\nWaitAfterDeath=1\n" + rating_targets.ini_text())
ASI = os.path.join(PLUG, "c47menu.asi")
MUTATE = [("ini", "c47menu", "Menu", "RatingScreen", "0")]   # tests/mutate.py (rating.rs:561 RT_SCREEN; audit batch 9)

def main():
    stock = "--stock" in sys.argv
    g = headless.Game(None, lock=True, timeout=180, own_profile=True, plugins=[] if stock else [ASI])
    call = (lambda name, *a: 0) if stock else (lambda name, *a: g.plugin_call(ASI, name, a))
    checks = {}
    try:
        tc.to_mission(g); tc.run(g, 2.0)
        cs = tc.chars(g)
        victim = [n for n in cs if n.startswith("RedDragonMember")][0]
        die = g.p.modules()["hitmandlc.dlc"] + (tc.DIE - 0x0fcc0000)
        g.remote.call(die, (), this=cs[victim]); tc.run(g, 3.0)
        lc = call("c47menu_rating_end_test"); tc.run(g, 1.5)
        sc = call("c47menu_rating_screen"); dh = call("c47menu_death")
        print("level control %#x; screen %#x (up %d, rating %d, kills %d); death hold %#x" % (lc, sc, sc & 1, (sc >> 8) & 0xff, (sc >> 16) & 0xff, dh))
        g.shot(os.path.join(TOOLS, "test-results", "rating_screen.png"))
        checks["end held, screen up"] = lc != 0 and sc & 1 == 1 and (dh >> 8) & 1 == 1
        checks["rating Professional, 1 kill"] = (sc >> 8) & 0xff == 1 and (sc >> 16) & 0xff == 1
        g.press("enter"); tc.run(g, 2.0)
        sc2 = call("c47menu_rating_screen"); dh2 = call("c47menu_death")
        print("after Enter: screen %#x, death %#x" % (sc2, dh2))
        checks["Enter closes it and releases the hold"] = sc2 & 1 == 0 and (dh2 >> 8) & 1 == 0
    except OSError as e:                     # the game died at the fake end (batch 1: the rating off killed it there)
        print("game died: %r" % e); checks["game alive"] = False
    finally:
        g.close()
    for k, v in checks.items(): print("%-40s %s" % (k, "ok" if v else "FAIL"))
    ok = all(checks.values()) and bool(checks); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
