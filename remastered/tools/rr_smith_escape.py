"""Remastered and Restored: C1_4 - Agent Smith (the CIA agent) runs off before he disappears (switch `smith_escape`).

Stock C1_4_CIAAgent.sdl, state Leaving: `WaitForNifEvent(OBS_PATHREQUEST, RunToReflocation(rPreExitPoint2))` returns as
soon as the path is REQUESTED, so he is teleported to rExitPoint and hidden a moment after the cut sequence - he seems to
vanish on the spot (the run to rPreExitPoint1 was commented out).

Now he runs to rPreExitPoint1, then rPreExitPoint2 (PosPreExitCia1 / 2, ~3.5 and ~5.5 m from his cell, top of the cell
block's short stairs - the level's own "don't run through the wall" hack points), then on through the basement to the
top of the far basement stairwell (C1-4_BasementStairs02, by its door at (3510, 125, 2505)): RunToAbsolute(3700, 0,
2550). The level's pathfinder takes him up Stairs_basement01, along Corridor01 past the basement guard's "Stairs2" post,
round into BasementStairs02 and up its steps - ~25 m and ~11 s of running, three corners out of sight of the cell
(probed 2026-11-29 with RunToAbsolute targets, `tools/scratch/smith_probe.py`). Only then is he
teleported to rExitPoint and hidden as before. Each leg ends within 1.2 m of its target or after a timeout (10 s for
the short legs, 25 s for the long one), so a blocked path can't keep him around forever.
GSC: && evaluates both operands - fine here (no side effects).
"""
MEMBER = "Scripts/C1_HongKong/C1_4_CIAAgent.sdl"

# top of C1-4_BasementStairs02 (the stairwell up to the door at (3510, 125, 2505)), game units (cm), Y up
FAR_POINT = (3700.0, 0.0, 2550.0)
# 2026-11-30 (playtest 003: "continue his escape"): out of the restaurant and away down the street. (x, y, z, timeout s)
# Probed with tools/scratch/smith_route_probe.py (RunToAbsolute legs, the level's own pathfinder) and screenshots
# (tools/scratch/look_at.py): from the stairwell the pathfinder takes him through the hall room and the lobby out of
# the front door (C1-4_Entrance, steps at (-750, 0, 300)); west along the street to the roadblock (a row of striped
# sawhorses about 1 m long with gaps, RoadSign+Lamp03..08 at x -4575..-4792 / z -493..205, out of bounds for 47 -
# pathobstacleRoadConstr2); he slips through the widest gap on the south side (between the sawhorses at z -493 and
# -314: waypoints at z -400 either side). West of the roadblock the baked path grid has the road (z ~-150) and the
# south side (z <= -350, where the side street starts) as separate areas joined only by the roadblock, so he stays on
# the south side to the T junction at the west end of the street (RoadT_02, x -6850) and turns into the side street
# there (CORNER, probed: no detour). Only then is he teleported to rExitPoint (PosExitCia, (-7100, 0, -1800): the
# level's own exit point, just round that corner) and hidden as before. ~100 s from the cell.
# 2026-11-30 evening (playtest 004: "he keeps running the whole way to where he vanishes, then slows to a quick stop - no
# early stop, no awkward stops at/after the barricade; keep the pause outside the restaurant"): each leg used to wait
# until he was within 1.2 m of its point - the path ends there, so he braked to a stand at every waypoint before the next
# one was given. Now the next leg is given while he is still R m out (5th value), so he runs on through; only the front
# steps (the pause you liked) and the last point (the quick stop) keep the 1.2 m arrival. Roadblock legs: 1.5 m (an
# earlier turn would cut towards the sawhorses).
ROUTE = [FAR_POINT + (25.0, 3.0),
         (-750.0, 0.0, 300.0, 30.0, 1.2),      # front steps of the restaurant (he stops: the pause outside)
         (-4350.0, 0.0, -400.0, 30.0, 1.5),    # in front of the roadblock, at its widest gap
         (-4850.0, 0.0, -420.0, 15.0, 1.5),    # through it
         (-6900.0, 0.0, -500.0, 25.0, 3.0),    # to the T junction at the end of the street
         (-6950.0, 0.0, -900.0, 10.0, 3.0),    # into the side street
         ]
CORNER = (-7050.0, 0.0, -1300.0, 10.0, 1.2)    # round the corner, out of sight of the street: the quick stop
ROUTE.append(CORNER)

# 2026-12-02 (playtest 007: "the 'damn you' line comes too late - as soon as he runs out of the main entrance"): once
# he reaches the front steps (ROUTE[OUT_AFTER]) scene int RR_SmithOut = 1; the guard who shot at him last curses then
# (rr_trespass.py RRShootSmith), not when he vanishes round the far corner
OUT_AFTER = 1
OUT = '\t\tCom.SetSceneInt("RR_SmithOut", 1);\n\t\tSystem.print("RRSMITH out");\n'

# GSC: a negative literal (or any expression) as an argument to a SCRIPT function is a parse error (native calls take
# them), so each leg's target goes through the member variables fRRWX / fRRWZ
OLD = """//		WaitForNifEvent(OBS_PATHFINISHED, TracklinkObj.RunToReflocation(rPreExitPoint1));
		WaitForNifEvent(OBS_PATHREQUEST, TracklinkObj.RunToReflocation(rPreExitPoint2));
"""
NEW = ("""		// R&R: run through the basement, out of the restaurant and away down the street before disappearing (was:
		// gone as soon as the path to the first point was requested). On the run nothing stops him (playtest 004:
		// "Smith is invincible": a shot's damage comes off iHitPoints, man.sdl HitByWeapon dies at 0) and C1_4's
		// guards who see him shoot at him (scene int RR_SmithRef = his ref; rr_trespass.py RRShootSmith)
		iHitPoints = 100000;
		Com.SetSceneInt("RR_SmithOut", 0);
		Com.SetSceneInt("RR_SmithCursed", 0);
		Com.SetSceneInt("RR_SmithRef", iRefThis);
		RRRunTo(rPreExitPoint1);
		RRRunTo(rPreExitPoint2);
""" + "".join("\t\tTracklinkObj.RunToAbsolute(%.1f, %.1f, %.1f);\n\t\tfRRWX = %.1f;\n\t\tfRRWZ = %.1f;\n"
              "\t\tRRWaitNear(fRRWX, fRRWZ, %.1f, %.1f);\n" % (x, y, z, x, z, t, r * r * 10000.0)
              + (OUT if i == OUT_AFTER else "") for i, (x, y, z, t, r) in enumerate(ROUTE))
       + """		Com.SetSceneInt("RR_SmithRef", 0);
		System.print("RRSMITH gone " # iHitPoints);
""")

# (GetDistanceToObject only measures to characters; the exit points are plain position objects: horizontal distance
# from GetPosition / GetObjectPos, in game units (cm))
LEAVING = "\tstate Leaving() \n\t{\n"
LEAVING_DECL = "\t\tfloat fRRWX;\n\t\tfloat fRRWZ;\n"
FUNC = """	// R&R: wait until he is within sqrt(fR2) (horizontally; fR2 in cm^2) of (fX, fZ), or fMax seconds (a failed path
	// can't keep him here; a leg that times out just goes on to the next one)
	function RRWaitNear(float fX, float fZ, float fMax, float fR2)
	{
		Position pRRMe;
		float fRRdx;
		float fRRdz;
		float fRRStart = System.GetTime();
		while (System.GetTime() - fRRStart < fMax) {
			Sleep(0.25);
			// guards' vision doesn't report him: tell every live character within 20 m he runs past (rr_trespass.py
			// RRSmithNear; HitmanDlc 0xfe029e0 posts the event to each one's script; the distance is in cm)
			TrackLinkObj.MsgToAllActors("RRSmithNear", 2000.0);
			pRRMe = TrackLinkObj.GetPosition();
			fRRdx = pRRMe.fx - fX;
			fRRdz = pRRMe.fz - fZ;
			if (fRRdx * fRRdx + fRRdz * fRRdz < fR2)
				return;
		}
	}

	// R&R: run to a position object until within 1.2 m of it (or 10 s)
	function RRRunTo(int rTarget)
	{
		Vector vRRT = TrackLinkObj.GetObjectPos(rTarget);
		TracklinkObj.RunToReflocation(rTarget);
		RRWaitNear(vRRT.fx, vRRT.fz, 10.0, 14400.0);
	}

"""
FUNC_ANCHOR = "\tfunction OnDead() \n"           # with the other functions: they must come before any state

# a head shot (Msg_InstantDeath) goes past HitByWeapon: swallowed while he is free
EVENT_OLD = """		StartDialog:
		{
			SwitchState( Dialog );
		}
"""
EVENT_NEW = """		StartDialog:
		{
			SwitchState( Dialog );
		}

		Msg_InstantDeath:
		{
			if ( !bFree )
			{
				InheritedHandler();
			}
		}
"""

# 2026-12-25: saved on his run and loaded, he stood on the spot for 92 s. A load puts his state (Leaving) back while his script still
# sleeps in the state the fresh level gave him, DoNothing: one Sleep(100). Now short sleeps: he runs on at once. Only he is touched.
WAIT_OLD = "\tstate DoNothing()\n\t{\n\t\tSleep( 100 );\n\t}\n"
WAIT_NEW = "\tstate DoNothing()\n\t{\n\t\twhile ( 1 )\n\t\t{\n\t\t\tSleep(0.25);      // R&R: was one Sleep(100); a loaded game puts Leaving back meanwhile\n\t\t}\n\t}\n"

def patch_text(t):
    nl = "\r\n" if "\r\n" in t else "\n"
    ev = EVENT_OLD.replace("\n", nl)
    assert t.count(ev) == 1, "CIA agent HandleEvent not as expected"
    t = t.replace(ev, EVENT_NEW.replace("\n", nl))
    old = OLD.replace("\n", nl)
    assert t.count(old) == 1, "CIA agent Leaving state not as expected"
    t = t.replace(old, NEW.replace("\n", nl))
    head = LEAVING.replace("\n", nl)
    assert t.count(head) == 1, "Leaving state header"
    t = t.replace(head, head + LEAVING_DECL.replace("\n", nl))      # GSC: declarations at the top of the block
    anchor = FUNC_ANCHOR.replace("\n", nl)
    assert t.count(anchor) == 1, "Leaving state header"
    wait = WAIT_OLD.replace("\n", nl)
    assert t.count(wait) == 1, "CIA agent DoNothing state not as expected"
    t = t.replace(wait, WAIT_NEW.replace("\n", nl))
    return t.replace(anchor, FUNC.replace("\n", nl) + anchor)      # functions before use (one-pass compiler)

def patch(read):
    """read(zip member) -> bytes. Returns {member: bytes}."""
    return {MEMBER: patch_text(read(MEMBER).decode("latin-1")).encode("latin-1")}
