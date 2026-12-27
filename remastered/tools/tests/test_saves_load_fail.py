"""Automated headless test: a load that gives up or stalls ends as a FAILED load - no half restore, the curtain down,
F5 / F9 working again (code review of the saves, findings 1 + 3; tasks/notes/saves-fail.md).

Before the fix: saves.rs moved on to the living / doors / items / scene restore as soon as the checkpoint replay's
phase was 0 - which is also every give-up of the replay (phase 2's 120 s, the menu route's timeouts) - so a load that
gave up restored the saved NPC states over the fresh mission start (finding 1). And step 2 of the replay had no time
limit: its "not 47's scene" deferral could repeat every 500 ms for ever, keeping the loading curtain + its music up and
F5 / F9 answering "busy" (finding 3: a soft-lock).

C2_2 (level list row 10), Easy, god 1, real route; F5 after 15 s. Failures are forced through c47menu_sv_skip
(saves.rs SV_SKIP): 1024 = the replay gives up in phase 2 where it would post step 1; 512 = step 2 is put off for ever.
  1. give-up: F9 with 1024. Checks: the load is reported failed (c47menu_sv_load_fails +1, sv_err 10 | 8 << 8 =
     the replay's end "forced give-up", the message "That save could not be loaded" = MSG 9), NO restore ran (loads
     done and exact states restored unchanged), the curtain down within CURTAIN_S of the failure, phase 0; then F5
     saves (not refused as busy).
  2. stall: F9 with 512. Step 2 deferrals start; the replay gives up at [Saves] ReplayCapMs (30 s): failed (sv_err
     10 | 6 << 8), no living restore, the curtain down within CAP_S + CURTAIN_S of the first deferral; F5 saves.
  3. F9 with nothing forced: the load finishes (F9 works again after two failed loads).
MUTATE: LoadDoneCheck=0 (the restore after a give-up, as before) -> red in part 1; ReplayCapMs=0 (no step-2 cap, as
before) -> red in part 2 (the curtain still up 45 s into the stall).
Muted, hidden desktop, no real mouse. RUN_ALONE (saves folder, menu route). Exit 0 = PASS.
"""
import os, shutil, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import test_checkpoint as tc
import test_saves as ts
import test_saves_all_levels as al

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Saves", "LoadDoneCheck", "0"), ("ini", "c47menu", "Saves", "ReplayCapMs", "0")]
LOG_OK = ["That save could not be loaded"]   # the expected failed-load message, quoted in part 1's check line (run_all's "could not" rule)
ASI = tc.ASI
LEVEL = "C2_2"
CAP_S = 30.0               # [Saves] ReplayCapMs default
CURTAIN_S = 2.0            # the curtain comes down 300 ms after the load is idle
STALL_LIMIT_S = CAP_S + 15.0
MSG_FAILED = 9
END_CAP, END_TEST = 6, 8   # checkpoint.rs CK_END_*

def main():
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, cmds=["god 1"], lock=True, timeout=240, own_profile=True, plugins=[ASI])
    def call(n, *a):
        try: return g.plugin_call(ASI, n, a) or 0
        except TimeoutError: return None          # the level load holds the loader lock
    checks = {}
    def loads(): v = call("c47menu_sv_dbg"); return None if v is None else (v >> 8) & 0xff
    def saves(): v = call("c47menu_sv_dbg"); return None if v is None else v & 0xff
    def fails(): v = call("c47menu_sv_load_fails"); return None if v is None else v & 0xffff
    def curtain(): v = call("c47menu_ls"); return None if v is None else v & 1

    def f5_saves(tag):
        s0 = saves(); busy0 = (call("c47menu_sv_msg") or 0) >> 8
        g.press("f5"); tc.run(g, 2.0)
        s1 = saves(); busy1 = (call("c47menu_sv_msg") or 0) >> 8
        print("  %s: F5 -> saves %s -> %s, refused as busy %d -> %d" % (tag, s0, s1, busy0, busy1))
        return s0 is not None and s1 == s0 + 1 and busy1 == busy0

    def failed_load(tag, skip, limit, started=None):
        """F9 with SV_SKIP `skip`; wait up to `limit` s (from the stall's start if `started` names a counter) for the
        load to end. -> (failed in time, seconds from the failure to the curtain down or None)."""
        call("c47menu_sv_skip", skip)
        l0, f0, st0 = loads(), fails(), call("c47menu_sv_states")
        print("%s: F9 with SV_SKIP %d (loads done %s, failed %s, states restored %s)" % (tag, skip, l0, f0, st0))
        d0 = ((call(started) or 0) >> 8) & 0xff if started else None
        g.take_log(); g.press("f9"); tc.run(g, 0.5)
        t0 = time.time(); t_start = None if started else t0; t_fail = None; t_down = None; msg = None
        while time.time() - t0 < 240:
            tc.run(g, 0.25)
            if not g.alive(): raise RuntimeError("the game died during the load")
            if started and t_start is None:
                d = call(started)
                if d is not None:
                    d = (d >> 8) & 0xff
                    if d > d0: t_start = time.time(); print("  step 2 put off (deferrals %d), %.1f s after F9" % (d, t_start - t0))
            f = fails()
            if t_fail is None and f is not None and f0 is not None and f > f0:
                t_fail = time.time(); msg = (call("c47menu_sv_msg") or 0) & 0xff
                print("  load failed %.1f s after F9%s" % (t_fail - t0, "" if t_start is None else ", %.1f s into the stall" % (t_fail - t_start)))
            l = loads()
            if l is not None and l0 is not None and l > l0: print("  the load RESTORED (loads done %d -> %d)" % (l0, l)); break
            if t_fail is not None and t_down is None and curtain() == 0: t_down = time.time(); break
            if t_start is not None and time.time() - t_start > limit: print("  nothing ended the load %.0f s into the stall" % limit); break
            if t_fail is not None and time.time() - t_fail > 10: break
        tc.run(g, 1.0)
        l1, st1 = loads(), call("c47menu_sv_states")
        end, err, ph, ls = call("c47menu_ck_end"), call("c47menu_sv_err"), call("c47menu_sv_state"), call("c47menu_ls")
        down = None if t_down is None or t_fail is None else t_down - t_fail
        print("  ck_end %s, sv_err %s, msg %s, load phase %s, replay phase %s, curtain %s; loads done %s -> %s, states restored %s -> %s, curtain down %s s after the failure" % (
            end, None if err is None else hex(err), msg, None if ph is None else ph >> 28, (call("c47menu_checkpoint") or 0) >> 28,
            None if ls is None else ls & 1, l0, l1, st0, st1, None if down is None else round(down, 2)))
        if started:
            in_time = t_fail is not None and t_start is not None and t_fail - t_start <= limit
            checks["%s: step 2 was put off (the stall ran)" % tag] = t_start is not None
        else:
            in_time = t_fail is not None and t_fail - t0 <= limit
        checks["%s: the load is reported failed in time" % tag] = in_time
        checks["%s: message 'That save could not be loaded'" % tag] = msg == MSG_FAILED
        checks["%s: no restore over the fresh mission (loads done, states unchanged)" % tag] = l0 is not None and l1 == l0 and st1 == st0
        checks["%s: curtain down within %.0f s of the failure" % (tag, CURTAIN_S)] = down is not None and down <= CURTAIN_S
        checks["%s: load + replay idle" % tag] = ph is not None and ph >> 28 == 0 and (call("c47menu_checkpoint") or 0) >> 28 == 0
        call("c47menu_sv_skip", 0)
        return end, err, in_time and down is not None

    try:
        al.to_level(g, al.ROW[LEVEL], al.has_laptop(LEVEL))
        call("c47menu_sv_set_difficulty", 0)
        for i in range(6):
            if not ((call("c47menu_sv_state") or 0) >> 1) & 1: break
            g.press("esc"); tc.run(g, 5.0)
        tc.run(g, 15.0)
        checks["first F5 saves"] = f5_saves("start")
        # 1. the replay gives up (as at phase 2's 120 s)
        end, err, ok1 = failed_load("1 give-up", 1024, 200.0)
        checks["1 give-up: replay end = forced give-up (%d), sv_err 10 | end << 8" % END_TEST] = end == END_TEST and err == 10 | END_TEST << 8
        if ok1: checks["1 give-up: F5 saves after it"] = f5_saves("after the give-up")
        # 2. step 2 stalls
        end, err, ok2 = failed_load("2 stall", 512, STALL_LIMIT_S, started="c47menu_ck_defer")
        checks["2 stall: replay end = step-2 cap (%d), sv_err 10 | end << 8" % END_CAP] = end == END_CAP and err == 10 | END_CAP << 8
        if ok2:
            checks["2 stall: F5 saves after it"] = f5_saves("after the stall")
            # 3. F9 works again: a whole load
            l0 = loads()
            print("3: F9, nothing forced (loads done %s)" % l0)
            g.take_log(); g.press("f9"); tc.run(g, 0.3)
            checks["3 F9 after two failed loads: the load finishes"] = al.wait_load(g, lambda n, *a: g.plugin_call(ASI, n, a), l0, LEVEL, True, [0])
            print("  curtain %s, sv_err %s" % (curtain(), call("c47menu_sv_err")))
        checks["game alive at the end"] = g.alive()
    except (OSError, RuntimeError, TimeoutError) as e:
        import traceback; traceback.print_exc(); checks["ran to the end"] = False
    finally:
        try: g.close()
        except Exception: pass
        shutil.rmtree(ts.SAVES, ignore_errors=True)
    for k, v in checks.items(): print("  %-72s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(checks) and all(checks.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
