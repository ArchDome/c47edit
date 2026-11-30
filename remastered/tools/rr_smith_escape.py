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

OLD = """//		WaitForNifEvent(OBS_PATHFINISHED, TracklinkObj.RunToReflocation(rPreExitPoint1));
		WaitForNifEvent(OBS_PATHREQUEST, TracklinkObj.RunToReflocation(rPreExitPoint2));
"""
NEW = """		// R&R: run through the basement and up the far stairwell before disappearing (was: gone as soon as the path
		// to the first point was requested)
		RRRunTo(rPreExitPoint1);
		RRRunTo(rPreExitPoint2);
		TracklinkObj.RunToAbsolute(%.1f, %.1f, %.1f);
		RRWaitNear(%.1f, %.1f, 25.0);
		System.print("RRSMITH gone");
""" % (FAR_POINT[0], FAR_POINT[1], FAR_POINT[2], FAR_POINT[0], FAR_POINT[2])

# (GetDistanceToObject only measures to characters; the exit points are plain position objects: horizontal distance
# from GetPosition / GetObjectPos, in game units (cm))
FUNC = """	// R&R: wait until he is within 1.2 m (horizontally) of (fX, fZ), or fMax seconds (a failed path can't keep him here)
	function RRWaitNear(float fX, float fZ, float fMax)
	{
		Position pRRMe;
		float fRRdx;
		float fRRdz;
		float fRRStart = System.GetTime();
		while (System.GetTime() - fRRStart < fMax) {
			Sleep(0.25);
			pRRMe = TrackLinkObj.GetPosition();
			fRRdx = pRRMe.fx - fX;
			fRRdz = pRRMe.fz - fZ;
			if (fRRdx * fRRdx + fRRdz * fRRdz < 14400.0)
				return;
		}
	}

	// R&R: run to a position object until within 1.2 m of it (or 10 s)
	function RRRunTo(int rTarget)
	{
		Vector vRRT = TrackLinkObj.GetObjectPos(rTarget);
		TracklinkObj.RunToReflocation(rTarget);
		RRWaitNear(vRRT.fx, vRRT.fz, 10.0);
	}

"""
FUNC_ANCHOR = "\tfunction OnDead() \n"           # with the other functions: they must come before any state

def patch_text(t):
    nl = "\r\n" if "\r\n" in t else "\n"
    old = OLD.replace("\n", nl)
    assert t.count(old) == 1, "CIA agent Leaving state not as expected"
    t = t.replace(old, NEW.replace("\n", nl))
    anchor = FUNC_ANCHOR.replace("\n", nl)
    assert t.count(anchor) == 1, "Leaving state header"
    return t.replace(anchor, FUNC.replace("\n", nl) + anchor)      # functions before use (one-pass compiler)

def patch(read):
    """read(zip member) -> bytes. Returns {member: bytes}."""
    return {MEMBER: patch_text(read(MEMBER).decode("latin-1")).encode("latin-1")}
