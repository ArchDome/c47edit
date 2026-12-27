"""Automated headless test: C1_4's two waiters keep working after a load (playtest 041, owner 12:05:26: "This green
waiter is stuck in his path" - F12 001/002: AsianWaiter_Green at (2746, 100, 3860) in C1_4_Waiter.DoWork, the same
spot 7.6 s apart and 78 s after the load; the yellow one walked).

C1_4_Waiter.DoWork (the level's script) is: WalkToRefLocation(one of 14 spots) + waitForNifEvent(OBS_PATHFINISHED),
then Sleep(2..5 s), then again. So a waiter in DoWork never stands still for more than ~5 s plus the turn at a spot.

Real route into C1_4 (level list row 4), Easy, no sound. 47 stands in the street outside the restaurant; F5, then F9
3 s later, as the owner did.
  1. no load: both waiters for WATCH s - their longest still stretch in DoWork (the check's fairness: must be short).
  2. LOADS times: F5, F9 3 s later, then WATCH s: each waiter's longest stretch standing still (within STILL_CM of
     where the stretch began) while his state is DoWork, in game seconds. Over STILL_MAX s = stuck.
     The owner's stuck state for certain: CANCEL_AT s into each watch the test cancels the green waiter's walk the
     way the engine does (a placement at his own spot while he walks: +0x7db = 1, no path, OBS_PATHCANCELED, which
     DoWork's wait ignores). The load's walker watch (saves.rs, [Saves] WalkerWatch) must get him walking again.
Prints each waiter's track (state, P = a path now / - none, +0x7db (1 = waits for a walk's result, 255 = nothing),
position; every 5 s) and pw_restore's verdict for him.
`--watch N`: seconds per watch (default 60). `--loads N` (default 3). `--spot x,y,z`: 47's spot.
"""
import os, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import numpy as np
import test_checkpoint as tc
import test_saves as ts
import test_saves_alert as ta
import test_saves_c1_4 as t4

RUN_ALONE = True
# mutate.py: [Saves] WalkerWatch=0 (saves.rs walker_watch, Q26) -> the green waiter stays on his cancelled walk;
# saves off -> red at "load done"
MUTATE = [("ini", "c47menu", "Saves", "WalkerWatch", "0"), ("feature_off", "saves")]
ASI = tc.ASI
WAITERS = ("AsianWaiter_Green", "AsianWaiter_Yellow")
SPOT = np.array([-776.0, -6.0, -128.0])                 # the street outside the restaurant (test_saves_c1_4_staff; at the owner's
                                                        # 041 spot (-846, 113, 1293) the test's 47 fell through the floor on the 2nd move)
STILL_CM = 40.0
STILL_MAX = 20.0                                        # game s: Sleep(<= 5 s) + turning; after a cancel the watch's 6-9 s too
CANCEL = "AsianWaiter_Green"
PROBE = [None]                                          # c47menu_sv_ww_probe(t), set once the game runs
CANCEL_AT = 12.0                                        # s into each watch after a load: past pw_restore (2.5 s) and pw_sweep (8 s)

def watch(g, secs, tag, cancel=None):
    """-> ({name: longest still stretch in DoWork (game s)}, cancelled); prints the tracks. cancel = (name, s): from
    that many s into the watch, the first moment he walks (a path), his walk is cancelled as the engine's own
    placement does (vfunc 0x5a0 at his own spot: +0x7db = 1, no path, OBS_PATHCANCELED - re-h2-walkers.md s.6)."""
    longest = {nm: 0.0 for nm in WAITERS}; anchor = {}; tracks = {nm: [] for nm in WAITERS}
    t0 = time.time(); t_end = t0 + secs; k = 0; done = None
    while time.time() < t_end:
        cs = tc.chars(g)
        if cancel and done is None and time.time() - t0 >= cancel[1] and cs.get(cancel[0]):
            t = cs[cancel[0]]
            try: walking = g.p.u32(t + 0x8c5) != 0
            except Exception: walking = False
            if walking:
                tc.move(g, t, np.array(g.char_pos(t), dtype=float))
                done = round(time.time() - t0, 1)
                tracks[cancel[0]].append("[walk cancelled at %.1f s: path %d, +0x7db %d]" % (done, g.p.u32(t + 0x8c5) != 0, g.p.read(t + 0x7db, 1)[0]))
                anchor.pop(cancel[0], None)
        try: gt = g.time()
        except Exception: gt = None
        for nm in WAITERS:
            t = cs.get(nm)
            if not t or gt is None: continue
            try: p = np.array(g.char_pos(t), dtype=float)
            except Exception: continue
            st = ta.state(g, t) or "?"
            if k % 10 == 0:
                try: walk = "%s%d" % ("P" if g.p.u32(t + 0x8c5) else "-", g.p.read(t + 0x7db, 1)[0])   # path now / +0x7db (1 = waits for a walk's result)
                except Exception: walk = "?"
                if PROBE[0]:
                    try: pr = PROBE[0](t); walk += " m%d e%d%s" % (pr & 0xff, pr >> 24, " K" if pr >> 17 & 1 else "")   # VM run mode, awaited event, watch-able
                    except Exception: pass
                tracks[nm].append("%s %s (%d %d %d)" % (st.split(".")[-1], walk, p[0], p[1], p[2]))
            if not np.all(np.isfinite(p)) or not st.endswith(".DoWork"): anchor.pop(nm, None); continue
            a = anchor.get(nm)
            if a is None or np.linalg.norm(p - a[0]) > STILL_CM: anchor[nm] = (p, gt); continue
            longest[nm] = max(longest[nm], gt - a[1])
        k += 1
        tc.run(g, 0.5)
    for nm in WAITERS:
        print("  %s %-19s longest still in DoWork %.1f s: %s" % (tag, nm, longest[nm], " -> ".join(tracks[nm])))
    return longest, done

def main():
    secs = float(sys.argv[sys.argv.index("--watch") + 1]) if "--watch" in sys.argv else 60.0
    loads = int(sys.argv[sys.argv.index("--loads") + 1]) if "--loads" in sys.argv else 3
    spot = np.array([float(v) for v in sys.argv[sys.argv.index("--spot") + 1].split(",")]) if "--spot" in sys.argv else SPOT
    import shutil; shutil.rmtree(ts.SAVES, ignore_errors=True)
    t4.ta.ASI = ASI
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[ASI])
    call = lambda name, *a: g.plugin_call(ASI, name, a)
    PROBE[0] = lambda t: call("c47menu_sv_ww_probe", t)
    checks = {}
    try:
        t4.to_level(g)
        call("c47menu_sv_set_difficulty", 0)
        tc.run(g, 3.0)
        cs = tc.chars(g)
        missing = [nm for nm in WAITERS if nm not in cs]
        if missing: raise RuntimeError("not in this level: %s" % missing)
        tc.move(g, g.hero(), spot); tc.run(g, 2.0)
        base, _ = watch(g, secs, "no load ")
        checks["no load: waiters never stand still in DoWork over %d s (the check is fair)" % STILL_MAX] = all(v <= STILL_MAX for v in base.values())
        for n in range(loads):
            tc.move(g, g.hero(), spot); tc.run(g, 1.0)
            cs = tc.chars(g)
            print("  load %d: at the F5 47 at %s; %s" % (n + 1, [round(v) for v in g.hero_pos()], ", ".join("%s %s at %s" % (
                nm, (ta.state(g, cs[nm]) or "?").split(".")[-1], [round(v) for v in g.char_pos(cs[nm])]) for nm in WAITERS if nm in cs)))
            g.press("f5"); tc.run(g, 3.0)
            loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
            g.take_log(); g.press("f9")
            ok = t4.wait_load(g, call, loads0, "waiters")
            checks["load %d done" % (n + 1)] = ok
            if not ok: break
            tc.run(g, 1.0); g._hero = 0
            after, cut = watch(g, secs, "load %d  " % (n + 1), cancel=(CANCEL, CANCEL_AT))
            checks["load %d: %s's walk cancelled by the test" % (n + 1, CANCEL)] = cut is not None and cut < secs - 25
            cs = tc.chars(g)
            for nm in WAITERS:
                w = call("c47menu_sv_pw_why", cs[nm]) if nm in cs else 0xffff
                ww = call("c47menu_sv_ww") or 0
                print("    %-19s pw slot %d why %d verdict %d (4 sent, 5 handler, 2 had a path); kicks so far %d; members stepped back %d;"
                      " walker watch kicks %d (rounds %d)" % (nm, w & 0xff, w >> 8 & 0xff, w >> 16 & 0xff, call("c47menu_sv_pw_sweep") or 0,
                      call("c47menu_sv_rewinds") or 0, ww & 0xffff, ww >> 16))
                checks["load %d: %s not stuck (still %.1f s <= %d)" % (n + 1, nm, after[nm], STILL_MAX)] = after[nm] <= STILL_MAX
    finally:
        g.close()
    for k, v in checks.items(): print("  %-70s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(checks) and all(checks.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
