"""C1_4: when can 47 walk through Lee Hong's mansion unseen? (reads a recording of mansion_watch.py; no game)

    python tools/re/mansion_route.py REC.json [--by]

Sight as the engine does it (tasks/notes/detection-tuning.md): 30 m, 140 x 90 deg round the facing, one ray to 47's
head against every BlockSight mesh of the level. The "within 2 m = seen" rule does not count for a sneaking 47, so 47
SNEAKS here (133 cm/s, notes/footstep-turn.md; heard within 1.5 m). Lee Hong counts as a guard (he attacks on sight).
seen[t, s] = somebody sees 47 at point s of ROUTE at time t; a search over (t, s) (step on, stay, step back) finds
every start time that gets him to the office and out again.
"""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); sys.path.insert(0, TOOLS)
import numpy as np
import levelmap as LM
import rr_mansion_patrols as R

# 47's way: (x, floor height, z) - lift door, lobby, stairs, living room, office
LIFT = [(-1100, 100, 12200), (-960, 100, 12215), (-700, 100, 12180), (-645, 100, 12025), (-460, 100, 11965)]      # round the lobby's pillar (-580, 12080)
# the front door instead of the lift: up the garden path, entrance hall, its west gate, lobby
FRONT = [(0, 60, 10300), (0, 100, 10640), (0, 100, 10880), (-300, 100, 11090), (-740, 100, 11110), (-745, 100, 11260), (-650, 100, 11880),
         (-460, 100, 11965)]
STAIRS = [(-460, 340, 11440), (-400, 340, 11345), (-340, 340, 11340), (380, 700, 11340), (440, 700, 11345), (470, 700, 11440), (440, 700, 11500)]
# Across the living room he RUNS (500 cm/s in the game; 400 here): sneaking takes 8 s and Lee Hong, who walks round and
# looks in every 5-8 s, leaves no regular gap for that, along the walls either (searched on a 40 cm grid of the floor).
ROOM = [(440, 700, 11530), (-60, 700, 12240), (-186, 700, 12393)]
HIDE = [(-330, 700, 12720), (-520, 700, 12720)]            # on into the office, behind the desk


def way(entrance="lift"):
    """The points from an entrance to the office."""
    return (FRONT if entrance == "front" else LIFT) + STAIRS + ROOM + [(-230, 700, 12500)] + HIDE


EYE, HEAD = 165.0, (165.0, 140.0)                          # eye height; 47's head standing / sneaking (both must be hidden)
STEP = 13.3; RUN_STEP = 40.0; DT = 0.2; RANGE = 3000.0
COS_H, COS_V = math.cos(math.radians(70)), math.cos(math.radians(45))
MARGIN = math.radians(6)                                   # stay this far out of the edge of a man's view


def points(way):
    p = [np.array(way[0], float)]
    for a, b in zip(way, way[1:]):
        step = RUN_STEP if a in ROOM and b in ROOM else STEP
        a, b = np.array(a, float), np.array(b, float); n = max(1, int(round(np.linalg.norm((b - a)[[0, 2]]) / step)))
        p += [a + (b - a) * k / n for k in range(1, n + 1)]
    return np.array(p)


def running(pts):
    """[bool] per point: he runs here (the living room)."""
    a, b = np.array(ROOM[0], float), np.array(ROOM[-1], float)
    return (pts[:, 1] > 699) & (pts[:, 2] >= a[2]) & (pts[:, 2] <= b[2] - 1)


class Sight:
    """Rays against the textured BlockSight meshes near the mansion."""
    def __init__(self, zpath=None):
        lev = LM.Level(LM.level_zip("C1_4", zpath)); tr, _, _ = LM.triangles(lev)
        lo, hi = np.array([-1700, -650, 10500.0]), np.array([1100, 1100, 13200.0])
        k = np.all(tr.max(1) >= lo, 1) & np.all(tr.min(1) <= hi, 1)
        ok = {i: lev.byid[i].get("BlockSight") == 1 for i in np.unique(lev.tri_obj[k])}
        # doors that open in front of 47 (the lift's sliding door) are not cover
        ok.update({i: False for i in ok if "Door" in lev.byid[i].name and lev.byid[i].name.startswith("SDoor")})
        # untextured faces are helpers (InsideBound boxes, gates, markers): with them nobody saw the lift door in stock.
        # Leaving them out can only make 47 MORE visible here than he is.
        k &= ~lev.tri_helper
        t = tr[k & np.array([ok.get(i, False) for i in lev.tri_obj])].astype(np.float64)
        self.t = t; self.lo, self.hi = t.min(1), t.max(1); self.lev = lev; self.cache = {}
    def clear(self, eye, heads):
        """[bool] per head: nothing between the eye and it."""
        # Moeller-Trumbore with everything that does not depend on the ray taken out: one matrix product per eye
        heads = np.asarray(heads, float); lo, hi = np.minimum(heads.min(0), eye), np.maximum(heads.max(0), eye)
        t = self.t[np.all(self.hi >= lo, 1) & np.all(self.lo <= hi, 1)]; e1, e2 = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
        d = (heads - eye).astype(np.float32); o = eye - t[:, 0]; q = np.cross(o, e1); f = np.float32
        det = d @ np.cross(e2, e1).T.astype(f); un = d @ np.cross(e2, o).T.astype(f); vn = d @ q.T.astype(f)
        tn = (e2 * q).sum(1)[None].astype(f)
        sg = np.sign(det); det = np.abs(det); un = un * sg; vn = vn * sg; tn = tn * sg
        hit = (det > 1e-6) & (un >= 0) & (vn >= 0) & (un + vn <= det) & (tn > 1e-3 * det) & (tn < 0.999 * det)
        out = ~hit.any(1)
        return out
    def from_spot(self, g, pts):
        k = (round(g[0] / 25), round(g[1] / 25), round(g[2] / 25))
        if k not in self.cache:
            eye = np.array([g[0], g[1] + EYE, g[2]]); c = np.zeros(len(pts), bool)
            for h in HEAD:
                for i in range(0, len(pts), 25): c[i:i + 25] |= self.clear(eye, pts[i:i + 25] + [0, h, 0])   # short stretches: few meshes each
            self.cache[k] = c
        return self.cache[k]


def seen_table(rec, pts, sight, near=0.0):
    """(times, seen[t, s], {name: seen by him}). near: a man this close (cm) sees 47 whatever way he faces (the 200 cm
    rule for a 47 who walks upright; 0 = he sneaks)."""
    T = np.array([r["t"] for r in rec]); seen = np.zeros((len(rec), len(pts)), bool); by = {}
    for i, r in enumerate(rec):
        for n, g in r["g"].items():
            d = pts - np.array(g[:3]); hor = np.hypot(d[:, 0], d[:, 2]); a = np.arctan2(d[:, 0], d[:, 2]) - math.radians(g[3])
            a = np.abs((a + math.pi) % (2 * math.pi) - math.pi)
            k = (hor < RANGE) & (a < math.radians(70) + MARGIN) & (np.abs(d[:, 1] - np.clip(d[:, 1], 0, EYE)) < np.maximum(hor, 60))        # his eye to any part of 47
            nr = (hor < near) & (np.abs(d[:, 1]) < 200)
            if n == "bridge": k &= d[:, 1] < 200.0                 # his script: not a 47 on a floor above him
            if k.any(): k &= sight.from_spot(g, pts)
            k |= nr
            if k.any(): seen[i] |= k; by.setdefault(n, np.zeros(seen.shape, bool))[i] |= k
    return T, seen, by


def reach(seen, start_s, goal_s, steps, t0=0, touch=1):
    """Latest-start table backwards: ok[t, s] = from s at t he can get to goal_s unseen. `steps` route points per
    time step; staying and stepping back allowed; a point is free when its `touch` neighbours are too."""
    nt, ns = seen.shape; free = ~seen
    for k in range(1, touch + 1): free[:, k:] &= ~seen[:, :-k]; free[:, :-k] &= ~seen[:, k:]
    ok = np.zeros((nt, ns), bool); ok[:, goal_s] = free[:, goal_s]
    for t in range(nt - 2, -1, -1):
        n = ok[t + 1].copy()
        for k in range(1, steps + 1): n[:-k] |= ok[t + 1][k:]; n[k:] |= ok[t + 1][:-k]
        ok[t] = free[t] & n
        ok[t, goal_s] = free[t, goal_s]
    return free, ok


def plan(T, seen, start_s, goal_s, steps, after=0.0, slack=3, latest=None):
    """Route index per time step from the first possible start at or after `after`: he goes on whenever that still gets
    him there, else waits / steps back. slack: a spot must also be free this many time steps before and after (47 is
    never exactly on time). None = no way."""
    s2 = seen.copy()
    for k in range(1, slack + 1): s2[k:] |= seen[:-k]; s2[:-k] |= seen[k:]
    _, ok = reach(s2, start_s, goal_s, steps); fwd = 1 if goal_s > start_s else -1
    i = int(np.searchsorted(T, after)); end = len(T) if latest is None else int(np.searchsorted(T, latest))
    while i < end and not ok[i, start_s]: i += 1
    if i >= end: return None
    out = np.full(len(T), start_s); s = start_s
    for t in range(i + 1, len(T)):
        if s == goal_s: out[t:] = s; break             # arrived: what is seen there later is not part of this way
        for k in range(steps, -steps - 1, -1):
            n = s + fwd * k
            if 0 <= n < seen.shape[1] and (n - goal_s) * fwd <= 0 and ok[t, n]: s = n; break
        else: raise AssertionError("the plan lost its way at %.1f s" % T[t])
        out[t] = s
    return out


def windows(T, good):
    """[(from, to)] of the runs of True."""
    out = []; s = None
    for t, g in zip(T, good):
        if g and s is None: s = t
        if not g and s is not None: out.append((s, t)); s = None
    if s is not None: out.append((s, T[-1]))
    return out


def table(rec, entrance, sight):
    """(points from the entrance to the office, times, seen, by whom)."""
    pts = points(way(entrance)); sight.cache = {}; return (pts,) + seen_table(rec, pts, sight, near=200.0 * running(pts))


# ---- in and out again (notes: "Staying in the office"): from one unseen place to the next, each hop without a stop
ON_STAIRS = (160, 590, 11340)                              # the upper flight, a third from the top: nobody sees x 140 to 180 in any second of the round (steps as the level has them)
SUN_ROOM = (-440, 700, 12240)                              # its north end by the vases: Lee Hong sees it only as he comes in and as he turns
OFFICE = (-100, 700, 12680)                                # the office's east wall by the low cabinet: seen by no guard, ever
HOPS = [("stairs to sun room", True, [ON_STAIRS, (340, 700, 11340), (400, 700, 11440), (380, 700, 11520), (220, 700, 11540), (-400, 700, 12140), SUN_ROOM]),
        ("sun room to office", False, [SUN_ROOM, (-440, 700, 12180), (-340, 700, 12080), (-300, 700, 12060), (-240, 700, 12060), (-220, 700, 12080),
                                       (-220, 700, 12260), (-180, 700, 12320), (-200, 700, 12580), OFFICE]),
        ("office to stairs", True, [OFFICE, (-100, 700, 12600), (-200, 700, 12480), (-180, 700, 12400), (-40, 700, 12380), (200, 700, 12160), (220, 700, 12020),
                                    (340, 700, 11740), (340, 700, 11680), (400, 700, 11600), (400, 700, 11460), (380, 700, 11380), (340, 700, 11340), ON_STAIRS])]
STRAIGHT = ("stairs to office", True, [ON_STAIRS, (340, 700, 11340), (400, 700, 11440), (380, 700, 11520), (60, 700, 11860), (0, 700, 11980), (-120, 700, 12340),
                                       (-180, 700, 12400), (-200, 700, 12540), OFFICE])          # only with a stop of Lee Hong's in the sun room


def even(way, step):
    """Points every `step` cm along a way."""
    w = np.array(way, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(w[:, [0, 2]], axis=0), axis=1))]; n = max(1, int(math.ceil(d[-1] / step)))
    return np.c_[tuple(np.interp(np.linspace(0, d[-1], n + 1), d, w[:, k]) for k in range(3))]


def hop_table(rec, sight, run, way):
    """(points, seen[t, point]) of a hop; a man within 2 m notices him whichever way he faces while he runs, and where he
    stands and waits (the first point)."""
    pts = even(way, RUN_STEP if run else STEP); sight.cache = {}; _, seen, _ = seen_table(rec, pts, sight, 200.0 if run else 0.0)
    if not run: sight.cache = {}; seen[:, :1] |= seen_table(rec, pts[:1], sight, 200.0)[1]
    return pts, seen


def through(seen, steps=2):
    """[bool] per time step: set off now, walk straight through without a stop, and nobody sees him anywhere."""
    nt, n = seen.shape; k = np.minimum(np.arange(int(math.ceil((n - 1) / steps)) + 1) * steps, n - 1); ok = np.zeros(nt, bool)
    for t in range(nt - len(k)): ok[t] = not seen[t + np.arange(len(k)), k].any()
    return ok, (len(k) - 1) * DT


def trips(rec, sight, hops=HOPS, least=3.0):
    """Every way in and out again in a recording: he may set off on each hop at any time of a window of at least `least` s, and
    whenever he does within it, nobody sees the place where he waits. [{"hops": [(from, to, takes)], "stay": (least, most)}];
    stay = how long he has at the last place before the end (the office): least = he comes as late as he may and still leaves `least`
    s before his way out closes."""
    T = np.array([r["t"] for r in rec]); tab = [hop_table(rec, sight, run, way) for _, run, way in hops]; W = []
    for pts, seen in tab:
        ok, d = through(seen); W.append([(a, b - DT, d) for a, b in windows(T, ok) if b - DT - a >= least - 1e-6])
    def hidden(k, a, b): i = (T >= a - 1e-6) & (T <= b + 1e-6); return not tab[k][1][i, 0].any()
    out = []
    for first in [q for a, b, d in W[0] for q in ([(a, b, d)] + ([(a, a + least, d)] if b - a > least + 0.5 else []))]:      # long window: or only its first part
        if out and out[-1]["hops"][0][0] == first[0]: continue
        way = [first]
        for k in range(1, len(hops)):
            a, b, d = way[-1]; nxt = [w for w in W[k] if w[0] >= b + d - 1e-6 and hidden(k, a + d, w[1])]
            # the window may already be open when he arrives: only what is left of it counts
            nxt += [(b + d, w[1], w[2]) for w in W[k] if w[0] < b + d and w[1] - b - d >= least - 1e-6 and hidden(k, a + d, w[1])]
            if not nxt: break
            way.append(min(nxt))
        else:
            come = way[-2] if len(way) > 1 else (way[-1][0], way[-1][0], 0.0)
            out.append({"hops": way, "stay": (way[-1][1] - least - come[1] - come[2], way[-1][1] - come[0] - come[2])})
    return T, tab, out


def plan_trip(rec, sight, entrance="lift", hops=HOPS, after=20.0, at=0.5, found=None):
    """47's whole walk: [(points, runs, route index per time step)] for the legs entrance -> stairs, the hops, stairs -> entrance,
    and the trip. He sets off at the part `at` of every window (0 = as early, 1 = as late as the plan allows). None = no way."""
    T, tab, all_ = found or trips(rec, sight, hops); up = points((FRONT if entrance == "front" else LIFT) + STAIRS[:3] + [ON_STAIRS]); sight.cache = {}
    _, seen, _ = seen_table(rec, up, sight); n = len(up) - 1
    for tr in all_:
        go = [a + (b - a) * at for a, b, _ in tr["hops"]]; back = go[-1] + tr["hops"][-1][2]
        if go[0] < after: continue
        a = plan(T, seen, 0, n, 2, after=max(after, go[0] - 75)); b = plan(T, seen, n, 0, 2, after=back)
        if a is None or b is None or T[int(np.argmax(a == n))] > go[0]: continue
        if seen[(T >= T[int(np.argmax(a == n))]) & (T <= go[0]), n].any() or seen[(T >= back) & (T <= T[int(np.argmax(b < n))]), n].any(): continue
        legs = [(up, False, a)]
        for (pts, _), t, (_, run, _) in zip(tab, go, hops): legs.append((pts, run, np.clip(np.floor((T - t) / DT + 0.01) * 2, 0, len(pts) - 1).astype(int)))
        return legs + [(up, False, b)], tr
    return None


def main():
    a = sys.argv; rec = json.load(open(a[1])); k = 2; si = Sight(); P = R.PERIOD      # 2 points in 0.2 s: 133 / 400 cm/s
    for ent in ("lift", "front"):
        pts, T, seen, by = table(rec, ent, si); n = len(pts) - 1
        for lab, s, g in (("in", 0, n), ("out", n, 0)):
            for slack in (0, 3):                      # 3 = 47 may be 0.6 s early or late everywhere
                s2 = seen.copy()
                for q in range(1, slack + 1): s2[q:] |= seen[:-q]; s2[:-q] |= seen[q:]
                _, ok = reach(s2, s, g, k); w = windows(T, ok[:, s])
                print("%-5s %-3s %.1f s slack: start windows (round: second + length)  %s" % (ent, lab, slack * DT,
                      "  ".join("%d: %.0f+%.0f" % (x // P, x % P, y - x) for x, y in w)))
        # the crossing itself: head of the stairs <-> office
        top = int(np.argmin(np.linalg.norm(pts - np.array(ROOM[0], float), axis=1)))
        for lab, s, g in (("in", top, n), ("out", n, top)):
            _, ok = reach(seen, s, g, k); w = windows(T, ok[:, s])
            print("%-5s crossing %-3s: %s" % (ent, lab, "  ".join("%d: %.0f+%.0f" % (x // P, x % P, y - x) for x, y in w)))
        if "--by" in a:
            for i in range(0, n + 1, 15): print("    ", pts[i].astype(int), "unseen %3d%%" % (100 * (~seen[:, i]).mean()),
                                                {m: int(100 * v[:, i].mean()) for m, v in by.items() if v[:, i].any()})


if __name__ == "__main__": main()
