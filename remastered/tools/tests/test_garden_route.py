"""Automated headless test: C1_4's rocks under Lee Hong's mansion (switch garden_route, tools/rr_garden_route.py; owner
2026-12-25): from the garden's drain and from the right of the front door to his dock. Also the invisible walls on the far right
of the entrance (tools/rr_water_walls.py HQ_KEEP).

data   (no game) the clean level with both edits, saved and read again: every new object once, a second apply adds nothing;
       NoWalk_01 / 21 where the game had them, 02 (the way down on the right) and the drain side 10 km down; every jump
       of the web 80-97 cm, no other two rocks closer; no start or way point in or against an invisible wall that is still there;
       the new room boxes clear of every other room's things; the legs in the code are the level's; no rock in the lift, the dock or the
       basement lift's shaft; no spot 47 or the camera reaches there lies outside every room box of the outside room; all
       three routes can be planned; the forbidden boxes cover every rock, the dock and the pier and nothing of the sand, slope,
       bridge, lift, shaft or basement, and are hooked up like the level's own; how much of each rock is hidden from the dock guard's three spots (printed).
drain  47 starts on the drain's floor and gets over rocks 1-5 and 19 to the dock's deck in front of the lift with the walk, run, mouse and jump keys only. Never below the
       sea, health untouched, his room is never ROOT (= nothing drawn), and the picture is never empty at the stops.
right  the same from the front path right of the bridge: down the slope, sand, rocks 6 7 8 11 12 15 16 17 18 19, up in front of the lift.
right4 the same to rock 4: 6 7 8 11 12 13 14 4.
hops   (--gaps 5-4,3-4: only these) a tour over all 24 rocks that uses every gap of the web in both directions, with walks between: every jump lands, he never
       sinks into a rock and never gets stuck (PLACED only once, on rock 1).
stones he walks off his rock onto each of the small low stones: he stands there or drowns, and from a stone he can jump up again.
cliff  down the far right-hand cliff (put past the wall): his room stays the outside room down to the sea.
wall   walking at the sea on the far right of the entrance from four spots: he stays up there.
seen   (47 visible, god, unarmed, the dock guard at his stock post, no rounds) in his suit on a rock in the guard's view: he attacks,
       as on the deck (the control; also in the stock game); behind a leg and on the drain's sand in his view: nobody does
       anything and the flag HitmanNotAllowedHere is 1 / 0; on the same rock in a Red Dragon's clothes: nothing.
stairs down the sewer stairs nearest to the new room box on the right cliff: always drawn, never the outside room.
water  the sea drowns him: off rock 2 (nothing under it), over the corridor's roof, and off the drain beach's east end and off the
       cliff's foot at x -200, where the storeroom's solid roof lies 3 m under the surface (he stood on it alive; dr_sea.rs) -
       these two after four different waits each, as the plain rule looked away for a moment every 0.4 s. In the basement he lives.
save   (the built level, from the menu) F5 on the beach and on a rock, walk off, F9: back on the spot, standing. And F5 on the
       dock's near end, forbidden only since garden_route, with the flag HitmanNotAllowedHere as the old level had it (0): after
       F9 it is 1. Twice: the flag not in the save (the usual old save) and 0 in it (its session began with a load on the dock;
       saves.rs scene_restore leaves the box's 1 alone, tasks/notes/garden-route.md).
`--stock` = the level without garden_route and with the walls as before 2026-12-25 (expected FAIL).   `--shots` keeps pictures in
test-results/garden_route.   A clip of a drive: tools/re/clip_garden_route.py.   usage: python test_garden_route.py [--stock] [--shots] [data drain right right4 cliff wall seen stairs water save]
"""
import math, os, shutil, struct, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
for p in (os.path.join(TOOLS, "re"), TOOLS, HERE): sys.path.insert(0, p)
import numpy as np
import headless, testcopy, rr_garden_route as G, rr_water_walls as W
import c47spk as S
from test_fp_jitter import plugin_set
from test_jump import alt, u32
from pe_util import Bin
from test_water_walls import place

RUN_ALONE = True                                             # (the save part uses the saves folder)
STOCK = "--stock" in sys.argv; SHOTS = "--shots" in sys.argv
MUTATE = [("const", "STOCK", True)]
FRESH = os.path.join(os.path.dirname(TOOLS), "Hitman Codename 47 GOG FRESH", "C1_HongKong", "C1_4.zip")
INSTALLED = os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")
OUT = os.path.join(TOOLS, "test-results", "garden_route")
PARTS = ("data", "drain", "right", "right4", "hops", "moving", "stones", "cliff", "wall", "seen", "stairs", "water", "save")
WANT = [a for a in sys.argv[1:] if a in PARTS] or list(PARTS)
SUNK = -760.0                                                # his position's height when he is in the water for good
DRAIN = (-3500.0, -640.0, 9090.0)
RIGHT = (230.0, 40.0, 9060.0)                                # the front path, left of NoWalk_01 (x 280..2369, z 8434..9120), before the bridge
SAND = [("walk", -3500, 9150), ("jump", -3500, 9335), ("walk", -3380, 9440), ("walk", -2950, 9430), ("walk", -2700, 9300),
        ("walk", -2200, 9310), ("walk", -1880, 9275), ("walk", -1720, 9410), ("walk", -1560, 9600), ("walk", -1340, 9730),
        ("walk", -1215, 9945), ("walk", -1090, 10180), ("walk", -900, 10330), ("walk", -815, 10450)]      # the drain's beach
SLOPE = [("walk", 235, 9180), ("walk", 425, 9190), ("walk", 440, 9400), ("walk", 430, 9640), ("walk", 385, 9850), ("walk", 370, 10020), ("walk", 375, 10085)]
ROUTES = {"drain": (DRAIN, 90.0, SAND, [1, 2, 3, 4, 5, 19], (-1045.0, 12035.0)),
          "right": (RIGHT, 90.0, SLOPE, [6, 7, 8, 11, 12, 15, 16, 17, 18, 19], (-1045.0, 12035.0)),
          "right4": (RIGHT, 90.0, SLOPE, [6, 7, 8, 11, 12, 13, 14, 4], None)}
# the dock guard's stops and where he looks there (0 = +z, 90 = +x), rr_mansion_patrols.py STOPS
GUARD = {"centre": (-1070.0, 11600.0), "near end": (-1122.0, 10988.0), "lift end": (-1160.0, 11900.0)}
LOOKS = {"centre": 90.0, "near end": 225.0, "lift end": 270.0}
try: import rr_mansion_patrols as MP                          # his clock, once both branches are together
except ImportError: MP = None
SHAFT = [(-570.0, 12465.0), (-340.0, 12465.0), (-340.0, 12710.0), (-570.0, 12710.0)]
ROCK = (-700.0, -560.0, 11000.0); BEACH = (-2200.0, -580.0, 9310.0)
NEAR_END = (-1040.0, -560.0, 11020.0)                        # the dock south of the level's own forbidden box (z 11102)
WALLS = ((1300.0, 8300.0), (1900.0, 8300.0), (2500.0, 8300.0), (3300.0, 8300.0))     # the wall part's starts, x / z
ROOF = {"off the beach's east end": ((-600.0, -590.0, 10330.0), 90.0), "off the cliff's foot": ((-200.0, -590.0, 10060.0), 90.0)}
WAITS = (0, 4, 8, 11)                                        # frames (33 ms) he stands before the step: the plain rule's window is 12
STAIRS = [(800, 8000), (950, 8050), (1100, 8050), (1100, 7700), (950, 7700), (800, 7700)]    # SewerStairs_01#2, y -400 down to -600

MEMBER = "Scripts/C1_HongKong/C1_4_TriadLeaderGuard.sdl"

def built():
    """The install's C1_4 with the rocks and rounds in it (what the player gets), or None: then a copy of the clean level is made."""
    if STOCK or "--clean" in sys.argv or not os.path.exists(INSTALLED): return None
    return INSTALLED if any(o.name == "RR_Route_Rock1" for o in S.Level(INSTALLED).objects) and b"iRRAt" in zipfile.ZipFile(INSTALLED).read(MEMBER) else None

def build(p, rounds=True, dress=False, clean=False):
    src = None if clean else built()
    if src:
        s = zipfile.ZipFile(src).read(MEMBER) if rounds else zipfile.ZipFile(FRESH).read(MEMBER)
        if dress: s = in_dress(s)
        if rounds and not dress: shutil.copy2(src, p)
        else: testcopy.make(src, p, drop=(os.path.basename(MEMBER),), scripts={MEMBER: s})
        return
    lv = S.Level(FRESH)
    if STOCK: W.HQ_KEEP = {"NoWalk_13", "NoWalk_19", "NoWalk_20"}
    W.apply(lv, "C1_4"); W.clear_water(lv, "C1_4")
    if not STOCK: G.apply(lv, "C1_4")
    lv.dirty.add(lv.objects[0]); lv.save(p)
    s = zipfile.ZipFile(p).read(MEMBER)
    if rounds and MP: s = MP.patch(zipfile.ZipFile(FRESH).read)[MEMBER]
    if dress: s = in_dress(s)
    if dress or (rounds and MP): testcopy.make(p, p, drop=(os.path.basename(MEMBER),), scripts={MEMBER: s})

def in_dress(s):
    """Test only: his guards see 47 in a Red Dragon's clothes."""
    line = b"string szSuit = TrackLinkObj.GetSuit(iRefHitman);"; assert s.count(line) >= 1
    return s.replace(line, b'string szSuit = "RedDragon_Test";')

# ---------------------------------------------------------------- data
def seg_gap(P, Q):
    """Shortest way between two outlines (closed, x / z)."""
    def d(p, a, b):
        t = np.clip(np.dot(p - a, b - a) / max(1e-9, np.dot(b - a, b - a)), 0, 1); return float(np.hypot(*(p - a - t * (b - a))))
    P, Q = np.array(P, float), np.array(Q, float)
    return min([d(p, Q[i], Q[(i + 1) % len(Q)]) for p in P for i in range(len(Q))] +
               [d(q, P[i], P[(i + 1) % len(P)]) for q in Q for i in range(len(P))])

def square(x, z, h=30.0): return [(x - h, z - h), (x + h, z - h), (x + h, z + h), (x - h, z + h)]

def depth(poly, pts):
    """How far inside the outline each point lies (cm, minus = outside)."""
    P = np.array(poly, float); Q = np.roll(P, -1, 0); pts = np.atleast_2d(np.array(pts, float)); d = Q - P
    t = np.clip(((pts[:, None] - P) * d).sum(2) / (d * d).sum(1), 0, 1); e = pts[:, None] - P - t[..., None] * d
    up = (P[:, 1] > pts[:, 1, None]) != (Q[:, 1] > pts[:, 1, None])
    with np.errstate(all="ignore"): x = P[:, 0] + (pts[:, 1, None] - P[:, 1]) * d[:, 0] / d[:, 1]
    odd = (up & (pts[:, 0, None] < x)).sum(1) % 2 == 1
    return np.where(odd, 1, -1) * np.hypot(e[..., 0], e[..., 1]).min(1)

def standing(n, edge=28.0, leg=26.0, step=6.0):
    """The spots of rock n where 47 can stand: `edge` cm from its rim and `leg` cm from a mansion leg (he is moved as a box 40 cm wide)."""
    o = np.array(G.ROCKS["RR_Route_Rock%d" % n][0]); a, b = o.min(0), o.max(0)
    p = np.array([(x, z) for x in np.arange(a[0], b[0], step) for z in np.arange(a[1], b[1], step)]); p = p[depth(o, p) >= edge]
    for l in G.LEGS: p = p[depth(square(*l), p) <= -leg]
    return p

def clear(a, b, gap=24.0):
    """No mansion leg nearer than `gap` to the straight way from a to b."""
    q = np.array(a) + np.linspace(0, 1, 25)[:, None] * (np.array(b) - np.array(a)); return all(depth(square(*l), q).max() < -gap for l in G.LEGS)

def way(spots, a, b):
    """The corners of a short way over the spots from a to b, round the legs: with more room to them where the rock has it."""
    for gap in (42.0, 34.0, 24.0):
        w = _way(spots, a, b, gap)
        if w: return w

def _way(spots, a, b, gap):
    import heapq
    if clear(a, b, gap): return [b]
    P = np.array(spots); wide = np.all([depth(square(*l), P) <= -gap for l in G.LEGS], axis=0) | (np.hypot(*(P - a).T) < 30) | (np.hypot(*(P - b).T) < 30); P = P[wide]
    if not len(P): return None
    s = int(np.hypot(*(P - a).T).argmin()); t = int(np.hypot(*(P - b).T).argmin()); best = {s: 0.0}; prev = {}; q = [(0.0, s)]
    while q:
        c, i = heapq.heappop(q)
        if i == t: break
        if c > best[i]: continue
        d = np.hypot(*(P - P[i]).T)
        for j in np.where((d > 0) & (d < 9))[0]:
            n = c + float(d[j])
            if n < best.get(int(j), 1e9): best[int(j)] = n; prev[int(j)] = i; heapq.heappush(q, (n, int(j)))
    if t not in best: return None
    line = [t]
    while line[-1] != s: line.append(prev[line[-1]])
    line = [tuple(P[i]) for i in line[::-1]] + [b]; out = []; i = 0
    while i < len(line) - 1:                                 # as far along as he can go straight
        j = max([k for k in range(i + 1, len(line)) if clear(line[i], line[k], gap)] or [i + 1]); out.append(line[j]); i = j
    return out

def hop(A, B):
    """(take-off spot, landing spot) between two sets of spots: short, straight, 85 cm from the middle of every leg where
    that can be had (nearer, his shoulder catches the leg and the jump is over: 5 -> 4 at 56 cm, 63 cm once 15 -> 12: seen in the game); or None."""
    d = np.hypot(A[:, None, 0] - B[None, :, 0], A[:, None, 1] - B[None, :, 1]); ii, jj = np.where(d <= max(200.0, d.min() + 15)); d = d[ii, jj]
    D = B[jj] - A[ii]; m = np.full(len(ii), 1e9)
    for l in G.LEGS:
        t = np.clip(((np.array(l) - A[ii]) * D).sum(1) / np.maximum(d * d, 1e-9), 0, 1); m = np.minimum(m, np.hypot(*(A[ii] + t[:, None] * D - np.array(l)).T))
    for k in np.argsort(d + 3.0 * np.maximum(0.0, 85.0 - m))[:4000:7]:
        if clear(A[ii[k]], B[jj[k]]): return tuple(A[ii[k]]), tuple(B[jj[k]])
    return None

def plan(name):
    """[(walk / jump, x, z)] of a whole route, or None. Lands 14 cm further in than he has to."""
    start, deg, first, rocks, dock = ROUTES[name]; steps = list(first); at = first[-1][1:]; here = None
    for n, nxt in zip(rocks, rocks[1:] + [None]):
        S = standing(n); land = standing(n, edge=40.0)
        if here is None: j = hop(np.array([at], float), land)
        else: j = hop(here, land)
        if j is None: return None
        if here is not None:
            w = way(here, at, j[0])
            if w is None: return None
            steps += [("walk",) + tuple(p) for p in w]
        steps.append(("jump",) + j[1]); at = j[1]; here = S
    if dock:
        j = hop(here, np.array([(dock[0], z) for z in np.arange(dock[1] - 25, dock[1] + 26, 5.0)])); w = way(here, at, j[0]) if j else None
        if w is None: return None
        steps += [("walk",) + tuple(p) for p in w] + [("jump",) + j[1]]
    return [(h, round(float(x)), round(float(z))) for h, x, z in steps]

def hidden(spots, eye):
    """For each spot: a leg (or the basement lift's shaft) between the eye and 47's middle and 22 cm to either side of it."""
    things = [square(*l) for l in G.LEGS] + [SHAFT]; e = np.array(eye); out = np.ones(len(spots), bool)
    for side in (-22.0, 0.0, 22.0):
        d = spots - e; L = np.hypot(*d.T); n = np.c_[-d[:, 1], d[:, 0]] / L[:, None]; q = spots + n * side; hit = np.zeros(len(spots), bool)
        for t in things:
            T = np.array(t); lo, hi = T.min(0), T.max(0); v = q - e
            with np.errstate(all="ignore"): a, b = (lo - e) / v, (hi - e) / v
            hit |= (np.maximum(np.minimum(a, b).max(1), 0) < np.minimum(np.maximum(a, b).min(1), 1))
        out &= hit
    return out

def in_view(spots, eye, deg, half=70.0):
    """For each spot: inside his view (70 degrees to either side of where he looks) and no leg covers it."""
    d = spots - np.array(eye); a = (np.degrees(np.arctan2(d[:, 0], d[:, 1])) - deg + 180) % 360 - 180
    return (np.abs(a) <= half) & ~hidden(spots, eye)

def ways(new):
    """No start, way point or straight way between two of them in, or within 25 cm of, an invisible wall that is still there;
    no new room box over a thing that belongs to another room."""
    import c47mesh as M
    lv = new.lv; walls = []; bad = []; over = []
    for o in lv.objects:
        if o.path[:1] == ["<clip>"] or o.classname != "ZSTDOBJ" or not M.has_mesh(lv, o): continue
        v = np.frombuffer(M.mesh_raw(lv, o)["verts"], "<f4").reshape(-1, 3)
        if not len(v): continue
        w = (np.c_[v, np.ones(len(v))] @ new.world[o.id])[:, :3]; a, b = w.min(0), w.max(0)
        if o.name.startswith("NoWalk") and a[1] < 200 and b[1] > -700: walls.append((o.name, np.linalg.inv(new.world[o.id]), v.min(0), v.max(0)))
        if G.ROOM not in o.path and any("Basement" in p or "Sewer" in p for p in o.path):
            for n, (lo, hi) in G.BOXES.items():
                if (np.minimum(b, hi) - np.maximum(a, lo) > 1).all(): over.append((n, o.path[-1], o.name))
    legs = {"%s start" % n: [ROUTES[n][0][::2]] + [q[1:] for q in plan(n)] for n in ROUTES}
    legs.update({"wall %d" % i: [w] for i, w in enumerate(WALLS)}); legs.update({n: [p[::2]] for n, (p, _) in ROOF.items()})
    legs.update({"rock": [ROCK[::2]], "beach": [BEACH[::2]], "near end": [NEAR_END[::2]], "stairs": STAIRS})
    for n, P in legs.items():
        P = np.array(P, float); Q = np.concatenate([P[:1]] + [p + np.linspace(0, 1, 12)[1:, None] * (q - p) for p, q in zip(P, P[1:])])
        for name, inv, lo, hi in walls:
            q = (np.c_[Q[:, 0], np.zeros(len(Q)), Q[:, 1], np.ones(len(Q))] @ inv)[:, [0, 2]]      # (the walls are turned round y only)
            hit = ((q > lo[[0, 2]] - 25) & (q < hi[[0, 2]] + 25)).all(1)
            if hit.any(): bad.append((n, name, tuple(int(c) for c in Q[hit][0])))
    for b in bad: print("  in an invisible wall: %s, %s, at %s" % b)
    for b in over[:5]: print("  room box %s lies over %s / %s" % b)
    return {"no start or way in an invisible wall (%d there)" % len(walls): bool(walls) and not bad, "the new room boxes are clear of the other rooms": not over}

def zones(old, new):
    """The forbidden boxes: hooked up like the level's own, over the rocks and the dock, not over the ways to them."""
    import c47mesh as M
    lv = new.lv; res = {}; kids = lambda l: [o for o in l.lv.objects if o.path == ["CheckInsideBoxes", "NoGos"] and o.classname == "ZBoxPrimitive"]
    refs = lambda l, o: [("/".join(l.lv.byid[e[2]].path + [l.lv.byid[e[2]].name])) for e in o.dbl.entries if e[0] == S.T_REF]
    def box(l, o):
        c = l.world[o.id][3][:3]; h = np.array([o.get(m) for m in ("scaleX", "scaleY", "scaleZ")]); return c - h, c + h
    lst = lambda l: [l.lv.byid[i].name for e in [o for o in l.lv.objects if o.name == G.NOGO_LIST][0].dbl.entries if e[0] == S.T_REFTAB for i in e[2]]
    mine = [o for o in kids(new) if o.name in G.NOGO]; a, b = {o.name: o for o in kids(old)}, {o.name: o for o in kids(new)}
    res["forbidden: every box is there once"] = sorted(o.name for o in mine) == sorted(G.NOGO)
    res["forbidden: they watch 47 and tell the guards' leader, as the dock's own"] = bool(mine) and all(
        refs(new, o) == refs(old, a[G.NOGO_DONOR]) and [e[2] for e in o.dbl.entries if e[0] == S.T_MSG] == [e[2] for e in a[G.NOGO_DONOR].dbl.entries if e[0] == S.T_MSG] for o in mine)
    res["forbidden: the leader's list has them after the level's own 20"] = lst(new) == lst(old) + list(G.NOGO)
    same = lambda n: refs(old, a[n]) == refs(new, b[n]) and np.allclose(box(old, a[n]), box(new, b[n]), atol=0.01)
    res["forbidden: the level's own boxes are as they were"] = all(n in b and same(n) for n in a)
    B = [box(new, o) for o in kids(new) if "Restaurant" not in o.name]; O = [box(new, o) for o in mine]
    held = lambda P, boxes: np.array([any((np.array(p) >= lo).all() and (np.array(p) <= hi).all() for lo, hi in boxes) for p in P], bool)
    at = lambda P, y: [(float(x), y, float(z)) for x, z in P]; rocks = np.concatenate([standing(n, edge=2.0, step=12.0) for n in range(1, 25)])
    deck = [(x, z) for x in range(-1195, -1000, 24) for z in range(10905, 12100, 40)] + [(x, z) for x in range(-1595, -1200, 24) for z in range(11505, 11700, 24)]
    air = []                                                  # between the rocks, and up to the dock
    for e in G.WEB:
        h = hop(standing(e[0]), standing(e[1])); air += [tuple(np.array(h[0]) + t * (np.array(h[1]) - np.array(h[0]))) for t in np.linspace(0, 1, 15)]
    res["forbidden: all of every rock, standing and jumping"] = all(held(at(rocks, y), B).all() for y in (-655.0, -625.0, -600.0, -435.0))
    res["forbidden: the whole deck and pier, standing and jumping"] = all(held(at(deck, y), B).all() for y in (-569.0, -565.0, -377.0))
    res["forbidden: the whole way of every jump"] = all(held(at(air, y), B).all() for y in (-625.0, -435.0))
    sand = [tuple(np.array(i) + t * (np.array(o) - np.array(i))) for l in (G.BEACH, G.SAND_RIGHT) for p, q in zip(l, l[1:]) for s in (0, .5, 1)
            for i, o in [(np.array(p[0]) + s * (np.array(q[0]) - np.array(p[0])), np.array(p[1]) + s * (np.array(q[1]) - np.array(p[1])))] for t in (0, .25, .5, .75, 1.0)]
    # the cliff: every corner and middle of its faces
    cl = []
    for o in new.lv.objects:
        if o.path[-1:] == [G.ROOM] and o.path[:1] != ["<clip>"] and o.name.startswith(("Cliff_0", "Edge_0")) and M.has_mesh(new.lv, o):
            m = M.mesh_raw(new.lv, o); v = np.frombuffer(m["verts"], "<f4").reshape(-1, 3); v = (np.c_[v, np.ones(len(v))] @ new.world[o.id])[:, :3]
            cl += [tuple(p + [0, 13, 0]) for t in np.frombuffer(m["tris"], "<u2").reshape(-1, 3) // 2 for p in list(v[t]) + [v[t].mean(0)]]
            cl += [tuple(p + [0, 13, 0]) for t in np.frombuffer(m["quads"], "<u2").reshape(-1, 4) // 2 for p in list(v[t]) + [v[t].mean(0)]]
    cl = [p for p in cl if p[1] > G.SEA]                      # what stands out of the water
    free = {"sand": [p for y in (-690.0, -625.0, -440.0) for p in at(sand, y)], "cliff": cl,
            "bridge": [(float(x), y, float(z)) for x in range(-200, 201, 50) for z in range(9150, 10801, 50) for y in (15.0, 95.0)],
            "way down on the right": [(425.0, 40.0, 9180.0), (417.0, -240.0, 9388.0), (430.0, -560.0, 9640.0), (238.0, -600.0, 9965.0), (113.0, -457.0, 9896.0), (-277.0, -636.0, 10099.0)],
            "lift": [(float(x), y, float(z)) for x in (-1190, -1100, -1010) for z in (12112, 12200, 12290) for y in (-567.0, -300.0, 113.0)],
            "basement lift": [(float(x), y, float(z)) for x in (-560, -460, -360) for z in (12495, 12600, 12700) for y in range(-1000, 1, 100)],
            "basement": [(x, y, z) for x, y, z in [(-450.0, -1398.0, 11200.0), (-478.0, -1398.0, 12344.0), (-400.0, -1396.0, 10438.0)]],
            "mansion": [(x, 113.0, z) for x in range(-950, 951, 100) for z in range(10850, 13151, 100)]}
    for k, P in free.items():
        n = int(held(P, O).sum())
        if n: print("  %d of %d points of the %s lie in a new forbidden box, e.g. %s" % (n, len(P), k, [p for p, h in zip(P, held(P, O)) if h][0]))
        res["forbidden: nothing new over the %s" % k] = bool(mine) and bool(P) and n == 0
    return res

def cover():
    """Prints, rock by rock, how much of its ground is hidden from the guard's spots, and the best spot for the centre."""
    print("  rock: hidden share of the ground from the centre / near end / lift end / all three; the best spot hidden from the centre")
    for k, e in GUARD.items():                                # with where he looks: 70 degrees to either side
        out = [n for n in range(1, 25) if in_view(standing(n, step=12.0), e, LOOKS[k]).any()]
        print("  from the %s he has in view: %s" % (k, "rocks %s" % out if out else "no rock"))
    good = []
    for n in range(1, 25):
        p = standing(n); h = [hidden(p, e) for e in GUARD.values()]; al = h[0] & h[1] & h[2]
        use = al if al.any() else h[0]; k = None
        if use.any():
            q = p[use]; rest = p[~use]; k = q[(np.hypot(q[:, None, 0] - rest[None, :, 0], q[:, None, 1] - rest[None, :, 1]).min(1) if len(rest) else np.zeros(len(q))).argmax()]
        if h[0].sum() * 36 >= 900: good.append(n)                # a patch of 30 x 30 cm for his middle
        print("  %2d: %3.0f %% / %3.0f %% / %3.0f %% / %3.0f %%   %s%s" % ((n,) + tuple(100 * x.mean() for x in h) + (100 * al.mean(),
              "(%.0f, %.0f)" % tuple(k) if k is not None else "none", " all three" if al.any() else "")))
    print("  a place to hide from the centre: rocks %s" % good)
    legs = [n for n in range(1, 25) if any(depth(G.ROCKS["RR_Route_Rock%d" % n][0], [l])[0] > 0 for l in G.LEGS)]
    return {"every rock with a leg has a place hidden from the guard's centre": all(n in good for n in legs)}

def data():
    import levelmap, c47mesh as M
    os.makedirs(OUT, exist_ok=True); t = os.path.join(OUT, "data_%d.zip" % os.getpid()); build(t, clean=True)
    lv = S.Level(t); objs = [o for o in lv.objects if o.path[:1] != ["<clip>"]]; names = [o.name for o in objs]
    res = {"every new object is there once": all(names.count(n) == 1 for n in list(G.BOXES) + ["RR_Route_Beach", "RR_Route_SandRight"] + list(G.ROCKS)),
           "a second apply adds nothing": G.apply(lv, "C1_4") is None}
    old, new = levelmap.Level(FRESH), levelmap.Level(t); os.remove(t)
    walls = lambda l: {o.name: l.world[o.id][3][:3] for o in l.lv.objects if o.name.startswith("NoWalk_") and o.path[-1:] == [G.ROOM] and o.path[:1] != ["<clip>"]}
    a, b = walls(old), walls(new)
    res["the walls on the far right are back"] = all(np.abs(a[n] - b[n]).max() < 1 for n in ("NoWalk_01", "NoWalk_21"))
    res["the drain side and the way down on the right are open"] = all(a[n][1] - b[n][1] > 900000 for n in ("NoWalk_02", "NoWalk_07", "NoWalk_08", "NoWalk_09"))
    # the jumps
    R = {n: G.ROCKS["RR_Route_Rock%d" % n][0] for n in range(1, 25)}; web = {frozenset(e) for e in G.WEB}
    tip = lambda line, k: [o for _, o in line[-k:]] + [i for i, _ in line[-k:]][::-1]
    gaps = {"sand-1": seg_gap(tip(G.BEACH, 7), R[1]), "sand-6": seg_gap(tip(G.SAND_RIGHT, 6), R[6])}
    gaps.update({"%d-%d" % e: seg_gap(R[e[0]], R[e[1]]) for e in G.WEB})
    gaps.update({"%d-dock" % n: min(x for x, _ in R[n]) + 1000.0 for n in (2, 3, 5, 19)})
    other = min((seg_gap(R[i], R[j]), i, j) for i in R for j in R if i < j and frozenset((i, j)) not in web and min(i, j) > 0)
    print("  jumps (cm): %s; nearest other two: %.0f (%d-%d)" % (", ".join("%s %.0f" % (k, v) for k, v in gaps.items()), *other))
    res["every jump 80-97 cm"] = all(80 <= v <= 97 for v in gaps.values()); res["no other rocks closer"] = other[0] >= 85
    # what stands there already
    poles = [o for o in old.lv.objects if o.name == "FoundationPoles" and o.path[:1] != ["<clip>"]][0]; m = np.frombuffer(M.mesh_raw(old.lv, poles)["verts"], "<f4").reshape(-1, 3)
    v = (np.c_[m, np.ones(len(m))] @ old.world[poles.id])[:, [0, 2]]; near = [int(np.hypot(*(np.array(G.LEGS) - p).T).argmin()) for p in v]
    res["the legs are the level's 24"] = len(set(near)) == 24 == len(G.LEGS) and max(np.abs(v[i] - G.LEGS[near[i]]).max() for i in range(len(v))) < 34
    solid = {"lift": [(-1200, 12100), (-1000, 12100), (-1000, 12300), (-1200, 12300)], "shaft": SHAFT, "dock": [(-1200, 10900), (-975, 10900), (-975, 12300), (-1200, 12300)]}
    res["no rock in the lift, the dock or the shaft"] = all(seg_gap(r, q) > 8 and depth(r, q).max() < 0 for r in R.values() for q in solid.values())
    # rooms: where 47 stands or jumps and 3.5 m round it for the camera
    box = []
    for o in new.lv.objects:
        if o.classname == "ZBOUND" and o.path[-1:] == [G.ROOM] and o.path[:1] != ["<clip>"]:
            q = np.frombuffer(M.mesh_raw(new.lv, o)["verts"], "<f4").reshape(-1, 3); q = (np.c_[q, np.ones(len(q))] @ new.world[o.id])[:, :3]; box.append((q.min(0), q.max(0)))
    spots = np.concatenate([standing(n, step=20.0) for n in R] + [np.array([p for p, _ in G.SAND_RIGHT] + [p for _, p in G.SAND_RIGHT], float)]); miss = set()
    for y in (-640.0, -450.0, -250.0, -120.0):
        for r in (0.0, 180.0, 350.0):
            for k in range(12 if r else 1):
                q = spots + r * np.array((math.cos(k * math.pi / 6), math.sin(k * math.pi / 6))); inn = np.zeros(len(q), bool)
                for lo, hi in box: inn |= (q[:, 0] >= lo[0] - 1) & (q[:, 0] <= hi[0] + 1) & (q[:, 1] >= lo[2] - 1) & (q[:, 1] <= hi[2] + 1) & (lo[1] <= y <= hi[1])
                inn |= depth(SHAFT, q) > -1                             # (the shaft is solid from z 12490; the camera stops at it)
                miss |= {(round(float(x)), y, round(float(z))) for x, z in q[~inn]}
    print("  spots outside every room box: %d %s" % (len(miss), sorted(miss)[:4])); res["the outside room covers all of it"] = not miss
    res.update(ways(new))
    for n in ROUTES:
        p = plan(n); j = [math.hypot(b[1] - a[1], b[2] - a[2]) for a, b in zip(p, p[1:]) if b[0] == "jump"] if p else []
        print("  %s: %s" % (n, "no way" if not p else "%d steps, jumps of %s cm" % (len(p), [round(x) for x in j]))); res["%s: a way with today's jump" % n] = bool(p) and max(j) <= 200
    res.update(zones(old, new)); res.update(cover())
    return res

# ---------------------------------------------------------------- driving 47 with the keys
class Rig:
    def __init__(self, god=False, res="800x600", seen=False, dress=False, rounds=None, sound=False, ini=()):
        """`seen`: the guards see him, and stand at their stock posts (rounds=True: they walk). `ini`: "Key=value" for c47menu.ini."""
        rounds = not seen if rounds is None else rounds; self.plugins, self.tmp = plugin_set(None); f = os.path.join(self.tmp, "c47menu.ini")
        if ini:
            t = open(f).read()
            for kv in ini:
                k = kv.split("=")[0]; assert t.count("\n%s=" % k) == 1, k; i = t.index("\n%s=" % k) + 1; t = t[:i] + kv + t[t.index("\n", i):]
            open(f, "w").write(t)
        self.path, rel = headless.cached_level("C1_HongKong", lambda p: build(p, rounds, dress),
                                            key=("garden_route", STOCK, not rounds, dress, built()), depends=[built() or FRESH, FRESH, W.__file__, G.__file__] + ([MP.__file__] if MP else []))
        self.g = g = headless.Game(rel.replace("\\", "/"), cmds=([] if seen else ["invisible 1"]) + (["god 1"] if god else []), lock=True,
                                   plugins=self.plugins, timeout=240, res=res, sound=sound)
        b = Bin(self.plugins[0]); self.cam = g.plugin_handles[self.plugins[0]] - b.base + b.exports["c47turn_cam"]      # (with sound the install's own, idle copy is loaded as well)
        self.sign = -1; self.low = 1e9; self.rooms = set(); self.n = 0; self.quick = 200      # (mouse counts in one frame)
        g.advance(3); g.press("esc"); g.advance(1); self.hp0 = self.hp()
    def clock(self, a, b):
        """Wait until the guards' common round (rr_mansion_patrols.py) is between second a and b. No rounds: go on."""
        if not MP: return
        for _ in range(int(MP.PERIOD * 5) + 5):
            if a <= self.g.time() % MP.PERIOD <= b: return
            self.g.advance(0.2)
    def close(self):
        self.g.close(); shutil.rmtree(self.tmp, ignore_errors=True)
        try: os.remove(self.path)
        except OSError: pass
    def pos(self): return np.array(self.g.hero_pos(), float)
    def hp(self): return struct.unpack("<i", self.g.p.read(self.g.hero() + 0x3024, 4))[0]
    def room(self):
        p = self.g.p; return p.cstr(p.u32(p.u32(p.u32(self.g.hero() + 0x44) + 0x44) + 0x34), 48)
    def step(self, n=1):
        self.g.step(n); p = self.pos(); self.low = min(self.low, p[1]); self.rooms.add(self.room()); return p
    def repeat(self, key="forward"):
        # a held key's repeats carry bit 30; without it the jump takes them for Alt + another key
        vk, sc = self.g.KEYS[key]; u32.PostMessageW(self.g.hwnd, 0x0100, vk, 1 | (sc << 16) | (1 << 30))
    def off(self, q):
        """How far the camera has to turn to look at q: the mouse turns the camera, and he walks where it looks (FreeLook)."""
        p = self.pos(); want = math.degrees(math.atan2(q[1] - p[2], q[0] - p[0]))
        orbit = struct.unpack("<f", self.g.p.read(self.cam + 8, 4))[0]           # c47turn_cam[2]: his heading - the camera's
        return (want - (self.g.hero_yaw() + 180 - orbit) + 180) % 360 - 180
    def turn_to(self, q, tol=3.0):
        for _ in range(16):
            e = self.off(q)
            if abs(e) < tol: return
            px = int(np.clip(self.sign * e / 0.0325, -1200, 1200)) or (1 if self.sign * e > 0 else -1)
            self.g.turn(px, steps=max(1, abs(px) // self.quick)); self.step(6)
            if abs(self.off(q)) > abs(e) + 1: self.sign = -self.sign
    def dist(self, q): p = self.pos(); return math.hypot(q[0] - p[0], q[1] - p[2])
    def walk(self, q, near=22.0, secs=15.0):
        """The forward key, steered with the mouse, until he is there. False: he fell, or something holds him."""
        a = self.pos(); full = max(1.0, self.dist(q))       # (past the spot counts: his position surges 15-30 cm with every step)
        self.turn_to(q); g = self.g; g.key_down("forward"); last = self.pos(); still = 0; ok = False
        for i in range(int(secs * 10)):
            p = self.step(3); self.repeat(); d = self.dist(q)
            if d < near or (p[0] - a[0]) * (q[0] - a[0]) + (p[2] - a[2]) * (q[1] - a[2]) > full * (full - near): ok = d < 45; break
            if p[1] < SUNK: break
            still = still + 1 if math.hypot(p[0] - last[0], p[2] - last[2]) < 1.0 else 0; last = p
            if still >= 8: break
            if i % 5 == 4 and d > 50 and abs(self.off(q)) > 5:
                g.key_up("forward"); self.turn_to(q); g.key_down("forward")
        g.key_up("forward"); self.step(8); return ok
    def jump(self, q, hold=20, lead=50.0):
        """Stand, hold Left Alt, let go, then run + forward in the air until he is LEAD cm past the spot (his position slides
        back about that much when his feet come down)."""
        # (run goes down before Alt: any new key while Alt is held drops the charge, jump.rs jp_msg)
        g = self.g; self.turn_to(q, 2.0); a = self.pos(); d = self.dist(q); far = lambda p: ((p[0] - a[0]) * (q[0] - a[0]) + (p[2] - a[2]) * (q[1] - a[2])) / d
        g.key_down("run"); self.step(2); alt(g, True)
        for _ in range(hold): self.step(1)
        alt(g, False); self.step(1); g.key_down("forward"); on = True; top = last = a[1]
        self.trace = []
        for i in range(75):
            p = self.step(1); top = max(top, p[1]); self.trace.append(tuple(p.round().astype(int).tolist()) + (on,))
            if on and i % 3 == 2: self.repeat()
            if on and (far(p) > d + lead or (i > 12 and p[1] < a[1] - 40) or (i > 20 and abs(p[1] - last) < 1)): g.key_up("forward"); on = False
            last = p[1]
            if p[1] < SUNK: break
        if on: g.key_up("forward")
        g.key_up("run"); p = self.step(10)
        self.air = (top - a[1], math.hypot(p[0] - a[0], p[2] - a[2])); return self.dist(q) < 80 and p[1] > SUNK
    def shot(self, name):
        os.makedirs(OUT, exist_ok=True); f = os.path.join(OUT, name + ".png")
        im = np.asarray(self.g.shot(f, blank_ok=True).convert("L"), float); h = im.shape[0]
        if not SHOTS: os.remove(f)
        return float(im[h // 6: h * 5 // 6].std())

# second of the round: he stands at the near end from about 14 (sets off at 6, 5 m to go) until he leaves at 30
CLIMB = (MP.STOPS[1][0] + 8.0, MP.STOPS[2][0] - 5.0) if MP else (0.0, 0.0)

def strides(steps, least=35.0):
    """A plan without walks shorter than one of his strides: a stop on a walk goes when the one before it is nearer than that."""
    out = []
    for i, x in enumerate(steps):
        if x[0] == "walk" and out and out[-1][0] == "walk" and math.dist(x[1:], out[-1][1:]) < least:
            if i + 1 < len(steps) and steps[i + 1][0] == "walk": continue
            out[-1] = x                                    # the take-off spot itself stays
        else: out.append(x)
    return out

def drive(name, film=None):
    """`film` (tools/re/clip_garden_route.py): makes a recorder for the game; it runs from the last steps on the sand to the end."""
    r = Rig(res="1280x720" if SHOTS or film else "800x600"); res = {}; rec = None
    try:
        if film: rec = film(r.g); r.quick = 40                # (1.3 degrees a frame: a turn one can watch)
        start, deg, _, rocks, dock = ROUTES[name]; steps = strides(plan(name)); place(r.g, start, deg); r.g.advance(1.0); r.step(); r.clock(*CLIMB); ok = True; empty = []
        print("  start %s in %s" % (r.pos().round().tolist(), r.room()))
        for i, (how, x, z) in enumerate(steps):
            if rec: rec.on = False
            if dock and i == len(steps) - 1: r.clock(*CLIMB)   # up on the deck while he stands at the near end
            if rec: rec.on = i >= len(ROUTES[name][2]) - 2
            ok = r.jump((x, z)) if how == "jump" else r.dist((x, z)) < 18 or r.walk((x, z), near=14.0 if steps[min(i + 1, len(steps) - 1)][0] == "jump" else 22.0); p = r.pos(); sd = r.shot("%s_%02d_%s" % (name, i, how))
            if sd < 10: empty.append(i)
            print("  %02d %s to (%d, %d): %s at %s%s, picture %.0f" % (i, how, x, z, "there" if ok else "NOT there", p.round().tolist(),
                  ", rose %.0f, %.0f cm far" % r.air if how == "jump" else "", sd), flush=True)
            if not ok: break
        p = r.pos(); r.g.advance(1.0); q = r.pos()
        if rec: r.g.advance(1.0); rec.on = False
        if dock: res["%s: 47 gets to the dock's deck" % name] = ok and -1210 < q[0] < -990 and 10890 < q[2] < 12110 and abs(q[1] - p[1]) < 5 and q[1] > -600
        else: res["%s: 47 stands on rock %d" % (name, rocks[-1])] = ok and depth(G.ROCKS["RR_Route_Rock%d" % rocks[-1]][0], [(q[0], q[2])])[0] > 0 and -660 < q[1] < -600
        res["%s: never in the water, health untouched" % name] = r.low > SUNK and r.hp() == r.hp0
        res["%s: the world stays drawn (no ROOT room, no empty picture)" % name] = "ROOT" not in r.rooms and not empty
        print("  rooms: %s" % sorted(r.rooms))
    finally:
        r.close()
        if rec: res["%s: the clip is made, no picture missed" % name] = bool(rec.finish()) and rec.fails == 0
    return res

def drain(): return drive("drain")
def right(): return drive("right")
def right4(): return drive("right4")

def tour():
    """[(from, to)]: rock after rock, every gap of the web in both directions, starting on rock 1."""
    todo = {e for e in G.WEB} | {e[::-1] for e in G.WEB}; at = 1; out = []; near = {n: [b for a, b in sorted(todo) if a == n] for n in range(1, 25)}
    while todo:
        prev = {at: None}; q = [at]                            # the shortest way to a rock with a gap still to do
        for n in q:
            if any((n, m) in todo for m in near[n]): break
            for m in near[n]:
                if m not in prev: prev[m] = n; q.append(m)
        way_ = [n]
        while prev[way_[-1]] is not None: way_.append(prev[way_[-1]])
        way_ = way_[::-1]; way_.append([m for m in near[n] if (n, m) in todo][0])
        for a, b in zip(way_, way_[1:]): out.append((a, b)); todo.discard((a, b))
        at = way_[-1]
    return out

def on_rock(n, p, slack=20.0):
    """He stands on rock n: over its outline, his position (about 13 cm over his feet) not under its top."""
    o, top = G.ROCKS["RR_Route_Rock%d" % n]; return depth(o, [(p[0], p[2])])[0] > -slack and top - 5 < p[1] < top + 45

def hops():
    """--gaps 5-4,3-4: only these, each from a fresh start on its first rock, three times. A fall into the sea or a hurt 47 = a new game."""
    r = Rig(god=True); res = {}; bad = []; stuck = []; low = []; T = tour(); only = "--gaps" in sys.argv
    if only: T = [tuple(int(c) for c in x.split("-")) for x in sys.argv[sys.argv.index("--gaps") + 1].split(",") for _ in range(3)]
    def put(n): s = standing(n); c = s[int(np.hypot(*(s - s.mean(0)).T).argmin())]; place(r.g, (c[0], -600.0, c[1]), 90.0); r.step(20)
    try:
        put(T[0][0]); rooms = set()
        for a, b in T:
            if only: put(a)
            j = hop(standing(a), standing(b, edge=40.0)); p = r.pos(); w = way(standing(a), (p[0], p[2]), j[0]) or [j[0]]
            for q in w:
                if r.dist(q) > 16 and not r.walk(q, near=14.0) and r.dist(q) > 24:          # against a leg: he must get off it, by himself
                    h = r.pos(); c = standing(a).mean(0); print("    held at %s on the way to (%.0f, %.0f)" % (h.round().tolist(), *q), flush=True)
                    for z in (way(standing(a), (h[0], h[2]), tuple(c)) or [tuple(c)]): r.walk(z, near=20.0)
                    p = r.pos(); free = math.hypot(p[0] - h[0], p[2] - h[2]) > 15
                    for z in (way(standing(a), (p[0], p[2]), q) or [q]): r.walk(z, near=14.0)
                    if not free and r.dist(q) > 24: stuck.append((a, tuple(round(float(c)) for c in q), h.round().tolist()))
            here = r.pos(); ok = r.jump(j[1]) and on_rock(b, r.pos()); p = r.pos()
            if not on_rock(a, here) and p[1] > SUNK: low.append((a, here.round().tolist()))
            print("  %2d -> %2d: from %s to (%.0f, %.0f): %s at %s, rose %.0f, %.0f cm far%s" % (a, b, here.round().tolist(), *j[1], "there" if ok else "NOT there", p.round().tolist(), *r.air, "" if r.hp() == r.hp0 else ", hurt"), flush=True)
            if not ok or r.hp() < r.hp0:
                bad.append((a, b)); print("    in the air (x, y, z): %s" % r.trace[::3]); rooms |= r.rooms
                if p[1] < SUNK or r.hp() < r.hp0: r.close(); r = Rig(god=True)
                put(b)
        res["hops: all %d jumps of the tour land" % len(T)] = not bad; res["hops: nothing holds him on a rock"] = not stuck; res["hops: he always stood on top of the rock"] = not low
        res["hops: always drawn"] = "ROOT" not in rooms | r.rooms
        for k, v in (("missed", bad), ("held", stuck), ("not on top", low)):
            if v: print("  %s: %s" % (k, v))
    finally: r.close()
    return res

def upjump(r, take, q, run, air_run=True, lead=50.0):
    """A jump on the move: from where he stands he walks or runs over `take` towards q, holding Alt on the way and letting go at `take`.
    Forward stays down until he is LEAD cm past q (as in Rig.jump). air_run: a walker presses Run once he is in the air.
    -> speed at the take-off (cm/s); r.reach = how far he was when his feet came down, r.hold = seconds Alt was down."""
    g = r.g; r.turn_to(q, 2.0); a = r.pos(); d = r.dist(q); to = math.hypot(take[0] - a[0], take[1] - a[2]); on_run = run
    far = lambda p: ((p[0] - a[0]) * (q[0] - a[0]) + (p[2] - a[2]) * (q[1] - a[2])) / d
    if run: g.key_down("run"); r.step(2)
    g.key_down("forward"); r.step(1); alt(g, True); t = [(g.time(), far(r.pos()))]
    for i in range(90):                                      # let go one step before the spot: the release acts on the next frame
        p = r.step(1); t.append((g.time(), far(p))); v = (t[-1][1] - t[-2][1])
        if i % 3 == 2: r.repeat()
        if far(p) + max(v, 0) >= to and i >= 3: break
    alt(g, False); r.hold = t[-1][0] - t[0][0]; k = t[-min(6, len(t)):]; speed = (k[-1][1] - k[0][1]) / max(1e-3, k[-1][0] - k[0][0]); up = r.pos(); top = last = up[1]; on = True; r.trace = []; r.reach = 0.0; down = False
    for i in range(75):
        p = r.step(1); top = max(top, p[1]); r.trace.append(tuple(p.round().astype(int).tolist()))
        if i == 0 and air_run and not on_run: g.key_down("run"); on_run = True
        if on and i % 3 == 2: r.repeat()
        down = down or (i > 12 and (p[1] < up[1] - 40)) or (i > 20 and abs(p[1] - last) < 1)
        if not down: r.reach = max(r.reach, far(p) - far(up))
        if on and (far(p) > d + lead or down): g.key_up("forward"); on = False
        last = p[1]
        if p[1] < SUNK: break
    if on: g.key_up("forward")
    if on_run: g.key_up("run")
    p = r.step(12); r.air = (top - up[1], math.hypot(p[0] - up[0], p[2] - up[2])); r.off_ = far(up) - to; return speed

WAYS = (("walk", False, False), ("walk, Run in the air", False, True), ("run", True, True))

def moving():
    """Jumps out of a walk and out of the player's run, with what the player has: first how fast and how far on the flat, then every gap of
    both routes both ways, for each way of jumping that is far enough on the flat. A rock with less than RUNUP cm of run-up is left to the
    jump from a stand (part hops). He may fall into the water here (Drown=0), it counts as missed."""
    r = Rig(god=True, ini=("Drown=0",)); res = {}; miss = {}; done = {}; RUNUP = 60
    flat = (-600.0, 60.0, 8300.0)
    try:
        for name, run, air in WAYS:
            place(r.g, flat, 0.0); r.step(30); r.g.key_down("run") if run else None; r.step(2); r.g.key_down("forward"); a = None
            for i in range(60):
                p = r.step(1); r.repeat() if i % 3 == 2 else None
                if i == 30: a, t = p, r.g.time()
            v = math.hypot(p[0] - a[0], p[2] - a[2]) / (r.g.time() - t); r.g.key_up("forward"); r.g.key_up("run") if run else None; h = math.atan2(p[2] - a[2], p[0] - a[0]); r.step(20)
            for gap in (165.0, 600.0):                       # let go past a rock's usual distance / forward held until he lands
                place(r.g, flat, 0.0); r.step(30); a = r.pos(); at = lambda d: (a[0] + d * math.cos(h), a[2] + d * math.sin(h)); s = upjump(r, at(150.0), at(150.0 + gap), run, air)
                print("  on the flat, %s: %.0f cm/s; jump at %.0f cm/s, Alt %.2f s, forward %s: in the air %.0f cm, stands %.0f cm further, rose %.0f" % (name, v, s, r.hold, "let go past 165 cm" if gap < 200 else "held till he lands", r.reach, r.air[1], r.air[0]), flush=True)
            done[name] = r.reach
            if run: res["moving: he runs like the player (over 400 cm/s)"] = v > 400
        gaps = [e for n in ("drain", "right") for e in zip(ROUTES[n][3], ROUTES[n][3][1:])] + [(2, 10), (10, 9), (9, 8), (8, 11), (14, 3), (13, 14), (12, 13)]; gaps = list(dict.fromkeys(gaps)); gaps += [e[::-1] for e in gaps]
        for name, run, air in WAYS:
            if done[name] < 140: print("  %s: only %.0f cm, no rock is that near" % (name, done[name])); continue
            miss[name] = []; tried = 0
            for x, y in gaps:
                S = standing(x); j = hop(S, standing(y, edge=40.0)); u = np.array(j[0]) - np.array(j[1]); u /= np.hypot(*u); back = np.array(j[0])
                for k in range(1, 26):                         # as long a run-up as the rock has, up to 2.5 m
                    c = np.array(j[0]) + u * 10.0 * k
                    if np.hypot(*(S - c).T).min() > 9 or not clear(tuple(c), j[0], 30.0): break
                    back = c
                room = float(np.hypot(*(back - j[0])))
                if room < RUNUP: continue
                tried += 1; place(r.g, (back[0], -600.0, back[1]), 0.0); r.step(20); s = upjump(r, j[0], j[1], run, air); p = r.pos(); ok = on_rock(y, p)
                print("  %s %2d -> %2d: run-up %3.0f cm, %3.0f cm/s, Alt %.2f s, off %+.0f, rose %.0f, %.0f cm in the air of %.0f: %s at %s" % (name, x, y, room, s, r.hold, r.off_, r.air[0], r.reach, math.dist(*j), "there" if ok else "NOT there", p.round().tolist()), flush=True)
                if not ok: miss[name].append((x, y)); print("    in the air: %s" % r.trace[::3])
            res["moving: %s, every gap with %d cm of run-up (%d jumps, missed %s)" % (name, RUNUP, tried, miss[name] or "none")] = tried > 0 and not miss[name]
    finally: r.close()
    return res

def stones():
    r = Rig(god=True, ini=("Drown=0",)); res = {}; bad = []
    try:
        for name, L in G.STONES.items():
            k = int(name[len("RR_Route_Rock"):]); s = standing(k)
            if "--stone" in sys.argv and k != int(sys.argv[sys.argv.index("--stone") + 1]): continue
            for x, z, size, top in L:
                place(r.g, tuple(np.insert(s[int(np.hypot(*(s - (x, z)).T).argmin())], 1, -600.0)), 0.0); r.step(20); r.turn_to((x, z)); r.g.key_down("forward")
                for i in range(40):
                    p = r.step(1)
                    if i % 3 == 2: r.repeat()
                    if r.dist((x, z)) < 8: break
                r.g.key_up("forward"); p = r.step(15); q = s[int(np.hypot(*(s - (p[0], p[2])).T).argmin())]
                if p[1] < SUNK: how = "in the water"
                elif p[1] > G.ROCKS[name][1]: how = "still on the rock"
                else:
                    up = False; mid = tuple(s.mean(0))
                    for t, q in enumerate((tuple(q), mid, tuple(q + 0.4 * (s.mean(0) - q)))):         # as a player would: another try, aimed further in
                        h = r.pos(); up = r.jump(q) and on_rock(k, r.pos()); print("    jump %d from %s to (%.0f, %.0f): rose %.0f, now at %s" % (t + 1, h.round().tolist(), *q, r.air[0], r.pos().round().tolist()))
                        if up or r.pos()[1] < SUNK: break
                        if on_rock(k, r.pos()): up = True; break
                    how = "on the stone, back up %s" % ("yes" if up else "NO")
                print("  stone at rock %d (%d, %d, top %d): %s, %s" % (k, x, z, top, p.round().tolist(), how), flush=True)
                if "NO" in how: bad.append((k, p.round().tolist(), r.pos().round().tolist()))
        res["stones: from every stone he can stand on he gets up again"] = not bad
    finally: r.close()
    return res

def cliff():
    r = Rig(god=True); res = {}
    try:
        for x in (1363.0, 1800.0):
            r.rooms = set(); r.low = 1e9; place(r.g, (x, -150.0, 8800.0), 90.0); r.step(10); sd = []
            r.g.key_down("forward")
            for i in range(40):
                p = r.step(3); r.repeat()
                if p[1] < SEA_FOOT: break
                if i % 5 == 0: sd.append(r.shot("cliff_%d_%02d" % (x, i)))
            r.g.key_up("forward")
            print("  cliff x %d: down to y %.0f, rooms %s, pictures %s" % (x, r.low, sorted(r.rooms), [round(v) for v in sd]))
            res["cliff x %d: drawn all the way down" % x] = r.rooms == {G.ROOM} and r.low < -450 and min(sd) >= 10
    finally: r.close()
    return res
SEA_FOOT = -640.0

def wall():
    r = Rig(god=True); res = {}
    try:
        for (x, z), deg in ((w, 90.0) for w in WALLS):
            place(r.g, (x, 50.0, z), deg); r.step(20); r.low = 1e9
            r.g.key_down("forward")
            for i in range(60): p = r.step(3); r.repeat()
            r.g.key_up("forward")
            print("  wall from (%d, %d) %d deg: after 6 s at %s, lowest %.0f" % (x, z, deg, p.round().tolist(), r.low))
            res["wall from (%d, %d) holds him" % (x, z)] = r.low > -200
    finally: r.close()
    return res

CALM = {"Behave", "Guard", "RunRoute", "RRPatrol", "Idle", "StartingPoint", ""}   # as mansion-patrols' tools/re/mansion_walk.py
SECS = 30.0                                                  # how long he has to react

def men(g):
    """{name: (state of his script, position, facing on the map)} of Lee Hong's and the tower men (as tools/re/mansion_watch.py reads it)."""
    out = {}; p = g.p
    for t in g.characters():
        try:
            n = p.cstr(p.u32(p.u32(t + 0x44) + 0x34), 64) or ""
            if not n.startswith(("RedDragonMemberTriadHQ", "RedDragonMemberTower")): continue
            vm = p.u32(t + 0xa43); s = (p.cstr(p.u32(vm + 0xb9), 96) or "").split(".")[-1] if vm else ""
            r = struct.unpack("<3f", p.read(p.u32(p.u32(t + 0x44) + 4), 12)); out[n] = (s, g.char_pos(t), math.degrees(math.atan2(-r[0], -r[2])))
        except OSError: continue
    return out

def spots_seen(post, deg):
    """(a spot on a rock in his full view, a spot on a rock behind a leg, a spot on the drain's sand in his view), each with
    the most room round it, for a man at `post` who looks `deg`."""
    best = {}
    for n in range(2, 25):
        p = standing(n, edge=34.0); d = p - np.array(post)
        a = np.abs((np.degrees(np.arctan2(d[:, 0], d[:, 1])) - deg + 180) % 360 - 180); cone = (a < 55) & (np.hypot(*d.T) < 1100)
        h = hidden(p, post); clear_ = np.ones(len(p), bool)
        for i, q in enumerate(p):                            # in full view: no leg within 30 cm of the line of sight
            clear_[i] = clear(tuple(q), post, 30.0)
        for k, ok in (("rock", cone & clear_), ("leg", cone & h)):
            if not ok.any(): continue
            q, rest = p[ok], p[~ok]; room = np.hypot(q[:, None, 0] - rest[None, :, 0], q[:, None, 1] - rest[None, :, 1]).min(1) if len(rest) else np.full(len(q), 60.0)
            i = int(room.argmax()); room = min(float(room[i]), 60.0)
            if room > best.get(k, (0,))[0]: best[k] = (room, n, tuple(q[i]))
    s = np.array([(np.array(i) * 0.5 + np.array(o) * 0.5) for i, o in G.BEACH[-8:]]); d = s - np.array(post)
    a = np.abs((np.degrees(np.arctan2(d[:, 0], d[:, 1])) - deg + 180) % 360 - 180); ok = (a < 60) & np.array([clear(tuple(q), post, 30.0) for q in s])
    if ok.any(): best["sand"] = (0.0, 0, tuple(s[ok][np.hypot(*d[ok].T).argmin()]))
    return best

def seen():
    res = {}; post, deg = None, None
    for name in ("deck", "rock", "leg", "sand", "clothes"):
        r = Rig(god=True, seen=True, dress=name == "clothes"); g = r.g
        try:
            from test_syringe_sleep_saves import scene_int
            m = men(g)[DOCK_MAN]; post, deg = (m[1][0], m[1][2]), m[2]; best = spots_seen(post, deg); k = "rock" if name == "clothes" else name
            if name == "deck": q = (-1100.0, -567.0, 11420.0)
            elif k in best: q = (best[k][2][0], -600.0, best[k][2][1])
            else: res["seen, %s: there is such a spot" % name] = False; continue
            place(g, q, 0.0); g.advance(0.5); t0 = g.time(); who = {}; flag = scene_int(g, "HitmanNotAllowedHere")
            while g.time() - t0 < SECS and not who:
                g.advance(0.25); who = {n: s for n, (s, _, _) in men(g).items() if s not in CALM}
            p = r.pos(); stood = math.hypot(p[0] - q[0], p[2] - q[2]) < 40 and p[1] > -680
            print("  %s: the dock guard at (%.0f, %.0f) looks %.0f, 47 at %s%s, flag %d, after %.1f s: %s" % (name, *post, deg, p.round().tolist(),
                  " (rock %d)" % best[k][1] if best.get(k, (0, 0))[1] else "", flag, g.time() - t0, who or "nobody reacts"), flush=True)
            r.shot("seen_%s" % name)
            res["seen, %s: 47 stands there" % name] = stood
            res["seen, %s: the forbidden flag" % name] = flag == (0 if name == "sand" else 1)
            if name in ("deck", "rock"): res["seen, %s: the dock guard goes for him" % name] = DOCK_MAN in who
            else: res["seen, %s: nobody does anything" % name] = not who
        finally: r.close()
    return res
DOCK_MAN = "RedDragonMemberTriadHQbridge"

def water():
    res = {}
    for name, (start, deg) in ROOF.items():
        for wait in WAITS:
            r = Rig(); asi = r.plugins[1]
            try:
                place(r.g, start, deg); r.step(30 + wait); a = r.pos(); d0 = r.g.plugin_call(asi, "c47menu_drown") & 0xff; r.low = 1e9; r.g.key_down("forward")
                for i in range(80):
                    r.step(3); r.repeat()
                    if r.hp() <= 0: break
                r.g.key_up("forward"); r.g.advance(1.0); d = (r.g.plugin_call(asi, "c47menu_drown") & 0xff) - d0
                print("  water, %s, step after %d frames: from %s, ends %s in %s, lowest %.0f, health %d, drowned x%d" % (
                    name, 30 + wait, a.round().tolist(), r.pos().round().tolist(), r.room(), r.low, r.hp(), d), flush=True)
                res["%s, after %d frames: he stood there" % (name, 30 + wait)] = -740 < a[1] < -560
                res["%s, after %d frames: he drowns" % (name, 30 + wait)] = r.hp() <= 0 and d > 0
            finally: r.close()
    for name, start, deg in (("off a rock", ROCK, 0.0), ("over the basement's roof", (-450.0, -600.0, 11200.0), 0.0)):
        r = Rig(); asi = r.plugins[1]; drowned = lambda: r.g.plugin_call(asi, "c47menu_drown") & 0xff
        try:
            if name != "off a rock":
                place(r.g, (-450.0, -1360.0, 11200.0), 90.0); r.step(60)      # the basement's corridor: dry
                print("  in the basement: at %s in %s, health %d, drowned x%d" % (r.pos().round().tolist(), r.room(), r.hp(), drowned()))
                res["in the basement he does not drown"] = r.hp() == r.hp0 and drowned() == 0 and r.pos()[1] < -1300
            place(r.g, start, deg); r.step(30 if name == "off a rock" else 1); a = r.pos(); d0 = drowned(); r.g.key_down("forward")
            for i in range(80):
                r.step(3); r.repeat()
                if r.hp() <= 0: break
            r.g.key_up("forward"); r.g.advance(1.0); d = drowned() - d0
            print("  water, %s: from %s, lowest %.0f, health %d, drowned x%d" % (name, a.round().tolist(), r.low, r.hp(), d), flush=True)
            if name == "off a rock": res["he stood on the rock"] = -660 < a[1] < -500
            res["%s he drowns" % name] = r.hp() <= 0 and d > 0
        finally: r.close()
    return res

def stairs():
    r = Rig(god=True, res="1280x720" if SHOTS else "800x600"); res = {}
    try:
        place(r.g, (STAIRS[0][0], -380.0, STAIRS[0][1]), 0.0); r.step(20); r.rooms = set(); ok = True; sd = [r.shot("stairs_0")]
        for i, q in enumerate(STAIRS[1:], 1):
            ok = r.walk(q) and ok; sd.append(r.shot("stairs_%d" % i))
        p = r.pos(); print("  stairs: ends %s, rooms %s, pictures %s" % (p.round().tolist(), sorted(r.rooms), [round(v) for v in sd]))
        res["the sewer stairs: he walks down them"] = ok and -620 < p[1] < -560
        res["the sewer stairs: never the outside room, never nothing"] = not {G.ROOM, "ROOT"} & r.rooms and min(sd) > 2
    finally: r.close()
    return res

def saved_flag(path):
    """The value of the forbidden flag in a save, None = not in it (saves.rs SceneVal: name 48, kind, value)."""
    b = open(path, "rb").read(); i = b.find(FLAG.encode() + b"\0"); return None if i < 0 else struct.unpack_from("<I", b, i + 52)[0]
FLAG = "HitmanNotAllowedHere"

def save():
    import test_checkpoint as tc, test_saves as ts, test_saves_all_levels as al
    shutil.rmtree(ts.SAVES, ignore_errors=True); res = {}
    g = headless.Game(None, cmds=["god 1", "invisible 1"], lock=True, timeout=240, own_profile=True, plugins=[tc.ASI])
    call = lambda n, *a: g.plugin_call(tc.ASI, n, a)
    try:
        al.to_level(g, al.ROW["C1_4"], True); tc.keep_alive(g, hp=5000); call("c47menu_sv_set_difficulty", 0); tc.run(g, 3.0); g._hero = 0
        for name, spot in (("a rock", ROCK), ("the beach", BEACH)):
            tc.move(g, g.hero(), spot); tc.run(g, 2.0); a = np.array(g.hero_pos())
            n0 = len(ts.quick_saves()); g.press("f5"); tc.run(g, 2.0); wrote = len(ts.quick_saves()) > n0
            tc.move(g, g.hero(), (-600.0, 60.0, 8300.0)); tc.run(g, 1.5); away = np.array(g.hero_pos())
            loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff; g.take_log(); g.press("f9")
            back = al.wait_load(g, call, loads0, "C1_4", True, [0]); g._hero = 0; b = np.array(g.hero_pos()) if back else a * 0
            tc.run(g, 3.0); c = np.array(g.hero_pos()) if back else b
            print("  save on %s: at %s, file %s, moved to %s, loaded %s: %s, 3 s later %s" % (name, a.round().tolist(), wrote, away.round().tolist(),
                  back, b.round().tolist(), c.round().tolist()), flush=True)
            res["save on %s: stands there" % name] = -670 < a[1] < -500 and wrote
            res["save on %s: back on the spot after the load" % name] = back and np.abs(c - a).max() < 40 and np.abs(away - a).max() > 500
            if not back: break
            tc.keep_alive(g, hp=5000)
        # Saves from before garden_route, made on a part of the dock that was not forbidden then. The old level had the flag 0
        # there, so it is put to 0 just before F5; the plugin writes the save itself. A save holds only what differs from the
        # start of its session: 0 is not in it - unless that session began with a load inside a forbidden box (the second case).
        from test_saves_scene import get, set_
        for how, want in (("the flag not in it", None), ("the flag 0 in it", 0)):
            tc.move(g, g.hero(), BEACH); tc.run(g, 1.5); tc.move(g, g.hero(), NEAR_END); tc.run(g, 1.5); a = np.array(g.hero_pos()); f0 = get(g, FLAG)
            old = set(ts.quick_saves()); set_(g, FLAG, 0); g.press("f5"); tc.run(g, 2.0); new = [f for f in ts.quick_saves() if f not in old]
            got = saved_flag(new[0]) if len(new) == 1 else "no save"
            tc.move(g, g.hero(), BEACH); tc.run(g, 1.5); f1 = get(g, FLAG)
            loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff; g.take_log(); g.press("f9")
            back = al.wait_load(g, call, loads0, "C1_4", True, [0]); g._hero = 0; tc.run(g, 3.0); f2 = get(g, FLAG) if back else -1
            print("  old save on the dock, %s: at %s, flag there %d, in the save %s, on the sand %d, loaded %s, then %d" % (
                how, a.round().tolist(), f0, got, f1, back, f2), flush=True)
            res["old save on the dock, %s: made as meant" % how] = f0 == 1 and f1 == 0 and got == want
            res["old save on the dock, %s: forbidden after the load" % how] = back and f2 == 1
            if not back: break
            tc.keep_alive(g, hp=5000)
    finally:
        g.close(); shutil.rmtree(ts.SAVES, ignore_errors=True)
    return res

if __name__ == "__main__":
    ok = True
    for part in WANT:
        print("%s:" % part, flush=True)
        try: res = globals()[part]()
        except Exception as e:
            import traceback; traceback.print_exc(); res = {"%s ran (%s)" % (part, e): False}
        for k, v in res.items(): print("  %-62s %s" % (k, "ok" if v else "FAIL"))
        ok = ok and bool(res) and all(res.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)
