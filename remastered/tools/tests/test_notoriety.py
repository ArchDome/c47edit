"""Automated headless test: notoriety carried between missions (c47menu notoriety.rs; feature `notoriety`, default off;
needs profiles; tasks/notes/notoriety.md).

Own c47menu.ini: [Menu] Rating=1 RatingScreen=1 Suspicion=1 Difficulty=1, [Profiles] Enabled=1 PickAtStart=0,
[Alert] Enabled=1, [Notoriety] Enabled=1 (WGuardKill=2, DecayPerMission=5, Level1At=50, SusPerPoint=5).
  1. module on: profile "RR Noto 1" picked (c47menu_profile_pick).
  2. c47menu_notoriety_set(60) -> within 2 s c47menu_notoriety [0] = 60, [3] (alert floor) = 1, [4] = 1300 (x1.3).
  3. the real route into C1_2: a new mission -> the alert level starts at 1 (c47menu_alert [1] >= 1).
  4. one guard killed (not a target), the mission ends well (c47menu_rating_end_test): delta = 1 x 2 - 5 = -3 ->
     value 57 ([1] = -3, notoriety.ini Value_1=57); screenshot test-results/notoriety_screen.png (the line at the right).
  5. cleanup: the test profile folder is removed (profiles.ini restored).
`--stock`: the main checkout's c47menu.asi - expected to FAIL.
"""
import os, shutil, struct, sys, configparser
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import headless
import test_checkpoint as tc
import rating_targets
from test_profiles import key_for

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Notoriety", "Enabled", "0")]    # notoriety.rs:115 (NT_ON stays 0); --stock (main's asi) has the module now
NAME = "RR Noto 1"
PLUG = os.path.join(TOOLS, "test-results", "notoriety_plugin")
STOCK_ASI = r"J:\GameDev\C47\mod\assets\plugins\c47menu.asi"
INI = ("[Menu]\nRating=1\nRatingCircle=1\nRatingScreen=1\nWaitAfterDeath=1\nSuspicion=1\nDifficulty=1\nDifficultyFromProfile=0\n"   # stay on Easy (the value is per difficulty)
       + rating_targets.ini_text()
       + "[Profiles]\nEnabled=1\nPickAtStart=0\n[Alert]\nEnabled=1\nMessages=1\n"
       "[Notoriety]\nEnabled=1\nWBody=10\nWAlarm=15\nWWitness=5\nWSpotted=3\nWCivKill=8\nWGuardKill=2\nCleanDecay=15\n"
       "DecayPerMission=5\nMax=100\nSusPerPoint=5\nLevel1At=50\nLevel2At=90\nShow=1\n")

def main():
    stock = "--stock" in sys.argv
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(STOCK_ASI if stock else tc.ASI, os.path.join(PLUG, "c47menu.asi"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write(INI)
    asi = os.path.join(PLUG, "c47menu.asi")
    root = os.path.join(headless.GAME, "C47Saves"); pdir = os.path.join(root, key_for(NAME))
    pini = os.path.join(root, "profiles.ini"); pini_before = open(pini, "rb").read() if os.path.exists(pini) else None
    if os.path.isdir(pdir): shutil.rmtree(pdir)
    g = headless.Game(None, lock=True, timeout=200, own_profile=True, plugins=[asi])
    def call(name, *a):
        try: return g.plugin_call(asi, name, a)
        except KeyError: return None
    def arr(name, n):
        if stock: return None
        k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
        base = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(name.encode() + b"\x00")))
        return struct.unpack("<%di" % n, g.p.read(base, 4 * n)) if base else None
    checks = {}
    try:
        tc.run(g, 1.0)
        picked = call("c47menu_profile_pick", g.remote.alloc(NAME.encode() + b"\x00"))
        setv = call("c47menu_notoriety_set", 60); tc.run(g, 2.0)
        n = arr("c47menu_notoriety", 8)
        print("pick %r, set %r, notoriety %r" % (picked, setv, n))
        checks["value 60, floor 1, suspicion x1.3"] = bool(n) and n[0] == 60 and n[3] == 1 and n[4] == 1300
        tc.to_mission(g); tc.run(g, 3.0)
        a = arr("c47menu_alert", 12)
        print("alert at mission start %r" % (a,))
        checks["mission starts on edge (level >= 1)"] = bool(a) and a[1] >= 1
        cs = tc.chars(g)
        victim = [c for c in cs if c.startswith("RedDragonMember")][0]
        die = g.p.modules()["hitmandlc.dlc"] + (tc.DIE - 0x0fcc0000)
        g.remote.call(die, (), this=cs[victim]); tc.run(g, 3.0)
        call("c47menu_rating_end_test"); tc.run(g, 1.5)
        n2 = arr("c47menu_notoriety", 8)
        g.shot(os.path.join(TOOLS, "test-results", "notoriety_screen.png"))
        cp = configparser.ConfigParser(); cp.read(os.path.join(pdir, "notoriety.ini"))
        v = cp.get("Notoriety", "Value_1", fallback=None)
        print("after the mission: %r, notoriety.ini Value_1=%r" % (n2, v))
        checks["delta -3 -> 57 stored"] = bool(n2) and n2[1] == -3 and n2[0] == 57 and v == "57"
        g.press("enter"); tc.run(g, 1.0)
    finally:
        g.close()
        if os.path.isdir(pdir): shutil.rmtree(pdir)
        if pini_before is None:
            if os.path.exists(pini): os.remove(pini)
        else: open(pini, "wb").write(pini_before)
    for k, v in checks.items(): print("%-44s %s" % (k, "ok" if v else "FAIL"))
    ok = all(checks.values()) and bool(checks); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
