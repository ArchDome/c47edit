"""Automated headless test: the jungle radio finds the same men after F5 / F9 (tasks/notes/bughunt-ai.md 5, branch ai-fix).

The bug: radio.rs resolve_units matched each unit's men to the ini's START spots (same-named men: the nearest within
30 m). After a load the men stand where the save put them, so C4_1's ~20 same-named "ColumbianSoldier_01" patrols were
lost (> 30 m from any start) or swapped between units. Fix: the match by start spot is made in a fresh copy, each man's
ordinal among the characters of his name is kept per level, and a loaded copy finds them by ordinal (checkpoint::ordinal,
the object-table order a fresh copy builds - what saves.rs uses for same-named men).

Real route into C4_1 (menu row 5), Easy, god 1 + invisible 1 (nobody reacts: no radio traffic). c47menu copied with the
TEST install's ini ([Radio] Enabled=1, [Radio_C4_1] from rr_jungle_radio).
  1. fresh copy: the units resolve (c47menu_radio[15] = 1, by start spots): men found [9] = n0, hash [14] = h0 (unit,
     man, ordinal among his name).
  2. 120 s of game time (the mobile patrols walk their routes), F5, 20 s, F9 through the restart.
  3. 8 s after the load: resolved again ([15] = 2, by ordinal), the same number of men (n0) and the same men (h0).
`--stock`: the pre-fix plugin (C47_PREFIX_ASI, default J:\\GameDev\\C47-wt\\ai-fix-prefix\\c47menu.asi) - expected FAIL
(no [14] / [15]; its [9] after the load is printed: fewer men than n0 = men lost by the start-spot match).
"""
import os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import test_checkpoint as tc
import test_saves as ts
import test_saves_all_levels as SA

RUN_ALONE = True
STOCK = "--stock" in sys.argv
WALK_S = 120.0
MUTATE = [("const", "STOCK", True)]                # tests/mutate.py: the pre-fix plugin = FAIL
PLUG = os.path.join(TOOLS, "test-results", "radio_load_plugin")
PREFIX_ASI = os.environ.get("C47_PREFIX_ASI", r"J:\GameDev\C47-wt\ai-fix-prefix\c47menu.asi")

def make_plugin():
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(PREFIX_ASI if STOCK else tc.ASI, os.path.join(PLUG, "c47menu.asi"))
    shutil.copy2(os.path.join(headless.GAME, "scripts", "c47menu.ini"), os.path.join(PLUG, "c47menu.ini"))
    return os.path.join(PLUG, "c47menu.asi")

def main():
    asi = make_plugin()
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    laptop = SA.has_laptop("C4_1")
    g = headless.Game(None, cmds=["god 1", "invisible 1"], lock=True, timeout=240, own_profile=True, plugins=[asi])
    call = lambda name, *a: g.plugin_call(asi, name, a)
    def radio():
        k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
        b = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(b"c47menu_radio\x00")))
        return struct.unpack("<16i", g.p.read(b, 64))
    checks = {}; manual = [0]
    try:
        SA.to_level(g, 5, laptop)
        call("c47menu_sv_set_difficulty", 0)
        for i in range(6):                                # the briefing laptop still up: power it
            if not (call("c47menu_sv_state") >> 1) & 1: break
            g.briefing_power(); tc.run(g, 5.0)
        r = radio()
        for _ in range(120):
            if r[15] or (STOCK and r[9]): break
            tc.run(g, 0.5); r = radio()
        n0, h0 = r[9], r[14]
        print("fresh copy: level data units %d, men found %d (how %d), hash %#x" % (r[13], n0, r[15], h0 & 0xffffffff))
        checks["fresh: resolved by start spots"] = r[15] == 1 and n0 > 0
        tc.run(g, WALK_S)
        g.cmd("invisible 1")
        g.press("f5"); tc.run(g, 2.0)
        print("after F5: sv_dbg %#x state %#x err %d" % (call("c47menu_sv_dbg"), call("c47menu_sv_state"), call("c47menu_sv_err")))
        tc.run(g, 20.0)
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
        g.take_log(); g.press("f9")
        done = SA.wait_load(g, call, loads0, "C4_1", laptop, manual)
        print("load done: %s (briefing pressed by the test %d x)" % (done, manual[0]))
        checks["the load finished"] = bool(done)
        g._hero = 0
        tc.run(g, 8.0)
        r = radio()
        print("after the load: men found %d (how %d), hash %#x; fresh %d / %#x" % (r[9], r[15], r[14] & 0xffffffff, n0, h0 & 0xffffffff))
        checks["loaded: resolved by ordinal"] = r[15] == 2
        checks["the same number of men"] = r[9] == n0
        checks["the same men (hash)"] = r[14] == h0 and h0 != 0
        checks["game alive"] = g.alive()
    except (OSError, RuntimeError, TimeoutError) as e:
        print("the test stopped early:", e)
    finally:
        try: g.close()
        except Exception: pass
        shutil.rmtree(ts.SAVES, ignore_errors=True)
    for k, v in checks.items(): print("  %-34s %s" % (k, "ok" if v else "FAIL"))
    ok = len(checks) == 6 and all(checks.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
