"""C1_4 basement: the whole way in and out past men who walk (rr_basement_shift.py, switch basement_way), second by second, no game.

    python tools/re/basement_route.py

Four stretches, each between two places nobody looks into: hall -> stairs, stairs -> the niche by Smith's door, and after Smith is
gone cell -> stairs, stairs -> hall. For each the seconds of the minute in which 47 can set off and is seen by nobody (5 degrees to spare).
t = 0: the second man sets off to relieve the door guard (scene float RR_ShNext). Standing men, the two of the change, the two
with a small round and the prison side's patrol (at any moment of his own round).
"""
import heapq, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import numpy as np
import basement_shift as P, basement_sight as BS, basement_way as BW, levelmap as LM, rr_basement_shift as R

DT, SPARE = 0.25, 5.0
HALL, DOOR, STAIRS = (3450., 0., 2230.), (3490., 0., 2530.), (3620., -160., 2220.)       # hall by the east wall; the door; hidden on the stairs
STAND = [("PowerRoom", (2207., -496., 2968.), 340.), ("Laundry1", (2462., -297., 4755.), 110.), ("Laundry2", (2097., -297., 4602.), 60.),
         ("HallRCorr5", (2701., 10., 2540.), 180.), ("StrgSafe", (4070., 0., 1892.), 70.)]
PTRL1 = [(804., -400., 3651.), (-1475., -400., 2859.)]


def answer(gone=False):
    """s after the second man sets off: the answer of the code phrase is over (what 47 listens for)."""
    keep = R.POST; R.POST = R.EMPTY if gone else keep
    try: return P.change()[1][2]
    finally: R.POST = keep


def small_round(post, yaw, via, look, leave, stand, over):
    """[(place, [yaws])] for every DT of the minute: he leaves his post `leave` s after the answer, walks via.., looks `look` for `stand` s, walks back."""
    out = P.length([post] + via) / P.WALK; f = []
    for k in range(int(R.EVERY / DT)):
        t = (k * DT - over - leave) % R.EVERY
        if t < out: p, y = P.along([post] + via, t * P.WALK); ys = [y, yaw] if t < P.TURN else [y]
        elif t < out + stand: p = via[-1]; ys = [P.along([post] + via, 1e9)[1], look] if t < out + P.TURN else [look]
        elif t < 2 * out + stand: u = t - out - stand; p, y = P.along(via[::-1] + [post], u * P.WALK); ys = [look, y] if u < P.TURN else [y]
        else: p = post; ys = [P.along(via[::-1] + [post], 1e9)[1], yaw] if t < 2 * out + stand + P.TURN else [yaw]
        f.append((p, ys))
    return f


def pair(gone, empty=None):
    """The two men of the change over a minute; gone: Smith is away, the man on duty stands at `empty` instead of the door."""
    keep = R.POST; R.POST = empty if gone else keep
    try: film, _ = P.change(after=70.0)
    finally: R.POST = keep
    n = round(DT / 0.1, 6); res = {"A": [], "B": []}
    for k in range(int(R.EVERY / DT)):
        _, men, _ = film[int(round(k * n))]
        for w in "AB":
            p, ys = men[w]
            if w == "A" and math.dist(p, R.ROUND[3]) < 5 and k * DT > 20: ys = [R.REST_YAW]
            res[w].append((p, ys))
    return res


class Route:
    def __init__(self):
        self.lev, self.N, self.adj = BW.build(); self.Z = BW.zone(self.lev, self.N); self.si = BS.Sight(BW.LO, BW.HI)
        self.so = BS.Sight(BW.LO, BW.HI, open_doors=("Dooor01_00", "Torture01/Dooor05_00")); self.memo = {}
    def way(self, *stops, avoid=(), clear=0.0):
        out = []
        for a, b in zip(stops, stops[1:]):
            i, g = (int(np.linalg.norm(self.N - np.array(x), axis=1).argmin()) for x in (a, b)); D = {i: 0.}; pv = {}; q = [(0., i)]
            while q:
                d, i = heapq.heappop(q)
                if i == g: break
                if d > D[i]: continue
                for j in self.adj.get(i, ()):
                    if any(math.hypot(self.N[j][0] - x, self.N[j][2] - z) < r and abs(self.N[j][1] - y) < 100 for (x, y, z), r in avoid): continue
                    n = d + float(np.linalg.norm(self.N[i] - self.N[j])) * (1.0 + clear * (8 - min(8, len(self.adj.get(j, ())))) / 8)     # clear: keep off the walls (a walker is 60 cm wide)
                    if n < D.get(j, 9e9): D[j] = n; pv[j] = i; heapq.heappush(q, (n, j))
            if g not in D: raise ValueError("no way %s to %s" % (a, b))
            w = [g]
            while w[-1] in pv: w.append(pv[w[-1]])
            out += [tuple(self.N[k]) for k in w[::-1]][1 if out else 0:]
        return out
    def steps(self, way, door_at=None, wait=P.OPEN):
        """47's place every DT, (place, a door is open): sneaking, with `wait` s at the door."""
        w, out, d = P.length(way), [], 0.0; at = None
        if door_at is not None: at = min(np.arange(0, w, 10.), key=lambda x: math.dist(P.along(way, x)[0], door_at))
        stood = 0.0
        while d < w:
            open_ = at is not None and d >= at - 1 and d < at + 1.5 * P.SNEAK + 100
            out.append((P.along(way, d)[0], open_))
            if at is not None and d >= at and stood < wait: stood += DT; continue
            d += P.SNEAK * DT
        return out + [(way[-1], False)]
    def seen(self, men, p, open_):
        """Which man's views (place, yaws) show him at p."""
        q = np.array(p, float)
        for pos, ys in men:
            key = (tuple(np.round(pos)), tuple(np.round(ys)), tuple(np.round(q)), open_)
            if key not in self.memo: self.memo[key] = any((self.so if open_ else self.si).sees(pos, y, p, SPARE) for y in ys)
            if self.memo[key]: return True
        return False
    def zone(self, p): return bool(self.Z[int(np.linalg.norm(self.N - np.array(p), axis=1).argmin())])
    def starts(self, steps, films, box=None):
        """Every DT of the minute: None = unseen all the way, or (who, step) of the first time he is seen. Outside the forbidden zones the suit is
        allowed; box (centre, half sizes): the hall guard's warning box counts as one."""
        n = int(R.EVERY / DT); need = [self.zone(p) or (box is not None and abs(p[0] - box[0]) < box[2] and abs(p[2] - box[1]) < box[3] and p[1] > -60) for p, o in steps]; res = []
        for s in range(n):
            hit = None
            for k, (p, o) in enumerate(steps):
                if not need[k]: continue
                for who, f in films.items():
                    if self.seen([f[(s + k) % n]], p, o): hit = (who, k); break
                if hit: break
            res.append(hit)
        return res


def windows(res):
    """[(from s, length s)] of the unbroken runs of None, over the end of the minute too."""
    ok = [r is None for r in res]; n = len(ok)
    if all(ok): return [(0.0, R.EVERY)]
    out = []; s0 = next(i for i in range(n) if not ok[i]); run = 0
    for k in range(1, n + 1):
        i = (s0 + k) % n
        if ok[i]: run += 1
        elif run: out.append((((i - run) % n) * DT, run * DT)); run = 0
    return sorted(out, key=lambda x: -x[1])


HALLBOX = (3378., 2565., 160., 120.)


def tell(name, res, over):
    who = {}
    for r in res:
        if r: who[r[0]] = who.get(r[0], 0) + 1
    print("%-26s can set off %s; else first seen by %s" % (name, " or ".join("%.1f to %.1f s after the answer" % ((a - over + 3) % R.EVERY - 3, (a - over + 3) % R.EVERY - 3 + n) for a, n in windows(res)[:2]) or "never", who or "nobody"), flush=True)


def patrol(rt, steps):
    """Can the prison side's patrol see any of it, from anywhere on his round, going either way?"""
    y = BS.az(*PTRL1); men = [(P.along(PTRL1, d)[0], [y, (y + 180) % 360]) for d in np.arange(0, P.length(PTRL1), 100.)]
    return sorted({(round(m[0][0]), round(m[0][2])) for m in men for p, o in steps[::2] if rt.zone(p) and rt.seen([m], p, o)})


def films(gone=False, stairs=True, hall=True):
    n = int(R.EVERY / DT); f = {w: [(p, [y])] * n for w, p, y in STAND}; f.update(pair(gone, R.EMPTY))
    f["Stairs2"] = small_round(*R.WAY_STAIRS, answer(gone)) if stairs else [(R.WAY_STAIRS[0], [R.WAY_STAIRS[1]])] * n
    f["HallStrs2"] = small_round(*R.WAY_HALL, answer(gone)) if hall else [(R.WAY_HALL[0], [R.WAY_HALL[1]])] * n
    return f


def stretches(rt):
    cell = (1850., -600., 2130.); down = rt.way(HALL, DOOR, STAIRS); in_ = rt.way(STAIRS, P.WAIT); out = rt.way(cell, STAIRS); up = rt.way(STAIRS, DOOR, HALL)
    return {"hall -> stairs": (rt.steps(down, DOOR), False), "stairs -> niche": (rt.steps(in_), False),
            "cell -> stairs": (rt.steps(out, (1850., -600., 2260.)), True), "stairs -> hall": (rt.steps(up, DOOR), True)}


def main():
    rt = Route(); st = stretches(rt)
    for label, kw in (("as it was (they stand)", dict(stairs=False, hall=False)), ("with the small rounds", {})):
        print("\n" + label)
        for name, (s, gone) in st.items(): tell("%s %.0f s" % (name, len(s) * DT), rt.starts(s, films(gone, **kw), HALLBOX), answer(gone))
    print("\npatrol Ptrl1 sees 47 on the way from:", {n: patrol(rt, s) or "nowhere" for n, (s, _) in st.items()})


if __name__ == "__main__": main()
