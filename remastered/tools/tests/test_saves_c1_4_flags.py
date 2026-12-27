"""Automated headless test: C1_4's LevelControl flags survive a load (saves.rs lc_*; walkthrough-c1_4.md section 2).

The level's C++ handler (HitmanDlc 0x0fcfa190) keeps two bytes:
- +0x1d9: 47 picked up the BottleFoodpoison;
- +0x1d8: its other condition.
With both set, it enables the PoisonFood action on the kitchen bowl. A load's replay gives the poison back without
the pickup message, so before this fix the flags were 0 after a load and the soup could not be poisoned.

Real route into C1_4, Easy, god mode.
  1. The hook found the LevelControl (handler calls counted).
  2. The state after a real poison pickup: the poison given (as the replay gives it) + the two flags set
     (c47menu_sv_lc_set 3). F5.
  3. The flags are set back to 0 (a later moment), F9 through the restart.
  4. Expected: the fresh LevelControl has both flags again (put back at the restore; messages to it are rare after
     a load) and the load sent the PoisonFood EnableAction to the bowl as the handler does; the poison is in 47's
     inventory, the handler keeps running.
Also a second save without the flags (fresh LevelControl, nothing put back; +0x1d9 may be the engine's own: 47 holds
the level's poison).
"""
import glob, os, shutil, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import test_checkpoint as tc
import test_saves as ts
import test_saves_c1_4 as t14

RUN_ALONE = True
# mutate.py: saves off -> F5 / F9 take the old checkpoint route (no saves.rs load) -> red at "saved" / "load done".
# Setup-level only: lc_restore (saves.rs:663) runs outside every SV_SKIP bit and has no switch
MUTATE = [("feature_off", "saves")]
ASI = tc.ASI

def lc(call):
    v = call("c47menu_sv_lc")
    return dict(calls=v & 0xffff, flags=(v >> 16) & 3, pending=(v >> 20) & 3, enabled=(v >> 22) & 3, put_back=v >> 24)

def poison(g):
    return [n for _, n, _ in tc.inventory(g) if n and "poison" in n.lower()]

def main():
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    checks = {}
    g = headless.Game(None, cmds=["god 1"], lock=True, timeout=240, own_profile=True, plugins=[ASI])
    call = lambda name, *a: g.plugin_call(ASI, name, a)
    try:
        t14.to_level(g)
        call("c47menu_sv_set_difficulty", 0)
        tc.run(g, 5.0)
        s = lc(call); print("at the start:", s)
        checks["the hook sees the C1_4 LevelControl"] = s["calls"] > 0
        tc.give(g, "BottleFoodpoison"); tc.run(g, 1.0)
        checks["LevelControl found"] = call("c47menu_sv_lc_set", 3) == 1
        tc.run(g, 1.0); print("flags set:", lc(call), "poison", poison(g))
        g.press("f5"); tc.run(g, 1.5)
        checks["saved"] = len(ts.quick_saves()) >= 1
        call("c47menu_sv_lc_set", 0); tc.run(g, 0.5)
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
        g.take_log(); g.press("f9")
        checks["load done"] = t14.wait_load(g, call, loads0, "F9")
        checks["game alive"] = g.alive()
        t0 = time.time(); c0 = lc(call)["calls"]
        for _ in range(60):                                   # put back on the LevelControl's next message
            tc.run(g, 0.5); s = lc(call)
            if s["put_back"] >= 1: break
        g._hero = 0
        print("after the load: %s after %.1f s (%d handler calls meanwhile), poison %s" % (s, time.time() - t0, s["calls"] - c0, poison(g)))
        checks["both flags back on the fresh LevelControl"] = s["flags"] == 3 and s["put_back"] >= 1 and s["pending"] == 0
        checks["the PoisonFood action enabled by the load"] = s["enabled"] >= 1
        checks["poison in 47's inventory"] = bool(poison(g))
        c0 = s["calls"]; tc.run(g, 5.0)
        checks["the handler keeps running"] = lc(call)["calls"] > c0
        # a save without the flags: nothing is put back
        call("c47menu_sv_lc_set", 0)
        g.press("f5"); tc.run(g, 1.5)
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff; n0 = lc(call)["put_back"]
        g.take_log(); g.press("f9")
        checks["second load done"] = t14.wait_load(g, call, loads0, "F9 2")
        tc.run(g, 5.0)
        s = lc(call); print("after the second load:", s)
        # 47 holds the level's own poison after the load (ck_items gives back the hidden original), so the engine's
        # handler sets +0x1d9 itself (flags bit 1); the other condition stays clear and the load put nothing back
        checks["no flags: nothing put back"] = s["flags"] & 1 == 0 and s["put_back"] == n0
    except (OSError, RuntimeError, TimeoutError) as e:
        import traceback; traceback.print_exc()
        print("stopped early:", e, "- game alive:", g.alive()); checks["ran to the end"] = False
    finally:
        try: g.close()
        except Exception: pass
        shutil.rmtree(ts.SAVES, ignore_errors=True)
    for k, v in checks.items(): print("  %-44s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(checks) and all(checks.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
