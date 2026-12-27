"""Automated headless test: a load does not count kills again (rating.rs RR_StKDead; saves session, 2026-12-11: after an
F9 in C4_1 the stats read "Guards killed 24 / Slips 24" with 2 killed at the save).

C4_1, real route (menu -> level list -> laptop -> power, like test_saves_all_levels), Easy, c47menu with Rating=1.
  1. ColumbianSoldier_01 (he rides the truck at the start) and Delegation_Officer are killed (Die native): 2 kills.
  2. F5, a third NPC killed (Patrol_03_Officer): 3 kills.
  3. F9: the load leaves extra dead objects under the rider's name (23 on main b79213c, a saves-side matter); the kills
     are 2 again (guards 2, Badass slips = 2 non-headshot kills) right after the load and still 10 s later, and the
     deaths counted in play (c47menu_rating_dead high word) are 2.
`--stock`: no plugin -> expected FAIL.
"""
import collections, glob, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import numpy as np
import test_checkpoint as tc
import test_saves as ts
import test_saves_all_levels as sal

RUN_ALONE = True
LEVEL, ROW = "C4_1", 5
VICTIMS, THIRD = ["ColumbianSoldier_01", "Delegation_Officer"], "Patrol_03_Officer"
IDX = dict(k_guard=4, k_civ=5, k_target=6, time=11)
MUTATE = [("ini", "c47menu", "Menu", "Rating", "0")]   # tests/mutate.py (audit batch 9): set-up only, RR_StKDead has no switch

def main():
    stock = "--stock" in sys.argv
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, cmds=["god 1"], lock=True, timeout=240, own_profile=True, plugins=[] if stock else [tc.ASI])
    call = (lambda name, *a: 0) if stock else (lambda name, *a: g.plugin_call(tc.ASI, name, a))
    get = lambda k: call("c47menu_rating_get", IDX[k])
    kills = lambda: get("k_guard") + get("k_civ") + get("k_target")
    checks = {}; manual = [0]
    def show(tag):
        d = call("c47menu_rating_dead")
        print("%-16s kills %d (guards %d) slips %d | dead objects %d, counted in play %d | time %.1f" % (
            tag, kills(), get("k_guard"), call("c47menu_badass_get", 9), d & 0xffff, d >> 16, get("time") / 10.0))
        sys.stdout.flush()
    def dead_names():
        c = collections.Counter()
        for t in g.characters():
            if t != g.hero() and sal.dead(g, t):
                try: c[g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60)] += 1
                except OSError: c["?"] += 1
        return dict(c)
    try:
        sal.to_level(g, ROW, sal.has_laptop(LEVEL))
        call("c47menu_sv_set_difficulty", 0)
        for i in range(6):                                # the briefing laptop still up: power it
            if not (call("c47menu_sv_state") >> 1) & 1: break
            g.briefing_power(); tc.run(g, 5.0)
        tc.run(g, 10.0)
        show("start")
        checks["start clean"] = kills() == 0
        cs = tc.chars(g)
        missing = [nm for nm in VICTIMS + [THIRD] if nm not in cs]
        if missing: raise RuntimeError("not in the level: %s" % missing)
        for nm in VICTIMS: sal.kill(g, cs[nm])
        tc.run(g, 4.0); show("2 killed")
        checks["two kills"] = kills() == 2
        sv = lambda: max([os.path.getmtime(p) for p in ts.quick_saves()] or [0])
        m0 = sv()
        for i in range(45):                               # a dialog refuses a save by design: retry
            g.press("f5"); tc.run(g, 1.5)
            if sv() > m0: break
            tc.run(g, 0.5)
        checks["saved"] = sv() > m0
        print("dead at the save: %s" % dead_names())
        sal.kill(g, cs[THIRD]); tc.run(g, 2.0); show("3rd killed")
        checks["third kill counted"] = kills() == 3
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
        g.take_log(); g.press("f9"); tc.run(g, 0.3)
        checks["load done"] = sal.wait_load(g, call, loads0, LEVEL, sal.has_laptop(LEVEL), manual)
        tc.run(g, 0.5); g._hero = 0
        print("dead after the load: %s" % dead_names())
        show("after the load")
        k1, s1, kd1 = kills(), call("c47menu_badass_get", 9), call("c47menu_rating_dead") >> 16
        tc.run(g, 10.0); show("load + 10 s")
        k2, s2 = kills(), call("c47menu_badass_get", 9)
        checks["after the load: 2 kills (not the load's dead)"] = k1 == 2 and k2 == 2
        checks["deaths counted in play: 2"] = kd1 == 2
        checks["slips: the 2 kills only"] = s1 <= 2 and s2 <= 2
        checks["game alive"] = g.alive()
    finally:
        g.close()
    for k, v in checks.items(): print("%-48s %s" % (k, "ok" if v else "FAIL"))
    ok = all(checks.values()) and len(checks) >= 9
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
