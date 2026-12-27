"""Automated headless test: the mission statistics come back with F9 (stage 1 of the rating system; plugins/c47menu
rating.rs, saves.rs scene values). Real route into C1_2 (like test_saves), c47menu with Rating=1.
  1. two NPCs killed (Die native): 2 kills, Silent Assassin lost (c47menu_rating[1]).
  2. F5 quicksave, a third NPC killed: 3 kills.
  3. F9 loads the quicksave (mission restart behind the curtain, the briefing laptop pressed through like test_saves):
     the kill count is 2 again (not 0, not 3) and Silent Assassin is still lost.
`--stock`: no plugin -> expected FAIL.
"""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import numpy as np
import test_checkpoint as tc

RUN_ALONE = True
ASI = tc.ASI
MUTATE = [("feature_off", "saves"), ("ini", "c47menu", "Menu", "Rating", "0")]   # tests/mutate.py (audit batch 9)
IDX = dict(circle=0, lost=1, shots=2, disg=3, k_guard=4, k_civ=5, k_target=6, bodies=7, witnesses=8, spotted=9, alarms=10, time=11)

def main():
    stock = "--stock" in sys.argv
    g = headless.Game(None, lock=True, timeout=180, own_profile=True, plugins=[] if stock else [ASI])
    call = (lambda name, *a: 0) if stock else (lambda name, *a: g.plugin_call(ASI, name, a))
    get = lambda k: call("c47menu_rating_get", IDX[k])
    kills = lambda: get("k_guard") + get("k_civ") + get("k_target")
    checks = {}
    try:
        tc.to_mission(g); tc.run(g, 2.0)
        for _ in range(30):                              # a loaded PC draws the first circle frames late (flaky 'start clean')
            if get("circle") > 0: break
            tc.run(g, 1.0)
        print("start: kills %d lost %d circle frames %d" % (kills(), get("lost"), get("circle")))
        checks["start clean"] = kills() == 0 and get("lost") == 0 and get("circle") > 0
        call("c47menu_sv_set_difficulty", 1); tc.run(g, 3.0)
        tc.wait_limo(g)                                      # C1_2's limo window: F5 is refused until the passengers left the car
        h = g.hero(); p0 = np.array(g.hero_pos())
        cs = sorted(tc.chars(g).items(), key=lambda kv: np.linalg.norm(np.array(g.char_pos(kv[1])) - p0))
        die = g.p.modules()["hitmandlc.dlc"] + (tc.DIE - 0x0fcc0000)
        g.remote.call(die, (), this=cs[0][1]); g.remote.call(die, (), this=cs[1][1]); tc.run(g, 2.0)
        print("2 killed: kills %d lost %d" % (kills(), get("lost")))
        checks["two kills, SA lost"] = kills() == 2 and get("lost") == 1
        al0 = get("alarms")
        g.press("f5"); tc.run(g, 1.5); print("after F5: sv_dbg %#x state %#x" % (call("c47menu_sv_dbg"), call("c47menu_sv_state")))
        g.remote.call(die, (), this=cs[2][1]); tc.run(g, 2.0)
        print("3rd killed: kills %d" % kills())
        checks["third kill counted"] = kills() == 3
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
        g.take_log(); g.press("f9")
        seen = []
        for i in range(320):
            tc.run(g, 0.25); seen += [l for l in g.take_log() if "cene" in l]
            if any("Prescene push C1_HongKong" in l for l in seen) and any(l.rstrip().endswith("C1_2_Laptop") for l in seen[-3:]): break
        tc.power_briefing(g)
        end = time.time() + 60
        while not stock and time.time() < end:
            if ((call("c47menu_sv_dbg") >> 8) & 0xff) > loads0 and (call("c47menu_sv_state") >> 28) == 0: break
            tc.run(g, 0.25)
        tc.run(g, 3.0)
        g._hero = 0
        print("dbg: sv_dbg %#x ck %#x; dead flags of the 3 victims:" % (call("c47menu_sv_dbg"), call("c47menu_checkpoint")), [bool(g.p.read(tc.chars(g)[n] + 0x76e, 1)[0]) for n, _ in cs[:3] if n in tc.chars(g)])
        print("after F9: kills %d (guards %d civilians %d targets %d), lost %d" % (kills(), get("k_guard"), get("k_civ"), get("k_target"), get("lost")))
        checks["F9 restores the kills"] = kills() == 2 and get("lost") == 1
        print("alarms before the save %d, after the load %d" % (al0, get("alarms")))
        checks["a load adds no alarm"] = get("alarms") == al0
    finally:
        g.close()
    for k, v in checks.items(): print("%-40s %s" % (k, "ok" if v else "FAIL"))
    ok = all(checks.values()); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
