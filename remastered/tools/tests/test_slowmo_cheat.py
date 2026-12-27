"""Automated headless test: the "bullet time" cheat makes the slow-mo meter endless (owner, playtest 035: "Lets add a debug
cheat for infinite slow mo meter capacity"; cheats.rs "#slowinf" / "#slowfin", slowmo.rs SM_INF).

C1_2 the real way, c47menu [Cheats] Enabled=1, [Menu] Rating=1, [SlowMo] Meter=1 Seconds=3.
  1. bar set to 0, type "bullet time" in the pause menu, bullet time (scale 0.1) for 5 s of real time:
     the bar stays full and bullet time keeps running.
  2. type it again (off), bar full, bullet time 5 s: the bar empties and bullet time ends (stock meter behaviour).
"""
import os, shutil, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import headless
import test_checkpoint as tc
import test_cheats as tch

RUN_ALONE = True
OUT = os.path.join(TOOLS, "test-results")
PLUG = os.path.join(OUT, "slowmo_cheat_plugin")
MUTATE = [("feature_off", "cheats")]   # tests/mutate.py (batch 11: tasks/notes/audit-batch11.md)

def main():
    os.makedirs(PLUG, exist_ok=True); shutil.copy2(tc.ASI, os.path.join(PLUG, "c47menu.asi"))
    open(os.path.join(PLUG, "c47menu.ini"), "w").write("[Cheats]\nEnabled=1\n[Menu]\nRating=1\nRatingCircle=1\n[SlowMo]\nMeter=1\nSeconds=3\n")
    asi = os.path.join(PLUG, "c47menu.asi")
    g = headless.Game(None, lock=True, timeout=200, own_profile=True, plugins=[asi])
    sm = lambda op, v=0: g.plugin_call(asi, "c47menu_slowmo_test", (op, v))
    res = {}
    def bullet(secs):
        sm(3, 100); t0 = time.time()
        while time.time() - t0 < secs: g.advance(0.25)
        return sm(0, 1), sm(2)
    try:
        tc.to_mission(g); tc.run(g, 3.0)
        g.cmd("god 1"); g.cmd("invisible 1"); tc.run(g, 1.0)
        g.plugin_call(asi, "c47menu_sv_set_difficulty", (2,))   # Professional: no passive refill (12-23) after the bar empties
        sm(1, 0)
        g.press("esc"); tc.run(g, 1.0); tch.type_phrase(g, "bullet time"); tc.run(g, 0.3); g.press("esc"); tc.run(g, 1.5)
        fill, scale = bullet(5.0)
        print("cheat on: after 5 s bullet time: fill x10 %d, time scale x1000 %d" % (fill, scale))
        res["on: bar full"] = fill >= 990
        res["on: bullet time still running"] = scale == 100
        sm(3, 1000); tc.run(g, 0.5)
        g.press("esc"); tc.run(g, 1.0); tch.type_phrase(g, "bullettime"); tc.run(g, 0.3); g.press("esc"); tc.run(g, 1.5)
        sm(1, 100)
        fill, scale = bullet(5.0)
        print("cheat off: after 5 s bullet time: fill x10 %d, time scale x1000 %d" % (fill, scale))
        res["off: bar emptied"] = fill == 0
        res["off: bullet time ended"] = scale == 1000
        res["alive"] = g.alive()
    finally:
        g.close()
    print(res)
    ok = all(res.values()) and len(res) == 5
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
