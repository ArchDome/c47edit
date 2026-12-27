"""Remastered and Restored: C1_4 - the town goes on all round the roofs (switch `roof_view`).

Owner 2026-12-25: "on this rooftop pass in c1_4, you can now see blank spots in the level. Could we extend the skybox and add more
buildings to fill in this view?" Stock: the painted city (C1-4_BackDrop/Backdrop, a ring of 15.6 m radius x 1000) covers the south
half, clouds the north (the garden's sea side), and between the roofs' walls and that ring there is nothing: plain grey, in which
the street's two apartment towers float.

What is added, all in the room C1-4_BackDrop, which the level draws first wherever the sky shows:
  RR_Roof_City  the painted city going on over the north side (routine ZSTDOBJ_DisableFogAndZBuffer and the room's lamps, like the
                stock ring): every real thing of the level is drawn over it.
  RR_Roof_Far   the same routine, no lamps: the rows of houses across the harbour, each with a veil of haze over it (the level's own
                C1_BackdropBlend_01, the picture that softens the ends of the painted city). No depth, so the faces stand in the
                order they must be painted, far to near; all have the see-through flag, because solid faces are drawn before those.
  RR_Roof_Near  the town itself, with depth and the level's own fog: houses in blocks round the level, low ones between the yard's
                wall and the two towers, and the street's own blocks once more (STREET): the roofs do not show the street's rooms.
                Those stand INSET inside the real houses, so down in the street the real ones cover them.
  RR_Roof_Again the houses of RR_Roof_Near once more, with the see-through flag: the painted sky (also the game's own ring) has no
                depth and comes after all solid faces of the room, so it paints over every house that rises into it. The solid
                ones have left their depth, so this copy shows exactly where a house is the nearest thing.
Houses = boxes with the pictures of the street's own far-away houses (their *_LowDetail meshes): the sides that can be seen + roof.
Nothing here is solid for 47: no collision shape and no script."""
import copy, struct
import numpy as np

ROOM = "C1-4_BackDrop"
SECTORS = 6                                                # the near houses in that many slices round the roofs: the engine skips a mesh that is off the screen
ALL = ("RR_Roof_City", "RR_Roof_Far") + tuple("RR_Roof_%s%d" % (k, i) for k in ("Near", "Again") for i in range(SECTORS))
EMPTY = ("RR_Roof_Near2", "RR_Roof_Again2"); NAMES = tuple(n for n in ALL if n not in EMPTY)      # slices without a house
CENTRE = (12.0, 2807.0)                                    # the painted ring's middle, x z
IDENTITY = bytes(12) + struct.pack("<f", 2.0)
CITY, HAZE = "Backdrop_06a", "C1_BackdropBlend_01"

# house kinds: size (along the W/E side, along the N/S side, height); picture and its part (u0, u1, v0, v1) per side; roof picture
K = lambda n, u, v0: dict((s, (n + "_" + s, u, 1 - u, v0, 1.0)) for s in "NESW")
KINDS = {
    "red":   ((1400, 800, 1400), dict(K("C1_Build01b_0000", .015, .002)), ("C1_Build01b_0000_T", .015, .985)),
    "tan":   ((1400, 2000, 2000), dict(K("C1_Build01_0000", .01, .002)), ("C1_Build01_0000_T", .015, .985)),
    "tan2":  ((2000, 1400, 2000), dict(K("C1_Build01a_0000", .01, .002)), ("C1_Build01b_0000_T", .015, .985)),
    "block": ((2020, 2020, 2050), dict(K("C1_Build02_0000", .005, .18)), ("C1_Build03_0000_T", .033, .967)),
    "slab":  ((2020, 2020, 3050), dict(K("C1_Build03_0000", .033, .238), S=("C1_Build03_0001_S", .033, .967, .307, 1.0)), ("C1_Build03_0000_T", .033, .967)),
    "wide":  ((3220, 2020, 2150), dict(K("C1_Build03_0001", .021, .307)), ("C1_Build03_0000_T", .033, .967)),
}
LOW, HIGH = ("red", "red", "tan", "tan2", "red", "tan"), ("block", "slab", "wide", "tan", "block")

VIEWS = ((3230.0, 4250.0), (5000.0, 2600.0), (-500.0, 3850.0), (-2000.0, 9000.0), (2750.0, -3000.0), (-4500.0, -2500.0), (-1100.0, 11600.0))


def house(kind, x, z, yaw, scale=1.0, tall=1.0, base=0.0, views=VIEWS, rim=0.0):
    """[(4 corners, uv, picture, flags)] of one box, seen from outside; only the sides that some view can see. A house lower than its
    picture loses the lower floors (the windows keep their size). rim: the walls stand that much above the roof."""
    (we, ns, h), sides, roof = KINDS[kind]; a, b, h = ns * scale / 2, we * scale / 2, h * scale * tall
    keep = min(1.0, tall)
    c, s = np.cos(np.radians(yaw)), np.sin(np.radians(yaw)); at = lambda u, y, w: (x + u * c + w * s, base + y, z - u * s + w * c)
    # corners left and right as seen from outside
    P = {"N": ((a, b), (-a, b)), "S": ((-a, -b), (a, -b)), "E": ((a, -b), (a, b)), "W": ((-a, b), (-a, -b))}; out = []
    for k, (l, r) in P.items():
        L, R = np.array(at(l[0], 0, l[1])), np.array(at(r[0], 0, r[1])); n = np.array([-(R - L)[2], (R - L)[0]]) * -1
        mid = np.array([(L[0] + R[0]) / 2, (L[2] + R[2]) / 2]); seen = max(((np.array(v) - mid) / np.linalg.norm(np.array(v) - mid)) @ n / np.linalg.norm(n) for v in views)
        if seen <= 0.02: continue
        pic, u0, u1, v0, v1 = sides[k]; v1 = v0 + (v1 - v0) * keep
        out.append((seen, ([at(r[0], 0, r[1]), at(r[0], h, r[1]), at(l[0], h, l[1]), at(l[0], 0, l[1])], [(u1, v1), (u1, v0), (u0, v0), (u0, v1)], pic, 0x20)))
    out = [f for _, f in sorted(out, key=lambda q: q[0])]; t, lo, hi = roof
    if rim:                                                # the walls' inner sides
        for k, (l, r) in P.items():
            out.append(([at(l[0], h - rim, l[1]), at(l[0], h, l[1]), at(r[0], h, r[1]), at(r[0], h - rim, r[1])], [(0, 1), (0, 0), (6, 0), (6, 1)], "Wall_01c", 0x20))
        h -= rim
    out.append(([at(a, h, -b), at(a, h, b), at(-a, h, b), at(-a, h, -b)], [(hi, hi), (hi, lo), (lo, lo), (lo, hi)], t, 0x20))
    return out


def ring(p, y0, y1, u0, u1, pic, flags, v0=0.0, v1=1.0):
    """A wall along the points p (x, z), seen from inside: p goes from right to left as 47 sees it (x to z, like the stock ring)."""
    out = []
    for i in range(len(p) - 1):
        (ax, az), (bx, bz) = p[i], p[i + 1]; ua, ub = (u0[i], u1[i]) if isinstance(u0, (list, tuple)) else (u0, u1)
        out.append(([(ax, y0, az), (ax, y1, az), (bx, y1, bz), (bx, y0, bz)], [(ua, v1), (ua, v0), (ub, v0), (ub, v1)], pic, flags))
    return out


def veil(p, y0, y1, dens, y2=None):
    """Haze over everything painted so far: `dens` 0..1 from the foot y0 up to y1, thinning out to nothing at y2 (without y2: from y0 on),
    and to nothing at both ends of the line."""
    u = lambda a: 0.03 + (1 - a) * 0.94; out = []; steps = [(y0, y1, 1, 1), (y1, y2, 1, 0)] if y2 else [(y0, y1, 1, 0)]; w = [0] + [dens] * (len(p) - 2) + [0]
    for (ax, az), (bx, bz), da, db in zip(p, p[1:], w, w[1:]):
        for lo, hi, a, b in steps: out.append(([(ax, lo, az), (ax, hi, az), (bx, hi, bz), (bx, lo, bz)], [(u(a * da), .5), (u(b * da), .5), (u(b * db), .5), (u(a * db), .5)], HAZE, 0x8220))
    return out


def along(p, step, rng):
    """Places along a path with uneven gaps: (x, z, direction in degrees of the way)."""
    for (ax, az), (bx, bz) in zip(p, p[1:]):
        n = np.hypot(bx - ax, bz - az); d = rng.uniform(0, step / 2)
        while d < n:
            yield ax + (bx - ax) * d / n, az + (bz - az) * d / n; d += step * rng.uniform(.75, 1.25)


# painted rows across the harbour, far to near: distance behind the line COAST, scale, step, share of high houses, haze at the foot and
# even haze afterwards
SHORE = ((2800, 1.0, 1750, .35, .95, .42), (0, .9, 1600, .22, .95, .3))
COAST = ((21000, 6500), (21000, 10500), (21000, 19000), (17000, 22500), (-17000, 22500), (-21000, 19000), (-21000, 10500), (-21000, 6500))
# the street's blocks: x0 z0 x1 z1 height kind (their *_LowDetail meshes)
# Lower than the real ones (1400-3050): the lit skyline in the south stays in sight over them.
STREET = ((300, -2000, 2300, -600, 1080, "tan"), (-3415, -2618, -1395, -598, 1150, "block"), (-800, -3750, 800, -2850, 1120, "tan"),
          (-3400, -4400, -1400, -3000, 900, "tan"), (-6310, -2100, -4260, -520, 1000, "block"), (-6310, -3880, -4260, -2200, 1180, "block"),
          (-8300, -900, -7500, 500, 1050, "red"), (-8300, -2500, -7500, -1100, 850, "red"), (-8300, 700, -7500, 2100, 950, "red"),
          (3020, -3810, 5210, -590, 860, "wide"), (-6300, -5600, -4300, -4200, 1050, "tan"), (-7036, -7665, -5036, -6265, 900, "tan"),
          (400, -6700, 1500, -5200, 1000, "tan2"), (2185, -6718, 4205, -4698, 1130, "block"), (5100, -6701, 6500, -4700, 900, "tan2"),
          (3640, -9620, 5660, -7600, 1200, "slab"), (-4800, -9100, -3800, -7750, 800, "red"), (-3500, -9350, -2500, -8000, 1000, "red"))
FRONT = {"tan": "C1_Build01_0000_S", "tan2": "C1_Build01a_0000_W", "red": "C1_Build01b_0000_W"}       # their north sides: the pictures of the bright sides (128 dots
                                                           # wide, not 64), darkened by the room's lamps; the others keep their dark ones with lit windows
INSET = 90.0
# low houses: kind x z turn height (share of the kind's); the first ones have a rim and things on the roof
NEAR = (("red", 6960, 2500, 4, .64), ("tan", 7450, 3850, -9, .43), ("red", 7010, 5250, 11, .74), ("tan2", 7520, 6650, -5, .4), ("red", 6990, 7950, 8, .56),
        ("block", 8060, 3300, 3, .42), ("red", 8350, 5050, -12, .92), ("tan", 8560, 6300, 9, .52), ("tan2", 8900, 7650, -14, .6), ("red", 7720, 2350, -3, .8),
        ("red", 7330, 9200, -7, .66), ("tan2", 8350, 9550, 5, .5), ("tan", 9900, 9650, -3, .62), ("red", 5700, 7080, 3, .5),
        ("red", -7350, 6950, 4, .7), ("tan", -7800, 5000, -5, .45), ("red", -7500, 3150, 8, .8))
# things on their roofs, copied from the yard and the roofs of the level: house, thing, place on the roof (shares of its half width), turn, size
VENT, FAN, PIPES = "VentilationBox_01", "fan_Box_01", "VentPipes_01"
THINGS = ((0, VENT, .2, .3, 10, 1.5), (0, PIPES, -.4, -.45, 0, 1.2), (0, FAN, -.3, .65, 90, 1.3), (1, FAN, .5, -.2, 0, 1.6), (1, PIPES, -.5, .5, 40, 1.4), (1, VENT, -.1, -.6, 80, 1.6),
          (2, PIPES, .3, .1, 20, 1.3), (2, VENT, -.4, -.5, 0, 1.5), (3, VENT, -.2, .3, 95, 1.7), (3, PIPES, .5, -.4, 0, 1.3), (4, FAN, .1, .1, 30, 1.6), (6, PIPES, 0, .3, 0, 1.4), (10, PIPES, -.2, .4, 0, 1.3))
MASTS = ((0, .6, -.7, 420), (1, .1, .1, 620), (2, -.6, .7, 380), (3, -.7, -.6, 520), (6, .5, -.5, 560), (10, .5, -.6, 480))      # house, place, height
RIM = 55.0
SEA = -700.0                                               # feet of the houses: below the harbour's water


def circle(r, a, b, n): return [(CENTRE[0] + r * np.cos(t), CENTRE[1] + r * np.sin(t)) for t in np.radians(np.linspace(a, b, n))]


def city():
    p = circle(15300, -15, 195, 15); n = len(p) - 1
    return ring(p, 250, 2650, [i % 2 for i in range(n)], [1 - i % 2 for i in range(n)], CITY, 0x220)


# the harbour's water out to the far shore, without the game's fog (that is plain grey long before the shore): share of the way from the
# roof to COAST, haze there
WATER, WATER_Y = ((.1, 0), (.3, .12), (.6, .35), (1.0, .6)), -1100


def water():
    E = np.array(VIEWS[0]); path = [np.array(q, float) for q in COAST]; at = lambda q, t: E + (q - E) * t; f, haze = [], []; u = lambda a: .03 + (1 - a) * .94
    for a, b in zip(path, path[1:]):
        for (t0, h0), (t1, h1) in zip(WATER, WATER[1:]):
            P = [at(a, t0), at(a, t1), at(b, t1), at(b, t0)]; Q = [(q[0], WATER_Y, q[1]) for q in P]
            f.append((Q, [(q[0] / 1600, q[1] / 1600) for q in P], "Ocean_01", 0)); haze.append((Q, [(u(h), .5) for h in (h0, h1, h1, h0)], HAZE, 0))
    return f + haze


def far():
    rng = np.random.default_rng(47); f = water()
    def row(path, scale, step, high, foot, even, base):
        r = []
        for x, z in along(path, step, rng):
            hi = rng.random() < high; kind = str(rng.choice(HIGH if hi else LOW))
            x += rng.uniform(-.25, .25) * step; z += rng.uniform(-.25, .25) * step
            r.extend(house(kind, x, z, rng.uniform(-14, 14), scale * rng.uniform(.85, 1.15), rng.uniform(.9, 1.45) if hi else rng.uniform(.7, 1.0), base)[:-1])      # (no roof: a pixel high from here)
        f.extend(sorted(r, key=lambda q: q[2]))                                  # by picture: each change of picture costs time
        f.extend(veil(path, base - 200, base + 60, foot, base + 1150 * scale)); f.extend(veil(path, base - 200, base + 1200, even, base + 4200))
    for d, s, st, hi, foot, even in SHORE: row([(x + np.sign(x) * d, z + (d if z > 12000 else 0)) for x, z in COAST], s, st, hi, foot, even, SEA)
    return [(P, uv, pic, 0x8220) for P, uv, pic, _ in f]


def sheet(x0, z0, x1, z1, y, pic, tile, n=4000.0):
    """Level ground in squares of about `n`, seen from above."""
    f = []; xs, zs = (np.linspace(a, b, max(1, int(round((b - a) / n))) + 1) for a, b in ((x0, x1), (z0, z1)))
    for a, b in zip(xs, xs[1:]):
        for c, d in zip(zs, zs[1:]):
            u, v = (b - a) / tile, (d - c) / tile; f.append(([(b, y, c), (b, y, d), (a, y, d), (a, y, c)], [(u, 0), (u, v), (0, v), (0, 0)], pic, 0x20))
    return f


# ground: x0 z0 x1 z1 height picture size of one tile; a little under the real road (0) and well under the harbour's waves (-687)
GROUND = ((-15500, -17500, 16500, -600, -35, "Asphalt_01", 400.0), (6700, -600, 16500, 10500, -35, "Asphalt_01", 400.0), (4450, 5950, 6700, 8000, -35, "Asphalt_01", 400.0), (-15500, -600, -8900, 10500, -35, "Asphalt_01", 400.0), (-8900, 2200, -6600, 8000, -35, "Asphalt_01", 400.0))


# the quay under the houses at the harbour: lines x z, the water on the left (seen from the water)
QUAY = (((16500, 10500), (6700, 10500), (6700, 8000), (4450, 8000)), ((-5650, 8000), (-8900, 8000), (-8900, 10500), (-15500, 10500)))


def quay():
    """(seen from the water)"""
    f = []
    for line in QUAY:
        for (ax, az), (bx, bz) in zip(line, line[1:]):
            n = max(1, round(np.hypot(bx - ax, bz - az) / 3000)); X, Z = np.linspace(ax, bx, n + 1), np.linspace(az, bz, n + 1); u = np.hypot(bx - ax, bz - az) / n / 700
            for i in range(n): f.append(([(X[i + 1], -1150, Z[i + 1]), (X[i + 1], -5, Z[i + 1]), (X[i], -5, Z[i]), (X[i], -1150, Z[i])], [(u, 1), (u, 0), (0, 0), (0, 1)], "Wall_08", 0x20))
    return f


def thing(lv, name, at, turn, size):
    """Faces of one of the level's own small meshes, set down at `at` (its foot)."""
    import c47mesh as M
    o = next(o for o in lv.objects if o.name == name and M.has_mesh(lv, o)); m = M.mesh_raw(lv, o); v = np.frombuffer(m["verts"], "<f4").reshape(-1, 3).astype(float) * size
    t, q = np.frombuffer(m["tris"], "<u2").reshape(-1, 3) // 2, np.frombuffer(m["quads"], "<u2").reshape(-1, 4) // 2; uv = np.frombuffer(m["uv1"], "<f4").reshape(-1, 4, 2)
    c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn)); v[:, 1] -= v[:, 1].min(); w = np.c_[v[:, 0] * c + v[:, 2] * s, v[:, 1], v[:, 2] * c - v[:, 0] * s] + np.array(at); out = []; k = 0
    for i, ix in enumerate([tuple(a) + (a[2],) for a in t] + [tuple(a) for a in q]):                      # (a triangle = a square with its last corner twice)
        fl, _, pic = struct.unpack_from("<3H", m["ftx"], i * 12)
        if not fl & 0x30: continue
        u = [tuple(map(float, a)) for a in uv[k]]; k += 1
        if i < len(t): u[3] = u[2]
        out.append(([tuple(w[a]) for a in ix], u, pic, 0x20))
    return out


def mast(x, y, z, h, a=9.0):
    P = [(x - a, z - a), (x - a, z + a), (x + a, z + a), (x + a, z - a)]; out = []
    for (ax, az), (bx, bz) in zip(P, P[1:] + P[:1]): out.append(([(ax, y, az), (ax, y + h, az), (bx, y + h, bz), (bx, y, bz)], [(0, 6), (0, 0), (1, 0), (1, 6)], "iron_bar_04", 0x20))
    return out


def near(lv=None):
    """Without a level: all but the things on the roofs."""
    rng = np.random.default_rng(1998); f = quay()
    for g in GROUND: f += sheet(*g)
    size = lambda k: 1.0 if k == "red" else .75
    def on_roof(i, u, w):
        k, x, z, yaw, tall = NEAR[i]; (we, ns, h), _, _ = KINDS[k]; c, s = np.cos(np.radians(yaw)), np.sin(np.radians(yaw)); u, w = u * ns / 2 * size(k), w * we / 2 * size(k)
        return x + u * c + w * s, h * size(k) * tall - RIM, z - u * s + w * c
    for k, x, z, yaw, tall in NEAR: f += house(k, x, z, yaw, size(k), tall, rim=RIM)
    if lv is not None:
        for i, name, u, w, turn, big in THINGS: f += thing(lv, name, on_roof(i, u, w), turn, big)
    for i, u, w, h in MASTS: f += mast(*on_roof(i, u, w), h)
    for x0, z0, x1, z1, h, k in STREET:
        (we, ns, hh), sides, roof = KINDS[k]; w, d = x1 - x0 - 2 * INSET, z1 - z0 - 2 * INSET
        g = house(k, 0, 0, 0, tall=(h - 20) / hh, views=[(v[0] - (x0 + x1) / 2, v[1] - (z0 + z1) / 2) for v in VIEWS])
        g = [(P, uv, FRONT[k] if pic == sides["N"][0] and k in FRONT else pic, fl) for P, uv, pic, fl in g]
        f += [([((x0 + x1) / 2 + p[0] * w / ns, p[1], (z0 + z1) / 2 + p[2] * d / we) for p in P], uv, pic, fl) for P, uv, pic, fl in g]
    # blocks round the level: x z of the grid, no house over the sea, the garden or what stands there already
    taken = [(x0, z0, x1, z1) for x0, z0, x1, z1, _, _ in STREET] + [(8130, -1400, 10320, 1820), (8900, 2100, 11300, 4200), (6831, -5692, 9000, -3687), (5390, -2610, 7410, -590)]
    for gx in np.arange(-15500, 17500, 2300.0):
        for gz in np.arange(-17000, 10500, 2300.0):
            if -9300 < gx < 8900 and gz > -10200: continue
            if gx < 0 and gz > 8800: continue
            x, z = gx + rng.uniform(-350, 350), gz + rng.uniform(-350, 350); away = np.hypot(x - VIEWS[0][0], z - VIEWS[0][1]); hi = rng.random() < .2 and away < 9000; k = str(rng.choice(HIGH if hi else LOW))
            if any(x0 - 1100 < x < x1 + 1100 and z0 - 1100 < z < z1 + 1100 for x0, z0, x1, z1 in taken): continue
            g = house(k, x, z, rng.uniform(-9, 9), rng.uniform(.8, .95), rng.uniform(.9, 1.15) if hi else rng.uniform(.55, .95) * (1 if away < 9000 else .55), 0.0 if gz < 8000 else SEA)
            if away < 13500: f += g                              # farther out there is nothing but fog
    return f


# ---------------------------------------------------------------- only what can be seen
def _grid(x0, x1, z0, z1, y, step): return [(x, y, z) for x in np.arange(x0, x1 + 1, step) for z in np.arange(z0, z1 + 1, step)]


# where the camera can be: yard, stairs' top and platforms, roof way, garden, helipad, street, side street, dock
EYES = np.array(_grid(3300, 6300, 400, 5800, 190, 1500) + _grid(2700, 4300, 3500, 5000, 920, 800) + _grid(3100, 3400, 3300, 5000, 1430, 850) + _grid(-5000, 4000, 4500, 9000, 220, 1500)
                + _grid(-900, 600, 3100, 4600, 1200, 750) + _grid(-3000, 6300, -500, 200, 190, 1500) + _grid(2300, 3200, -5000, -700, 190, 1400) + [(-1100, -390, 11600), (500, -390, 12500), (-1100, 200, 11600)], float)
RING_FOOT, RING_NEAR, RING_FAR = 382.0, 12800.0, 15600.0                          # the level's painted ring round CENTRE


ONCE = 8500.0                                               # houses farther than this from the roof way write no depth and are drawn once
PIXELS = 80                                                 # a face that never covers more of a 1280 x 720 picture is left out


def seen(faces):
    """(seen from any of EYES behind the other faces of the list, and that before the painted ring), a yes / no per face."""
    Q = np.array([[np.array(p, float) for p in P] for P, _, _, _ in faces]); A = Q[:, 0]; N = np.cross(Q[:, 1] - A, Q[:, 2] - A)
    tr = np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]); a0 = tr[:, 0]; e1, e2 = tr[:, 1] - a0, tr[:, 2] - a0; big = np.linalg.norm(np.cross(e1, e2), axis=1) > 4e4; a0, e1, e2 = a0[big], e1[big], e2[big]
    at = np.array([(u, v) for u in (.03, .35, .65, .97) for v in (.03, .35, .65, .97)]); u, v = at.T; w = np.stack([(1 - u) * (1 - v), (1 - u) * v, u * v, u * (1 - v)], 1); S = np.einsum("pk,fkc->fpc", w, Q)
    vis, ring = np.zeros(len(Q), bool), np.zeros(len(Q), bool)
    for eye in EYES:
        s = eye - a0; q = np.cross(s, e1); t0 = (e2 * q).sum(1); e = eye[[0, 2]] - np.array(CENTRE, float)
        for i in np.where(((A - eye) * N).sum(1) > 0)[0]:
            if ring[i]: continue
            d = S[i] - eye; h = np.cross(d[:, None, :], e2[None]); a = (e1[None] * h).sum(2); ok = abs(a) > 1e-9; f = np.where(ok, 1 / np.where(ok, a, 1), 0)
            uu, vv, t = f * (s[None] * h).sum(2), f * (d @ q.T), f * t0[None]; free = ~(ok & (uu >= 0) & (vv >= 0) & (uu + vv <= 1) & (t > 1e-4) & (t < .997)).any(1)
            far2 = (d * d).sum(1); px = (free * abs(d @ N[i]) / far2 ** 1.5).mean() * 865000                      # (|N| = the face's area; 930 pixels to one radian)
            if px < PIXELS: continue
            vis[i] = True; flat = np.hypot(d[:, 0], d[:, 2]); b = (d[:, [0, 2]] / flat[:, None]) @ e; c = b * b - e @ e; far, near = -b + np.sqrt(c + RING_FAR ** 2), -b + np.sqrt(np.maximum(c + RING_NEAR ** 2, 1))
            ring[i] = (free & (d[:, 1] / flat > np.minimum((RING_FOOT - eye[1]) / far, (RING_FOOT - eye[1]) / near) - .01)).any()
    return vis, ring


# ---------------------------------------------------------------- the level edit
# the pictures' ids in C1_4 (test_roof_view.py compares them with the level's names)
TEX = {"Wall_01c": 2752, "iron_bar_04": 1704, "Asphalt_01": 1799, "Backdrop_06a": 3, "C1_BackdropBlend_01": 1, "C1_Build01_0000_E": 1978, "C1_Build01_0000_N": 1893, "C1_Build01_0000_S":
       1969, "C1_Build01_0000_T": 2204, "C1_Build01_0000_W": 1894, "C1_Build01a_0000_E": 2143, "C1_Build01a_0000_N": 2141, "C1_Build01a_0000_S": 2144,
       "C1_Build01a_0000_W": 2142, "C1_Build01b_0000_E": 1965, "C1_Build01b_0000_N": 1947, "C1_Build01b_0000_S": 1958, "C1_Build01b_0000_T": 2103,
       "C1_Build01b_0000_W": 1948, "C1_Build02_0000_E": 1908, "C1_Build02_0000_N": 1909, "C1_Build02_0000_S": 1977, "C1_Build02_0000_W": 1999,
       "C1_Build03_0000_E": 2231, "C1_Build03_0000_N": 2232, "C1_Build03_0000_T": 1824, "C1_Build03_0000_W": 1822, "C1_Build03_0001_E": 2057,
       "C1_Build03_0001_N": 2058, "C1_Build03_0001_S": 2062, "C1_Build03_0001_W": 2059, "Ocean_01": 2511, "Wall_08": 459}


def _add(lv, room, donor, name, faces, dbl):
    from rr_garden_route import _mesh
    org = np.mean([q for f in faces for q in f[0]], axis=0).round(); verts, quads, recs, uvs = [], [], [], []
    for P, uv, pic, fl in faces:
        quads.append(range(len(verts), len(verts) + 4)); verts += [np.array(q) - org for q in P]; recs.append((fl, 0, TEX.get(pic, pic), 0, 0, 0)); uvs += [c for q in uv for c in q]
    h = list(lv.header(donor.hoff)); h[1] = 0; h[6:13] = _mesh(lv, verts, [], [tuple(q) for q in quads], recs, uvs)
    return lv.insert_object(room, name, h, dbl, tuple(float(c) for c in org), IDENTITY)


def apply(lv, tag):
    """Returns a note for the build log, or None (another level, already there)."""
    if tag != "C1_4": return None
    room = [o for o in lv.objects if o.name == ROOM and o.classname == "ZROOM"]
    if len(room) != 1 or any(o.name in NAMES for o in lv.objects): return None
    room = room[0]; stock = {o.name: o for o in lv.objects if o.path[-1:] == [ROOM]}; lit, bare = stock["Backdrop"], stock["Backdrop Patch_02"]
    plain = copy.deepcopy(lit.dbl); [e for e in plain.entries if e[0] == 4][0][2] = ""                     # no routine: fog and depth as usual
    del plain.entries[[e[0] for e in plain.entries].index(6, 4) + 1:]                                      # (and not the routine's own values)
    n = near(lv); vis, ring = seen(n)                                            # each face costs time: leave out what nobody can see
    n, vis, ring = zip(*sorted(zip(n, vis, ring), key=lambda q: str(q[0][2])))       # by picture (both have the depth to sort them on the screen)
    side = lambda f: int((np.degrees(np.arctan2(np.mean([p[2] for p in f[0]]) - VIEWS[0][1], np.mean([p[0] for p in f[0]]) - VIEWS[0][0])) + 180 / SECTORS) % 360 // (360 / SECTORS))
    parts = [(city(), lit, copy.deepcopy(lit.dbl)), (far(), bare, copy.deepcopy(bare.dbl))]
    dist = lambda f: float(np.hypot(np.mean([p[2] for p in f[0]]) - VIEWS[0][1], np.mean([p[0] for p in f[0]]) - VIEWS[0][0]))
    flat = lambda f: f[2] in ("Ocean_01", "Asphalt_01"); once = lambda f: dist(f) > ONCE and not flat(f)          # far houses: only after the ring, from the back to the front
    parts += [([f for f, k in zip(n, vis) if k and side(f) == i and not once(f)], lit, copy.deepcopy(plain)) for i in range(SECTORS)]
    parts += [([(f[0], f[1], f[2], 0x220) for f in sorted((f for f, k in zip(n, vis) if k and side(f) == i and once(f)), key=lambda f: -dist(f))]
                + [(f[0], f[1], f[2], 0x220) for f, k in zip(n, ring) if k and side(f) == i and not flat(f) and not once(f)], lit, copy.deepcopy(plain)) for i in range(SECTORS)]
    parts = [(n,) + p for n, p in zip(ALL, parts) if p[0]]
    if tuple(p[0] for p in parts) != NAMES: raise ValueError("roof view: the slices with houses changed, correct EMPTY: %s" % [(p[0], len(p[1])) for p in parts])
    for name, faces, donor, dbl in parts: _add(lv, room, donor, name, faces, dbl)
    return "roof view: %s faces" % " + ".join(str(len(f)) for _, f, _, _ in parts)
