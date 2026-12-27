"""Remastered and Restored: C1_4 - the jump route from the garden's drain to Lee Hong's dock (switch `garden_route`).

Owner, 2026-12-25 (tasks/notes/garden-route/PLAN.md): jump off the drain sill -> a thin new beach along the wall and the
cliff -> hop over rocks under the mansion -> up on the boat dock -> sneak in. Same day, later: rocks "underneath the mansion just
all over, so if you approach from the right side you can also make your way over"; no thin posts, the mansion's own legs hide him.
World units are cm, y up; the sea sheet (OceanWater) is at y -687, the drain sill at -650, the dock deck at -580.

room_boxes()  The level draws only the rooms the camera is in or looks into; the outside room (C1-4_TriadLeaderHQOutside)
              is a set of ZBOUND boxes, and they leave holes: the right-hand cliff below y 0 (x -850..4400, z 8100..9000)
              and the middle of the space under the mansion (x -559..1000). With the camera in a hole nothing is drawn
              (playtest 042, snapshot 014). New boxes fill both; they stay clear of the basement's rooms (ElevatorRoom02
              x -400..900 z 8000..8700, ElevatorShaft01 x -570..-340 z 12465..12710, SewerStairs_01#2 x 700..1200 z 7600..8100).
ground()      Two strips of sand and 24 rocks: new solid objects (Background 1, as Cliff-inna-water) in the outside room, with
              meshes made here from numbers and the level's own textures (Sand_01b, CliffWall_01). 47 walks off their edges
              like off any other (measured 2026-12-25) and drowns; the gaps are 0.8-0.95 m, a standing jump with run + forward
              in the air carries him about 2 m, one with forward alone 0.6-1 m.
forbidden()   Where 47 may not be. The level's own zone at the dock (NoGoTraidHQ3) covers only the deck from z 11102 to 12102: a
              guard who saw him on the rocks or on the near end of the dock did nothing. More boxes of the same kind.
The walls at the dock (NoWalk_10-15) and above the beach (NoWalk_07-09) are gone with water_walls: the route needs it.
"""
import copy, math, struct
import numpy as np

ROOM = "C1-4_TriadLeaderHQOutside"
PREFIX = "RR_Route_"
SEA = -687.0

# ---------------------------------------------------------------- 1. the holes in the outside room
BOXES = {                                                   # name: (min, max), world cm
    "RR_Route_Bound_Cliff": ((900.0, -1000.0, 8105.0), (4400.0, 0.0, 9000.0)),
    "RR_Route_Bound_Cliff2": ((-850.0, -830.0, 8700.0), (900.0, 0.0, 9000.0)),
    "RR_Route_Bound_Under1": ((-560.0, -1000.0, 10800.0), (1000.0, -50.0, 12465.0)),
    "RR_Route_Bound_Under2": ((-340.0, -1000.0, 12465.0), (1000.0, -50.0, 12710.0)),
    "RR_Route_Bound_Under3": ((-560.0, -1000.0, 12710.0), (1000.0, -50.0, 13200.0)),
}

# ---------------------------------------------------------------- 2. the beach: (inner x, z), (outer x, z), west to east
# The inner edge lies inside the wall / cliff (its line at y -600), the outer one is where the sand meets the sea.
BEACH = [((-3860, 9340), (-3890, 9385)), ((-3780, 9340), (-3795, 9465)), ((-3701, 9340), (-3710, 9510)),
         ((-3699, 9262), (-3690, 9515)), ((-3500, 9260), (-3500, 9540)), ((-3301, 9262), (-3310, 9525)),
         ((-3299, 9340), (-3290, 9522)), ((-3100, 9340), (-3095, 9535)), ((-2901, 9340), (-2915, 9505)),
         ((-2899, 9190), (-2890, 9500)), ((-2700, 9190), (-2705, 9400)), ((-2500, 9190), (-2490, 9385)),
         ((-2301, 9190), (-2305, 9400)), ((-2299, 9222), (-2290, 9402)), ((-2145, 9222), (-2190, 9410)),
         ((-2030, 9095), (-2075, 9385)), ((-1812, 9154), (-1910, 9365)), ((-1631, 9293), (-1785, 9465)),
         ((-1490, 9490), (-1635, 9670)), ((-1329, 9563), (-1470, 9750)), ((-1200, 9700), (-1375, 9835)),
         ((-1102, 9886), (-1310, 9975)), ((-1040, 10095), (-1200, 10235)), ((-884, 10199), (-990, 10390)),
         ((-754, 10268), (-835, 10485)), ((-700, 10268), (-725, 10470)), ((-606, 10247), (-625, 10395)),
         ((-540, 10238), (-550, 10320))]
# The sand on the right, at the foot of the cliff beside the front door's bridge: from the slope he comes down round the corner
SAND_RIGHT = [((600, 9384), (640, 9440)), ((520, 9430), (605, 9530)), ((465, 9466), (560, 9620)), ((395, 9530), (520, 9700)),
              ((329, 9592), (492, 9790)), ((270, 9690), (475, 9880)), ((230, 9760), (458, 9950)), ((205, 9950), (440, 10020)),
              ((198, 9965), (415, 10095)), ((185, 9968), (340, 10135)), ((160, 9970), (250, 10115)), ((115, 9972), (150, 10080))]
# across the beach: (share of the way from the inner to the outer edge, height); past 1.0 the sand goes on under water
PROFILE = [(0.0, -634.0), (0.35, -648.0), (0.7, -665.0), (1.0, -686.0), (1.14, -704.0), (1.15, -900.0)]
GATE_Y = -662.0                                             # the sand in the gateway: its edge faces the drain sill

# ---------------------------------------------------------------- 3. the rocks: name -> (outline x, z ...; top y)
# The mansion's 24 legs (FoundationPoles, 60 cm square, y -1000..0) hide 47 from the dock whichever way he stands.
# Rocks 1-5 lead from the drain's beach to the dock, 6-24 come from the sand on the right. Kept clear of: the lift by the dock
# (LiftA01 ColiBox_01, an invisible solid box x -1200..-1000, z 12100..12300 - so the way up is in front of it), the basement
# lift's shaft (x -570..-350, z 12490..12710; its own room starts at z 12465: standing there the world would vanish).
LEGS = [(x, z) for z in (11000.0, 13000.0) for x in (-800.0, -400.0, 0.0, 400.0, 800.0)] + \
       [(x, z) for z in (11400.0, 11800.0, 12200.0, 12600.0) for x in (-800.0, 800.0)] + \
       [(x, z) for z in (11600.0, 12000.0, 12400.0) for x in (-200.0, 200.0)]
ROCKS = {
    "RR_Route_Rock1": ([(-908, 10625), (-865, 10580), (-785, 10577), (-735, 10625), (-730, 10710), (-775, 10772),
                        (-865, 10774), (-912, 10715)], -640.0),
    "RR_Route_Rock2": ([(-892, 10900), (-820, 10866), (-730, 10868), (-660, 10915), (-635, 10985), (-655, 11075),
                        (-725, 11120), (-820, 11123), (-892, 11085), (-906, 10985)], -636.0),
    "RR_Route_Rock3": ([(-892, 11255), (-815, 11214), (-725, 11217), (-655, 11285), (-632, 11380), (-650, 11465),
                        (-720, 11508), (-820, 11512), (-894, 11475), (-908, 11370)], -632.0),
    "RR_Route_Rock4": ([(-822, 11615), (-775, 11600), (-690, 11601), (-640, 11622), (-644, 11658), (-695, 11684),
                        (-780, 11685), (-826, 11662)], -642.0),
    "RR_Route_Rock5": ([(-890, 11800), (-820, 11774), (-725, 11776), (-655, 11810), (-632, 11870), (-655, 11940),
                        (-730, 11985), (-820, 11984), (-892, 11945), (-906, 11865)], -636.0),
    # by the lift: a ledge towards the deck in front of it, and ground behind the leg at (-800, 12200)
    "RR_Route_Rock19": ([(-906, 12092), (-858, 12077), (-762, 12074), (-685, 12108), (-643, 12185), (-655, 12275),
                         (-712, 12336), (-792, 12342), (-862, 12305), (-901, 12215)], -634.0),
}


def blob(x, z, r, shape):
    """An uneven rock's outline round (x, z); `shape` picks one of the forms (9-11 corners, longer one way than the other)."""
    n = 9 + shape % 3; out = []
    for k in range(n):
        t = 2 * math.pi * k / n + shape * 0.7
        q = r * (1 + 0.11 * math.sin(2 * t + shape) + 0.07 * math.sin(3 * t + shape * 2.1) + 0.04 * math.sin(5 * t + shape * 0.9))
        out.append((x + q * math.cos(t), z + q * math.sin(t)))
    return out


# number: (x, z, about how big, form, top y). Fitted so that every jump of WEB is 85-95 cm (test_garden_route.py data)
MORE = {
    6: (369, 10308, 89, 19, -644), 7: (406, 10615, 139, 22, -633), 8: (386, 10981, 138, 25, -640), 9: (-2, 10984, 165, 28, -628),
    10: (-403, 10968, 162, 31, -639), 11: (338, 11316, 97, 11, -648), 12: (203, 11628, 158, 37, -630), 13: (-201, 11619, 157, 40, -642),
    14: (-509, 11548, 70, 43, -647), 15: (233, 11999, 120, 46, -637), 16: (220, 12364, 160, 49, -626), 17: (-176, 12351, 141, 52, -641),
    18: (-484, 12265, 76, 52, -649), 20: (655, 11193, 129, 23, -645), 21: (886, 11455, 158, 54, -631),
    22: (853, 11830, 161, 33, -640), 23: (580, 12097, 136, 70, -647), 24: (-143, 11992, 141, 73, -635),
}
ROCKS.update({"RR_Route_Rock%d" % n: (blob(x, z, r, f), float(top)) for n, (x, z, r, f, top) in MORE.items()})
# Small low stones against the rocks, on sides nobody jumps from or to: rock -> (x, z, size, top y)
STONES = {
    "RR_Route_Rock1": ((-928, 10679, 26, -666),),
    "RR_Route_Rock3": ((-623, 11302, 40, -667),),
    "RR_Route_Rock5": ((-615, 11897, 37, -668),),
    "RR_Route_Rock6": ((472, 10293, 27, -673),),
    "RR_Route_Rock7": ((571, 10615, 34, -669),),
    "RR_Route_Rock9": ((29, 10806, 31, -670),),
    "RR_Route_Rock10": ((-396, 10780, 38, -666),),
    "RR_Route_Rock11": ((236, 11279, 28, -671),),
    "RR_Route_Rock13": ((-338, 11751, 42, -672),),
    "RR_Route_Rock14": ((-481, 11464, 32, -668),),
    "RR_Route_Rock17": ((-59, 12448, 36, -674),),
    "RR_Route_Rock18": ((-459, 12188, 26, -670),),
    "RR_Route_Rock21": ((1052, 11410, 30, -667),),
    "RR_Route_Rock22": ((1038, 11883, 37, -672),),
    "RR_Route_Rock23": ((605, 12240, 27, -668),),
}
WEB = [(1, 2), (2, 3), (3, 4), (4, 5), (6, 7), (7, 8), (8, 9), (9, 10), (10, 2), (8, 11), (11, 12), (12, 13), (13, 14), (14, 3), (14, 4),
       (12, 15), (15, 16), (16, 17), (17, 18), (18, 19), (19, 5), (8, 20), (20, 21), (21, 22), (22, 23), (23, 15), (13, 24), (24, 17)]
SAND_TEX, ROCK_TEX = "Sand_01b", "CliffWall_01"
TEX_FROM = {SAND_TEX: ("C1-4_RoadOutside04", "Sphere02"), ROCK_TEX: (ROOM, "Cliff-inna-water")}   # stock users of both


def _wobble(x, z, amount):
    """The same small unevenness for the same spot in every build."""
    return amount * (math.sin(x * 0.031 + z * 0.017) + math.sin(x * 0.013 - z * 0.041 + 1.7)) / 2


def _facing(tri, out):
    """tri's corners in the engine's order: it draws the side cross(b - a, c - a) points AWAY from (measured on the
    level's own ground and walls)."""
    a, b, c = (np.array(p, float) for p in tri)
    return tri if float(np.cross(b - a, c - a) @ np.array(out, float)) < 0 else (tri[0], tri[2], tri[1])


def beach_faces(line=None):
    """[((3 world points), (3 uv))]"""
    rows = []
    for (ix, iz), (ox, oz) in line or BEACH:
        gate = -3700 < ix < -3300 and iz < 9290
        row = []
        for s, y in PROFILE:
            x, z = ix + (ox - ix) * s, iz + (oz - iz) * s
            if gate and s < 0.7: y = min(y, GATE_Y + (0 if s == 0 else 5))
            if 0 < s < 1: y += _wobble(x, z, 4.0)
            row.append((x, y, z))
        rows.append(row)
    F = []
    def quad(a, b, c, d, out, uv):
        for t in ((a, b, c), (a, c, d)):
            t = _facing(t, out); F.append((t, tuple(uv(p) for p in t)))
    flat = lambda p: (p[0] / 260.0, p[2] / 260.0)
    side = lambda p: ((p[0] + p[2]) / 260.0, p[1] / 260.0)
    for r, q in zip(rows, rows[1:]):
        for k in range(len(PROFILE) - 2):
            quad(r[k], q[k], q[k + 1], r[k + 1], (0, 1, 0), flat)
        o = np.array(r[-1]) - np.array(r[0]); o[1] = 0
        quad(r[-2], q[-2], q[-1], r[-1], o, side)
        # the gateway's edge towards the drain, and the ends
        if r[0][2] < 9290 and q[0][2] < 9290 and r[0][0] < -3300:
            quad(r[0], q[0], (q[0][0], -900.0, q[0][2]), (r[0][0], -900.0, r[0][2]), (0, 0, -1), side)
    for r, q in ((rows[0], rows[1]), (rows[-1], rows[-2])):
        out = np.array(r[2]) - np.array(q[2]); out[1] = 0
        for k in range(len(PROFILE) - 2):
            a, b = r[k], r[k + 1]
            quad(a, b, (b[0], -900.0, b[2]), (a[0], -900.0, a[2]), out, side)
    return F


def rock_faces(outline, top):
    pts = np.array(outline, float); c = pts.mean(0); F = []
    ring = lambda k, y, wob: [(c[0] + (p[0] - c[0]) * k, y + _wobble(p[0] * 3, p[1] * 3, wob), c[1] + (p[1] - c[1]) * k)
                              for p in pts]
    rings = [ring(0.55, top, 5.0), ring(1.0, top - 7, 5.0), ring(1.05, SEA - 6, 0.0), ring(0.85, -900.0, 0.0)]   # undercut: a
    # jump that falls short sinks past the rock (a wider foot held him standing between two rocks, neck-deep)
    n = len(pts)
    run = [0.0]
    for i in range(n): run.append(run[-1] + float(np.hypot(*(pts[(i + 1) % n] - pts[i]))))
    flat = lambda p: (p[0] / 210.0, p[2] / 210.0)
    mid = (c[0], top + 2, c[1])
    for i in range(n):
        j = (i + 1) % n
        t = _facing((mid, rings[0][i], rings[0][j]), (0, 1, 0)); F.append((t, tuple(flat(p) for p in t)))
        for k in range(3):
            a, b, d, e = rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]
            out = (0, 1, 0) if k == 0 else ((a[0] + b[0]) / 2 - c[0], 0, (a[2] + b[2]) / 2 - c[1])
            u = {a: run[i], e: run[i], b: run[i + 1], d: run[i + 1]}
            for t in ((a, b, d), (a, d, e)):
                t = _facing(t, out)
                F.append((t, tuple(flat(p) if k == 0 else (u[p] / 210.0, p[1] / 210.0) for p in t)))
    return F


# ---------------------------------------------------------------- 4. where 47 may not be: the rest of the dock, the rocks
# How the level does it: a ZBoxPrimitive (scaleX/Y/Z = half its size) with the script ZGEOM_CheckInside, whose two references
# are 47 (the only one it watches) and the guards' invisible leader. It tells the leader when 47 comes in (scene int
# HitmanNotAllowedHere = 1) and when he leaves; the leader then asks NoGoList whether another box still holds him (0 only if
# not). So a new box needs the same script and a place on that list, and its name may not contain "Restaurant" (another flag).
# Readers of the flag: every guard's ValidateAttack, each with !HeroDressedUp() (a Red Dragon's or bodyguard's clothes pass).
# Lee Hong's and the tower men attack at sight, the other guards of the level warn first (rr_trespass.py).
# Left out on purpose: both strips of sand, the cliff, the bridge (all above or beside these boxes), the lift's cabin (z 12100 on,
# free in the stock game too), the basement lift's shaft (x -570..-350, z from 12490) and the basement (y below -1100).
NOGO_LIST, NOGO_DONOR = "NoGoList", "NoGoTraidHQ3"
NOGO_Y = (-700.0, -270.0)                                  # 47's own height: -567 on the deck, about -625 on a rock, 190 up in a jump
NOGO = {                                                   # name: (x from, x to, z from, z to)
    "RR_NoGoDock": (-1210.0, -1000.0, 10890.0, 12100.0),
    "RR_NoGoPier": (-1610.0, -1200.0, 11490.0, 11710.0),
    "RR_NoGoRocks": (-1002.0, 1080.0, 10700.0, 12465.0),
    "RR_NoGoRocksFar": (-335.0, 1080.0, 12460.0, 13200.0),
    "RR_NoGoRocksLift": (-1000.0, -575.0, 12460.0, 13200.0),
    "RR_NoGoRock1": (-1002.0, -600.0, 10531.0, 10705.0),     # from the middle of the jump off the sand
    "RR_NoGoRock6": (230.0, 640.0, 10178.0, 10705.0),        # the same on the right
}

# ---------------------------------------------------------------- the level edit
def _room(lv):
    r = [o for o in lv.objects if o.name == ROOM and o.path[:1] != ["<clip>"]]
    return r[0] if len(r) == 1 else None


def _kid(lv, name):
    """The outside room's object of that name (the clip tree has copies)."""
    return [o for o in lv.objects if o.name == name and o.path[-1:] == [ROOM] and o.path[:1] != ["<clip>"]][0]


IDENTITY = bytes(12) + struct.pack("<f", 2.0)              # XTMP: how the level stores "not turned"


def _mesh(lv, verts, tris, quads, recs, uvs):
    """Append a mesh; returns header fields 6..12 (as c47_furniture_break.apply)."""
    R = lambda t: lv.root.find(t)
    rev, caf, xtf, cvu = (bytearray(R(t).maindata) for t in ("REVP", "CAFP", "XTFP", "CVUP"))
    voff = len(rev) // 4; rev += np.asarray(verts, "<f4").tobytes()
    qoff = len(caf) // 2; caf += struct.pack("<%dH" % (4 * len(quads)), *[2 * i for q in quads for i in q])
    toff = len(caf) // 2; caf += struct.pack("<%dH" % (3 * len(tris)), *[2 * i for t in tris for i in t])
    uv1 = len(cvu) // 4; cvu += struct.pack("<%df" % len(uvs), *uvs); uv2 = len(cvu) // 4
    ftx = len(xtf) + 1
    xtf += struct.pack("<III", uv1, uv2, len(recs)) + b"".join(struct.pack("<6H", *r) for r in recs)
    for t, d in (("REVP", rev), ("CAFP", caf), ("XTFP", xtf), ("CVUP", cvu)): R(t).maindata = bytes(d)
    lv.add_ftx_faces(len(recs))                            # the scene's face count, untextured faces too: 30 short, the sky broke
    return [voff, qoff, toff, ftx, len(verts), len(quads), len(tris)]


def _add(lv, name, donor, pos, fields):
    h = list(lv.header(donor.hoff)); h[1] = 0; h[6:13] = fields
    return lv.insert_object(_room(lv), name, h, copy.deepcopy(donor.dbl), pos, IDENTITY)


def _tex_id(lv, name):
    """Id of a level texture, read from the first textured face of a stock object that uses it (the clean level's zip has
    no texture names of its own: they are in the game's Repeat.PAL)."""
    import c47mesh as M
    par, obj = TEX_FROM[name]
    o = [x for x in lv.objects if x.name == obj and x.path[-1:] == [par] and x.path[:1] != ["<clip>"]][0]
    f = M.mesh_raw(lv, o)["ftx"]
    return [r[2] for r in (struct.unpack_from("<6H", f, i * 12) for i in range(len(f) // 12)) if r[0] & 0x30][0]


def room_boxes(lv):
    """Fills the holes in the outside room. Returns how many boxes were added."""
    import c47mesh as M
    if _room(lv) is None or any(o.name in BOXES for o in lv.objects): return 0
    for name, (lo, hi) in BOXES.items():
        donor = _kid(lv, "InsideBound08"); m = M.mesh_raw(lv, donor)
        v = np.frombuffer(m["verts"], "<f4").reshape(-1, 3); a, b = v.min(0), v.max(0)
        size = np.array(hi) - np.array(lo)
        verts = np.where(v < (a + b) / 2, 0.0, size)       # the donor's corners and faces, another size
        quads = [tuple(int(i) // 2 for i in q) for q in np.frombuffer(m["quads"], "<u2").reshape(-1, 4)]
        recs = [struct.unpack_from("<6H", m["ftx"], i * 12) for i in range(len(m["ftx"]) // 12)]
        _add(lv, name, donor, lo, _mesh(lv, verts, [], quads, recs, []))
    return len(BOXES)


def ground(lv):
    """The two strips of sand and the rocks. Returns how many objects were added."""
    if _room(lv) is None or any(o.name == "RR_Route_Beach" for o in lv.objects): return 0
    things = [("RR_Route_Beach", beach_faces(), SAND_TEX), ("RR_Route_SandRight", beach_faces(SAND_RIGHT), SAND_TEX)] + [(n, rock_faces(*r) + [f for x, z, k, y in STONES.get(n, ()) for f in rock_faces(blob(x, z, k, int(k)), y)], ROCK_TEX)
             for n, r in ROCKS.items()]
    for name, faces, tex in things:
        tid = _tex_id(lv, tex); org = np.mean([p for t, _ in faces for p in t], axis=0).round()
        ids = {}; verts = []; tris = []; recs = []; uvs = []
        for t, uv in faces:
            if abs(np.linalg.norm(np.cross(np.subtract(t[1], t[0]), np.subtract(t[2], t[0])))) < 1.0: continue
            tri = []
            for p in t:
                k = tuple(round(float(c), 2) for c in p)
                if k not in ids: ids[k] = len(verts); verts.append(np.array(k) - org)
                tri.append(ids[k])
            tris.append(tri); recs.append((0x20, 0, tid, 0, 0, 0))
            uvs += [c for q in uv for c in q] + [0.0, 0.0]
        _add(lv, name, _kid(lv, "Cliff-inna-water"), tuple(float(c) for c in org), _mesh(lv, verts, tris, [], recs, uvs))
    return len(things)


def forbidden(lv):
    """The dock's forbidden zone goes on over the whole dock and the rocks. Returns how many boxes were added."""
    main = lambda n: [o for o in lv.objects if o.name == n and o.path == ["CheckInsideBoxes", "NoGos"]]
    if len(main(NOGO_LIST)) != 1 or len(main(NOGO_DONOR)) != 1 or any(o.name in NOGO for o in lv.objects): return 0
    for name, (x0, x1, z0, z1) in NOGO.items():
        donor, lst = main(NOGO_DONOR)[0], main(NOGO_LIST)[0]
        group = [o for o in lv.objects if o.name == "NoGos" and o.path == ["CheckInsideBoxes"]][0]
        dbl = copy.deepcopy(donor.dbl); lo, hi = (x0, NOGO_Y[0], z0), (x1, NOGO_Y[1], z1)
        for m, a, b in zip(("scaleX", "scaleY", "scaleZ"), lo, hi): dbl.entries[donor.index_of(m)][2] = (b - a) / 2
        at = [c is lst.chunk for c in group.chunk.subchunks].index(True)              # before the list, like the level's own
        new = lv.insert_object(group, name, list(lv.header(donor.hoff)), dbl, tuple((a + b) / 2 for a, b in zip(lo, hi)), IDENTITY, index=at)
        e = [e for e in lst.dbl.entries if e[0] == 9][0]; e[2] = list(e[2]) + [new.id]; lv.dirty.add(lst)
    return len(NOGO)


def apply(lv, tag):
    """Returns a note for the build log, or None (another level)."""
    if tag != "C1_4": return None
    n = room_boxes(lv); k = ground(lv); z = forbidden(lv)
    return "garden route: %d room boxes, %d sand and rock objects, %d forbidden boxes" % (n, k, z) if n or k or z else None
