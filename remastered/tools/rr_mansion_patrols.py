"""Remastered and Restored: C1_4 - Lee Hong's guards walk rounds, so 47 can sneak to him in his own suit (switch
`mansion_patrols`).

Owner, 2026-12-25: "those guards that are standing, staring at a certain angle, that make it impossible to approach ...
need to go on a patrol back and forth". Stock: 12 of the 14 C1_4_TriadLeaderGuard men stand on one spot for the whole
mission and between them see the lobby, both flights of the stairs and the living room all the time.

Every man in ROUNDS keeps his stock post and facing, and once per PERIOD seconds walks to a second spot where he looks
away from the way in, stays there, and walks back. All of them read one clock (game time modulo PERIOD), so the gaps
between them come back every round: the lobby opens first, then the stairs, then the top floor.
  - leave / back: seconds into the round when he sets off from his post / from the far spot. Guards walk 1.21 m/s.
  - way: the points he walks out through; the last leg sets where he looks (a walk to a bare position leaves him facing
    the way he walked; the walk to the GuardPoint object turns him to the post's own facing).
  - free: the pathfinder is off for his walk.
The man on the dock has four stops instead (STOPS), without the pathfinder (the dock has two pathfinder cells in all).
The routine holds no position in a "step N of the walk" way: it compares the clock with where he last arrived
(iRRAt), so a game loaded in the middle of a walk, or a man back from an alert, simply walks where he should be now.
Lee Hong stands at two windows by the same clock instead of walking all the time (LEE): 47 can wait beside his office door,
come up behind him, and nobody else ever looks into the east half of the office (tools/re/mansion_garrote.py).
Alerts are stock: every fight still takes over, and when an alarm guard (C1_4_AlarmGuard) has run to lock the house he sends
C1_4StandTense: everybody runs to his stock post and stays there with his gun out. After Lee Hong's quiet death the rounds
go on (C1_4Panic is commented out in the stock script). The stock game locks the front door of the
house (DDoor_01) 20 to 30 s after it; rr_house_open.py (switch house_stays_open) ends that: he may leave by the front door too.
GSC: no negative number as an argument of a script function, no if without braces in an event handler - either one and
none of the 14 men has an AI (gsc_check.py finds both).
Patched after rr_enforcers (his idle loop polls the enforcer suspicion when that feature is in).
"""
MEMBER = "Scripts/C1_HongKong/C1_4_TriadLeaderGuard.sdl"
PERIOD = 80.0             # Lee Hong's own loop is 31.2 s with the mod's plugins (35.4 s without); at 72 s he spoilt 7 rounds in a row

# name part (unique in szNameThis) -> (leave, back, [(x, y, z), ...], free)
TOP = {
    # both by the head of the stairs: to the east wall by the dining table / into the bedroom, looking out
    "HQStairsUp": (10.0, 64.0, [(300.0, 700.0, 11780.0), (535.0, 700.0, 11790.0)], 0),
    "LivingRoom": (8.0, 64.0, [(290.0, 700.0, 12500.0), (150.0, 700.0, 12690.0)], 0),
    # from the balcony door to its south-west corner, looking out to sea
    "LivingBalcony": (10.0, 64.0, [(-520.0, 700.0, 11780.0)], 0),
}
GROUND = {
    # the lobby round the foot of the stairs: into the bathroom / dojo / stair hall, backs to the lobby
    "TriadHQLobby2": (4.0, 56.0, [(-820.0, 100.0, 12860.0), (-650.0, 100.0, 12900.0)], 0),
    "TriadHQLobby3": (4.0, 54.0, [(0.0, 100.0, 12560.0), (300.0, 100.0, 12900.0)], 0),
    "HQStairsDown": (4.0, 54.0, [(420.0, 100.0, 11720.0)], 0),
    # by the entrance hall: to its west window
    "PanicLobby1": (8.0, 52.0, [(-760.0, 100.0, 10990.0), (-890.0, 100.0, 10940.0)], 0),
    # the landing: down the stairs and to the lobby's west window
    "PanicStairs": (0.0, 52.0, [(-660.0, 100.0, 11990.0), (-690.0, 100.0, 11710.0), (-890.0, 100.0, 11705.0)], 0),
    # the entrance hall: up the hallway (1.5 m further on he looks through to the lobby); the walker's stock round (east end <-> west end), on the common clock
    "TriadHQEntrance": (8.0, 54.0, [(720.0, 100.0, 11250.0), (720.0, 100.0, 11550.0)], 0),
    "PanicEntrancePtrl": (56.0, 76.0, [(-700.0, 100.0, 10985.0)], 0),
    # the front door: one step aside each, looking along the front of the house
    "OutEntranceLeft": (2.0, 50.0, [(-280.0, 100.0, 10690.0)], 0),
    "OutEntranceRight": (2.0, 50.0, [(275.0, 100.0, 10696.0)], 0),
}
# The dock guard has four stops (owner, 2026-12-25: "walks back and forth and then maybe stops in the center to look
# toward the mansion"): (second he sets off for it, the point he comes to, the point he steps on to). The last 60 cm
# are a step in the direction he then looks in: a walk to a bare position leaves a man facing the way he walked, so no
# facing stored in the level is used. He looks under the mansion for 9 s each time: with 14 a man on the rocks had to stand still
# for 49 s behind one pillar, with 9 for 26 (40 is the limit we set).
# The deck is x -1200..-1000, z 10940..12260, flat (y -580), posts along both edges.
DOCK = "TriadHQbridge"
# The two door men step to the side of the forecourt, right above the first rocks on either side of the house (garden_route).
# A man sees 140 degrees to the sides and, with the engine's 90 degrees up and down, as steeply down as he likes: they saw 47 on
# the rocks 7 m below. The engine compares atan(sin(pitch)) with half the angle: the rocks are 36 or more for them, 47 on the
# forecourt 30 or less from 215 cm on (nearer than 2 m a man notices him anyway). So with 60 they see the forecourt and the bridge as
# before and nobody on the rocks: only the man on the dock is to be watched down there (owner). In a fight they see as always.
LEVEL_EYES = ("OutEntranceLeft", "OutEntranceRight"); EYES_HIGH = 60.0
STOPS = [
    (69.0, (-1130.0, -578.0, 11600.0), (-1070.0, -578.0, 11600.0)),     # the middle, looking under the mansion (+x)
    (1.0, (-1080.0, -578.0, 11030.0), (-1122.0, -578.0, 10988.0)),      # the near end, out to sea, his back to the lift
    (30.0, (-1130.0, -578.0, 11600.0), (-1070.0, -578.0, 11600.0)),     # the middle again
    (44.0, (-1100.0, -578.0, 11900.0), (-1160.0, -578.0, 11900.0)),     # towards the lift, out to sea (west); 47 climbs up
                                                                         # by the lift at about (-1045, 12050)
]

# Lee Hong himself (owner, 2026-12-25: 47 waits beside the office door, garrotes him while he is not looking). Stock: office,
# bedroom, sun room and round again without a stop, from a random one of the three. Now he looks out of the sun room's window
# until sun_until, then out of the office's west window until office_until (seconds of the guards' round), his back to the door.
LEE_MEMBER = "Scripts/C1_HongKong/C1_4_LeeHong.sdl"
# Each stop ends with a step of 1 m towards the window: a walk to a bare position leaves him facing the way he walked.
LEE = {"sun_until": 26.5, "office_until": 57.0, "way": [(-380.0, 700.0, 12570.0), (-480.0, 700.0, 12580.0)],
       "sun_way": [(-442.0, 700.0, 11966.0), (-536.0, 700.0, 12000.0)]}


def rounds():
    out = {}
    for d in (TOP, GROUND): out.update(d)
    return out


MEMBERS = """	// R&R mansion patrols (rr_mansion_patrols.py)
	int   iRRWay = 0;          // points on the way to his second spot (0 = no round: stock routine)
	int   iRRAt = 0;           // where he last arrived: 0 = his post, 1 = the second spot
	int   iRRStops = 0;        // 1 = the dock guard: four stops, iRRAt = 1..4 (0 = his stock post)
	int   iRRFree = 0;         // 1 = walks without the pathfinder
	float fRRLeave = 0.0;
	float fRRBack = 0.0;
	float fRRNext = 0.0;        // time of his next idle movement
	Position tRRW1;
	Position tRRW2;
	Position tRRW3;
"""

# Where a man believes he is (iRRAt) is not enough: a failed or blocked path leaves him somewhere else with iRRAt
# unchanged, and he stood there until the clock next moved him (review of 663c6057). So he measures it. In the recording every man
# stands within 1 cm of his spot (feet up to 40 cm above the number in the table), so 80 cm is far enough from a false alarm.
FAR = """	// R&R: 1 = he is more than fRRLim cm away from there (level with it: 3 m; the floors are 6 m apart)
	function int RRFar(float fRRX, float fRRY, float fRRZ, float fRRLim)
	{
		Vector vRRMe = TrackLinkObj.GetObjectPos(iRefThis);
		float fRRDx = vRRMe.fx - fRRX;
		float fRRDy = vRRMe.fy - fRRY;
		float fRRDz = vRRMe.fz - fRRZ;
		if (fRRDx * fRRDx + fRRDz * fRRDz > fRRLim * fRRLim)
			return 1;
		if (fRRDy * fRRDy > 90000.0)
			return 1;
		return 0;
	}

"""

FUNCTIONS = """	// R&R: seconds into the guards' common round
	function float RRPhase()
	{
		float fRRT = System.GetTime();
		int iRRN = fRRT / %(period).1f;
		float fRRDone = iRRN;
		fRRT = fRRT - fRRDone * %(period).1f;     // (GSC: no expression after return)
		return fRRT;
	}

	// R&R: 1 = the clock says he belongs at the second spot now
	function int RRAway()
	{
		float fRRP = RRPhase();
		if (fRRLeave > fRRBack)          // his stay runs over the end of the round
		{
			if (fRRP >= fRRLeave)
				return 1;
			if (fRRP < fRRBack)
				return 1;
			return 0;
		}
		if (fRRP < fRRLeave)
			return 0;
		if (fRRP < fRRBack)
			return 1;
		return 0;
	}

	// R&R: 1 = he is farther than that (cm) from his post
	function int RROffPost(float fRROffLim)
	{
		Vector vRRPost = TrackLinkObj.GetObjectPos(GuardPoint);
		int iRRIsOff = RRFar(vRRPost.fx, vRRPost.fy, vRRPost.fz, fRROffLim);
		return iRRIsOff;
	}

	// R&R: 1 = he isn't where he last arrived (a failed or blocked path)
	function int RROff()
	{
		int iRRIsOff = 0;
		if (iRRAt == 0)
			iRRIsOff = RROffPost(80.0);
		else if (iRRStops || iRRWay == 2)
			iRRIsOff = RRFar(tRRW2.fx, tRRW2.fy, tRRW2.fz, 80.0);
		else if (iRRWay == 3)
			iRRIsOff = RRFar(tRRW3.fx, tRRW3.fy, tRRW3.fz, 80.0);
		else
			iRRIsOff = RRFar(tRRW1.fx, tRRW1.fy, tRRW1.fz, 80.0);
		return iRRIsOff;
	}

	function RRPoint(int iRRK)
	{
		if (iRRFree)
			TrackLinkObj.EnablePathFinder(0);
		if (iRRK == 1)
			WalkToAbsLocationWait(tRRW1.fx, tRRW1.fy, tRRW1.fz);
		if (iRRK == 2)
			WalkToAbsLocationWait(tRRW2.fx, tRRW2.fy, tRRW2.fz);
		if (iRRK == 3)
			WalkToAbsLocationWait(tRRW3.fx, tRRW3.fy, tRRW3.fz);
		if (iRRFree)
			TrackLinkObj.EnablePathFinder(1);
	}

	// R&R: the dock guard's stop by the clock, 1..4
	function int RRStop()
	{
		float fRRP = RRPhase();
%(stop_when)s	}

	// R&R: to a stop; the last step is in the direction he then looks in
	function RRGoStop(int iRRK)
	{
%(stop_go)s		TrackLinkObj.EnablePathFinder(0);
		WalkToAbsLocationWait(tRRW1.fx, tRRW1.fy, tRRW1.fz);
		WalkToAbsLocationWait(tRRW2.fx, tRRW2.fy, tRRW2.fz);
		TrackLinkObj.EnablePathFinder(1);
	}

	// R&R: a fight breaks off a walk that had the pathfinder off (Guard.sdl calls this first)
	function OnAttackTarget()
	{
		TrackLinkObj.EnablePathFinder(1);
		TrackLinkObj.SetSight(140.0, 90.0);
	}

	// R&R: a fifth of a second on his spot. The guard movements are started without waiting for them (they last up to
	// about 20 s): waiting made him set off up to 9 s late and the gaps between the men closed.
	function RRIdle()
	{
		float fRRT = System.GetTime();
		if (fRRNext > fRRT + 40.0)       // another clock (a new mission)
			fRRNext = 0.0;
		if (fRRT >= fRRNext)
		{
			// a man sees where his HEAD points (70 degrees to either side), and "Stand_Relaxed" alone turns it by up to 65
			// more: at the two ends of the dock he speaks into his radio (his head stays with the sea), so that he leaves the
			// rocks behind him alone; he looks round in the middle
			if (iRRStops && (iRRAt == 2 || iRRAt == 4))
			{
				if (fRRNext == 0.0)
				{
					PlayAnim("Stand_Relaxed");
					fRRNext = fRRT + 0.3;            // (started together with the stand, the clip does not play)
				}
				else
				{
					TrackLinkObj.PlayAnim("UB_Headset");
					fRRNext = fRRT + 2.5;            // (3.1 s, ends as it begins; with a gap his head swings out)
				}
			}
			else
			{
				PlayAnim("Stand_Relaxed");
				switchDist(system.random()) {
					upto 0.60: { TrackLinkObj.PlayAnim("UB_LookAround"); }
					upto 0.80: { TrackLinkObj.PlayAnim("UB_StandGuard01"); }
					upto 1.00: { TrackLinkObj.PlayAnim("UB_StandGuard02"); }
				}
				fRRNext = fRRT + 22.0;
			}
		}
		sleep(0.2);
	}

	// R&R: his walk is over. He stands properly at once; not where he wanted to be (no way there): another try in 5 seconds
	function RRArrived(int iRRSpot)
	{
		iRRAt = iRRSpot;
		fRRNext = 0.0;
		if (RROff())
		{
			RRIdle();
			sleep(5.0);
		}
	}

"""

STATE = """	// R&R: post <-> second spot by the clock
	state RRPatrol()
	{
		int iRRGo = 0;
		int iRROff = 0;
		if (iRRStops)
			iRRGo = RRStop();
		else
			iRRGo = RRAway();
		iRROff = RROff();
		%(poll)s
		if (iRRGo == iRRAt && iRROff == 0)
		{
			RRIdle();
		}
		else if (iRRStops)
		{
			// an alert took him off the dock (its far ends are 6.2 m from his post, the house floor 6.8 m above): back by
			// the pathfinder first, the straight walks know no walls
			if (RROffPost(660.0))
			{
				RunToRefLocationWait(GuardPoint);
				sleep(2.0);
			}
			else
			{
				TrackLinkObj.SetStopDistance(0.0);
				RRGoStop(iRRGo);
				RRArrived(iRRGo);
			}
		}
		else if (iRRFree && iRROff)
		{
			// his straight walks start at his post
			WalkToRefLocationWait(GuardPoint);
			RRArrived(0);
		}
		else
		{
			TrackLinkObj.SetStopDistance(0.0);
			if (iRRGo)
			{
				RRPoint(1);
				if (iRRWay > 1)
					RRPoint(2);
				if (iRRWay > 2)
					RRPoint(3);
			}
			else
			{
				if (iRRWay > 2)
					RRPoint(2);
				if (iRRWay > 1)
					RRPoint(1);
				if (iRRFree)
					TrackLinkObj.EnablePathFinder(0);
				WalkToRefLocationWait(GuardPoint);
				if (iRRFree)
					TrackLinkObj.EnablePathFinder(1);
			}
			RRArrived(iRRGo);
		}
	}

"""

A_MEMBERS = "\tint   iNextPoint = 0;\n"
A_CONSTRUCT = "\t\tsetStartState(Behave);\n"
A_FUNCS = "\tfunction InitPanicPoints() {\n"
A_ROUTE = "\tstate RunRoute()\n\t{\n"
A_TENSE = "\t\t\tbStandTense = true;\n\t\t\tDrawWeapon();\n\t\t\tSwitchState(Guard);\n"


LEE_MEMBERS = """	// R&R mansion patrols: Lee Hong's day by the guards' clock (rr_mansion_patrols.py)
	int   iRRAt = 0;           // where he last arrived: 1 = his office window, 2 = the sun room, 0 = elsewhere
	float fRRNext = 0.0;       // time of his next standing movement
"""
LEE_PHASE = FUNCTIONS[:FUNCTIONS.index("	// R&R: 1 = the clock")]
LEE_FUNCS = """	// R&R: 1 = he isn't at that window (a failed or blocked path): measured, iRRAt only says where he last went
	function int RROff(int iRRK)
	{
		Vector vRRSpot = TrackLinkObj.GetObjectPos(refPosHQ_3);
		int iRRIsOff = 0;
		if (iRRK == 1)
			iRRIsOff = RRFar(%(office)s, 80.0);
		else
			iRRIsOff = RRFar(vRRSpot.fx, vRRSpot.fy, vRRSpot.fz, 80.0);
		return iRRIsOff;
	}

	// R&R: a fifth of a second at the window
	function RRStand()
	{
		float fRRT = System.GetTime();
		if (fRRNext > fRRT + 40.0)       // another clock (a new mission)
			fRRNext = 0.0;
		if (fRRT >= fRRNext)
		{
			checkPlayAnim("Stand_Relaxed");
			fRRNext = fRRT + 22.0;
		}
		sleep(0.2);
	}

	// R&R: his walk is over; not where he wanted to be (no way there): another try in 2 seconds
	function RRArrived(int iRRSpot)
	{
		iRRAt = iRRSpot;
		fRRNext = 0.0;
		RRStand();
		if (RROff(iRRSpot))
		{
			sleep(2.0);
		}
	}

"""
LEE_IDLE = """	// R&R: the sun room's window until second %(go).1f of the guards' round, the office window until %(stay).0f, then through the bedroom back
	state Idle()
	{
		float fRRP = RRPhase();
		int iRRGo = 2;
		int iRROff = 0;
		if (fRRP >= %(go).1f && fRRP < %(stay).1f)
			iRRGo = 1;
		iRROff = RROff(iRRGo);
		if (iRROff == 0 && iRRAt == iRRGo)       // put on the spot by the level's start he looks where its marker looks: he walks there once
		{
			RRStand();
		}
		else if (iRRGo == 1)
		{
			TrackLinkObj.SetStopDistance(0.0);
%(way)s			RRArrived(1);
		}
		else
		{
			TrackLinkObj.SetStopDistance(0.0);
			if (iRRAt == 1)
				WalkToRefLocationWait(refPosHQ_2);
%(sun)s			RRArrived(2);
		}
	}
"""
L_MEMBERS = "\tbool\tbAtDinner;\n"
L_FUNCS = "\tfunction OnDead()\n"
L_START = "\t\tSetStartState( StartingPoint );\n"
L_IDLE = "\tstate Idle()\n\t{\n\t\tWalkToRefLocationWait(refPosHQ_1);\n\t\tWalkToRefLocationWait(refPosHQ_2);\n\t\tWalkToRefLocationWait(refPosHQ_3);\n\t}\n"
L_DINNER = "\t\t\tbAtDinner\t= true;\n"


def patch_lee(t):
    """Lee Hong's script with his two stops; None when the text isn't the one we know."""
    nl = "\r\n" if "\r\n" in t else "\n"; t = t.replace("\r\n", "\n").replace("(refPosHQ_3);\t\n", "(refPosHQ_3);\n")
    if "iRRAt" in t or any(t.count(a) != 1 for a in (L_MEMBERS, L_START, L_FUNCS, L_IDLE, L_DINNER)): return None
    steps = lambda way: "".join("\t\t\tWalkToAbsLocationWait(tRRW.fx, tRRW.fy, tRRW.fz);\n".join(["".join("\t\t\ttRRW.f%s = %.1f;\n" % (a, v) for a, v in zip("xyz", p)), ""]) for p in way)
    spot = "".join("\t\ttRRO.f%s = %.1f;\n" % (a, v) for a, v in zip("xyz", LEE["way"][-1]))
    t = t.replace(L_MEMBERS, L_MEMBERS + LEE_MEMBERS + "\tPosition tRRW;\n\tPosition tRRO;            // the office window\n").replace(L_START, spot + L_START).replace(L_FUNCS, LEE_PHASE % {"period": PERIOD} + FAR + LEE_FUNCS % {"office": "tRRO.fx, tRRO.fy, tRRO.fz"} + L_FUNCS)
    t = t.replace(L_IDLE, LEE_IDLE % {"go": LEE["sun_until"], "stay": LEE["office_until"], "way": steps(LEE["way"]), "sun": steps(LEE["sun_way"])})
    return t.replace(L_DINNER, "\t\t\tiRRAt = 0;\n" + L_DINNER).replace("\n", nl)


def setup(men):
    out = "\t\t// R&R mansion patrols: his round\n"
    for name, (leave, back, way, free) in men.items():
        assert 1 <= len(way) <= 3 and 0 <= leave < PERIOD and 0 <= back < PERIOD and leave != back, name
        out += '\t\tif (szNameThis.contains("%s")) {\n\t\t\tiRRWay = %d;\n\t\t\tiRRFree = %d;\n' % (name, len(way), free)
        out += "\t\t\tfRRLeave = %.1f;\n\t\t\tfRRBack = %.1f;\n" % (leave, back)
        for k, p in enumerate(way, 1):
            out += "".join("\t\t\ttRRW%d.f%s = %.1f;\n" % (k, a, v) for a, v in zip("xyz", p))
        if name in LEVEL_EYES: out += "\t\t\tTrackLinkObj.SetSight(140.0, %.1f);\n" % EYES_HIGH
        out += "\t\t}\n"
    return out


def stop_code():
    """The two generated bodies: which stop the clock wants, and the walk to each."""
    order = sorted(range(len(STOPS)), key=lambda k: -STOPS[k][0])
    when = "".join("\t\tif (fRRP >= %.1f)\n\t\t\treturn %d;\n" % (STOPS[k][0], k + 1) for k in order)
    when = when + "\t\treturn %d;\n" % (order[0] + 1)               # before the first change: still the last one
    go = "".join("\t\tif (iRRK == %d)\n\t\t{\n%s\t\t}\n" % (k + 1, "".join(
        "\t\t\ttRRW%d.f%s = %.1f;\n" % (n, x, v) for n, p in ((1, a), (2, b)) for x, v in zip("xyz", p)))
        for k, (_, a, b) in enumerate(STOPS))
    return when, go


A_VALID = "\tfunction int ValidateAttack(int rObject) {\n"
ABOVE = """\t\t// R&R: the lift's shaft is open to the dock. The engine's "nothing between us" from 47 in the lift still counted when he had
\t\t// stepped out into the lobby, and the dock guard, turning to the mansion, attacked him from under the floor. A 47 more than
\t\t// 2 m above his feet is out of his sight; on the dock, the rocks and at the foot of the lift he is not
\t\tif (iRRStops == 1 && rObject == iRefHitman)
\t\t{
\t\t\tVector vRRHim = TrackLinkObj.GetObjectPos(iRefHitman);
\t\t\tif (vRRHim.fy > %.1f)
\t\t\t{
\t\t\t\treturn 0;
\t\t\t}
\t\t}
"""


def floor_above(t):
    """The dock guard does not see 47 on a floor above him. None when the text isn't the one we know; twice = once."""
    nl = "\r\n" if "\r\n" in t else "\n"; t = t.replace("\r\n", "\n")
    if "vRRHim" in t: return t.replace("\n", nl)
    if "iRRStops" not in t or t.count(A_VALID) != 1: return None
    return t.replace(A_VALID, A_VALID + ABOVE % (STOPS[0][1][1] + 200.0)).replace("\n", nl)


def patch_text(t, men=None, dock=True):
    """The guard script with the rounds of `men` (default: all). None when the text isn't the one we know.
    dock: False = the dock guard keeps his stock post. He walks without the pathfinder, and only the hunt AI's Guard.sdl
    switches it on again in every alert state (a body, a call for help, a shot); without that he would search through walls."""
    nl = "\r\n" if "\r\n" in t else "\n"
    t = t.replace("\r\n", "\n")
    if "function OnAttackTarget()" in t or any(t.count(a) != 1 for a in (A_MEMBERS, A_CONSTRUCT, A_FUNCS, A_ROUTE, A_TENSE)): return None
    poll = "RREnforcerPoll();" if "function RREnforcerPoll()" in t else "// (no enforcers)"
    t = t.replace(A_MEMBERS, A_MEMBERS + MEMBERS)
    when, go = stop_code()
    stops = '\t\tif (szNameThis.contains("%s")) {\n\t\t\tiRRWay = 1;\n\t\t\tiRRStops = 1;\n\t\t}\n' % DOCK if dock else ''
    t = t.replace(A_CONSTRUCT, setup(rounds() if men is None else men) + stops + A_CONSTRUCT)
    t = t.replace(A_FUNCS, FAR + FUNCTIONS % {"period": PERIOD, "stop_when": when, "stop_go": go} + A_FUNCS)
    # RunRoute is entered at his post (state Guard runs him there first), also after every alert
    t = t.replace(A_ROUTE, STATE % {"poll": poll} + A_ROUTE +
                  "\t\tif (iRRStops)\n\t\t{\n\t\t\tTrackLinkObj.EnablePathFinder(1);\n\t\t}\n"
                  "\t\tif (iRRWay && !bStandTense)\n\t\t{\n\t\t\tiRRAt = 0;\n\t\t\tSwitchState(RRPatrol);\n\t\t}\n")
    # the house is locked (C1_4_AlarmGuard): he runs to his stock post from wherever on the dock he is, in a straight line
    # (no cells there). Every other alert is Guard.sdl's; its states switch the pathfinder on again (rr_hunt_ai.py).
    t = t.replace(A_TENSE, "\t\t\tif (iRRStops && iStatus == 0)\n\t\t\t{\n\t\t\t\tTrackLinkObj.EnablePathFinder(0);\n\t\t\t}\n" + A_TENSE)
    t = t.replace("\n", nl)
    return floor_above(t) if dock else t


def patch(read, dock=True):
    """read(zip member) -> bytes; dock: see patch_text. Returns {member: bytes} ({} when the script is not the expected one)."""
    t = patch_text(read(MEMBER).decode("latin-1"), dock=dock); lee = patch_lee(read(LEE_MEMBER).decode("latin-1"))
    return {n: x.encode("latin-1") for n, x in ((MEMBER, t), (LEE_MEMBER, lee)) if x}


# ------------------------------------------------------------------ for the tests: is he where the clock wants him?
def dock_faults(rec, slow=10.5):
    """What is wrong with the dock guard in a recording ([{"t", "g": {name: [x, y, z, yaw, ...]}}]), [] = nothing. At each
    stop, from `slow` s after he sets off until he leaves: within 40 cm of it and looking within 25 degrees of the
    direction of its last step; always on the deck (its T: the long part, the arm to the boat)."""
    import math
    name = [n for n in rec[0]["g"] if n and n in DOCK]; out = []; seen = {}
    if not name: return ["the dock guard was not recorded"]
    order = sorted((s[0], k) for k, s in enumerate(STOPS))
    for r in rec:
        if name[0] not in r["g"]: out.append("%.0f s: gone" % r["t"]); break
        x, y, z, yaw = r["g"][name[0]][:4]; p = r["t"] % PERIOD
        if not (abs(y + 578) < 25 and ((-1205 < x < -995 and 10935 < z < 12100) or (-1605 < x < -995 and 11495 < z < 11705))):
            out.append("%.0f s: off the deck at (%.0f, %.0f, %.0f)" % (r["t"], x, y, z))
        at, k = ([q for q in order if q[0] <= p] or [(order[-1][0] - PERIOD, order[-1][1])])[-1]
        if p - at < slow or r["t"] - rec[0]["t"] < 20: continue
        (ax, _, az), (bx, _, bz) = STOPS[k][1:]; want = math.degrees(math.atan2(bx - ax, bz - az)); seen[k] = seen.get(k, 0) + 1
        if math.hypot(x - bx, z - bz) > 40: out.append("%.0f s: at (%.0f, %.0f), stop %d is (%.0f, %.0f)" % (r["t"], x, z, k + 1, bx, bz))
        elif abs((yaw - want + 180) % 360 - 180) > 25: out.append("%.0f s: stop %d, looks %.0f, wanted %.0f" % (r["t"], k + 1, yaw, want))
    if len(seen) < len(STOPS): out.append("only stops %s were checked" % sorted(k + 1 for k in seen))
    return out


def lee_faults(rec, skip=45.0, late=6.0):
    """What is wrong with Lee Hong's two stops in a recording, [] = nothing: at the office window from 13.5 + `late` s after
    sun_until to a second before office_until, at the sun room's window from second 1 + `late` to half a second before sun_until, and at both he looks
    out (within 30 degrees of his last step). `skip`: he may start anywhere."""
    import math
    out = []; seen = [0, 0]; ways = ((LEE["way"], LEE["sun_until"] + 13.5 + late, LEE["office_until"] - 1.0, "office"), (LEE["sun_way"], 1.0 + late, LEE["sun_until"] - 0.5, "sun room"))
    for r in rec:
        if r["t"] - rec[0]["t"] < skip: continue
        if "LeeHong" not in r["g"]: return ["Lee Hong is gone"]
        x, _, z, yaw = r["g"]["LeeHong"][:4]; p = r["t"] % PERIOD
        for k, ((fr, at), a, b, name) in enumerate(ways):
            if not a <= p <= b: continue
            seen[k] += 1; want = math.degrees(math.atan2(at[0] - fr[0], at[2] - fr[2]))
            if ((x - at[0]) ** 2 + (z - at[2]) ** 2) ** 0.5 > 40: out.append("%.0f s: at (%.0f, %.0f), not at the %s window" % (r["t"], x, z, name))
            elif abs((yaw - want + 180) % 360 - 180) > 30: out.append("%.0f s: at the %s window he looks %.0f, wanted %.0f" % (r["t"], name, yaw, want))
    return out + ["never checked at the %s window" % w[3] for w, n in zip(ways, seen) if not n]
