"""Automated headless test: Lee Hong's guards walk rounds and 47 can sneak to his office in his own suit (feature
mansion_patrols, tools/rr_mansion_patrols.py). C1_4 as built, lockstep, no sound.

  1. rounds: 47 waits at the entrance (god, invisible) for SECS (10 minutes); every man of the table leaves his post
     and is back in every round, and at most LATE_MAX s after his time.
     The dock guard: at each of his four stops by the clock, looking the way he should, never off the deck.
  2. ways: through that recording there is a way in (entrance -> office corner) and out in most rounds, with nobody
     seeing 47 (3D line of sight; tools/re/mansion_route.py).
  3. Lee Hong's day by the same clock (rr_mansion_patrols.LEE), looking out of both windows, and the plan of
     tools/re/mansion_garrote.py: in every round 47 can wait on the upper stairs until Lee Hong has gone into the office, sneak in
     BEHIND him, come up behind him at the window, garrote him, hide the body and sneak out by the lift in the next round, with 3 s
     or more to choose from at each step. (The corner beside the office door, there before Lee Hong, is only printed.)
  4. walk: one more game, 47 mortal and visible, in his own suit, is put before the lift's upper door (or the entrance) and does all that
     with real keys, at the first moment of every window (0.3 s inside): no man leaves his peaceful routine, 47 is unhurt, the
     body ends where no guard looks. He leaves in the next round. He has every item (console giveall) and takes the wire in hand on the stairs.
`--sus=1 --peek`: as the owner plays, with the suspicion meter, and 47 watches from the top of the stairs until Lee Hong is in the office (with the meter
off a guard notices him there after 7 s). `--late`: a second walk at the last moments; FAILS: Lee Hong dies, but the man at the stairs comes back too soon.
`--stock`: the same with the men on their posts (the guards' script from the clean install): must FAIL.
`--sound`: with Sound.dll; guards hear 47's steps (footstep_turn) only then.
`--entrance lift|front` (default lift = the dock lift's upper door), `--secs N`, `--rec FILE` keeps the recording, `--use FILE` takes that one instead of
a new one (the same level: a lockstep game repeats exactly).
"""
import atexit, json, math, os, re, shutil, subprocess, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import numpy as np
import headless, testcopy, walklib, mansion_garrote as G, mansion_route as MR, mansion_walk as MW, mansion_watch as W
import rr_mansion_patrols as R
from test_suspicion import place

RUN_ALONE = True
STOCK = "--stock" in sys.argv; OLD_SIGHT = "--old-sight" in sys.argv; SOUND = "--sound" in sys.argv
MUTATE = [("const", "STOCK", True)]
FRESH = os.path.join(os.path.dirname(TOOLS), "Hitman Codename 47 GOG FRESH", "C1_HongKong", "C1_4.zip")
PLUGINS = [os.path.join(TOOLS, "test-results", "mansion_plugins_%d" % os.getpid(), n + ".asi") for n in ("c47menu", "c47turn")]
LATE_MAX = 4.0


def build(p):
    """The built C1_4; before a build has the feature: the built level with the patch put in (same function)."""
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"); z = zipfile.ZipFile(src); t = {n: z.read(n) for n in (R.MEMBER, R.LEE_MEMBER)}
    if STOCK: t = {n: zipfile.ZipFile(FRESH).read(n) for n in t}
    else: t = {n: x if b"iRRAt" in x else R.patch(z.read)[n] for n, x in t.items()}
    if not STOCK and not OLD_SIGHT: t[R.MEMBER] = R.floor_above(t[R.MEMBER].decode("latin-1")).encode("latin-1")
    testcopy.make(src, p, drop=tuple(os.path.basename(n) for n in t), scripts=t)
    if any(b"RR_Sneak_Forward" in z.read(i) for i in z.infolist()): return
    # the installer puts Contracts' sneak in (crouch_walk): 133 cm/s, which the plan counts on; C47's own is 70
    r = subprocess.run([sys.executable, os.path.join(TOOLS, "anm_crouch_port.py"), p, p + ".sneak"], capture_output=True, text=True)
    if r.returncode or not os.path.exists(p + ".sneak"): raise RuntimeError("anm_crouch_port failed: " + (r.stdout + r.stderr)[-800:])
    os.replace(p + ".sneak", p)


def level():
    return headless.cached_level("C1_HongKong", build, key=("mansion_patrols", "sneak", STOCK, OLD_SIGHT), depends=[
        os.path.join(TOOLS, "anm_crouch_port.py"),
        os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), os.path.join(TOOLS, "rr_mansion_patrols.py"),
        os.path.join(TOOLS, "re", "testcopy.py")])


def plugins():
    """Private copies with the installed c47turn.ini (its Contracts sneak is 133 cm/s, C47's own 70), but FreeLook=0: with it the mouse turns only the
    camera, and the walker here steers 47 himself."""
    os.makedirs(os.path.dirname(PLUGINS[0]), exist_ok=True)
    for p in PLUGINS: shutil.copy2(os.path.join(headless.SHARED_PLUGINS, os.path.basename(p)), p)
    ini = os.path.join(headless.GAME, "scripts", "c47turn.ini"); t = open(ini, encoding="latin-1").read() if os.path.exists(ini) else ""
    t = re.sub(r"(?m)^FreeLook=.*$", "FreeLook=0", t) if re.search(r"(?m)^FreeLook=", t) else t + "\n[Camera]\nFreeLook=0\n"
    with open(PLUGINS[1][:-4] + ".ini", "w", encoding="latin-1") as f: f.write(t)
    atexit.register(shutil.rmtree, os.path.dirname(PLUGINS[0]), ignore_errors=True)
    if "--sus=1" in sys.argv:                                  # as the owner plays: the suspicion meter on
        t = open(os.path.join(headless.GAME, "scripts", "c47menu.ini"), encoding="latin-1").read(); t, n = re.subn(r"(?m)^Suspicion=\d", "Suspicion=1", t); assert n == 1
        with open(PLUGINS[0][:-4] + ".ini", "w", encoding="latin-1") as f: f.write(t)
    return PLUGINS


def start(rel, spot, zip_path, cmds):
    g = headless.Game(rel.replace("\\", "/"), cmds=cmds, lock=True, timeout=600, sound=SOUND, plugins=plugins())
    g.advance(3.0); s = MW.Sneak(g, zip_path); s.w.place(spot); return g, s


def door_point(pts):
    """The first point of a way that lies outside the lift's upper door (0 = the way does not begin in the lift). In the lift the action key is
    the floor button, and he rode down again: so he waits in the lift, is put before its door when the plan has him there, and walks from there."""
    return int(np.argmax(pts[:, 0] > -925)) if pts[0][0] < -1000 else 0


def out_of_the_lift(s, pts, idx):
    """Waits in the lift until the plan passes its door, then stands him there, facing the way. The plan from that point on."""
    k = door_point(pts)
    if not k: return idx
    t = s.T[int(np.argmax(idx >= k))]
    while s.g.time() < t - 0.3: s.g.advance(0.1); s.check()
    a, b = pts[k], pts[k + 6]; place(s.g, a + [0, 5, 0], math.degrees(math.atan2(b[2] - a[2], b[0] - a[0])))
    s.g.step(4); return np.maximum(idx, k)              # without a frame the walker reads the old facing and spins him round for 10 s


TOP, TOP_FROM = (400.0, 700.0, 11440.0), 15.0          # the top of the stairs: nobody sees it in second 13 to 58; from the landing Lee Hong cannot be seen


def over_the_top(s, pts, idx, lab):
    """As the owner plays it: when the man at the stairs has gone 47 sneaks up to the top, watches Lee Hong go into the office (second 31 to 34)
    and only then goes on as planned. The plan from there on."""
    g, w = s.g, s.w; k = int(np.argmin(np.linalg.norm(np.asarray(pts) - np.array(TOP), axis=1))); go = s.T[int(np.argmax(np.asarray(idx) > 0))]; c = go // R.PERIOD * R.PERIOD
    while g.time() < c + TOP_FROM: g.advance(0.1); s.check()
    if not s.follow(pts[:k + 1], np.where(s.T >= c + TOP_FROM, k, 0), end=c + 30, run=False): raise MW.Seen("he did not get to the top of the stairs")
    print("    at the top of the stairs: %.1f s, 47 at %s" % (g.time(), w.pos().round())); s.turn_to(DOOR); shot = False
    while g.time() < go:
        g.advance(0.1); s.check(); lee = w.cpos("TriadLeader")
        if not shot and math.dist(lee[[0, 2]], DOOR[::2]) < 150: shot = True; g.shot(os.path.join(headless.RUNS, "mansion_top_%s.png" % lab)); print("    Lee Hong at the office door: %.1f s, %s" % (g.time(), lee.round()))
    return np.maximum(idx, k)


DOOR = (-190.0, 700.0, 12420.0)                         # the office door


def lateness(rec):
    """{man: (rounds he walked, rounds seen, worst lateness at leaving)}."""
    out = {}; T = np.array([r["t"] for r in rec])
    for n in rec[0]["g"]:
        key = [x for x in R.rounds() if x in W.GUARD + n]
        if not key: continue
        leave, back, way, _ = R.rounds()[key[0]]; P = np.array([r["g"][n][:3] for r in rec]); post = P[0]
        away = np.linalg.norm(P - post, axis=1) > 40; walked = seen = 0; worst = 0.0
        for c in range(1, int(T[-1] // R.PERIOD)):
            t0 = c * R.PERIOD + leave
            if t0 + R.PERIOD > T[-1]: break
            seen += 1; k = np.flatnonzero((T >= t0) & (T < t0 + 30) & away)
            home = (~away[(T >= t0) & (T < t0 + R.PERIOD)]).any()
            if len(k) and home: walked += 1; worst = max(worst, T[k[0]] - t0)
            else: worst = 99.0
        out[n] = (walked, seen, round(float(worst), 1))
    return out


def main():
    opt = lambda n, d: type(d)(sys.argv[sys.argv.index(n) + 1]) if n in sys.argv else d
    entrance = opt("--entrance", "lift"); secs = opt("--secs", 620.0); checks = {}
    spot = np.array(MR.way(entrance)[0], float) + [0, 5, 0]
    path, rel = level(); src = path
    try:
        rec = json.load(open(sys.argv[sys.argv.index("--use") + 1])) if "--use" in sys.argv else []
        if not rec:
            g, s = start(rel, spot, src, ["god 1", "invisible 1"])
            try:
                while g.time() < secs: rec.append(s.watch.snap()); g.advance(0.2)
            finally: g.close()
        if "--rec" in sys.argv: json.dump(rec, open(sys.argv[sys.argv.index("--rec") + 1], "w"))
        late = lateness(rec)
        for n, (a, b, c) in sorted(late.items()): print("  %-20s %d of %d rounds, leaves at most %.1f s late" % (n, a, b, c))
        dock = R.dock_faults(rec); print("  dock guard: %s" % ("four stops, facings and deck ok" if not dock else "%d faults: %s" % (len(dock), "; ".join(dock[:6]))))
        men = {x for x in R.rounds() if any(x in W.GUARD + n for n in late)}
        checks["all %d men with a round were measured" % len(R.rounds())] = men == set(R.rounds())
        checks["the dock guard: four stops, looks the right way, never off the deck"] = not dock
        checks["every man walks every round for %d s" % secs] = bool(late) and all(a == b and b > 0 for a, b, _ in late.values())
        checks["nobody leaves over %.0f s late" % LATE_MAX] = bool(late) and all(c <= LATE_MAX for _, _, c in late.values())
        si = MR.Sight(); steps = 2; N = int(rec[-1]["t"] // R.PERIOD) - 1;        # 2 points in 0.2 s = 133 cm/s sneaking
        pts, T, seen, by = MR.table(rec, entrance, si); n = len(pts) - 1
        for lab, a, b in (("in", 0, n), ("out", n, 0)):
            _, ok = MR.reach(seen, a, b, steps); w = MR.windows(T, ok[:, a])
            best = [max([y - x for x, y in w if c * R.PERIOD <= x < (c + 1) * R.PERIOD] or [0]) for c in range(N)]
            print("  way %-3s: longest start window per round (s): %s" % (lab, " ".join("%.0f" % v for v in best)))
            checks["a way %s of 3 s or more in at least 2 rounds of 3" % lab] = sum(v >= 3 for v in best) * 3 >= 2 * N
        sight = MR.Sight(); q = G.Plan(rec, sight); print("  Lee Hong: %s" % ", ".join("%s %s" % (k, v if isinstance(v, bool) else "%.1f" % v) for k, v in q.t.items()))
        t = q.t; checks["Lee Hong: in the sun room until %.0f s, at the office window 15 s or more, by the clock" % R.LEE["sun_until"]] = (
            t["in the sun room"] and t["leaves the window"] >= R.LEE["office_until"] - 1 and 15 <= t["leaves the window"] - t["at the window"] <= 25)
        k = (q.T % R.PERIOD > t["at the window"] + 1) & (q.T % R.PERIOD < t["leaves the window"] - 1) & (q.T > R.PERIOD)
        turn = [abs((r["g"]["LeeHong"][3] + 90 + 180) % 360 - 180) for r, on in zip(rec, k) if on]
        checks["Lee Hong: at the window he looks out (within 30 deg of west)"] = bool(turn) and max(turn) <= 30
        bad = R.lee_faults(rec); print("  Lee Hong at his windows: %s" % ("; ".join(bad[:3]) or "looks out of both")); checks["Lee Hong: looks out of both windows, by the clock"] = not bad
        f = lambda r, *k: ", ".join("%s %.1f-%.1f" % (x, r[x][0] % 80, r[x][1] % 80) for x in k)
        for c, r in enumerate(q.rounds(first=1), 1): print("    round %d, in the corner before Lee Hong: %s" % (c, "no way (not a fault: the way behind him is the one that counts)" if r is None else f(r, "in", "strike", "out")))
        rounds = q.behind(first=1)
        for c, r in enumerate(rounds, 1): print("    round %d, behind Lee Hong: %s" % (c, "no way" if r is None else f(r, "in", "strike", "out")))
        checks["behind Lee Hong: a way in, the garrote, the body hidden, out, 3 s for each, in every round"] = bool(rounds) and all(rounds)
        for late in (False, True) if "--late" in sys.argv else (False,):      # late: the kill works, but the man at the stairs is back 2 s before the body is away
            lab = "late" if late else "early"; key = "47 (%s): in, garrote, body away, out, nobody alarmed" % lab; checks[key] = False
            x = q.walk(entrance, sight, late, behind=True)
            if x is None: print("  %s: no plan" % lab); continue
            g, s = start(rel, spot, src, ["giveall"]); s.rec = rec; s.T = q.T; w = s.w; took = body = None; out = False
            try:
                w.holster(); s.stance(True)
                for name, (p, idx) in zip(("up the stairs", "beside the door"), x["legs"]):
                    if name == "up the stairs": idx = out_of_the_lift(s, p, idx)
                    elif "--peek" in sys.argv: idx = over_the_top(s, p, idx, lab)
                    if not s.follow(p, idx, run=False): raise MW.Seen("he did not get %s" % name)
                    print("    %s: %.1f s, 47 at %s" % (name, g.time(), w.pos().round()))
                    if name == "up the stairs" and not s.wire(): raise MW.Seen("no wire in his hand")      # nobody looks there; he keeps it in hand
                if not s.armed(): raise MW.Seen("the wire is no longer in his hand")
                app = x["legs"][2][0]; s.turn_to(app[len(app) // 2]); s.check()      # he turns while he waits
                s.stance(True); g.shot(os.path.join(headless.RUNS, "mansion_beside_door_%s.png" % lab))
                if not s.follow(*x["legs"][2], run=False): raise MW.Seen("he did not get up behind him")
                print("    behind him: %.1f s, 47 at %s, Lee Hong at %s" % (g.time(), w.pos().round(), w.cpos("TriadLeader").round())); took = s.garrote()
                if took is None: raise MW.Seen("the wire missed")
                checks["47 (%s): Lee Hong's death counts (StatusHong)" % lab] = w.scene_int("StatusHong") == 1
                g.shot(os.path.join(headless.RUNS, "mansion_garrote_%s.png" % lab)); drag = s.haul(G.SPOT47); body = w.cpos("TriadLeader"); print("    wire %.1f s, body away %.1f s later (planned %.1f and %.1f), at %s, %.1f s" % (
                    took, drag, G.WIRE, G.GRAB + q.d_drag, body.round(), g.time()))
                s.stance(True); go = q.leave(g.time() + 1.0); checks["47 (%s): out in the next round" % lab] = go is not None and go[0] - x["strike"] < 90
                pts, seen_up = x["down"]; out = go is not None and s.follow(q.p_out, go[1], run=False); down = MR.plan(q.T, seen_up, len(pts) - 1, door_point(pts), 2, after=g.time() + 0.6) if out else None
                out = down is not None and s.follow(pts, down, run=False); print("    out %s, %.1f s, 47 at %s" % (out, g.time(), w.pos().round()))
            except (MW.Seen, walklib.Fail) as e: print("  FAILED (%s): %s" % (lab, e))
            finally: g.close()
            print("  the men were at most %.0f cm off the recording, 47 at most %.0f cm off his plan" % (s.off, s.late))
            if "--track" in sys.argv: json.dump(s.track, open(sys.argv[sys.argv.index("--track") + 1] + "." + lab, "w"))
            checks[key] = bool(out); checks["47 (%s): the wire no longer than planned + 1 s" % lab] = took is not None and took <= G.WIRE + 1
            checks["47 (%s): the body lies where no guard looks (east half of the office)" % lab] = body is not None and body[0] > -290 and body[2] > 12520
    finally:
        if os.path.exists(path): os.remove(path)
    for k, v in checks.items(): print("  %-70s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(checks) and all(checks.values()); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)


if __name__ == "__main__": main()
