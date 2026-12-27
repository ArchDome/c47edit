"""C1_4 basement: the change of guard at Agent Smith's door on paper (rr_basement_shift.py's own numbers), no game.

    python tools/re/basement_shift.py [--png OUT.png]

Plays one change second by second: where both men are, where they look, when 47 is in view on his way from the niche to the
cell, with and without a coin. Prints the numbers and draws the plan. Guards walk 1.21 m/s, 47 sneaks 1.33 m/s (both
measured earlier). GUESSED, for the game to settle: a turn takes TURN s (he may see either way during it), the door OPEN s,
closing it behind him SHUT s, 47 sets off REACT s after the coin lands.
"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import numpy as np
import basement_sight as BS, coin_throw as CT, levelmap as LM, rr_basement_shift as R

WALK, SNEAK = 121.0, 133.0
TURN, OPEN, SHUT, REACT = 1.2, 1.0, 2.0, 0.5
AIMS, HOLDS = np.arange(270, 316, 3), np.arange(0.15, 0.81, 0.05)     # degrees; s the coin key is held (coin.rs: 5 to 12 m)
WAIT = (2140.0, -500.0, 2175.0)                             # the niche's south-west corner: the only part no man looks into all minute
HIDE = (2130.0, -500.0, 2270.0)                             # its mouth, for the throw
WAY = [HIDE, (2115.0, -500.0, 2325.0), (1890.0, -600.0, 2325.0), (1850.0, -600.0, 2290.0)]      # to the door
INSIDE = [(1850.0, -600.0, 2290.0), (1850.0, -600.0, 2130.0)]
COIN = None                                                 # main() sets it: where the coin is heard, from the middle of what works
VIA_ON = [R.ROUND[3], R.TALK_B]
VIA_OFF = [R.TALK_A, (1380.0, -496.0, 2460.0), R.ROUND[0], (1100.0, -496.0, 2420.0), (950.0, -496.0, 2600.0), R.ROUND[1],
           (1560.0, -496.0, 3100.0), R.ROUND[2], (1560.0, -496.0, 3100.0), (1560.0, -496.0, 2960.0), R.ROUND[3]]


def length(p): return sum(math.dist(a, b) for a, b in zip(p, p[1:]))


def along(p, d):
    for a, b in zip(p, p[1:]):
        n = math.dist(a, b)
        if d < n: return tuple(a[i] + (b[i] - a[i]) * d / n for i in range(3)), BS.az(a, b)
        d -= n
    return p[-1], BS.az(p[-2], p[-1])


def stepped(m, c, t=99.0):
    """Where man m stands t seconds after he set off towards the coin at c (R.STEP, or 70 cm short of it)."""
    d = math.hypot(c[0] - m[0], c[2] - m[2]); s = max(0, min(R.STEP, d - 70, t * WALK)) / d
    return (m[0] + (c[0] - m[0]) * s, m[1], m[2] + (c[2] - m[2]) * s)


def change(coin=None, dt=0.1, after=8.0):
    """[(t, {"A": (place, [yaws]), "B": ...}, phase)] of one change; coin: second it lands (None = none). t = 0: B sets off."""
    AB, BA = BS.az(R.TALK_A, R.TALK_B), BS.az(R.TALK_B, R.TALK_A); say = R.SAY + 0.5
    ta, tb = length([R.POST, R.TALK_A]) / WALK, length(VIA_ON) / WALK; t2 = max(ta, tb) + TURN; t3 = t2 + say; t4 = t3 + say
    look = coin is not None and t2 <= coin < t4
    if look:                                                  # the line on the lips is cut and not said again
        end = coin + R.LOOK + TURN
        t3 = end if coin < t3 else t3; t4 = end + say if coin < t3 or coin >= t3 and t3 == end else end
    out = []; t = 0.0
    while t < t4 + after:
        if t < t2:
            def leg(p, face):
                d = t * WALK; pos, yaw = along(p, d)
                return (pos, [yaw, face] if d >= length(p) else [yaw])
            a, b = leg([R.POST, R.TALK_A], AB), leg(VIA_ON, BA)
        elif t < t4:
            a, b = (R.TALK_A, [AB]), (R.TALK_B, [BA])
            if look and coin <= t < coin + R.LOOK + TURN:
                ca, cb = BS.az(R.TALK_A, COIN), BS.az(R.TALK_B, COIN); mid = coin + TURN <= t < coin + R.LOOK
                a, b = (stepped(R.TALK_A, COIN, t - coin - TURN), [ca] if mid else [AB, ca]), (stepped(R.TALK_B, COIN, t - coin - TURN), [cb] if mid else [BA, cb])
        else:
            pb, yb = along([R.TALK_B, R.POST], (t - t4) * WALK); done = (t - t4) * WALK >= math.dist(R.TALK_B, R.POST)
            b = (pb, [0.0] if done else [yb]); pa, ya = along(VIA_OFF, (t - t4) * WALK); a = (pa, [ya])
        out.append((round(t, 2), {"A": a, "B": b}, 1 if t < t2 else 2 if t < t3 else 3 if t < t4 else 0)); t += dt
    return out, (t2, t3, t4)


def hero(t):
    """47 t seconds after he set off: (place, "way" | "door" | "in" | "shut")."""
    w = length(WAY) / SNEAK; i = length(INSIDE) / SNEAK
    if t < w: return along(WAY, t * SNEAK)[0], "way"
    if t < w + OPEN: return WAY[-1], "door"
    if t < w + OPEN + i: return along(INSIDE, (t - w - OPEN) * SNEAK)[0], "in"
    return INSIDE[-1], "in" if t < w + OPEN + i + SHUT else "shut"


NEED = length(WAY) / SNEAK + OPEN + length(INSIDE) / SNEAK + SHUT


def run(start, coin=None, si=None, sopen=None, margin=0.0):
    """47 leaves the niche at `start`. (first time he is seen or None, by whom, where he was then, nearest a man came in cm)."""
    film, _ = change(coin, after=70.0); near = 1e9
    for t, men, _ in film:
        if t < start: continue
        p, what = hero(t - start)
        if what == "shut": break
        for n, (pos, yaws) in men.items():
            near = min(near, math.dist(pos, p))
            if any((sopen if what in ("door", "in") else si).sees(pos, y, p, margin) for y in yaws): return t, n, what, near
    return None, "", "", near


def report(si, so):
    _, (t2, t3, t4) = change()
    n = {"way": length(WAY) / SNEAK, "need": NEED, "talk": (t2, t4), "round": length(VIA_OFF) / WALK, "spot": t4 + length(VIA_OFF) / WALK}
    print("one change: B sets off 0.0 s, both stand %.1f s, answer %.1f s, over %.1f s; then the round takes %.0f s, back at %.0f s of %.0f (with a coin %.0f)"
          % (t2, t3, t4, n["round"], n["spot"], R.EVERY, n["spot"] + R.LOOK + TURN))
    print("47: niche to door %.1f m = %.1f s; door open, in, door shut: %.1f s in all" % (length(WAY) / 100, n["way"], NEED))
    c = t2 + 2.0; away = (c + TURN, c + R.LOOK); need_from = c + max(REACT, TURN); n["margin"] = away[1] - (need_from + NEED)
    print("coin lands %.1f s: both look away %.1f to %.1f s; 47 sets off %.1f, door shut %.1f: margin %.1f s" % (c, *away, need_from, need_from + NEED, n["margin"]))
    for name, st, co in (("coin in the talk", need_from, c), ("no coin, same moment", need_from, None), ("coin while they walk up (1 s)", 1.0 + TURN, 1.0),
                         ("no coin, as B sets off", 0.0, None), ("no coin, as they part", t4 + 1.0, None), ("coin in the talk, sees 6 degrees more", need_from, c)):
        s = run(st, co, si, so, 6.0 if "6 deg" in name else 0.0)
        print("  %-40s %s, nearest man %.0f cm" % (name, "unseen" if s[0] is None else "SEEN at %.1f s by %s (47: %s)" % (s[0], s[1], s[2]), s[3]))
    good = [round(x, 1) for x in np.arange(0, t4, 0.5) if run(x + TURN, x, si, so)[0] is None]
    free = [round(x, 1) for x in np.arange(0, R.EVERY - 14, 0.5) if run(x, None, si, so)[0] is None]
    n["good"], n["free"] = good, free
    print("  coin landing times that work: %s" % (("%.1f to %.1f s" % (good[0], good[-1])) if good else "none"))
    print("  start times that work without a coin, every half second of the minute: %s" % (free or "none"))
    return n


OTHERS = {"BsmtStairs2": ((2962.0, -400.0, 2644.0), 130.0), "BsmtPowerRoom": ((2207.0, -496.0, 2968.0), 340.0), "the door guard": (R.POST, 0.0)}
WAYS = {"the hallway from the east": [(2650, -400, 2350), (2480, -400, 2350), (2380, -500, 2350), (2200, -500, 2350), HIDE],
        "Corridor01 from the north": [(2700, -400, 3300), (2650, -400, 2900), (2650, -400, 2350)],
        "the stairs from the hall room": [(3700, -300, 2050), (3650, -400, 1850), (3100, -400, 1850), (3100, -400, 2300), (3000, -400, 2600), (2800, -400, 2650), (2650, -400, 2350)]}


def ways(si):
    """Which standing man sees 47 on his way to the niche (facings from the level data, turned by 180 degrees: levelmap.py)."""
    for n, w in WAYS.items():
        L = length(w); hit = {}
        for d in np.arange(0, L, 25.0):
            p = along(w, d)[0]
            for m, (pos, yaw) in OTHERS.items():
                if si.sees(pos, yaw, p): hit.setdefault(m, []).append(d / 100)
        print("  %-30s %.0f m: %s" % (n, L / 100, "; ".join("%s sees him from %.1f to %.1f m" % (m, v[0], v[-1]) for m, v in hit.items()) or "nobody sees him"))


CLEAR = 35.0                                                # cm a coin must pass beside a man (coin-shop: whether a man stops it is not known)


def throws(si, so, tris, at=HIDE):
    """(flights, marks): for every aim and hold a mark. # = works: neither man sees 47 at `at` (nor 20 cm round it) as he turns to where the
    coin is heard, nor any point of 47's way in once he has walked his steps, 5 degrees to spare; h = seen as they turn; s = seen on the way;
    b = the coin comes within CLEAR of a man; . = nobody hears it where it matters."""
    fl = CT.flights(tris, at, AIMS, [CT.far(h) for h in HOLDS]); way = [at] + WAY[1:]
    pts = [along(way, d)[0] for d in np.arange(0, length(way) + 1, 30.0)]; ins = [along(INSIDE, d)[0] for d in np.arange(0, length(INSIDE) + 1, 40.0)]
    ring = [(at[0] + u, at[1], at[2] + w) for u, w in ((0, 0), (20, 0), (-20, 0), (0, 20), (0, -20))]; men = (R.TALK_A, R.TALK_B)
    def mark(i, j):
        c = fl["heard"][i, j]
        if np.isnan(c[0]) or max(math.dist(m, c) for m in men) > 1500: return "."
        p = fl["path"][:, i, j]
        if any((np.hypot(p[:, 0] - m[0], p[:, 2] - m[2])[p[:, 1] < m[1] + 185] < CLEAR).any() for m in men): return "b"
        if any(si.sees(m, BS.az(m, c), q, 5.0) for m in men for q in ring): return "h"
        return "s" if any(s.sees(stepped(m, c), BS.az(m, c), q, 5.0) for m in men for s, v in ((si, pts), (so, ins)) for q in v) else "#"
    return fl, [[mark(i, j) for j in range(len(HOLDS))] for i in range(len(AIMS))]


def block(marks):
    """The best unbroken block of throws that work: (degrees, seconds of hold, aim from, to, hold from, to); at least 0.15 s if there is one."""
    best = (0, 0, 0, 0, 0, 0, 0)
    for a in range(len(HOLDS)):
        for b in range(a + 1, len(HOLDS)):
            run = 0
            for i, row in enumerate(marks):
                run = run + 1 if all(x == "#" for x in row[a:b + 1]) else 0
                if run > 1 and b - a >= 3: best = max(best, ((run - 1) * (b - a), (run - 1) * 3, HOLDS[b] - HOLDS[a], AIMS[i - run + 1], AIMS[i], HOLDS[a], HOLDS[b]))
    return best[1:]


def main():
    lo, hi = (400, -650, 1700), (4000, -100, 3600); si, so = BS.Sight(lo, hi), BS.Sight(lo, hi, open_doors=("Torture01/Dooor05_00",))
    global COIN
    tr, _, _ = LM.triangles(si.lev); k = np.all(tr.max(1) >= [850, -660, 1950], 1) & np.all(tr.min(1) <= [2500, -150, 3300], 1) & ~si.lev.tri_helper; tris = tr[k]
    fl, marks = throws(si, so, tris); bl = block(marks); i = int(np.abs(AIMS - (bl[2] + bl[3]) / 2).argmin()); j = int(np.abs(HOLDS - (bl[4] + bl[5]) / 2).argmin()); COIN = tuple(fl["heard"][i, j])
    for n, m, y in (("door guard at the door", R.POST, 0.0), ("B at the talk", R.TALK_B, BS.az(R.TALK_B, R.TALK_A)), ("A at the talk", R.TALK_A, BS.az(R.TALK_A, R.TALK_B)),
                    ("B after the coin", R.TALK_B, BS.az(R.TALK_B, COIN)), ("A after the coin", R.TALK_A, BS.az(R.TALK_A, COIN))):
        print("%-24s looks %3.0f:" % (n, y), {k: bool(si.sees(m, y, p)) for k, p in (("niche", HIDE), ("hallway", WAY[1]), ("door", WAY[-1]), ("steps east", (2450, -440, 2350)))})
    n = report(si, so); ways(si); n["coin"], n["block"], n["marks"], n["path"] = COIN, bl, marks, fl["path"][:, i, j]
    print("coin from the niche's mouth, aim %d, key held %.2f s: heard at (%.0f, %.0f) after %.2f s" % (AIMS[i], HOLDS[j], COIN[0], COIN[2], fl["when"][i, j]))
    print("hold (s)  " + " ".join("%.2f" % h for h in HOLDS))
    for a, row in zip(AIMS, marks): print("aim %d      " % a + "    ".join(row))
    for at in (HIDE, (2145, -500, 2270), (2130, -500, 2290), (2145, -500, 2290), (2115, -500, 2315), (2130, -500, 2250)):
        print("  best block from %s: %d degrees x %.2f s (aim %d to %d, held %.2f to %.2f s)" % ((at[::2],) + block(throws(si, so, tris, at)[1])))
    film, (t2, t3, t4) = change(after=45.0)
    for place, h in (("the mouth", HIDE), ("the back of the niche", WAIT)):
        ring = [(h[0] + u, h[1], h[2] + w) for u, w in ((0, 0), (20, 0), (-20, 0), (0, 20), (0, -20))]; bad = {}
        for t, men, ph in film:
            for who, (pos, yaws) in men.items():
                if any(si.sees(pos, y, q, 5.0) for y in yaws for q in ring): bad.setdefault((who, ph), []).append(t)
        print("47 standing in %s, 20 cm and 5 degrees to spare, a whole change without a coin (talk %.1f to %.1f s): %s" % (place, t2, t4, {k: (v[0], v[-1]) for k, v in bad.items()} or "never seen"))
    ring = [HIDE]
    for who, m, y in (("the door guard at his post", R.POST, 0.0), ("B waiting", R.ROUND[3], 205.0)): print("  %s sees the mouth: %s; is %.0f cm away" % (who, any(si.sees(m, y, q, 5.0) for q in ring), math.dist(m, HIDE)))
    if "--png" in sys.argv:
        import basement_plan; basement_plan.draw(sys.argv[sys.argv.index("--png") + 1], si, n)


if __name__ == "__main__": main()
