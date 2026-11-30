"""Remastered and Restored: Hitman-WoA-style trespassing for C1_4 restricted-zone guards.

Patches the level's original .sdl sources (from the level zip) and returns {zip path: new bytes} plus the
PSCR entries to drop so the game recompiles them at load.

Behaviour (restricted zones = C1_4 "NoGo" boxes, scene int HitmanNotAllowedHere):
  - weapons / bodies / changing clothes / known target: unchanged, instant hostility
  - 47 trespassing in a suit or the wrong disguise: one guard approaches, warns (voice + HUD) and escorts him,
    following until he leaves the zone (20 s limit). 2nd strike = final warning. Ignoring it, or coming back after it = hostile (scene int RR_TrespassWarnings = 3).
    Stepping back in within 10 s of leaving is the same strike; 2 minutes out of all zones forgives the warnings
    (scene float RR_LeftAt).
  - GSC has no short-circuit &&: every operand runs, so RRTrespassHostile() (it starts escorts) sits in a nested if.
    Before that fix any guard who merely saw 47 anywhere started warning -> final warning -> attack.
  - Lee Hong's HQ guards (C1_4_TriadLeaderGuard), tower guards, door guards: unchanged (hostile/door logic).
  - Takes turns with the restaurant guards' own dinner-time warnings (scene ints WarningPending, RR_Escorter,
    RR_RestaurantClosed) and with other in-world lines (scene float RR_SpeechUntil).
"""
SCRIPTS = "Scripts/C1_HongKong/"
CHANGED = ["C1_4_AlarmGuard.sdl", "C1_4_RedDragonGuard.sdl", "C1_4_PatrolBodyGuard.sdl", "C1_4_PatrolRedDragon.sdl"]
RECOMPILE = ["C1_4_RedDragonGuard.sdl", "C1_4_PatrolBodyGuard.sdl", "C1_4_PatrolRedDragon.sdl", "C1_4_SafeGuard.sdl"]

LOCALE = [("RRTrespass", "You are trespassing - leave the restricted area."),
          ("RRTrespassFinal", "Final warning - leave now or the guards will open fire!"),
          ("RRTrespassHostile", "You ignored the warnings - guards are hostile!"),
          ("RRLeftArea", "You left the restricted area.")]

OLD_VALIDATE = """		if (rObject == iRefHitman && !HeroDressedUp() && com.GetSceneInt("HitmanNotAllowedHere"))
		{
			NewTarget(iRefHitman);
			return iRefHitman;
		}
		int tgt = ValidateAttackForGuard(rObject);
		if (tgt) {
			NewTarget(tgt);
		}
		return tgt;"""
NEW_VALIDATE = """		// R&R: real threats first (weapon, body, clothes change, known target), then trespassing
		int tgt = ValidateAttackForGuard(rObject);
		if (tgt) {
			NewTarget(tgt);
			return tgt;
		}
		// GSC evaluates every operand of && (no short-circuit): RRTrespassHostile() starts escorts, so it must only
		// run once 47 really is in a restricted zone - a nested if, never "... && RRTrespassHostile()"
		if (rObject == iRefHitman && !HeroDressedUp() && com.GetSceneInt("HitmanNotAllowedHere"))
		{
			if (RRTrespassHostile())
			{
				NewTarget(iRefHitman);
				return iRefHitman;
			}
		}
		return 0;"""

MEMBERS = """	// R&R trespassing / escort
	bool  bRREscorting = false;
	float fRRStart = 0.0;
"""

FUNCTIONS = """	// R&R: decide what to do about a trespassing 47. Returns true when the guard should attack.
	function bool RRTrespassHostile()
	{
		if (iStatus == 1)
			return true;
		if (Com.GetSceneInt("RR_TrespassWarnings") >= 3)
			return true;
		if (bRREscorting)
			return false;
		// a restaurant guard is already warning 47, or the restaurant is closed for dinner and its own guards
		// throw him out: leave it to them (no double warnings)
		if (Com.GetSceneInt("WarningPending"))
			return false;
		if (Com.GetSceneInt("RR_RestaurantClosed") && Com.GetSceneInt("HitmanInRestaurant"))
			return false;
		int iEsc = Com.GetSceneInt("RR_Escorter");
		if (iEsc != 0 && iEsc != iRefThis)
			return false;
		Com.SetSceneInt("RR_Escorter", iRefThis);
		bRREscorting = true;
		SwitchState(RREscortApproach);
		return false;
	}

"""

STATES = """	// R&R: walk up to 47 and warn him
	state RREscortApproach()
	{
		iStatus = 0;
		// strikes: stepping straight back in (within 10 s of leaving) is the same strike, and 2 minutes out of
		// every restricted zone forgives the warnings (not hostility)
		int iWarn = Com.GetSceneInt("RR_TrespassWarnings");
		float fRRAway = System.GetTime() - Com.GetSceneFloat("RR_LeftAt");
		if (iWarn > 0 && iWarn < 3 && fRRAway > 120.0)
			iWarn = 0;
		if (iWarn == 0 || fRRAway > 10.0)
			iWarn = iWarn + 1;
		Com.SetSceneInt("RR_TrespassWarnings", iWarn);
		if (iWarn >= 3)
		{
			// third strike: he came back after a final warning
			bRREscorting = false;
			Com.SetSceneInt("RR_Escorter", 0);
			TrackLinkObj.DisplayWarning("C1_4/Info/RRTrespassHostile", 1, 0.0, 0.0, 0.0);
			NewTarget(iRefHitman);
			SwitchState(AttackTarget);
		}
		StopPath();
		HolsterWeapon();
		TrackLinkObj.LookAt(iRefHitman);
		if (iWarn >= 2)
			TrackLinkObj.DisplayWarning("C1_4/Info/RRTrespassFinal", 1, 0.0, 0.0, 0.0);
		else
			TrackLinkObj.DisplayWarning("C1_4/Info/RRTrespass", 1, 0.0, 0.0, 0.0);
		if (TrackLinkObj.GetDistanceToObject(iRefHitman) > 3.0)
		{
			StartPath();
			TrackLinkObj.WalkToRefLocation(iRefHitman);
			waitForCondition(IsPathDone() || TrackLinkObj.GetDistanceToObject(iRefHitman) < 2.5 || !Com.GetSceneInt("HitmanNotAllowedHere"));
			StopPath();
		}
		TrackLinkObj.LookAt(iRefHitman);
		PlayAnim("Deny_access");
		string sLine = "AllLevels/GuardsChinese/NoEntrance/4G";
		if (iWarn < 2)
		{
			switchDist(system.random())
			{
				upto 0.5: { sLine = "AllLevels/GuardsChinese/NoEntrance/1G"; }
				upto 1.0: { sLine = "AllLevels/GuardsChinese/NoEntrance/3G"; }
			}
		}
		// only the speaking guard is a dialog actor (47 as actor B kept a talk loop - see rr_free_speech.py)
		Dialog.SetActorA(TrackLinkObj.Ref());
		Dialog.SetActorB(0);
		// one voice at a time: wait for any other in-world line to finish, then reserve the time of ours
		while (System.GetTime() < Com.GetSceneFloat("RR_SpeechUntil")) {
			sleep(0.25);
		}
		System.print("RRSAY " # sLine);
		float fTime = Dialog.ShowText(sLine);
		float fUntil = System.GetTime() + fTime;
		Com.SetSceneFloat("RR_SpeechUntil", fUntil);
		sleep(fTime);
		Dialog.RemoveText();
		SwitchState(RREscortFollow);
	}

	// R&R: follow 47 until he leaves the restricted area
	state RREscortFollow()
	{
		fRRStart = System.GetTime();
		while (Com.GetSceneInt("HitmanNotAllowedHere") && System.GetTime() - fRRStart < 20.0)
		{
			if (TrackLinkObj.GetDistanceToObject(iRefHitman) > 4.0)
			{
				StartPath();
				TrackLinkObj.WalkToRefLocation(iRefHitman);
				waitForCondition(IsPathDone() || TrackLinkObj.GetDistanceToObject(iRefHitman) < 2.5 || !Com.GetSceneInt("HitmanNotAllowedHere"));
				StopPath();
			}
			else
			{
				TrackLinkObj.LookAt(iRefHitman);
				sleep(0.5);
			}
		}
		bRREscorting = false;
		Com.SetSceneInt("RR_Escorter", 0);
		if (Com.GetSceneInt("HitmanNotAllowedHere"))
		{
			if (Com.GetSceneInt("RR_TrespassWarnings") >= 2)
			{
				Com.SetSceneInt("RR_TrespassWarnings", 3);
				TrackLinkObj.DisplayWarning("C1_4/Info/RRTrespassHostile", 1, 0.0, 0.0, 0.0);
				NewTarget(iRefHitman);
				SwitchState(AttackTarget);
			}
			bRREscorting = true;
			Com.SetSceneInt("RR_Escorter", iRefThis);
			SwitchState(RREscortApproach);
		}
		TrackLinkObj.DisplayInfo("C1_4/Info/RRLeftArea", 1, 0.0, 0.0, 0.0);
		float fRRLeft = System.GetTime();
		Com.SetSceneFloat("RR_LeftAt", fRRLeft);
		GoToGuardPoint();
		SwitchAbsDerivedState(Guard);
	}

"""

def _sub(text, old, new, count=1):
    nl = "\r\n" if "\r\n" in text else "\n"
    old = old.replace("\n", nl); new = new.replace("\n", nl)
    assert text.count(old) == count, (old[:60], text.count(old))
    return text.replace(old, new)

RESTAURANT = "C1_4_RestaurantGuard.sdl"
OLD_REST_VISIBLE = """				&& !COM.GetSceneInt("WarningPending") """
NEW_REST_VISIBLE = """				&& !COM.GetSceneInt("WarningPending") 
				&& !COM.GetSceneInt("RR_Escorter") """
OLD_REST_DINNER = """			bHitmanNotAllowedInRestaurant = true;
"""
NEW_REST_DINNER = """			bHitmanNotAllowedInRestaurant = true;
			COM.SetSceneInt("RR_RestaurantClosed", 1);
"""

def patch(read):
    """read(zip_member_name) -> bytes. Returns ({member: bytes}, [pscr entries to drop])."""
    out = {}
    s = read(SCRIPTS + "C1_4_AlarmGuard.sdl").decode("latin-1")
    s = _sub(s, "	bool bLockedDoor = false;\n", "	bool bLockedDoor = false;\n" + MEMBERS)
    # one-pass compiler: functions must be defined before use, so put ours in front of ValidateAttack
    s = _sub(s, "	function int ValidateAttack(int rObject) {\n", FUNCTIONS + "	function int ValidateAttack(int rObject) {\n")
    s = _sub(s, "	function OnDead() {\n", "	function OnDead() {\n		if (bRREscorting) {\n			Com.SetSceneInt(\"RR_Escorter\", 0);\n		}\n")
    s = _sub(s, OLD_VALIDATE, NEW_VALIDATE)
    i = s.rfind("	HandleEvent(InEvent ev)")
    s = s[:i] + STATES.replace("\n", "\r\n" if "\r\n" in s else "\n") + s[i:]
    out[SCRIPTS + "C1_4_AlarmGuard.sdl"] = s.encode("latin-1")
    for n in ("C1_4_RedDragonGuard.sdl", "C1_4_PatrolBodyGuard.sdl", "C1_4_PatrolRedDragon.sdl"):
        t = read(SCRIPTS + n).decode("latin-1")
        out[SCRIPTS + n] = _sub(t, OLD_VALIDATE, NEW_VALIDATE).encode("latin-1")
    # restaurant guards: wait while an escort is under way; tell the escort when the restaurant closes for dinner
    t = out.get(SCRIPTS + RESTAURANT) or read(SCRIPTS + RESTAURANT)
    t = t.decode("latin-1")
    t = _sub(t, OLD_REST_VISIBLE, NEW_REST_VISIBLE)
    t = _sub(t, OLD_REST_DINNER, NEW_REST_DINNER)
    out[SCRIPTS + RESTAURANT] = t.encode("latin-1")
    return out, RECOMPILE
