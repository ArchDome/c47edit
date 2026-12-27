"""C1_4: 47 waits beside the door of Lee Hong's office, garrotes him at the window, hides the body, walks out (no game).

    python tools/re/mansion_garrote.py REC.json [--spots] [--out REC_OUT.json]

Lee Hong's day is rr_mansion_patrols.LEE (sun room until a second of the guards' clock, the office window until another);
his walk between is cut out of the recording REC and joined to the new stop in the office. The guards are the recording's.
47 sneaks at 133 cm/s all the way (measured, notes/footstep-turn.md): guards that turn to footsteps do not turn to a sneak.
--spots: every place in the office, how long Lee Hong's eyes are off it. --out: writes the recording with the new Lee
Hong (for garrote_film.py).
"""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); sys.path[:0] = [HERE, TOOLS]
import numpy as np
import mansion_route as MR, mansion_options as MO, rr_mansion_patrols as R

DT, P = 0.2, R.PERIOD
SNEAK = 133.0
WIRE = 0.8 + 0.6 + 5.8                                    # stops and aims, fire held, then the clip "Carrot" to its end (145 frames at 25, tests/test_garrote_full.py)
GRAB, DRAG = 3.2, 105.0                                   # after the clip: wire away, B, his hands close, half a turn; cm/s dragging it backwards (both played 2026-12-26)
HANDS = 1.5                                               # beside the door: he turns to the window (the wire is in his hand since the stairs)
EARS = 400.0                                              # Guard.sdl: a man who does not see 47 but is within 4 m of a strangling is alarmed


def bend(a, b): return (b - a + 180) % 360 - 180


def leg(track, to, v=119.0, turn=100.0):
    """Walk on in a straight line: he turns on the spot first when it is a sharp turn, then walks."""
    x, y, z, yaw = track[-1]; want = math.degrees(math.atan2(to[0] - x, to[2] - z)); d = math.hypot(to[0] - x, to[2] - z)
    while abs(bend(yaw, want)) > 60: yaw += math.copysign(turn * DT, bend(yaw, want)); track.append([x, y, z, yaw])
    n = max(1, int(round(d / v / DT)))
    for k in range(1, n + 1):
        yaw += max(-turn * DT * 1.5, min(turn * DT * 1.5, bend(yaw, want))); track.append([x + (to[0] - x) * k / n, to[1], z + (to[2] - z) * k / n, yaw])
    while abs(bend(yaw, want)) > 5: yaw += max(-turn * DT, min(turn * DT, bend(yaw, want))); track.append([track[-1][0], to[1], track[-1][2], yaw])


def lee_round(rec):
    """Lee Hong for every fifth of a second of the 80 s: [x, y, z, yaw]; {"sun", "office", ...: second he gets there / leaves}."""
    L = MO.loop(rec); at = lambda s: int(round(s / DT)); go, stay = R.LEE["sun_until"], R.LEE["office_until"]
    a = [list(map(float, p)) for p in L[at(22.0):at(29.6)]]                       # from the sun room to the office door
    for p in R.LEE["way"]: leg(a, p)
    t = {"leaves the sun room": go, "in the door": go + 7.6, "at the window": go + len(a) * DT}
    a += [list(a[-1]) for _ in range(at(stay - go) - len(a))]; assert t["at the window"] < stay
    for p in list(reversed(R.LEE["way"]))[1:] + [tuple(L[at(4.4)][:3])]: leg(a, p)
    t["out of the office"] = go + len(a) * DT; a += [list(map(float, p)) for p in L[at(4.4):at(22.0)]]; t["in the sun room"] = go + len(a) * DT
    a += [[*MO.HQ["sun room"][:1], 700.0, MO.HQ["sun room"][1], y] for y in np.linspace(-115, -70, 4)]; n = at(P)
    assert len(a) < n, "his round is too long: %.1f s" % (len(a) * DT)
    a += [list(a[-1]) for _ in range(n - len(a))]; return np.roll(np.array(a), at(go), axis=0), t


def lee_times(rec, first=1):
    """The same seconds, worst case, measured in a recording with the new Lee Hong (of the game, or new_rec's)."""
    T = np.array([r["t"] for r in rec]); g = np.array([r["g"]["LeeHong"][:4] for r in rec]); w, sun = R.LEE["way"][-1], MO.HQ["sun room"]
    there = np.hypot(g[:, 0] - w[0], g[:, 2] - w[2]) < 25; room = (g[:, 2] > 12363) & (g[:, 0] < -20); sunny = np.hypot(g[:, 0] - sun[0], g[:, 2] - sun[1]) < 25; v = {}
    for c in range(first, int((T[-1] + 1) // P)):
        for k, col in (("in the door", room), ("at the window", there)):
            x = T[(T >= c * P + R.LEE["sun_until"]) & (T < (c + 1) * P) & col]; v.setdefault(k, []).append(x[0] - c * P if len(x) else 999.0)
        x = T[(T >= c * P + 45) & (T < (c + 1) * P) & there]; v.setdefault("leaves the window", []).append(x[-1] - c * P if len(x) else 0.0)
        x = T[(T >= c * P + 14) & (T < c * P + R.LEE["sun_until"])]; v.setdefault("in the sun room", []).append(bool(len(x)) and sunny[np.isin(T, x)].all())
    return {"in the door": min(v["in the door"]), "at the window": max(v["at the window"]), "leaves the window": min(v["leaves the window"]), "in the sun room": all(v["in the sun room"])}


def new_rec(rec, dead=None, body=None):
    """The recording with him on that clock; from `dead` on he lies where body(t) says."""
    tr, _ = lee_round(rec); out = []
    for r in rec:
        q = dict(r["g"]); q["LeeHong"] = [*map(float, tr[int(round(r["t"] % P / DT)) % len(tr)]), "sim"]
        if dead is not None and r["t"] >= dead: q["LeeHong"] = [*map(float, body(r["t"])), "Dead"]
        out.append({"t": r["t"], "g": q})
    return out


def round_table(rec, pts, sight, who=None, near=0.0, first=2):
    """seen[phase, point] over all rounds from `first` on, by the men `who` (None = all but Lee Hong)."""
    q = [{"t": r["t"], "g": {k: v for k, v in r["g"].items() if (k == "LeeHong") == (who == "LeeHong")}} for r in rec if r["t"] >= first * P]
    if who == "LeeHong": q = q[:int(P / DT)]
    sight.cache = {}; T, seen, _ = MR.seen_table(q, np.asarray(pts, float), sight, near); out = np.zeros((int(P / DT), len(pts)), bool)
    for t, s in zip(T, seen): out[int(round(t % P / DT)) % len(out)] |= s
    return out


def free(col):
    """[(from, to)] seconds of the round in which nobody sees it (from may be > to: over the end of the round)."""
    n = len(col)
    if not col.any(): return [(0.0, P)]
    s = [i for i in range(n) if not col[i] and col[i - 1]]; out = []
    for i in s:
        k = 0
        while not col[(i + k) % n]: k += 1
        out.append((round(i * DT, 1), round((i + k) % n * DT, 1)))
    return out


# ---- 47's way: upper stairs -> beside the door (his right as he walks in) -> behind Lee Hong -> the body to the east wall -> stairs
WAIT = (-100.0, 700.0, 12580.0)
IN = [MR.ON_STAIRS, (380, 700, 11340), (400, 700, 11360), (400, 700, 11500), (360, 700, 11560), (360, 700, 11620), (-200, 700, 12200), (-180, 700, 12320), (-200, 700, 12480), WAIT]
STRIKE = (-380.0, 700.0, 12580.0)                         # 1 m behind him at the window; the last 20 cm: mansion_walk.garrote()
SPOT47, BODY = (-110.0, 700.0, 12690.0), [(-190.0, 700.0, 12690.0), (-280.0, 700.0, 12690.0)]      # 47 at the end of the drag; the body before him, 0.8 to 1.7 m
OUT = [SPOT47, (-100, 700, 12620), (-200, 700, 12500), (-180, 700, 12180), (-100, 700, 12080), (-100, 700, 12000), (400, 700, 11500), (400, 700, 11360),
       (360, 700, 11340), MR.ON_STAIRS]
LYING = (15.0, 45.0, 80.0)                                # heights of a lying or dragged body


def way(points, v=SNEAK):
    """(points every 2/3 step, seconds he needs)."""
    pts = MR.even(points, v * DT / 2); return pts, (len(pts) - 1) * DT / 2


def walk_ok(seen, steps=2):
    """[bool] per time step: sets off now, walks through, nobody sees him."""
    return MR.through(seen, steps)[0]


class Plan:
    """Every hop of the garrote in a recording with the new Lee Hong. windows() = per round the seconds he may set off."""
    def __init__(self, rec, sight):
        self.rec, self.T = rec, np.array([r["t"] for r in rec]); self.g = [{"t": r["t"], "g": {k: v for k, v in r["g"].items() if k != "LeeHong"}} for r in rec]
        self.t = lee_times(rec); si = sight; heads = MR.HEAD
        def table(who, pts, near=0.0): si.cache = {}; return MR.seen_table(who, np.asarray(pts, float), si, near)[1]
        self.p_in, self.d_in = way(IN); self.p_app, self.d_app = way([WAIT, STRIKE]); self.p_out, self.d_out = way(OUT); self.p_drag, self.d_drag = way([STRIKE, SPOT47], DRAG)
        self.s_in = table(rec, self.p_in); self.s_wait = table(rec, [WAIT], 200.0)[:, 0]; self.s_app = table(rec, self.p_app); self.s_out = table(self.g, self.p_out)
        s_drag = table(self.g, self.p_drag); lee = np.array([R.LEE["way"][-1]]); s_kill = table(self.g, [STRIKE, lee[0]]).any(1)
        MR.HEAD = LYING; q = self.p_drag - (np.array(STRIKE) - lee[0]) * [.8, 0, .8]; s_body = table(self.g, np.vstack([q, lee, BODY])); MR.HEAD = heads
        self.s_kill = s_kill | s_body[:, len(q)]; self.s_drag = s_drag | s_body[:, :len(q)]; self.s_body = s_body[:, len(q) + 1:].any(1)
        k = np.array([[np.linalg.norm(np.array(v[:3]) - lee[0]) for v in r["g"].values()] for r in self.g]); self.ears = k.min(1)
        self.kill_all = self.d_app + WIRE + GRAB + self.d_drag

    def strike(self):
        """[bool] per time step: he leaves the corner now and all of it - behind him, wire, drag - goes unseen and unheard."""
        T, n = self.T, len(self.T); step = lambda s: int(math.ceil(s / DT - 1e-6)); ok = walk_ok(self.s_app); a, w, g, d = step(self.d_app), step(WIRE), step(GRAB), step(self.d_drag); out = np.zeros(n, bool)
        at, end = self.t["at the window"], self.t["leaves the window"] - 1.0                    # the wire is round his neck 1 s before he turns
        for i in np.flatnonzero(ok):
            if i + a + w + g + d >= n: break
            p = (T[i] + a * DT) % P
            if not (at <= p <= end) or (self.ears[i + a:i + a + w] < EARS).any() or self.s_kill[i + a:i + a + w + g].any(): continue
            j = np.arange(d + 1); k = np.minimum((j * 2), len(self.p_drag) - 1); out[i] = not self.s_drag[i + a + w + g + j, k].any()
        return out

    def rounds(self, first=0, least=3.0):
        """[{"in", "strike", "out": (from, to)}] per round: he may set off at any time in the window; None = no plan of `least` s.
        "at once": seconds left of this round's way out when he struck as early as he could (else he waits by the body for the next)."""
        T = self.T; W = lambda ok: [(a, b - DT) for a, b in MR.windows(T, ok)]; win, wst, wout = W(walk_ok(self.s_in)), W(self.strike()), W(walk_ok(self.s_out)); out = []
        for c in range(first, int(T[-1] // P)):
            door = c * P + self.t["in the door"]; best = None
            for a, b in win:
                a, b = max(a, c * P), min(b, door - self.d_in)                             # in the corner before Lee Hong is in the door
                if b - a < least: continue
                for x, y in wst:
                    if not (c * P < x < (c + 1) * P) or y - x < least: continue
                    quiet = not self.s_wait[(T >= a + self.d_in - 1e-6) & (T <= y + 1e-6)].any(); lies = not self.s_body[(T >= x + self.kill_all) & (T <= x + self.kill_all + 2 * P)].any()
                    o = [(max(p, y + self.kill_all), q) for p, q in wout if q - max(p, y + self.kill_all) >= least]
                    if quiet and lies and o: best = {"in": (a, b), "strike": (x, y), "out": o[0], "door": door, "at once": max([q - x - self.kill_all for p, q in wout if p <= x + self.kill_all <= q] or [0.0])}
            out.append(best)
        return out


    def behind(self, first=0, least=3.0):
        """The same for the way BEHIND Lee Hong: 47 waits on the stairs, sets off when Lee Hong has gone into the office, stops beside the door
        for HANDS s and strikes while he looks out of the window. The way out is always the next round's, from beside the body."""
        T = self.T; W = lambda ok: [(a, b - DT) for a, b in MR.windows(T, ok)]; win, wst, wout = W(walk_ok(self.s_in)), W(self.strike()), W(walk_ok(self.s_out)); out = []
        for c in range(first, int(T[-1] // P)):
            best = None; quiet = lambda s, a, b: not s[(T >= a - 1e-6) & (T <= b + 1e-6)].any()
            for x, y in wst:
                if not c * P < x < (c + 1) * P: continue
                for a, b in win:
                    # not before Lee Hong is through the door: a clear line through the doorway counts for some seconds after it has closed (the engine's lag),
                    # and he noticed a 47 who had set off 5 s earlier when he turned to the window (played 2026-12-26)
                    a, b = max(a, c * P + self.t["in the door"]), min(b, y - HANDS - self.d_in)
                    if b - a < least: continue
                    x2 = max(x, a + self.d_in + HANDS); end = y + self.kill_all; o = [(max(p, end), q) for p, q in wout if q - max(p, end) >= least]
                    if y - x2 >= least and o and quiet(self.s_wait, a + self.d_in, y) and quiet(self.s_body, x2 + self.kill_all, o[0][1] + 2 * P) and quiet(self.s_out[:, 0], x2 + self.kill_all, o[0][0]):
                        best = {"in": (a, b), "strike": (x2, y), "out": o[0], "door": c * P + self.t["in the door"], "at once": 0.0}
            out.append(best)
        return out

    def walk(self, entrance, sight, late=False, after=20.0, inset=0.3, behind=False):
        """The whole way from an entrance for tests and film: {"legs": [(points, route index per time step)] entrance -> stairs,
        stairs -> beside the door, up behind him; "round": rounds()'s entry, "down": (points, seen) lift -> stairs, the way out: the front way is worked out in rounds() too; without house_stays_open the front door is locked 20 s after his death}. He sets off `inset` s after each window opens (or,
        late, before it closes); None = no way."""
        def lower(e): p = MR.points((MR.FRONT if e == "front" else MR.LIFT) + MR.STAIRS[:3] + [MR.ON_STAIRS]); sight.cache = {}; s = MR.seen_table(self.g, p, sight)[1]; s[:, p[:, 0] < -925] = False; return p, s      # in the lift nobody sees him
        T = self.T; up, seen = lower(entrance); n = len(up) - 1
        at = lambda w: w[1] - inset if late else w[0] + inset; idx = lambda t, p: np.clip(np.floor((T - t) / DT + 0.01) * 2, 0, len(p) - 1).astype(int)
        for r in self.behind() if behind else self.rounds():
            if r is None or at(r["in"]) < after: continue
            for before in range(75, 14, -5):                              # as early as he can wait on the stairs unseen
                i = MR.plan(T, seen, 0, n, 2, after=max(after, at(r["in"]) - before)); there = None if i is None or not (i == n).any() else T[int(np.argmax(i == n))]
                if there is not None and there <= at(r["in"]) - 1 and not self.s_in[(T >= there) & (T <= at(r["in"])), 0].any(): break
            else: continue
            return {"legs": [(up, i), (self.p_in, idx(at(r["in"]), self.p_in)), (self.p_app, idx(at(r["strike"]), self.p_app))], "round": r, "down": (up, seen) if entrance == "lift" else lower("lift"),
                    "strike": at(r["strike"])}
        return None

    def leave(self, now):
        """(set-off time, route index per time step) of the first way out to the stairs from `now` on, open for 0.6 s."""
        T, ok = self.T, walk_ok(self.s_out)
        for a, b in MR.windows(T, ok):
            t = max(a, now)
            if b - DT - t >= 0.6: return t, np.clip(np.floor((T - t) / DT + 0.01) * 2, 0, len(self.p_out) - 1).astype(int)
        return None


def main():
    a = sys.argv; rec = json.load(open(a[1])); si = MR.Sight(); rec2 = new_rec(rec); tr, t = lee_round(rec)
    print("Lee Hong:", ", ".join("%s %.1f" % (k, v % P) for k, v in t.items()))
    if "--out" in a: json.dump(rec2, open(a[a.index("--out") + 1], "w"))
    if "--spots" in a:
        g = np.array([(x, 700, z) for z in range(12740, 12320, -20) for x in range(-560, 0, 20)], float); s = round_table(rec2, g, si, "LeeHong")
        i0, i1 = int(t["leaves the sun room"] / DT), int(R.LEE["office_until"] / DT); o = s[i0:i1].sum(0).reshape(-1, 28) * DT
        print("seconds he sees a standing or sneaking 47 from the sun room to the end of his stop at the window; rows z 12740.., columns x -560..-20")
        for z, row in zip(range(12740, 12320, -20), o): print(z, " ".join("%3.0f" % v if v >= 1 else "%3.1f" % v if v else "  ." for v in row))
    q = Plan(rec2, si); print("measured:", q.t); i0, i1 = int(t["leaves the sun room"] / DT), int(R.LEE["office_until"] / DT)
    print("beside the door: Lee Hong comes no nearer than %.0f cm; the way in takes %.1f s, up behind him %.1f, wire %.1f, grab and drag %.1f, out %.1f" % (
        min(math.hypot(p[0] - WAIT[0], p[2] - WAIT[2]) for p in tr[i0:i1]), q.d_in, q.d_app, WIRE, GRAB + q.d_drag, q.d_out))
    for c, r in enumerate(q.rounds()):
        if r is None: print("round %d: no way" % c); continue
        f = lambda w: "%.1f-%.1f (%.1f s)" % (w[0] % P, w[1] % P, w[1] - w[0])
        x, y = r["strike"]; k = (q.T >= x + q.d_app) & (q.T <= y + q.d_app + WIRE); b = (q.T >= x + q.kill_all)
        print("round %d: from the stairs %s, beside the door %.1f s or more before Lee Hong, strike %s, body away by %.1f, out %s (or at once, %.1f s to spare); nearest man to the wire %.1f m, body seen later: %s" % (
            c, f(r["in"]), r["door"] - r["in"][1] - q.d_in, f(r["strike"]), (y + q.kill_all) % P, f(r["out"]), r["at once"], q.ears[k].min() / 100, bool(q.s_body[b].any())))


if __name__ == "__main__": main()
