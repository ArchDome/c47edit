"""C1_4: the guards' rounds as the table in rr_mansion_patrols.py plans them, without the game.

    python tools/re/mansion_sim.py STOCK.json OUT.json [--secs 640] [--late 1.0]

Writes a recording like mansion_watch.py's: every man of the table walks his way at 1.21 m/s in straight lines, `late`
seconds after his time on average (an idle movement has to end first); everybody else, Lee Hong included, is looped
from the stock recording. For trying a table before a game run; the game run decides.
"""
import json, math, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); sys.path.insert(0, TOOLS)
import rr_mansion_patrols as R
WALK = 121.0; LEE = 35.4


def leg(path, t):
    """Position and heading t seconds into a walk along path (None = arrived)."""
    d = t * WALK
    for a, b in zip(path, path[1:]):
        n = math.dist(a, b)
        if d < n: return [a[i] + (b[i] - a[i]) * d / n for i in range(3)], math.degrees(math.atan2(b[0] - a[0], b[2] - a[2]))
        d -= n
    return None


def man(name, post, yaw, secs, dt, late):
    leave, back, way, _ = R.rounds()[name]; P = R.PERIOD; rnd = random.Random(name); out = []; at = 0; t = 5.0; walk = None; hold = 0
    pos, face = list(post), yaw; path = [post] + list(way)
    if name == "PanicStairs": path = [post, (-460, 340, 11440), (-460, 100, 11960)] + list(way)     # the pathfinder's way down
    if name == "HQStairsUp": path = [post, (470, 700, 11460)] + list(way)
    if name == "LivingRoom": path = [post, (270, 700, 11830)] + list(way)
    while t < secs:
        p = t % P; go = int((p >= leave or p < back) if leave > back else leave <= p < back)
        if walk is None and go != at:
            if not hold: hold = t + rnd.random() * 2 * late
            if t >= hold: walk = (t, path if go else path[::-1], go); hold = 0
        if walk:
            w = leg(walk[1], t - walk[0])
            if w: pos, face = w
            else:
                pos = list(walk[1][-1]); at = walk[2]; walk = None
                if at == 0: face = yaw
        out.append([round(x, 1) for x in pos] + [round(face, 1), "sim"]); t += dt
    return out


def dock(post, yaw, secs, dt, late):
    """The dock guard: STOPS by the clock."""
    P = R.PERIOD; order = sorted((s[0], k) for k, s in enumerate(R.STOPS)); out = []; at = -1; pos, face = list(post), yaw; t = 5.0; walk = None; due = None
    while t < secs:
        p = t % P; go = ([k for a, k in order if p >= a] or [order[-1][1]])[-1]
        if walk is None and go != at:
            due = t + late if due is None else due
            if t >= due: walk = (t, [tuple(pos), R.STOPS[go][1], R.STOPS[go][2]], go); due = None
        if walk:
            w = leg(walk[1], t - walk[0])
            if w: pos, face = w
            else: pos = list(walk[1][-1]); at = walk[2]; walk = None
        out.append([round(x, 1) for x in pos] + [round(face, 1), "sim"]); t += dt
    return out


def main():
    a = sys.argv; opt = lambda n, d: float(a[a.index(n) + 1]) if n in a else d
    st = json.load(open(a[1])); secs = opt("--secs", 640); dt = 0.2; late = opt("--late", 1.0)
    first = st[10]["g"]; n = int((secs - 5) / dt) + 1; g = {}
    for k in first:
        key = [x for x in R.rounds() if x in "RedDragonMemberTriadHQ" + k]; assert len(key) < 2, (k, key)
        if k in R.DOCK: g[k] = dock(first[k][:3], first[k][3], secs, dt, late)
        elif key: g[k] = man(key[0], first[k][:3], first[k][3], secs, dt, late)
        else:
            loop = int((2 * LEE if k == "LeeHong" else 140) / dt); g[k] = [st[i % loop]["g"][k] for i in range(n)]
    m = min(len(v) for v in g.values())
    json.dump([{"t": round(5 + i * dt, 2), "g": {k: v[i] for k, v in g.items()}} for i in range(m)], open(a[2], "w"))


if __name__ == "__main__": main()
