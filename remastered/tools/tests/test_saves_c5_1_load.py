"""Automated headless test: F9 and a respawn in C5_1 put 47 back alive where F5 saved him (nightly 2026-12-21:
test_playthrough_messy "C5_1 step 2" - 47 at y = -999883, health 0, after every load; the load pushed c1_1 scenes).

What that nightly row really was (tasks/notes/saves-c5_1-load.md): the level list's click on "The Setup" missed, so
Enter started the default C1_1. In C1_1 the F5 was made on 47's start spot, in the street; the soak's load wait did
not see C1_1's briefing (its arrival cutscene's scene line comes after the laptop's), so it stood idle ~90 s after
each load, and C1_1's limo runs 47 over at ~67 s of game time (stock: "Hitman died", LevelControl "Setting HM pos"
parks him at (4, -1e6, 30)); drown.rs then ends the fall (health 0). No saves-code fault in C1_1 or in C5_1.

This test is the quick check in the REAL C5_1 (the soak's C5_1 job takes 10 min):
  1. level list -> click "The Setup" -> its scene must be C5_Sanitarium\\C5_1 (fails at once on a missed click,
     instead of silently testing C1_1); laptop power + intro Esc, Easy.
  2. 47 walks off his start spot; F5 (retried while the intro's scenes refuse a save).
  3. 47 moved 6 m; F9 -> the load must finish, 47 within 1 m of the save, health as saved, and still there and
     alive 20 s later (nothing parks him under the map).
  4. 47 killed -> death screen -> Enter = respawn into the same save: the same checks.
Muted, hidden desktop, no real mouse (posted clicks only). RUN_ALONE (saves folder, menu clicks). Exit 0 = PASS.
"""
import os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import numpy as np
import headless
import test_checkpoint as tc
import test_saves as ts
from test_death_wait import kill

RUN_ALONE = True
ASI = tc.ASI
# mutate.py: LEVEL "C1_1" = the nightly's missed click (C1_1 started) -> red at once; SV_SKIP 256 = the load does not
# place 47 (saves.rs SV_SKIP, c47menu_sv_skip) -> red at "47 at the saved spot"
MUTATE = [("const", "LEVEL", "C1_1"), ("const", "SV_SKIP", 256)]
LEVEL = "C5_1"
SV_SKIP = 0
UNDER = -10000.0
class Stop(Exception): pass             # a failed early check: the rest can't run (no traceback)          # anything this low is under every C5_1 floor (the parked spot is y -1e6)

def main():
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[ASI])
    def call(n, *a):
        try: return g.plugin_call(ASI, n, a) or 0
        except TimeoutError: return 0
    def me():
        g._hero = 0
        h = g.hero()
        return h, np.array(struct.unpack("<3f", g.p.read(h + 0x8e8, 12))), struct.unpack("<i", g.p.read(h + 0x3024, 4))[0]
    checks = {}
    def wait_load(loads0, what, secs=150):
        """No keys: the plugin powers the fresh briefing laptop itself. Done = loads counted up and the load phase 0.
        47's lowest y is sampled all the way (memory reads only)."""
        t0 = time.time(); low = 1e9; scenes = []
        while time.time() - t0 < secs:
            tc.run(g, 0.5)
            scenes += [l.rstrip()[-45:] for l in g.take_log() if "cene" in l]
            try: low = min(low, me()[1][1])
            except Exception: pass
            if time.time() - t0 > 3 and ((call("c47menu_sv_dbg") >> 8) & 0xff) > loads0 and (call("c47menu_sv_state") >> 28) == 0:
                print("   %s done in %.1f s; scenes %s" % (what, time.time() - t0, scenes[-4:]))
                return True, scenes
        print("   %s NOT done in %d s: sv_state %#x, sv_err %#x, checkpoint %#x, ck_why %#x; scenes %s" % (what, secs,
              call("c47menu_sv_state"), call("c47menu_sv_err"), call("c47menu_checkpoint"), call("c47menu_ck_why"), scenes[-6:]))
        return False, scenes
    def after(what, done, scenes, saved_pos, saved_hp):
        tc.run(g, 1.0)
        _, p1, hp1 = me()
        low = p1[1]; t0 = time.time()
        while time.time() - t0 < 20:                   # 20 s more: still in place, still alive
            tc.run(g, 0.5); _, p, hp = me(); low = min(low, p[1])
        _, p2, hp2 = me()
        d1 = float(np.linalg.norm(p1 - saved_pos)); d2 = float(np.linalg.norm(p2 - saved_pos))
        print("%s: 47 %.0f cm from the save (y %.0f, saved %.0f), health %d (saved %d); 20 s later %.0f cm, health %d, lowest y %.0f"
              % (what, d1, p1[1], saved_pos[1], hp1, saved_hp, d2, hp2, low))
        checks[what + ": load done, still C5_1"] = done and not any("c1_hongkong" in s.lower() for s in scenes)
        checks[what + ": 47 at the saved spot"] = d1 < 100
        checks[what + ": health as saved"] = hp1 == saved_hp
        checks[what + ": alive and in place 20 s later"] = hp2 > 0 and d2 < 150 and low > UNDER
    try:
        # 1. the real C5_1
        g.capture_log(); g.menu_start_level(LEVEL)
        sc = [l for l in g.take_log() if "cene" in l]
        level_ok = any("C5_Sanitarium\\C5_1" in l for l in sc) and not any("C1_HongKong\\C1_1" in l for l in sc)
        print("level list -> The Setup: scenes %s" % [l.rstrip()[-40:] for l in sc][-4:])
        checks["C5_1 started (not C1_1)"] = level_ok
        if not level_ok: raise Stop("the level list click missed C5_1 (the default C1_1 started?)")
        g.briefing_power(); g.advance(8.0); g.press("esc"); g.advance(3.0)    # the laptop's power button, the intro
        for i in range(6):                                                   # an intro scene still up (test_saves_dead)
            if not (call("c47menu_sv_state") >> 1) & 1: break
            g.briefing_power(); tc.run(g, 5.0)
        call("c47menu_sv_set_difficulty", 0); tc.run(g, 1.0)                 # Easy: respawn on death
        h, p0, _ = me()
        g.hold("forward", 1.5); tc.run(g, 1.0)
        # 2. F5
        f0 = call("c47menu_sv_dbg") & 0xff
        for k in range(10):
            g.press("f5"); tc.run(g, 1.5)
            if call("c47menu_sv_dbg") & 0xff > f0: break
            print("   F5 refused (blocked %d, falling %#x): the intro's scenes; again in 4 s" % (call("c47menu_sv_blocked"), call("c47menu_sv_falling")))
            tc.run(g, 4.0)
        h, sp, shp = me()
        print("F5: 47 at %s (walked %.0f cm from the start), health %d" % (sp.round(), float(np.linalg.norm(sp - p0)), shp))
        checks["F5 saved"] = call("c47menu_sv_dbg") & 0xff > f0
        if not checks["F5 saved"]: raise Stop("no save")
        # 3. F9
        tc.move(g, h, sp + np.array([400.0, 100.0, 450.0])); tc.run(g, 1.5)
        print("moved: 47 at %s" % me()[1].round())
        if SV_SKIP: call("c47menu_sv_skip", SV_SKIP)
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
        g.take_log(); g.press("f9"); tc.run(g, 0.3)
        done, scenes = wait_load(loads0, "F9")
        after("F9", done, scenes, sp, shp)
        # 4. respawn
        tc.run(g, 1.0); g._hero = 0
        kill(g)
        held = False; end = time.time() + 40
        while time.time() < end:
            if (call("c47menu_death") >> 8) & 1: held = True; break
            tc.run(g, 0.5)
        checks["death screen offers the respawn"] = held
        tc.run(g, 1.5)
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
        g.take_log(); g.press("enter"); tc.run(g, 0.3)
        done, scenes = wait_load(loads0, "respawn")
        after("respawn", done, scenes, sp, shp)
    except Stop as e: print("the test stopped early:", e)
    except (OSError, RuntimeError) as e:
        import traceback; traceback.print_exc()
        print("the test stopped early:", e)
    finally:
        try: g.close()
        except Exception as e: print("close:", e)
        shutil.rmtree(ts.SAVES, ignore_errors=True)
    for k, v in checks.items(): print("  %-45s %s" % (k, "ok" if v else "FAIL"))
    ok = len(checks) == 11 and all(checks.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
