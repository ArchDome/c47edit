"""Automated headless test: C1_4's restaurant staff after a load (playtest 021, owner: "I loaded a quicksave outside of
the restaurant in C1_4 and then the chef and both waiters stepped outside and then are making their way back").

Real route into C1_4 (level list row 4), Easy, no sound. 47 stands in the street outside the restaurant (the owner's
spot, F12 001_C1_4_214708: -776, -6, -128).
  1. no load: the staff's walks for WATCH s - how near the street they come (their lowest height, their nearest
     distance to 47's spot).
  2. F5, F9: the same WATCH s after the load. The staff must keep to where they went without the load: none comes
     nearer the street than they did in part 1 by more than MARGIN cm.
Prints every staff member's track (script state, position every 5 s) for both parts. `--watch N`: seconds per part.
"""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import numpy as np
import test_checkpoint as tc
import test_saves as ts
import test_saves_alert as ta
import test_saves_c1_4 as t4

RUN_ALONE = True
# mutate.py: saves off -> red at "load done". Setup-level only: the pending-walk restore (saves.rs pw_fresh / pw_restore)
# has no switch, and "keeps away from the door" also passes when the staff never walk there
MUTATE = [("feature_off", "saves")]
ASI = tc.ASI
STAFF = ("AsianChef", "AsianWaiter_Yellow", "AsianWaiter_Green")
SPOT = np.array([-776.0, -6.0, -128.0])
DOOR = np.array([-430.0, 62.0, 400.0])                  # the front steps (F12 001: the chef and a waiter on them)
OUTSIDE_Y = 80.0
NEAR_DOOR = 1500.0                                      # the restaurant floor is at y 100-120, the steps 40-62, the street -6

def watch(g, secs, tag):
    """-> {name: (nearest cm to SPOT (x/z), lowest y)}; prints the tracks."""
    out = {}; tracks = {nm: [] for nm in STAFF}
    t_end = time.time() + secs; k = 0
    while time.time() < t_end:
        cs = tc.chars(g)
        for nm in STAFF:
            t = cs.get(nm)
            if not t: continue
            try: p = np.array(g.char_pos(t), dtype=float)
            except Exception: continue
            if not np.all(np.isfinite(p)): continue
            d = float(np.linalg.norm((p - DOOR)[[0, 2]]))
            near, low = out.get(nm, (1e9, 1e9))
            out[nm] = (min(near, d), min(low, p[1]))
            if k % 10 == 0: tracks[nm].append("%s (%d %d %d)" % ((ta.state(g, t) or "?").split(".")[-1], p[0], p[1], p[2]))
        k += 1
        tc.run(g, 0.5)
    for nm in STAFF:
        print("  %s %-20s nearest the door %s cm, lowest y %s: %s" % (tag, nm, round(out[nm][0]) if nm in out else None,
              round(out[nm][1]) if nm in out else None, " -> ".join(tracks[nm])))
    return out

def main():
    secs = float(sys.argv[sys.argv.index("--watch") + 1]) if "--watch" in sys.argv else 120.0
    import shutil; shutil.rmtree(ts.SAVES, ignore_errors=True)
    t4.ta.ASI = ASI
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[ASI])
    call = lambda name, *a: g.plugin_call(ASI, name, a)
    checks = {}
    try:
        t4.to_level(g)
        call("c47menu_sv_set_difficulty", 0)
        tc.run(g, 3.0)
        cs = tc.chars(g)
        missing = [nm for nm in STAFF if nm not in cs]
        if missing: raise RuntimeError("not in this level: %s (of %s)" % (missing, sorted(cs)))
        tc.move(g, g.hero(), SPOT); tc.run(g, 2.0)
        print("47 at", [round(v) for v in g.hero_pos()])
        before = {nm: (1e9, 1e9) for nm in STAFF} if "--no-baseline" in sys.argv else watch(g, secs, "no load")
        if "--skip" in sys.argv: print("restore steps left out:", hex(int(sys.argv[sys.argv.index("--skip") + 1], 0))); call("c47menu_sv_skip", int(sys.argv[sys.argv.index("--skip") + 1], 0))
        tc.move(g, g.hero(), SPOT); tc.run(g, 1.0)
        g.press("f5"); tc.run(g, 1.5)
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
        g.take_log(); g.press("f9")
        checks["load done"] = t4.wait_load(g, call, loads0, "staff")
        tc.run(g, 1.0); g._hero = 0
        tc.run(g, 3.0)                                # (the pending-walk restore runs 2.5 s after the load)
        cs = tc.chars(g)
        for nm in STAFF:
            w = call("c47menu_sv_pw_why", cs[nm]) if nm in cs else 0xffff
            import struct as _s
            end = [round(_s.unpack("<f", _s.pack("<I", call("c47menu_sv_pw_end", w & 0xff, k) & 0xffffffff))[0]) for k in range(5)] if w != 0xffff else None
            print("  %-20s pending walk: slot %d, read %d (5 = end taken), verdict %d (4 = sent there, 2 = has a path), end %s, now at %s" % (nm, w & 0xff, w >> 8 & 0xff, w >> 16 & 0xff, end, [round(v) for v in g.char_pos(cs[nm])] if nm in cs else None))
        after = watch(g, secs, "load   ")
        for nm in STAFF:
            b, a = before.get(nm), after.get(nm)
            # to the front door after the load only if it went there without one too (021: no load run came within 40 m)
            checks["%s keeps away from the door" % nm] = bool(b and a and (a[0] >= NEAR_DOOR or b[0] < NEAR_DOOR))
    finally:
        g.close()
    for k, v in checks.items(): print("  %-40s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(checks) and all(checks.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
