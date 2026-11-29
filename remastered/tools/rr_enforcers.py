"""Remastered and Restored: Hitman-WoA-style enforcers for C1_4 - Lee Hong's personal guards (C1_4_TriadLeaderGuard)
see through a Red Dragon / bodyguard disguise if 47 lingers close to them.

Behaviour (switch `disguise_enforcers`): while 47 is in a disguise these guards accept (their HeroDressedUp) and the
guard sees him within 4 m, suspicion builds: after ~1.5 s a HUD hint ("keep your distance"), after ~5 s the guard
sees through the disguise and attacks. A check that finds 47 out of sight or further than 4 m clears it. Not dressed
up = the stock logic (restricted areas, weapons, bodies) unchanged.

The guards' idle routine is a loop of blocking animations and ObjectVisible -> ValidateAttack only fires when 47
comes into view (an edge event), so suspicion is checked at the top of every idle-animation round (StandLooking) and
in ValidateAttack, and ACCUMULATES the time between checks (capped at 3 s per check) while 47 stays near - sparse
checks still add up. The suspicion function has side effects, so it sits in nested ifs (GSC's && evaluates every
operand). Returns {zip member: new .sdl bytes}; the build recompiles changed scripts at load (PSCR entries dropped).
"""
SCRIPTS = "Scripts/C1_HongKong/"
TARGET = "C1_4_TriadLeaderGuard.sdl"

LOCALE = [("RREnforcer", "One of Lee Hong's bodyguards is looking at you closely - keep your distance."),
          ("RREnforcerSpotted", "Lee Hong's bodyguard saw through your disguise!")]

MEMBERS = """	// R&R enforcer suspicion
	float fRRSusp = 0.0;
	float fRRLastCheck = -100.0;
	bool  bRRNear = false;
	bool  bRRSuspInfo = false;
"""

FUNCTIONS = """	// R&R: forget the suspicion (47 out of sight, too far, or not disguised)
	function RREnforcerClear()
	{
		fRRSusp = 0.0;
		bRRNear = false;
		bRRSuspInfo = false;
	}

	// R&R: the guard sees a disguised 47. Within 4 m suspicion accumulates the time since the last check (max 3 s per
	// check). Returns true once the guard sees through the disguise.
	function bool RREnforcerSees()
	{
		float fRRNow = System.GetTime();
		float fRRdt = fRRNow - fRRLastCheck;
		fRRLastCheck = fRRNow;
		if (TrackLinkObj.GetDistanceToObject(iRefHitman) > 4.0)
		{
			RREnforcerClear();
			return false;
		}
		if (!bRRNear)
		{
			bRRNear = true;
			return false;
		}
		if (fRRdt > 3.0)
			fRRdt = 3.0;
		fRRSusp = fRRSusp + fRRdt;
		if (!bRRSuspInfo && fRRSusp > 1.5)
		{
			TrackLinkObj.DisplayWarning("C1_4/Info/RREnforcer", 1, 0.0, 0.0, 0.0);
			bRRSuspInfo = true;
		}
		if (fRRSusp > 5.0)
		{
			TrackLinkObj.DisplayWarning("C1_4/Info/RREnforcerSpotted", 1, 0.0, 0.0, 0.0);
			System.print("RRENFORCER spotted");
			return true;
		}
		return false;
	}

	// R&R: checked at the top of every idle-animation round
	function RREnforcerPoll()
	{
		if (iStatus == 1)
			return;
		if (!bHitmanVisible)
		{
			RREnforcerClear();
			return;
		}
		if (!HeroDressedUp())
		{
			RREnforcerClear();
			return;
		}
		if (RREnforcerSees())
		{
			NewTarget(iRefHitman);
			SwitchState(AttackTarget);
		}
	}

"""

OLD_VALIDATE = """	function int ValidateAttack(int rObject) {
		if (rObject == iRefHitman && !HeroDressedUp() && com.GetSceneInt("HitmanNotAllowedHere"))
		{
			NewTarget(iRefHitman);
			return iRefHitman;
		}
"""
NEW_VALIDATE = """	function int ValidateAttack(int rObject) {
		if (rObject == iRefHitman && !HeroDressedUp() && com.GetSceneInt("HitmanNotAllowedHere"))
		{
			NewTarget(iRefHitman);
			return iRefHitman;
		}
		// R&R enforcer: nested (RREnforcerSees has side effects)
		if (rObject == iRefHitman && HeroDressedUp())
		{
			if (RREnforcerSees())
			{
				NewTarget(iRefHitman);
				return iRefHitman;
			}
		}
"""

def _sub(text, old, new):
    nl = "\r\n" if "\r\n" in text else "\n"
    old = old.replace("\n", nl); new = new.replace("\n", nl)
    assert text.count(old) == 1, (old[:60], text.count(old))
    return text.replace(old, new)

def patch(read):
    """read(zip member) -> bytes. Returns {member: bytes}."""
    s = read(SCRIPTS + TARGET).decode("latin-1")
    s = _sub(s, "	int   iNextPoint = 0;\n", "	int   iNextPoint = 0;\n" + MEMBERS)
    # one-pass compiler: functions before use -> in front of ValidateAttack (StandLooking comes after it)
    s = _sub(s, OLD_VALIDATE, FUNCTIONS + NEW_VALIDATE)
    # check at the top of each of StandLooking's animation rounds (tense and relaxed branch)
    nl = "\r\n" if "\r\n" in s else "\n"
    loop = "			while( iTmp > 0) {" + nl
    assert s.count(loop) == 2, s.count(loop)
    s = s.replace(loop, loop + "				RREnforcerPoll();" + nl)
    return {SCRIPTS + TARGET: s.encode("latin-1")}
