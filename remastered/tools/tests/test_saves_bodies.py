"""Automated headless test (lane 1.2): bodies survive loads - present, dead, at the spot where they lay.

Owner, playtest 009 (C1_4, gun kills): "bodies the player killed are GONE after a load". His snapshot after the
third load listed them at x / z NaN (its JSON prints "0"), and the next save kept the NaN.
C1_4, real route, Easy, god. Two characters are killed (Die native): the roof patrol guard once he walked > 3 m from
his start (a body away from where the fresh level starts him) and the garden patrol guard. Then F5 / walk off / F9 twice (the
NaN came back through the second save). Checks 20 s after each load: both dead, at finite positions within 1 m of
where they lay at the first save.
Found while writing it (body_spot_probe.py): a body the load moved after its re-kill tore - on the roof its position
went to NaN 5-15 s after the load, and the next load never finished. The load now moves the character to the body's
spot before the re-kill (the ragdoll forms there), and corrects only a body that ended more than 1 m off.
"""
import os, shutil, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import test_checkpoint as tc
import test_saves as ts
import test_saves_all_levels as al

RUN_ALONE = True
# mutate.py: saves off -> F5 / F9 take the old checkpoint route (no saves.rs load counted) -> red at "load 1 done".
# Setup-level only: the fix (the body placed BEFORE the re-kill, checkpoint.rs step 1) has no switch, and no SV_SKIP
# bit leaves the re-kills out (32 skips only 47's place / dress / items - the kill loop runs after that block)
MUTATE = [("feature_off", "saves")]
ASI = tc.ASI
WHO = ["RedDragonMemberRoofTopPtrl", "AsianBodyguard_YoungGardenPtrl"]

def main():
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, cmds=["god 1", "invisible 1"], lock=True, timeout=240, own_profile=True, plugins=[ASI])
    call = lambda name, *a: g.plugin_call(ASI, name, a)
    def bad():
        try: return call("c47menu_ck_bad_place")
        except KeyError: return 0                               # a build before the fix (the test must fail there)
    checks = {}
    try:
        al.to_level(g, al.ROW["C1_4"], True)
        call("c47menu_sv_set_difficulty", 0)
        for i in range(6):
            if not (call("c47menu_sv_state") >> 1) & 1: break
            g.briefing_power(); tc.run(g, 5.0)
        cs = tc.chars(g)
        start = np.array(g.char_pos(cs[WHO[0]]))
        for i in range(40):
            tc.run(g, 1.0)
            if np.linalg.norm((np.array(g.char_pos(cs[WHO[0]])) - start)[[0, 2]]) > 300: break
        for nm in WHO: al.kill(g, cs[nm])
        tc.run(g, 5.0)
        lay = {nm: np.array(g.char_pos(cs[nm])) for nm in WHO}
        print("bodies at the save: %s (the first %.0f cm from its start)" % ({k: v.round() for k, v in lay.items()}, np.linalg.norm((lay[WHO[0]] - start)[[0, 2]])))
        bad0 = bad()
        for n in (1, 2):
            g.press("f5"); tc.run(g, 1.5)
            g.hold("back", 1.5); tc.run(g, 0.5)
            loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
            g.take_log(); g.press("f9"); tc.run(g, 0.3)
            checks["load %d done" % n] = al.wait_load(g, call, loads0, "C1_4", True, [0]) and g.alive()
            if not checks["load %d done" % n]: break
            tc.run(g, 20.0); g._hero = 0                         # the torn ragdoll went to NaN 5-15 s after the load
            cs2 = tc.chars(g)
            try: dv = call("c47menu_sv_load_diff")
            except KeyError: dv = 0
            print("  load %d: load-diff report: %d differences, %d reports written" % (n, dv & 0xffff, dv >> 16))
            checks["load %d: load_diff report written" % n] = (dv >> 16) >= n
            for nm in WHO:
                t = cs2.get(nm)
                p = np.array(g.char_pos(t)) if t else None
                fin = p is not None and bool(np.all(np.isfinite(p)))
                d = float(np.linalg.norm(p - lay[nm])) if fin else None
                print("  load %d: %s dead %s, at %s (%s cm from where it lay)" % (n, nm, bool(t and g.p.read(t + 0x76e, 1)[0]), None if p is None else p.round(), None if d is None else round(d)))
                checks["load %d: %s dead" % (n, nm)] = bool(t and g.p.read(t + 0x76e, 1)[0])
                checks["load %d: %s's body there (finite, within 1 m)" % (n, nm)] = fin and d < 100
        b = bad()
        print("placements with no rotation saved: %d, non-finite positions skipped: %d" % ((b & 0xffff) - (bad0 & 0xffff), b >> 16))
    except Exception as e:
        print("  error: %s" % e)
    finally:
        g.close()
        shutil.rmtree(ts.SAVES, ignore_errors=True)    # the quicksave in the shared test install's C47Saves (was left behind)
    ok = bool(checks) and all(checks.values()) and len(checks) >= 12
    for k, v in checks.items(): print("  %-60s %s" % (k, "ok" if v else "FAIL"))
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
