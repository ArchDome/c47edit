"""Automated headless test: Lee Hong's guards keep walking their rounds after a load (feature mansion_patrols,
tools/rr_mansion_patrols.py). Needs a TEST install built with the feature.

Real route into C1_4 (level list row 4), Easy, no sound; 47 stands in the street outside the restaurant. Three quick
saves at chosen seconds of the guards' 80 s round, F9 3 s after each:
  12 s: most men are on their way out; 35 s: all stand at their second spots; 67 s: the top floor walks back.
After each load the men are watched for WATCH s of game time (over two rounds): every man of the table must be both
away from his post and back on it, and never stand still where he belongs on the way (longer than STILL_MAX s off both
of his spots).
`--stock` = with the men's rounds taken out of the checked level: not possible here (the game loads the installed level),
so without the feature in the build the test fails by itself ("no rounds").
"""
import math, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import numpy as np
import headless, mansion_watch as W, rr_mansion_patrols as R
import test_checkpoint as tc, test_saves as ts, test_saves_c1_4 as t4

RUN_ALONE = True
MUTATE = [("feature_off", "mansion_patrols")]
SPOT = np.array([-776.0, -6.0, -128.0])         # the street (test_saves_waiters)
PHASES = (12.0, 35.0, 67.0); WATCH = 175.0; STILL_MAX = 25.0


def script_clock(g):
    """The clock the scripts read: after a load the plugin adds an offset (c47menu_sv_tofs), so that it goes on from the save;
    the engine's own time starts again at 0. From here on g.time() is the scripts' clock."""
    v = g.plugin_call(tc.ASI, "c47menu_sv_tofs", ()); off = 0.0
    if v >> 31 & 1: v &= 0x7fffffff; off = (v - (1 << 31) if v & 0x40000000 else v) / 1000.0
    g.time = lambda: headless.Game.time(g) + off


def key(n): return next((x for x in R.rounds() if x in W.GUARD + n), None)


def watch(g, secs):
    w = W.Watch(g); rec = []; end = g.time() + secs
    while g.time() < end: rec.append(w.snap()); g.advance(0.25)
    return rec


def judge(rec, posts):
    """{man: "" (fine) or what is wrong}."""
    out = {}
    for n, post in posts.items():
        if n not in rec[0]["g"]: out[n] = "gone"; continue
        P = np.array([r["g"][n][:3] for r in rec]); T = np.array([r["t"] for r in rec]); far = np.array(R.rounds()[key(n)][2][-1])
        home = np.linalg.norm((P - post)[:, [0, 2]], axis=1) < 45; away = np.linalg.norm((P - far)[:, [0, 2]], axis=1) < 45
        still = 0.0; t0 = T[0]
        for i in range(1, len(T)):
            if home[i] or away[i] or np.linalg.norm(P[i] - P[i - 1]) > 2: t0 = T[i]
            still = max(still, T[i] - t0)
        bad = []
        if not home.any(): bad.append("never home")
        if not away.any(): bad.append("never at his second spot")
        if still > STILL_MAX: bad.append("stands on the way for %.0f s" % still)
        out[n] = ", ".join(bad) + (" (%s, state %s)" % (P[-1].round().tolist(), rec[-1]["g"][n][4]) if bad else "")
    return out


def main():
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[tc.ASI])
    call = lambda name, *a: g.plugin_call(tc.ASI, name, a); checks = {}
    try:
        t4.to_level(g); call("c47menu_sv_set_difficulty", 0); tc.run(g, 3.0)
        tc.move(g, g.hero(), SPOT); g.advance(1.0)
        # posts: where each man stands just before he sets off
        rec = watch(g, 150.0); posts = {}          # (150 s: lee_faults leaves out the first 45 s and needs a whole round after them)
        for n in rec[0]["g"]:
            if not key(n): continue
            leave = R.rounds()[key(n)][0]; r = min(rec, key=lambda a: abs((a["t"] - leave + 1.0 + 40) % R.PERIOD - 40)); posts[n] = np.array(r["g"][n][:3])
        checks["%d men with a round are in the level" % len(R.rounds())] = len(posts) == len(R.rounds())
        first = judge(rec, posts); print("  no load:", {k: v for k, v in first.items() if v} or "all walk")
        checks["no load: everybody walks"] = not any(first.values())
        dock = R.dock_faults(rec); print("  dock guard:", dock[:4] or "ok"); checks["no load: the dock guard is at his stops"] = not dock
        lee = R.lee_faults(rec); print("  Lee Hong:", lee[:4] or "at his two windows by the clock"); checks["no load: Lee Hong is at his two windows"] = not lee
        for ph in PHASES:
            if not all(checks.values()): break
            g.advance((ph - g.time()) % R.PERIOD)
            before = W.Watch(g).snap(); g.press("f5"); tc.run(g, 3.0)
            loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff; g.take_log(); g.press("f9")
            ok = t4.wait_load(g, call, loads0, "mansion"); checks["saved at %.0f s: load done" % ph] = ok
            if not ok: break
            script_clock(g); g._hero = 0; g.advance(1.0); a = W.Watch(g).snap()
            print("  saved at %.1f s of the round, clock %.1f -> %.1f after the load; furthest man moved %.0f cm" % (
                before["t"] % R.PERIOD, before["t"], a["t"], max(math.dist(v[:3], a["g"][n][:3]) for n, v in before["g"].items() if n in a["g"] and key(n))))
            checks["saved at %.0f s: the clock goes on from the save" % ph] = -1.0 <= a["t"] - before["t"] <= 30.0
            rec = watch(g, WATCH); res = judge(rec, posts); dock = R.dock_faults(rec); print("   dock guard:", dock[:4] or "at his stops by the clock")
            checks["saved at %.0f s: the dock guard is at his stops by the clock" % ph] = not dock
            lee = R.lee_faults(rec); print("   Lee Hong:", lee[:4] or "at his two windows by the clock"); checks["saved at %.0f s: Lee Hong is at his two windows by the clock" % ph] = not lee
            print("   after:", {k: v for k, v in res.items() if v} or "all walk")
            checks["saved at %.0f s: everybody walks his round again" % ph] = not any(res.values())
    finally: g.close()
    for k, v in checks.items(): print("  %-70s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(checks) and all(checks.values()) and len(checks) == 4 + 5 * len(PHASES); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)


if __name__ == "__main__": main()
