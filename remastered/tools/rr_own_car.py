"""Remastered and Restored: C1_4 - 47's own car stands beside him when the mission starts, and he can leave with it (switch own_car_exit;
owner, 2026-12-25: "make it so the player can leave the mission with his car too", "47 brings a black car to the mission").

Stock: C1_1, C1_2 and C1_3 have the car (Car_02c_HitmanEscape) about 3 m from 47's start, C1_4 has none.
The car: C1_2's copy, taken from the player's own clean install at build time. (C1_3's is the same car, but as a room of its own.)
It stands on the road at the south kerb, 25 cm off it, front to the west (left-hand traffic, as in C1_3), 1.5 m from 47.

How the exit works in C1_3: a box round the car, no key, no cut scene. 47 walks up to the car and the mission ends. At the start he
stands 1.1 m outside the box. The same here, but the box is a copy of C1_4's own boat box (ZGEOM_CheckInside): it reports to 47's
script, which already asks for the four objectives at the boat. The script takes the car's box through the same questions and only
leaves out the boat's cut scene. With something still open the car does nothing at all, unlike the boat, which brings up the laptop's status
page: the second time that page is closed with Esc the game crashes (system.dll+0x16ecf, an old fault, 044 has it at the boat too), and a car
beside the start would bring it up again and again (2026-12-26; as the plane in C4_3, which also just waits).

Not as in C1_3: at the start 47 looks straight at the car. The car counts only once he has
been 8 m away: a second box round his start tells the script when he leaves it (scene int RR_CarLeft, which a save keeps), or when he
comes back into it (a save from before this feature, made somewhere else in the level). The engine also reports a box that 47 stands in
at the first moment of a level, so that "comes back" counts only from 5 s after the level's start.

The level part is apply_zip (needs textures from another level), the script part is patch().
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

DONOR, CAR = "C1_HongKong/C1_2.zip", "Car_02c_HitmanEscape"
ROOM = "C1_HongKong/C1_4-Facade.zip/C1-4_RoadOutside07"
START = "Characters/Hero/Ground"
BOAT, BOX, NAME = "CheckInsideBoxes/BoxBoat", "RR_OwnCarBox", "RR_OwnCar"
ROAD_Y = -19.6                                  # as in C1_3: wheels on a road 20 cm below the pavement
KERB = ((-1500.0, -5100.0), (900.0, -4700.0))   # the south kerb of the start street (Road_254 / Pavement_369), x, z
HALF = (252.5, 100.0)                           # the car's half length and half width
GAP, ALONG = 25.0, 390.0                        # from the kerb; from 47 to the car's middle along the kerb
BOX_HALF = (290.0, 150.0, 150.0)                # length, height, width: 40-50 cm round the car (C1_3: 140 x 320 x 270 round the same car)
NEAR, NEAR_DONOR, NEAR_HALF = "RR_OwnCarNear", "CheckInsideBoxes/BackYardHQDooor", (800.0, 300.0, 800.0)   # round 47's start
BY_NAME = 29                                    # the box's setting (its place in ZGEOM_CheckInside's values): see apply
SCRIPT = "Scripts/C1_HongKong/C1_4_Hitman.sdl"


def place(start):
    """(x, z) of the car's middle and its rows (its own x axis = forwards, to the west) for 47's start (x, z)."""
    (ax, az), (bx, bz) = KERB; n = math.hypot(bx - ax, bz - az); ux, uz = (bx - ax) / n, (bz - az) / n
    s = (start[0] - ax) * ux + (start[1] - az) * uz + ALONG; off = GAP + HALF[1]
    return (ax + ux * s - uz * off, az + uz * s + ux * off), [[-ux, 0.0, -uz], [0.0, 1.0, 0.0], [uz, 0.0, -ux]]


def apply(lv, src):
    """lv: C1_4, src: the clean C1_2 (both c47lvl levels)."""
    import c47lvl as L
    donor = [o for o in src.objects if o.name == CAR and o.classname == "ZGROUP"]
    room, boat, near, hero = (L.find_path(lv, p) for p in (ROOM, BOAT, NEAR_DONOR, START))
    if len(donor) != 1 or not (room and boat and near and hero): raise RuntimeError("own_car_exit: car, room, boxes or 47 not found")
    if [o for o in lv.objects if o.name in (NAME, BOX, NEAR)]: raise RuntimeError("own_car_exit: the level already has the car")
    h = L.get_pos(lv, L.parent_of(lv, hero)); (x, z), rows = place((h[0], h[2]))
    car = L.import_subtree(lv, src, donor[0], room, name=NAME, pos=[x, ROAD_Y, z]); L.set_rot(lv, car, rows)
    box = L.duplicate(lv, boat, BOX); L.set_pos(lv, box, [x, ROAD_Y + 100.0, z]); L.set_rot(lv, box, rows)
    away = L.duplicate(lv, near, NEAR); L.set_pos(lv, away, [h[0], 0.0, h[2]]); L.set_rot(lv, away, [[1.0, 0, 0], [0, 1.0, 0], [0, 0, 1.0]])
    for o, half in ((box, BOX_HALF), (away, NEAR_HALF)):
        for m, v in zip(("scaleX", "scaleY", "scaleZ"), half): o.set(m, v)
        for e in o.dbl.entries:
            if e[0] == 8: e[2] = hero.id             # whom the box watches and whom it tells: 47 (the donor told the guard leader)
    # What the event's name is: 1 = the box's own name, 0 (the boat's box) = the name of whom it watches, "Ground" for 47. With 0 the script
    # took the car for the boat: the boat's cut scene at the car, and the car counted from the first step (first c14-all game, 2026-12-25).
    if near.dbl.entries[BY_NAME][2] != 1 or boat.dbl.entries[BY_NAME][2] != 0: raise RuntimeError("own_car_exit: the boxes are not the expected ones")
    box.dbl.entries[BY_NAME][1:] = near.dbl.entries[BY_NAME][1:]
    lv.dirty |= {car, box, away}
    return "47's own car"


def apply_zip(level_zip, donor_dir, repeat_dir=None):
    """build_mod: in place, through the save gate. donor_dir = the clean install, repeat_dir = the folder with Repeat.PAL / .DXT."""
    import c47lvl as L
    repeat_dir = repeat_dir or donor_dir
    lv = L.open_level(level_zip, repeat_dir=repeat_dir)
    note = apply(lv, L.open_level(os.path.join(donor_dir, DONOR), repeat_dir=repeat_dir))
    tmp = level_zip + ".car.zip"
    L.save(lv, tmp, base=level_zip, game_dir=repeat_dir); os.replace(tmp, level_zip)
    return note


EDITS = [
    ("\tbool	bDone;\n", """	bool	bDone;
	bool	bRRCar;			// R&R (rr_own_car.py): he stands at his own car, not at the boat
	string	sRRBox;
	float	fRRStart;
"""),
    ("\t\tbDone				= false;\n", """		bDone				= false;
		bRRCar				= false;
		fRRStart			= System.GetTime();
		Com.SetSceneInt( "RR_CarLeft",				0 );
"""),
    ("\t\t\tint r = GeomObj.Ref();\n\t\t\tWaitForNifEvent(CutSequence_End,GeomObj.SendCommand_i( refCutSeq_Boat, \"CutSequence_Start\", r ) );\n",
     """			int r = GeomObj.Ref();
			if (!bRRCar)
			{
				WaitForNifEvent(CutSequence_End,GeomObj.SendCommand_i( refCutSeq_Boat, "CutSequence_Start", r ) );
			}
"""),
    ("""		CheckInsideEnter:
		{
			if ( !bDone )
			{
""", """		CheckInsideLeave:
		{
			sRRBox = ev.name;
			if (sRRBox == "%(near)s")
			{
				Com.SetSceneInt("RR_CarLeft", 1);
			}
		}

		CheckInsideEnter:
		{
			// R&R: near his start (not a way out), his car (a way out once he has been away from it), or the boat as before
			bool bRRSkip = false;
			bool bRRAtCar = false;
			sRRBox = ev.name;
			System.print("RRCAR box " # sRRBox);
			if (sRRBox == "%(near)s")
			{
				bRRSkip = true;
				if (System.GetTime() > fRRStart + 5.0)
				{
					Com.SetSceneInt("RR_CarLeft", 1);
				}
			}
			if (sRRBox == "%(box)s")
			{
				bRRAtCar = true;
				if (Com.GetSceneInt("RR_CarLeft") == 0)
				{
					bRRSkip = true;
				}
				// anything still open: the car does nothing, no status page (see rr_own_car.py)
				if (Com.GetSceneInt("StatusJade") == 0 || Com.GetSceneInt("StatusSafeCombination") == 0)
				{
					bRRSkip = true;
				}
				if (Com.GetSceneInt("StatusSafeLocation") == 0 || Com.GetSceneInt("StatusHong") == 0)
				{
					bRRSkip = true;
				}
			}
			if ( !bDone && !bRRSkip )
			{
				bRRCar = false;
				if (bRRAtCar)
				{
					bRRCar = true;            // not = bRRAtCar: the compiler takes no bool variable there (script-rules.md)
				}
""" % {"near": NEAR, "box": BOX}),
]


def patch(read):
    """read(member) -> bytes; returns {member: new bytes}."""
    t = read(SCRIPT).decode("latin-1"); crlf = "\r\n" in t; t = t.replace("\r\n", "\n")
    for a, b in EDITS:
        if t.count(a) != 1: raise RuntimeError("own_car_exit: anchor not found once: %r" % a.strip()[:60])
        t = t.replace(a, b)
    return {SCRIPT: (t.replace("\n", "\r\n") if crlf else t).encode("latin-1")}
