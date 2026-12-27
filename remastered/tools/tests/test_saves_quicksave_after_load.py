"""Automated headless test: a quicksave right after a load does not send the load's late steps to the wrong characters
(code review of the saves, finding 2; tasks/notes/saves-fail.md).

The load's later steps work on its saved entries: pw_restore (+2.5 s: a walker whose walk the placement cancelled is
sent to the END of the path read from him before the placement, or gets his walk-result handler) and pw_sweep (+8 s
after that). They took the entry -> character map from SV_CAP_TLO / SV_HEAD.nl, which every save rewrites with its own
capture: after an F5 in those seconds, entry i's path end went to the i-th character of the NEW capture - someone else
whenever the order differs (a character died since, another table order). The fix: the load keeps its own copy (saves.rs
PW_TLO / PW_NL; also 47's items check: CK + SV_LOAD_HELD instead of SV_CK / SV_TAIL). [Saves] LoadOwnMap=0 = as before.

C2_2 (level list row 10), Easy, god 1, real route (test_saves_patrol_dir's level). 15 s in: every Enemy.sPatrol walker
is tracked for 2 s (direction), F5, F9 through the restart. As soon as the load is done:
  - the load's map is read (c47menu_sv_pw_map: entry -> character it placed);
  - the living character of the LOWEST mapped entry is killed (Die, as a player's shot) - a save's capture then skips
    him, so every later entry shifts by one in the new capture (the realistic "load, shoot, quicksave" order);
  - F5 at ~+1 s (must save before pw_restore's +2.5 s).
Checks: the quicksave was made before +2.5 s; pw_restore ran (+2.5 s) and took, for EVERY entry, the character the load
placed for it (c47menu_sv_pw_map 0x100 + i == entry i's character; with LoadOwnMap=0 the shifted capture's); at +10 s
(after pw_sweep's +8 s) the walkers walk their own routes: the walkers judged in both 2 s windows (before the save,
at +10 s after the load) - at most MAX_TURNED_FRAC turned more than TURN_DEG (printed per walker; the routes' own turns
make this one loose, see patrol_dir), and every character pw_restore sent walking heads to his own end.
Muted, hidden desktop, no real mouse. RUN_ALONE (saves folder, menu route). Exit 0 = PASS.
"""
import glob, math, os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import numpy as np
import test_checkpoint as tc
import test_saves as ts
import test_saves_all_levels as al
import test_saves_patrol_dir as pd

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Saves", "LoadOwnMap", "0")]   # tests/mutate.py: the fix off -> FAIL
ASI = tc.ASI
LEVEL = "C2_2"
TURN_DEG = 135.0
MAX_TURNED_FRAC = 0.35     # 12 s between the windows: walkers on 2-point routes turn back on their own on the way
MIN_CM = 60.0

def wait_load_fast(g, call, loads0, laptop=True):
    """al.wait_load, but polling the load count every 0.1 s from 0.5 s after the briefing laptop is gone (al.wait_load
    looks from +3 s, every 0.25 s: the load can be done 1-2 s before it notices, and pw_restore comes 2.5 s after).
    -> the time the load was seen done, or None."""
    seen = []; t0 = time.time(); powered = 0; brief_at = 0; last_esc = 0; lv = LEVEL.lower()
    while time.time() - t0 < 240:
        tc.run(g, 0.1 if powered else 0.25)
        if not g.alive(): return None
        seen += [l.rstrip().lower() for l in g.take_log() if "cene" in l]
        if powered and time.time() - powered > 0.5:
            n = call("c47menu_sv_dbg")
            if n is not None and ((n >> 8) & 0xff) > loads0: return time.time()
        brief = len(seen) >= 2 and seen[-1].endswith(lv + "_laptop") and any(l.endswith("\\" + lv) for l in seen[-3:-1])
        if brief and not brief_at: brief_at = time.time()
        if not brief and brief_at and not powered: powered = time.time()
        if brief and brief_at and time.time() - brief_at > 25 and time.time() - last_esc > 4:
            g.press("esc"); g.advance(1); last_esc = time.time(); powered = powered or time.time()
        if not powered and time.time() - t0 > 70: powered = time.time()
    return None

def f32(v): return struct.unpack("<f", struct.pack("<I", v & 0xffffffff))[0]

def main():
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, cmds=["god 1"], lock=True, timeout=240, own_profile=True, plugins=[ASI])
    def call(n, *a):
        try: return g.plugin_call(ASI, n, a) or 0
        except TimeoutError: return None
    checks = {}
    try:
        al.to_level(g, al.ROW[LEVEL], al.has_laptop(LEVEL))
        call("c47menu_sv_set_difficulty", 0)
        for i in range(6):
            if not ((call("c47menu_sv_state") or 0) >> 1) & 1: break
            g.press("esc"); tc.run(g, 5.0)
        tc.run(g, 15.0)
        ws = pd.walkers(g)
        print("%d walkers in Enemy.sPatrol" % len(ws))
        pre = pd.track(g, ws, 2.0)
        s0 = call("c47menu_sv_dbg") & 0xff
        g.press("f5"); tc.run(g, 1.5)
        checks["F5 saved"] = (call("c47menu_sv_dbg") & 0xff) == s0 + 1
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
        g.take_log(); g.press("f9"); tc.run(g, 0.3)
        t_done = wait_load_fast(g, call, loads0)
        checks["load done"] = t_done is not None
        if t_done is None: raise RuntimeError("the load did not finish")
        # quickly (pw_restore is due 2.5 s after the load): the lowest entry's character dies, F5. The rest of the
        # load's map (PW_TLO, PW_END: no save writes them) is read after pw_restore.
        victim = None
        for i in range(4):
            t = call("c47menu_sv_pw_map", i)
            if t and al.dead(g, t) is False: victim = (i, t); break
        checks["a living character to shoot"] = victim is not None
        if victim is None: raise RuntimeError("no living mapped character")
        s1 = call("c47menu_sv_dbg") & 0xff
        al.kill(g, victim[1])
        print("killed entry %d (0x%x), %.1f s after the load was seen done" % (victim[0], victim[1], time.time() - t_done))
        g.press("f5")
        while time.time() - t_done < 2.2:
            tc.run(g, 0.1)
            if (call("c47menu_sv_dbg") & 0xff) > s1: break
        t_save = time.time() - t_done
        saved = (call("c47menu_sv_dbg") & 0xff) == s1 + 1
        print("quicksave %s %.1f s after the load" % ("made" if saved else "NOT made", t_save))
        checks["quicksave made before pw_restore (+2.5 s)"] = saved and t_save < 2.5
        # +10 s (after pw_restore +2.5 s and pw_sweep ~+10.5 s): the walkers first, then the load's map (PW_TLO /
        # PW_END / PW_SEEN: no save writes them; ~0.08 s per plugin call, so it is read after the tracking)
        while time.time() - t_done < 10.0: tc.run(g, 0.25)
        ws2 = {nm: t for nm, t in tc.chars(g).items() if nm in ws}
        post = pd.track(g, ws2, 2.0)
        nl = call("c47menu_sv_pw_map", 0xffff)
        cmap = [call("c47menu_sv_pw_map", i) for i in range(nl)]
        seen = [call("c47menu_sv_pw_map", 0x100 + i) for i in range(nl)]
        has = [f32(call("c47menu_sv_pw_end", i, 3)) for i in range(nl)]
        ends = [(has[i], [f32(call("c47menu_sv_pw_end", i, k)) for k in range(3)] if has[i] >= 1.0 else [0.0] * 3) for i in range(nl)]
        print("load: %d entries, %d mapped, %d with a path end read (pw_fresh); read by +%.1f s" % (
            nl, sum(1 for t in cmap if t), sum(1 for e in ends if e[0] >= 1.0), time.time() - t_done))
        pw = call("c47menu_sv_pw")
        wrong = [i for i in range(nl) if seen[i] != cmap[i]]
        print("pw_restore: had %d, walks %d, handlers %d, skipped %d; entries given another character: %d of %d%s" % (
            pw & 0xff, (pw >> 8) & 0xff, (pw >> 16) & 0xff, pw >> 24, len(wrong), nl,
            "" if not wrong else " (first: %s)" % ", ".join("%d: 0x%x for 0x%x" % (i, seen[i], cmap[i]) for i in wrong[:5])))
        checks["pw_restore ran"] = any(seen)
        checks["pw_restore took the load's own character for every entry"] = any(seen) and not wrong
        # the walks pw_restore started (verdict 4): each heads to the end read from that character (entry i's own)
        walked = [i for i in range(nl) if ends[i][0] == 1.0 and cmap[i] and (call("c47menu_sv_pw_why", cmap[i]) >> 16) & 0xff == 4]
        p_walk0 = {i: al.pos(g, cmap[i]) for i in walked}
        if walked: tc.run(g, 3.0)
        bad_walk = 0
        for i in walked:
            a, b = p_walk0.get(i), al.pos(g, cmap[i]); e = np.array(ends[i][1])
            if a is None or b is None: continue
            closer = np.linalg.norm((b - e)[[0, 2]]) < np.linalg.norm((a - e)[[0, 2]]) - 30 or np.linalg.norm((b - e)[[0, 2]]) < 100
            bad_walk += not closer
            print("  walked entry %d: to its end %s, %.0f -> %.0f cm%s" % (i, np.round(e), np.linalg.norm((a - e)[[0, 2]]), np.linalg.norm((b - e)[[0, 2]]), "" if closer else "  NOT CLOSER"))
        print("  walks to check: %d" % len(walked))
        checks["every walk pw_restore started heads to that character's own end"] = bad_walk == 0
        judged = turned = 0
        for nm in sorted(ws):
            h0, d0 = pd.heading(pre[nm]); h1, d1 = pd.heading(post.get(nm, []))
            dd = None if h0 is None or h1 is None else (h1 - h0 + 180) % 360 - 180
            use = dd is not None and d0 >= MIN_CM and d1 >= MIN_CM
            bad = use and abs(dd) > TURN_DEG
            judged += use; turned += bad
            print("  %-22s before %5s deg %4.0f cm, +10 s %5s deg %4.0f cm: %s%s" % (nm, None if h0 is None else round(h0), d0,
                  None if h1 is None else round(h1), d1, "not judged" if not use else "%+.0f deg" % dd, "  TURNED" if bad else ""))
        print("  %d judged, %d turned more than %.0f deg" % (judged, turned, TURN_DEG))
        checks[">= 10 walkers judged at +10 s"] = judged >= 10
        checks["<= %.0f %% of them turned back at +10 s" % (100 * MAX_TURNED_FRAC)] = judged > 0 and turned <= MAX_TURNED_FRAC * judged
        checks["game alive at the end"] = g.alive()
    except (OSError, RuntimeError, TimeoutError) as e:
        import traceback; traceback.print_exc(); checks["ran to the end"] = False
    finally:
        try: g.close()
        except Exception: pass
        shutil.rmtree(ts.SAVES, ignore_errors=True)
    for k, v in checks.items(): print("  %-64s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(checks) and all(checks.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
