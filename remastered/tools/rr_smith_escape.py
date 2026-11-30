"""Remastered and Restored: C1_4 - Agent Smith (the CIA agent) runs off before he disappears (switch `smith_escape`).

Stock C1_4_CIAAgent.sdl, state Leaving: `WaitForNifEvent(OBS_PATHREQUEST, RunToReflocation(rPreExitPoint2))` returns as
soon as the path is REQUESTED, so he is teleported to rExitPoint and hidden a moment after the cut sequence - he seems to
vanish on the spot (the run to rPreExitPoint1 was commented out). Now he runs to rPreExitPoint1, then rPreExitPoint2
(PosPreExitCia1 / 2, ~3.5 and ~5.5 m from his cell), each time until he is within 1.2 m or 10 s have passed (a
path that fails can't keep him around), then teleports and hides as before. GSC: && evaluates both operands - fine
here (no side effects).
"""
MEMBER = "Scripts/C1_HongKong/C1_4_CIAAgent.sdl"

OLD = """//		WaitForNifEvent(OBS_PATHFINISHED, TracklinkObj.RunToReflocation(rPreExitPoint1));
		WaitForNifEvent(OBS_PATHREQUEST, TracklinkObj.RunToReflocation(rPreExitPoint2));
"""
NEW = """		// R&R: run all the way to both points before disappearing (was: gone as soon as the path was requested)
		RRRunTo(rPreExitPoint1);
		RRRunTo(rPreExitPoint2);
		System.print("RRSMITH gone");
"""

# (GetDistanceToObject only measures to characters; the exit points are plain position objects: horizontal distance
# from GetPosition / GetObjectPos, in game units (cm))
FUNC = """	// R&R: run to a position object until within 1.2 m of it (or 10 s, so a failed path can't keep him here)
	function RRRunTo(int rTarget)
	{
		Vector vRRT = TrackLinkObj.GetObjectPos(rTarget);
		Position pRRMe;
		float fRRdx;
		float fRRdz;
		float fRRStart = System.GetTime();
		TracklinkObj.RunToReflocation(rTarget);
		while (System.GetTime() - fRRStart < 10.0) {
			Sleep(0.25);
			pRRMe = TrackLinkObj.GetPosition();
			fRRdx = pRRMe.fx - vRRT.fx;
			fRRdz = pRRMe.fz - vRRT.fz;
			if (fRRdx * fRRdx + fRRdz * fRRdz < 14400.0)
				return;
		}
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
