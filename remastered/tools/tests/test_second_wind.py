"""Automated headless test: Second Wind (feature `second_wind`, c47menu second_wind.rs, [SecondWind]).

Real route into C1_2 (like test_rating_targets), ini [SecondWind] Enabled=1 Seconds=6 Headshots=3 ReviveHealth=25.
  1. a "gunshot" death (plugin test hook: the next death counts as a gunshot; the death is test_death_wait's kill = health 0 +
     the hero's die slot): 47 is NOT dead - the window opens (state 1), health 1.
  2. three headshots (test hook, the real zone hook needs a real shot - see tasks/notes/second-wind.md): the window closes,
     47 is back at ReviveHealth 25, one revive counted.
  3. a second fatal hit in the same mission: no second window (once per mission) - 47 dies (health <= 0).
  4. (fresh mission) window opens, no headshots: after Seconds the normal death happens (health <= 0, a fail counted).
  5. a death that is not a gunshot (no force flag, no shots) is not intercepted - 47 dies.
`--stock`: no plugin -> expected FAIL.
"""
import os, sys, shutil, struct, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import headless
import test_checkpoint as tc
from test_death_wait import kill

RUN_ALONE = True
MUTATE = [("feature_off", "second_wind")]   # tests/mutate.py (batch 11: tasks/notes/audit-batch11.md)
PLUG = os.path.join(TOOLS, "test-results", "second_wind_plugin")
os.makedirs(PLUG, exist_ok=True); shutil.copy2(os.environ.get("C47_SW_ASI", tc.ASI), os.path.join(PLUG, "c47menu.asi"))
with open(os.path.join(PLUG, "c47menu.ini"), "w") as f:
    f.write("[Menu]\nWaitAfterDeath=1\n[SecondWind]\nEnabled=1\nSeconds=6\nHeadshots=3\nTimeScalePercent=25\nReviveHealth=25\nRedPercent=55\n")
# --music N: revived at N health (default 40, the preset's), does the fight music (under 35 % of the most health he had) stop? Needs
# Sounds/FightMusic.wav in the install (a preset install: C47_GAME).
MUSIC = int(([a for a in sys.argv[sys.argv.index("--music") + 1:] if a.isdigit()] or ["40"])[0]) if "--music" in sys.argv else 0
if MUSIC:
    t = open(os.path.join(PLUG, "c47menu.ini")).read().replace("ReviveHealth=25", "ReviveHealth=%d" % MUSIC)
    open(os.path.join(PLUG, "c47menu.ini"), "w").write(t + "[FightMusic]\nEnabled=1\nLowHealth=35\nHitSecs=0\nStopSecs=4\n")
ASI = os.path.join(PLUG, "c47menu.asi")

def hp(g):
    return struct.unpack("<i", g.p.read(g.hero() + 0x3024, 4))[0]

def main():
    stock = "--stock" in sys.argv
    checks = {}
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[] if stock else [ASI])
    call = (lambda name, *a: 0) if stock else (lambda name, *a: g.plugin_call(ASI, name, a))
    try:
        tc.to_mission(g); tc.run(g, 2.0)
        full = hp(g); st0 = call("c47menu_sw")
        print("hooks in: %s" % (st0 >> 31))
        call("c47menu_sw_test", 1); kill(g); tc.run(g, 1.0)
        st = call("c47menu_sw"); print("after the fatal 'shot': state %d, health %d" % (st & 0xff, hp(g)))
        checks["window opens, 47 alive"] = (st & 0xff) == 1 and hp(g) > 0
        for _ in range(3): call("c47menu_sw_test", 2)
        tc.run(g, 1.5)
        st = call("c47menu_sw"); print("after 3 headshots: state %d, health %d, revives %d" % (st & 0xff, hp(g), (st >> 24) & 0x7f))
        if MUSIC:
            music = lambda: call("c47menu_fight_music") & 0x1ff; m = [music()]
            tc.run(g, 9.0); m.append(music()); ok = (st & 0xff) == 2 and hp(g) == MUSIC and m[1] & 0xff > 0 and not m[1] >> 8
            print("fight music (starts, playing) just after the revive %s, 9 s later %s, health %d of %d" % ((m[0] & 0xff, m[0] >> 8), (m[1] & 0xff, m[1] >> 8), hp(g), full))
            print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
        checks["3 headshots: revived at 25"] = (st & 0xff) == 2 and hp(g) == 25 and (st >> 24) & 0x7f == 1
        call("c47menu_sw_test", 1); kill(g); tc.run(g, 1.5)
        print("second fatal hit: health %d" % hp(g))
        checks["once per mission"] = hp(g) <= 0
    finally:
        g.close()
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[] if stock else [ASI])
    call = (lambda name, *a: 0) if stock else (lambda name, *a: g.plugin_call(ASI, name, a))
    try:
        tc.to_mission(g); tc.run(g, 2.0)
        kill(g); tc.run(g, 1.0)                       # no force flag, no shot fired: not a gunshot
        print("non-gunshot death: health %d, state %d" % (hp(g), call("c47menu_sw") & 0xff))
        checks["non-gunshot death not intercepted"] = hp(g) <= 0 and (call("c47menu_sw") & 0xff) == 0
    finally:
        g.close()
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[] if stock else [ASI])
    call = (lambda name, *a: 0) if stock else (lambda name, *a: g.plugin_call(ASI, name, a))
    try:
        tc.to_mission(g); tc.run(g, 2.0)
        call("c47menu_sw_test", 1); kill(g); tc.run(g, 0.5)
        opened = (call("c47menu_sw") & 0xff) == 1
        end = time.time() + 12
        while time.time() < end and (call("c47menu_sw") & 0xff) == 1: tc.run(g, 0.5)
        st = call("c47menu_sw"); tc.run(g, 1.0)
        print("timeout: opened %s, state %d, health %d, fails %d" % (opened, st & 0xff, hp(g), call("c47menu_sw_test", 3)))
        checks["timeout: dies the normal way"] = opened and (st & 0xff) == 2 and hp(g) <= 0 and call("c47menu_sw_test", 3) >= 1
    finally:
        g.close()
    for k, v in checks.items(): print("%-40s %s" % (k, "ok" if v else "FAIL"))
    ok = all(checks.values()) and len(checks) == 5; print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
