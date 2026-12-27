"""Automated headless test: the load's waits are real waits (the `GetTickCount() | 1` wrap, audit 12-22 22:32).

saves.rs / checkpoint.rs stamp the start of a wait as `GetTickCount() | 1` (0 = none). On an even tick the stamp is
now + 1; the worker (Sleep 10) often reads the same tick again (GetTickCount moves in 15.6 ms steps, and the game's
renderer DLLs raise the timer resolution, so about 1 Sleep(10) in 3 sees the same tick: 122 of 400 measured 12-23).
An unsigned `now - at` then reads 0xFFFF_FFFF ms and the wait is over at once:
  - the curtain's last-net cap (LS_CAP_MS, minutes) drops the load curtain ~10 ms into the load (SV_LS_CAPPED +1),
  - the replay's step-2 cap (CK_S2_CAP 30 s) gives the replay up at once (c47menu_ck_end 6: the living restored with
    no replay),
  - the briefing / repower / Options Esc goes twice ~10 ms apart, the 300 / 600 / 200 ms and 47-steady 1 s waits pass.
Fix: saves::el() - elapsed signed, clamped at 0 (the Q5 fade fix). c47menu_tick_wrap(k) counts the negative readings
per site (k 0-11, see saves.rs el()), with or without the fix: > 0 shows this run met the wrap.
The hidden test window gets no raised timer resolution (Windows 11), so the headless worker repeats a tick ~1 in 100
(6 loads met the wrap 0-2 times, never at the caps): the test steps the plugin clock in 128 ms
(c47menu_tw_coarse 1: the plugin clock TICKS) so every stamp is read again within its step, as a player's game does about 1 tick in 3.
Route: menu -> C1_4 (row 4) -> laptop -> power, Easy, god mode; LOADS times F5 / walk off / F9.
Checks per load: the load finished; the curtain was not taken down by its cap; the replay did not end on its cap.
Run: the wrap was met at least once (else the run proved nothing about the fix: FAIL, run it again).
Sabotage: ini [Saves] TickWrapFix=0 = the old unsigned read -> red at "curtain not cut by its cap" / "replay not
capped" on a load that meets the wrap.
"""
import os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import numpy as np
import test_checkpoint as tc
import test_saves as ts
import test_saves_all_levels as al

RUN_ALONE = False
MUTATE = [("ini", "c47menu", "Saves", "TickWrapFix", "0")]
ASI = tc.ASI
LOADS = int(os.environ.get("C47_TW_LOADS", "6"))
CK_END_CAP = 6
SITES = ["fall still", "curtain idle", "curtain cap", "run-again wait", "confirm", "load curtain", "hp probe",
         "replay cap", "repower", "briefing", "Options Esc", "47 steady", "own click", "input-lock cap"]

def wraps(call):
    return [call("c47menu_tick_wrap", k) or 0 for k in range(14)]

def main():
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, cmds=["god 1"], lock=True, timeout=240, own_profile=True, plugins=[ASI])
    call = lambda name, *a: g.plugin_call(ASI, name, a)
    checks = {}; met = []; manual = [0]
    try:
        al.to_level(g, al.ROW["C1_4"], True)
        call("c47menu_sv_set_difficulty", 0)
        for i in range(6):
            if not (call("c47menu_sv_state") >> 1) & 1: break
            g.briefing_power(); tc.run(g, 5.0)
        tc.run(g, 3.0)
        # the hidden test window gets no raised timer resolution (~1 repeated tick in 100, a player ~1 in 3): step the
        # worker's clock in 128 ms so every stamp is read again in its step (c47menu_tw_coarse; C47_TW_COARSE=0 = off)
        if os.environ.get("C47_TW_COARSE", "1") != "0": call("c47menu_tw_coarse", 1)
        print("  fix on: %s, coarse clock: %s" % (call("c47menu_tick_wrap", 14), call("c47menu_tw_coarse", 1) if os.environ.get("C47_TW_COARSE", "1") != "0" else 0))
        w0 = wraps(call)
        for n in range(1, LOADS + 1):
            g.press("f5"); tc.run(g, 1.5)
            save_pos = np.array(g.hero_pos())
            for k in ("forward", "back"):
                g.hold(k, 2.0); tc.run(g, 0.5)
                if np.linalg.norm(np.array(g.hero_pos()) - save_pos) > 100: break
            loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
            capped0 = (call("c47menu_sv_load_fails") or 0) >> 16
            br0, rp0 = call("c47menu_ck_briefs") or 0, call("c47menu_ck_repower") or 0
            g.take_log(); g.press("f9"); tc.run(g, 0.3)
            done = al.wait_load(g, call, loads0, "C1_4", True, manual)
            checks["load %d done" % n] = done and g.alive()
            if not g.alive(): break
            tc.run(g, 1.0); g._hero = 0
            capped = (call("c47menu_sv_load_fails") or 0) >> 16
            end = call("c47menu_ck_end")
            w1 = wraps(call)
            d = [b - a for a, b in zip(w0, w1)]; w0 = w1
            met.append(sum(d))
            print("  load %d: done %s, curtain caps %d -> %d, ck_end %s, briefing Esc +%d, repower +%d, negative readings %s" % (
                n, done, capped0, capped, end, (call("c47menu_ck_briefs") or 0) - br0, ((call("c47menu_ck_repower") or 0) - rp0) & 0xffff,
                ", ".join("%s %d" % (SITES[k], v) for k, v in enumerate(d) if v) or "none"))
            checks["load %d: curtain not cut by its cap" % n] = capped == capped0
            checks["load %d: replay not ended by its cap" % n] = end != CK_END_CAP
            if not done: break
    except Exception as e:
        print("  error: %s" % e)
    finally:
        g.close()
    print("  negative readings per load: %s (total %d)" % (met, sum(met)))
    checks["the run met the wrap (a negative reading at least once)"] = sum(met) > 0
    ok = bool(checks) and all(checks.values()) and len(checks) == 1 + 3 * LOADS
    for k, v in checks.items(): print("  %-58s %s" % (k, "ok" if v else "FAIL"))
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
