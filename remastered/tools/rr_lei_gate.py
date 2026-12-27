"""Remastered and Restored: C1_4 - the way in through Lei Ling's gate and over the fire ladder (switch `lei_gate`).

Owner, 2026-12-25: "sneak through the right side of the mission. Move the street barriers back so the gate where Lei Ling sneaks
out can be accessed. This gate should be openable. And the ladder where you sneak out in the cutscene should be climbable both
ways. Fix any movement glitches where the player gets stuck and the world doesn't render."  Plan: tasks/notes/lei-gate/.
World units are cm, y up, +x east, +z north. The level's stock data holds everything used here; nothing new is modelled but the
ladder's foot (its own rungs again) and boxes nobody sees.

roadblock()  East of 47's side street the road was shut at x 3240 (six sawhorses, a sand heap, a hole in the road, and the invisible
             wall Coli_Box_02). All of it goes 30 m further east, behind the backyard's mouth (x 5050..6300). The road piece with
             the hole changes places with a plain one of the same length (Road_261). North of the moved wall the kerb runs on behind
             the houses (z 290..370, 60-80 cm wide): one more box closes it. One sawhorse stands 2 m further back than the others,
             so that Lei Ling, who runs off that way, has a gap to run through (1.6 m; the invisible wall keeps 47 in).
gate()       IronFenceDoor_01 / _02 get the routine of the level's own doors (ZGEOM_NormalDoor: opened and shut with the action key
             from both sides, away from who opens it, shuts itself), with the metal door's sounds. The right wing turns 68 degrees
             only: at 90 it would stand in the crates behind it. They keep their place, so the goodbye sequence still moves _02.
ladder()     The backyard ladder ended 1.8 m above the ground and its climb guide 2.2 m: one could only drop off it. The ladder gets 7
             more rungs. 47 takes hold of a guide when his middle, 1.1 m above his feet, is within 20 cm of its first or last piece
             (hero vfunc 0xfdec310): every ladder he can climb in the other levels has its ends 1.1 m above the floors there. Both of
             C1_4's had them 0.55 m above (made for the cut scenes only), so nobody could climb either: now 1.1 m, top and bottom.
             They also hung 20 cm from the rungs: going down the roof ladder 47 jammed halfway, neither key freed him. Now 43 cm (GUIDE_OUT).
roof_wall()  A solid sheet nobody sees stood between the top of the stairs over the roof and the top of the roof ladder.
street_end() The sheets that end the view down the street move back with the roadblock.
paths()      The baked path grid stops on both sides of the closed gate and of the old roadblock: joined (c47pf_edit.py).
boxes()      Where the camera is in none of a room's boxes the game draws nothing. The roof (stock, also after the ladder sequence)
             has such places behind its railings and above the top of the stairs: filled.
patch()      Lei: her ladder sequence started from any box that sees 47 - also the one behind the gate - once she waited at the
             ladder: only when he is up there with her. After the goodbye she runs round the moved roadblock. The backyard's guard:
             two stops of 8 s, so that 47 can get past him in the suit."""
import copy, struct

TAG = "C1_4"
STREET, YARD, ROOF = "C1-4_RoadOutside04", "C1-4_Backyard", "C1-4_RoofTop"
MEMBER = "Scripts/C1_HongKong/C1_4_Lei.sdl"
GUARD = "Scripts/C1_HongKong/C1_4_RedDragonMemberRoof.sdl"
IDENTITY = bytes(12) + struct.pack("<f", 2.0)              # XTMP: not turned

BACK = 3000.0                                              # how far the roadblock moves east
SIGNS = {"RoadSign+Lamp": 0.0, "RoadSign+Lamp01": 0.0, "RoadSign+Lamp02": 0.0, "RoadSign+Lamp03": 0.0, "RoadSign+Lamp04": 0.0,
         "RoadSign+Lamp05": 200.0}                         # and how much more
MOVED = {"Sphere02": BACK, "Road_159": BACK, "HoleInTheGound": BACK, "Road_261": -BACK}
WALL = ("C1-4__ExitBoxes", "Coli_Box_02")
SLIT = ("RR_LeiGate_Wall", (6302.0, 0.0, 285.0), (7367.0, 600.0, 640.0))
LEI_RUN = ((6150.0, 230.0), (6480.0, 230.0), (6800.0, 95.0))   # x, z: round the corner, to the gap, through it (north of the hole)

WINGS = {"IronFenceDoor_01": 90.0, "IronFenceDoor_02": 68.0}
DOOR = "Door_Storage_02"                                   # a plain unlocked back door of the same yard
SOUNDS = ("Door_Metal_Open", "Door_Metal_Close")

LADDER, GUIDE = "Ladder_01", "T1Guide_stairs01"
GUIDE_DOWN = 108.0                                         # its lower end: 220 -> 112 above the ground
GUIDE_UP = 55.0                                            # its upper end (755 -> 810, the stairs 705) and both ends of the roof ladder's (700, 1235)
RUNG, RUNGS = 25.0, 7                                      # 180 - 7 * 25 = 5 above the ground

FLOOR = {YARD: [(5540, 6065, 1240, 1290, 15)],             # through the gate
         STREET: [(3236, 3336, -510, -410, 17), (3236, 3336, -310, 90, -8), (3236, 3336, 140, 340, 17)]}   # past the old roadblock

BOXES = {                                                  # name: (room, its box the new one is made like, min, max)
    "RR_LeiGate_Bound1": (ROOF, "InsideBound02", (1200.0, 700.0, 5100.0), (3200.0, 1600.0, 5500.0)),
    "RR_LeiGate_Bound2": (ROOF, "InsideBound02", (-1400.0, 700.0, 5900.0), (1400.0, 1600.0, 6250.0)),
    "RR_LeiGate_Bound3": (ROOF, "InsideBound02", (-2800.0, 740.0, 3100.0), (-1800.0, 1600.0, 3500.0)),
    "RR_LeiGate_Bound4": (ROOF, "InsideBound02", (-2640.0, 740.0, 2860.0), (-2500.0, 1600.0, 3100.0)),
    "RR_LeiGate_Bound5": (ROOF, "InsideBound02", (1200.0, 800.0, 1300.0), (1700.0, 1600.0, 1985.0)),
    "RR_LeiGate_Bound7": (ROOF, "InsideBound02", (1200.0, 700.0, 5500.0), (1600.0, 1600.0, 5900.0)),
    "RR_LeiGate_Bound8": (ROOF, "InsideBound02", (900.0, 800.0, 1250.0), (1200.0, 1600.0, 1500.0)),
    "RR_LeiGate_Bound9": (ROOF, "InsideBound02", (1200.0, 700.0, 3850.0), (1500.0, 1600.0, 4000.0)),
    "RR_LeiGate_Bound10": (ROOF, "InsideBound02", (1200.0, 700.0, 3602.0), (1300.0, 1600.0, 3650.0)),
    "RR_LeiGate_Bound6": (YARD, "InsideGate05", (3200.0, 1510.0, 2898.0), (3989.0, 2100.0, 5950.0)),
}


# ---------------------------------------------------------------- helpers
def _one(lv, name, parent):
    r = [o for o in lv.objects if o.name == name and o.path[-1:] == [parent] and o.path[:1] != ["<clip>"]]
    if len(r) != 1: raise ValueError("%d x %s/%s" % (len(r), parent, name))
    return r[0]


def _shift(lv, o, dx):
    import c47lvl as L
    x, y, z = L.get_pos(lv, o); L.set_pos(lv, o, (x + dx, y, z))


def _mesh(lv, verts, quads, recs, uv1=b"", uv2=b""):
    """Append a mesh of quads; returns header fields 6..12 (as rr_garden_route)."""
    import c47mesh as M                                     # the engine writes light-map coordinates for faces it does not even draw
    if len(uv1) != 32 * sum(1 for r in recs if r[0] & 0x30) or len(uv2) != 32 * M.uv2_slots(recs): raise ValueError("a mesh without room for its coordinates")
    R = lambda t: lv.root.find(t)
    rev, caf, xtf, cvu = (bytearray(R(t).maindata) for t in ("REVP", "CAFP", "XTFP", "CVUP"))
    voff = len(rev) // 4; rev += b"".join(struct.pack("<3f", *map(float, v)) for v in verts)
    qoff = len(caf) // 2; caf += struct.pack("<%dH" % (4 * len(quads)), *[2 * i for q in quads for i in q])
    a = len(cvu) // 4; cvu += uv1; b = len(cvu) // 4; cvu += uv2
    ftx = len(xtf) + 1
    xtf += struct.pack("<III", a, b, len(recs)) + b"".join(struct.pack("<6H", *r) for r in recs)
    for t, d in (("REVP", rev), ("CAFP", caf), ("XTFP", xtf), ("CVUP", cvu)): R(t).maindata = bytes(d)
    lv.add_ftx_faces(len(recs))
    return [voff, qoff, 0, ftx, len(verts), len(quads), 0]


def _read(lv, o):
    """(vertices, quads, face records, uv1 bytes, uv2 bytes)"""
    import c47mesh as M
    m = M.mesh_raw(lv, o)
    v = [struct.unpack_from("<3f", m["verts"], i) for i in range(0, len(m["verts"]), 12)]
    q = [tuple(i // 2 for i in struct.unpack_from("<4H", m["quads"], k)) for k in range(0, len(m["quads"]), 8)]
    if len(m["tris"]): raise ValueError(o.name + " has triangles")
    return v, q, [struct.unpack_from("<6H", m["ftx"], i) for i in range(0, len(m["ftx"]), 12)], m["uv1"], m["uv2"]


def _box(lv, parent, donor, name, lo, hi):
    """A copy of the box object `donor` with other corners (its own faces and properties); parents are not moved or turned."""
    import c47mesh as M
    v, q, recs, uv1, _ = _read(lv, donor)
    if len(v) != 8 or len(q) != 6: raise ValueError(donor.name + " is no plain box")
    mid = [(min(p[k] for p in v) + max(p[k] for p in v)) / 2 for k in range(3)]
    verts = [tuple(0.0 if p[k] < mid[k] else hi[k] - lo[k] for k in range(3)) for p in v]
    h = list(lv.header(donor.hoff)); h[1] = 0; h[6:13] = _mesh(lv, verts, q, recs, uv1, bytes(32 * M.uv2_slots(recs)))
    return lv.insert_object(parent, name, h, copy.deepcopy(donor.dbl), lo, IDENTITY)


# ---------------------------------------------------------------- the edits
def roadblock(lv):
    for n, more in SIGNS.items(): _shift(lv, _one(lv, n, STREET), BACK + more)
    for n, dx in MOVED.items(): _shift(lv, _one(lv, n, STREET), dx)
    wall = _one(lv, WALL[1], WALL[0]); _shift(lv, wall, BACK)
    group = [o for o in lv.objects if o.name == WALL[0] and o.path[:1] != ["<clip>"]][0]
    _box(lv, group, wall, *SLIT)


def gate(lv):
    import c47lvl as L
    ids = {n: i for i, n in L.sounds(lv).items()}
    src = _one(lv, DOOR, "Dooor_" + DOOR[5:]); names = src._names(); at = names.index("<end ZSTDOBJ>") + 1
    routine = src.dbl.entries[at:]
    if src.get("Routs") != "ZGEOM_NormalDoor 0" or routine[0][2] != 90.0 or len(routine) != 17: raise ValueError(DOOR + " is another door")
    for n, angle in WINGS.items():
        o = _one(lv, n, YARD)
        if o.get("Routs"): raise ValueError(n + " has a routine")
        lv.unshare(o); o.set("Routs", "ZGEOM_NormalDoor 0"); d = copy.deepcopy(routine)
        d[0][2] = angle
        d[3][2] = 0                                        # NotifyGate: no portal hangs in this gateway
        d[6][2], d[7][2] = ids[SOUNDS[0]], ids[SOUNDS[1]]
        o.dbl.entries += d; lv.dirty.add(o)


GUIDE_OUT = 23.0                                           # both guides further from their rungs: 20 -> 43 cm, as at the cranes of C2_1 (at 20
                                                           # 47 jammed halfway down the roof ladder)


def ladder(lv):
    g = _one(lv, GUIDE, YARD); h = lv.header(g.hoff); R = lv.root.find("REVP")
    b = bytearray(R.maindata); at = h[6] * 4                # 10 points of a curve in 3 pieces, then its two corners
    p = [list(struct.unpack_from("<3f", b, at + 12 * i)) for i in range(h[10])]
    if h[10] != 12 or abs(p[0][1] + 100) > 1 or abs(p[6][1] - 435) > 1: raise ValueError("another ladder guide")
    for i in (0, 1, 2, 3, 11): p[i][1] -= GUIDE_DOWN
    for i in (6, 7, 8, 9, 10): p[i][1] += GUIDE_UP
    for i in (4, 5): p[i][1] = p[3][1] + (p[6][1] - p[3][1]) * (i - 3) / 3
    for i in (0, 1, 2, 3, 4, 5, 6, 11): p[i][0] += GUIDE_OUT
    for i, q in enumerate(p): struct.pack_into("<3f", b, at + 12 * i, *q)
    h = lv.header(_one(lv, GUIDE, ROOF).hoff); at = h[6] * 4
    if h[10] != 12: raise ValueError("another guide at the roof ladder")
    for i in range(12): struct.pack_into("<f", b, at + 12 * i + 4, struct.unpack_from("<f", b, at + 12 * i + 4)[0] + GUIDE_UP)
    for i in (0, 1, 2, 3, 4, 5, 6, 11): struct.pack_into("<f", b, at + 12 * i, struct.unpack_from("<f", b, at + 12 * i)[0] + GUIDE_OUT)
    R.maindata = bytes(b)
    # the foot: the lowest 7 rungs again, 7 rungs lower, and the rails cut to that length
    o = _one(lv, LADDER, YARD); v, quads, recs, uv1, uv2 = _read(lv, o)
    if not all(r[0] & 0x30 for r in recs) or len(uv1) != 32 * len(quads): raise ValueError("another ladder")
    slots = len(uv2) // 32 == len(quads); low = min(q[1] for q in v); cut = low + RUNG * RUNGS
    V, Q, F, U1, U2 = [], [], [], b"", b""
    for k, q in enumerate(quads):
        c = [v[i] for i in q]; ys = [p[1] for p in c]; t = list(struct.unpack_from("<8f", uv1, 32 * k))
        if min(ys) > cut - 1: continue
        if max(ys) - min(ys) > 100:                        # a rail: its texture runs on as before
            top, bot = max(ys), min(ys); f = (cut - bot) / (top - bot); lows = [i for i in range(4) if ys[i] - bot < 1]
            new = list(c); s = list(t)
            for i in range(4):
                if i in lows: continue
                j = min(lows, key=lambda a: abs(c[a][0] - c[i][0]) + abs(c[a][2] - c[i][2]))   # the corner under it
                new[i] = tuple(c[j][m] + (c[i][m] - c[j][m]) * f for m in range(3))
                for m in (0, 1): s[2 * i + m] = t[2 * j + m] + (t[2 * i + m] - t[2 * j + m]) * f
            c, t = new, s
        elif max(ys) > cut + 1: raise ValueError("a rung across the cut")
        Q.append(tuple(range(len(V), len(V) + 4))); V += [(x, y - RUNG * RUNGS, z) for x, y, z in c]; F.append(recs[k])
        U1 += struct.pack("<8f", *t)
        if slots: U2 += uv2[32 * k:32 * k + 32]
    if uv2 and not slots: raise ValueError("ladder light map")
    import c47lvl as L
    h = list(lv.header(o.hoff)); mtx = lv.root.find("XTMP").maindata[h[3] * 16:h[3] * 16 + 16]
    h[1] = 0; h[6:13] = _mesh(lv, V, Q, F, U1, U2)
    parent = [x for x in lv.objects if x.name == YARD and x.path[:1] != ["<clip>"]][0]
    lv.insert_object(parent, "RR_LeiGate_LadderFoot", h, copy.deepcopy(o.dbl), L.get_pos(lv, o), mtx)


def roof_wall(lv):
    """The backdrop sheet round the roof is solid (Background 1; the yard's own is not): from y 1200 up it stands at x 3200,
    between the top of the roof ladder and the top of the stairs - nobody could walk through there, only the sequence flew over."""
    o = _one(lv, "BackdropBox", "BackdropBox")
    if o.path[-2:] != [ROOF, "BackdropBox"] or o.get("Background") != 1: raise ValueError("another roof backdrop")
    lv.unshare(o); o.set("Background", 0)


def street_end(lv):
    """BackdropBox_01: plain sheets that shut off what lies behind the streets' ends, and one lid over all of them. Two of them stood
    at x 5826 (the street's end behind the old roadblock) and across the backyard's mouth (z 700): in the middle of the way now.
    The first moves as far as the roadblock, the second stands beside it, and the lid reaches that far."""
    o = _one(lv, "BackdropBox_01", "C1-4_BackdropBox"); h = lv.header(o.hoff); R = lv.root.find("REVP"); b = bytearray(R.maindata); at = h[6] * 4
    v = [list(struct.unpack_from("<3f", b, at + 12 * i)) for i in range(44)] if h[10] == 44 else []
    x, z = 6006.5, -693.5                                  # its own coordinates: world 5826, 700
    if not v or any(abs(v[i][0] - x) > 2 for i in (1, 3, 17, 19, 20, 21, 22, 23)) or any(abs(v[i][2] - z) > 2 for i in (3, 16, 17, 18, 19, 20, 22)):
        raise ValueError("another backdrop box")
    for i in (1, 3, 20, 21, 22, 23): v[i][0] += BACK
    wide = v[17][0] - v[16][0]
    for i in (16, 18): v[i][0] = v[20][0]; v[i][2] += wide
    for i in (17, 19): v[i][0] = v[20][0]
    for i, q in enumerate(v): struct.pack_into("<3f", b, at + 12 * i, *q)
    R.maindata = bytes(b)


def paths(lv):
    import c47pf_edit as P
    o, g = P.grid(lv)
    for name, rects in FLOOR.items(): P.add_floor(P.room(g, name), rects)
    P.store(lv, o, g)


def boxes(lv):
    for name, (room, donor, lo, hi) in BOXES.items():
        parent = [o for o in lv.objects if o.name == room and o.path[:1] != ["<clip>"]][0]
        _box(lv, parent, _one(lv, donor, room), name, lo, hi)


def apply(lv, tag):
    """Returns a note for the build log, or None (another level, or done already)."""
    if tag != TAG or any(o.name == SLIT[0] for o in lv.objects): return None
    roadblock(lv); gate(lv); ladder(lv); roof_wall(lv); street_end(lv); paths(lv); boxes(lv)
    return "Lei's gate: roadblock 30 m back, 2 gate wings open, ladder to the ground, %d room boxes" % len(BOXES)


# ---------------------------------------------------------------- Lei's script
FUNC = """	// R&R (rr_lei_gate.py): 47 is up here (the box behind the gate sees him too, and starts no ladder sequence)
	function bool RRHitmanUp()
	{
		Vector vRRHm = TrackLinkObj.GetObjectPos(iRefHitman);
		if ( vRRHm.fy > 500.0 )
			return true;
		return false;
	}

	// R&R: until she is within 1 m of (fX, fZ), or fMax seconds
	function RRLeiNear(float fX, float fZ, float fMax)
	{
		Position pRRMe;
		float fRRdx;
		float fRRdz;
		float fRRStart = System.GetTime();
		while (System.GetTime() - fRRStart < fMax) {
			Sleep(0.1);
			if (System.GetTime() < fRRStart)		// a loaded save set the clock back
				fRRStart = System.GetTime();
			pRRMe = TrackLinkObj.GetPosition();
			fRRdx = pRRMe.fx - fX;
			fRRdz = pRRMe.fz - fZ;
			if (fRRdx * fRRdx + fRRdz * fRRdz < 10000.0)
				return;
		}
	}

"""
EDITS = [("	function OnRunToSafeLocation() \n", FUNC + "	function OnRunToSafeLocation() \n"),
         ("""				if ( iPositionState==3 )
				{
					SwitchState( CutSeq_Ladder );
				}
""", """				if ( iPositionState==3 )
				{
					// R&R: a separate if, && would ask RRHitmanUp every time
					if ( RRHitmanUp() )
					{
						SwitchState( CutSeq_Ladder );
					}
				}
"""),
         ("""		// run-away and hide
""", """		// R&R: round the roadblock, which stands further back now
""" + "".join("		TrackLinkObj.RunToAbsolute(%.1f, 0.0, %.1f);\n		RRLeiNear(%.1f, %.1f, 20.0);\n" % (x, z, x, z) for x, z in LEI_RUN)
          + "\n		// run-away and hide\n")]


# The backyard's guard never stood still (62 s a round). Behind his back 47 had 5 s to start in and nothing to spare on the ladder,
# and no way back out unseen (3 s to spare; tools/scratch/lei_gate/route.py). Now he stands 8 s at the far end and 8 s at the gate:
# in 3-17 s after he leaves the gate, out 20-57 s after it (from the top of the stairs).
STOPS = {2: 8.0, 4: 8.0}
GUARD_EDITS = [("		WalkToRefLocationWait(refPos%d);\n		WalkToRefLocationWait(refPos%d);\n" % (k, k % 4 + 1),
                "		WalkToRefLocationWait(refPos%d);\n		Sleep(%.1f);		// R&R (rr_lei_gate.py)\n		WalkToRefLocationWait(refPos%d);\n" % (k, s, k % 4 + 1))
               for k, s in STOPS.items()]


def patch_text(t, edits=None):
    nl = "\r\n" if "\r\n" in t else "\n"; t = t.replace("\r\n", "\n")
    for old, new in edits or EDITS:
        if t.count(old) != 1: raise ValueError("C1_4 script not as expected: %r" % old[:50])
        t = t.replace(old, new)
    return t.replace("\n", nl)


def patch(read):
    return {m: patch_text(read(m).decode("latin-1"), e).encode("latin-1") for m, e in ((MEMBER, EDITS), (GUARD, GUARD_EDITS))}
