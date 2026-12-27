"""C1_4: can 47 cross the rocks under Lee Hong's mansion while the dock guard walks his round? No game: the guard's stops
and clock from rr_mansion_patrols.py, the rocks from rr_garden_route.py, the level's own meshes as cover.

    python tools/re/mansion_dock.py [--rocks PATH/rr_garden_route.py] [--look 14] [--slack 0.6]

47 sneaks at 133 cm/s on the rocks, a jump takes 2 s (0.6 s charging, 1.2 s in the air, 0.2 s landing). Seen = in the
guard's 140 x 90 deg view (6 deg margin), within 30 m, nothing of the level between his eyes and 47's head. Two players,
ten starts each, 8 s apart: one who watches the guard and waits where a leg hides him, one who goes without stopping.
"""
import importlib.util, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); sys.path[:0] = [HERE, TOOLS]
import numpy as np
import mansion_route as MR, mansion_sim as MS, rr_mansion_patrols as R

SLACK = int(float(sys.argv[sys.argv.index("--slack") + 1]) / 0.2) if "--slack" in sys.argv else 0      # s he may be early or late
DT = 0.2; GRID = 133.0 * DT; JUMP = (3, 6, 1); REACH = 195.0; HEAD_Y = -640.0; DECK = -580.0
POST = (-1206.0, -577.0, 11603.0)


def inside(poly, p):
    x, z = p[:, 0], p[:, 1]; r = np.zeros(len(p), bool); q = np.array(poly, float)
    for (ax, az), (bx, bz) in zip(q, np.roll(q, -1, 0)):
        c = (az > z) != (bz > z); r[c] ^= x[c] < (bx - ax) * (z[c] - az) / (bz - az) + ax
    return r


def edge_dist(poly, p):
    q = np.array(poly, float); d = np.full(len(p), 1e9)
    for a, b in zip(q, np.roll(q, -1, 0)):
        t = np.clip(((p - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1); d = np.minimum(d, np.linalg.norm(p - a - t[:, None] * (b - a), axis=1))
    return d


def cells(G, poly, y, edge):
    q = np.array(poly, float); lo, hi = q.min(0), q.max(0)
    g = np.array([(x, z) for x in np.arange(lo[0], hi[0], GRID) for z in np.arange(lo[1], hi[1], GRID)])
    ok = inside(poly, g) & (edge_dist(poly, g) > edge)
    for lx, lz in G.LEGS: ok &= (np.maximum(abs(g[:, 0] - lx), abs(g[:, 1] - lz)) > 54)
    return [(x, y, z) for x, z in g[ok]]


class Net:
    """Places to stand (a name each), steps between neighbours, jumps between rocks."""
    def __init__(self, G, sand, web, goal, back):
        self.p = []; self.who = []
        areas = {"sand": sand}; areas.update({k: G.ROCKS["RR_Route_Rock%d" % k][0] for k in sorted({x for e in web for x in e if isinstance(x, int)})})
        for n, poly in areas.items():
            c = cells(G, poly, HEAD_Y, 24.0); self.p += c; self.who += [n] * len(c)
        b = np.array(back, float); c = np.array(self.p)[:, [0, 2]]; w = np.array([n == "sand" for n in self.who] + [False])
        self.back = w & (np.linalg.norm(np.vstack([c, [1e9, 1e9]]) - b, axis=1) < 120)       # where he waits for his moment
        self.p.append(goal); self.who.append("dock"); self.p = np.array(self.p, float); P = self.p[:, [0, 2]]; N = len(P)
        self.step = {1: [], 2: []}; self.jump = []; self.mid = []
        legs = np.array(G.LEGS)
        for i in range(N):
            d = np.linalg.norm(P - P[i], axis=1)
            for j in np.flatnonzero((d > 1) & (d < 1.5 * GRID)):
                if self.who[j] == self.who[i]: self.step[1 if d[j] < 1.1 * GRID else 2].append((i, j))
            for j in np.flatnonzero((d > 60) & (d <= REACH)):
                a, b = self.who[i], self.who[j]
                if a == b or ((a, b) not in web and (b, a) not in web): continue
                q = P[i] + np.linspace(0, 1, 15)[:, None] * (P[j] - P[i])
                if min(np.abs(q[:, None] - legs[None]).max(2).min(), 99) < 50: continue            # a leg in the way
                self.jump.append((i, j)); self.mid.append((self.p[i] + self.p[j]) / 2 + [0, 100, 0])
        self.mid = np.array(self.mid); self.step = {k: np.array(v).reshape(-1, 2) for k, v in self.step.items()}; self.jump = np.array(self.jump).reshape(-1, 2)


def guard(look, late=0.8, secs=640.0):
    """His track with the two looks from the middle `look` s long (the rest goes to the near end)."""
    keep = R.STOPS; walk5 = 5.0; s = [list(x) for x in keep]
    d = 14.0 - look; s[1][0] -= d; s[3][0] -= 0; s[2][0] += d; R.STOPS = [tuple(x) for x in s]      # leaves the middle d s earlier, comes back d s later
    try: return MS.dock(POST, 150.0, secs, DT, late)
    finally: R.STOPS = keep


def best(net, seen, smid, t0, limit):
    """Earliest arrival (time step) of the player who waits and picks his moment; None = not within `limit` steps."""
    N = len(net.p); n = seen.shape[0]; end = min(n - 12, t0 + limit); F = np.zeros((n + 12, N), bool)
    goal = N - 1; back = net.back; c, a, l = JUMP; J = c + a + l
    # free[t, k] tables of a whole jump
    for t in range(t0, end):
        F[t] |= back & ~seen[t]                      # he may still be waiting there
        f = F[t] & ~seen[t]
        F[t + 1] |= f & ~seen[t + 1]
        for k, e in net.step.items():
            if len(e): m = f[e[:, 0]] & ~seen[t + 1, e[:, 1]] & ~seen[t + k, e[:, 1]]; F[t + k, e[m, 1]] = True
        m = f[net.jump[:, 0]]
        if m.any():
            e = net.jump[m]; ok = ~seen[t:t + c, e[:, 0]].any(0) & ~smid[t + c:t + c + a][:, m].any(0) & ~seen[t + c + a:t + J, e[:, 1]].any(0)
            F[t + J, e[ok, 1]] = True
        if F[t, goal]: return t
    return None


def shortest(net):
    """Without looking: the quickest way, [(time step, x, y, z)]."""
    import heapq
    N = len(net.p); adj = [[] for _ in range(N)]
    for k, e in net.step.items():
        for i, j in e: adj[i].append((k, j, None))
    for q, (i, j) in enumerate(net.jump): adj[i].append((sum(JUMP), j, q))
    first = int(np.flatnonzero(net.back)[0])
    D = {first: 0}; prev = {}; h = [(0, first)]
    while h:
        d, i = heapq.heappop(h)
        if d > D[i]: continue
        for c, j, q in adj[i]:
            if d + c < D.get(j, 1e9): D[j] = d + c; prev[j] = (i, q); heapq.heappush(h, (d + c, j))
    i = N - 1; way = [(i, None)]
    while i in prev: i, q = prev[i]; way.append((i, q))
    return D[N - 1], [(i, D[i]) for i, _ in way[::-1]], [(D[prev[i][0]], prev[i][1]) for i, _ in way[::-1] if i in prev and prev[i][1] is not None]


def main():
    o = lambda n, d: type(d)(sys.argv[sys.argv.index(n) + 1]) if n in sys.argv else d
    path = o("--rocks", os.path.join(TOOLS, "rr_garden_route.py")); spec = importlib.util.spec_from_file_location("rr_garden_route", path)
    G = importlib.util.module_from_spec(spec); spec.loader.exec_module(G)
    line = lambda rows: [a for a, b in rows] + [b for a, b in rows[::-1]]
    cases = {"right side -> lift": (line(G.SAND_RIGHT), [("sand", 6)] + [e for e in G.WEB if min(e) >= 6] + [(3, 14), (4, 14), (3, 4), (4, 5), (5, 19), (19, "dock")], (-1045.0, DECK, 12060.0), (560, 9500)),
             "drain -> near end": (line(G.BEACH[16:]), [("sand", 1), (1, 2), (2, "dock")], (-1045.0, DECK, 10990.0), (-1720, 9330))}
    si = MR.Sight(); P = int(R.PERIOD / DT); looks = [o("--look", 14.0)] if "--look" in sys.argv else [14.0, 12.0, 10.0, 8.0, 6.0]
    for name, (sand, web, goal, back) in cases.items():
        net = Net(G, sand, web, goal, back); jumps = len(net.jump); allp = np.vstack([net.p, net.mid]) if jumps else net.p
        print("== %s: %d places to stand, %d jumps" % (name, len(net.p), jumps))
        dur, way, js = shortest(net); si.cache = {}
        print("   without stopping: %.0f s over %s" % (dur * DT, " ".join(str(w) for k, w in enumerate([net.who[i] for i, _ in way]) if k == 0 or w != net.who[way[k - 1][0]])))
        for look in looks:
            rec = [{"t": 5 + i * DT, "g": {"bridge": v}} for i, v in enumerate(guard(look))]; T, s, _ = MR.seen_table(rec, allp, si); raw = s.copy()
            for q in range(1, SLACK + 1): s[q:] |= raw[:-q]; s[:-q] |= raw[q:]
            seen, smid = s[:, :len(net.p)], s[:, len(net.p):]
            starts = [int((80 - 5) / DT) + int(k * P / 10) for k in range(10)]; arr = [best(net, seen, smid, t, int(240 / DT)) for t in starts]
            blind = 0
            for t in starts:
                bad = 0; pos = dict((d, i) for i, d in way); cur = way[0][0]; air = {d + q: j for d, j in js for q in range(JUMP[0], JUMP[0] + JUMP[1])}
                for q in range(dur):
                    cur = pos.get(q, cur); bad += smid[t + q, air[q]] if q in air else seen[t + q, cur]
                blind += bad == 0
            got = [(a - t) * DT for a, t in zip(arr, starts) if a is not None]
            print("   look %2.0f s: watching him %2d of 10 (%s s), without looking %d of 10; where he starts nobody sees him %d %% of the time" % (
                look, len(got), " ".join("%.0f" % g for g in got), blind, 100 * (~seen[:, net.back]).any(1).mean()))


if __name__ == "__main__": main()
