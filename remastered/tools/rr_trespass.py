"""Remastered and Restored: Hitman-WoA-style trespassing for C1_4 restricted-zone guards.

Patches the level's original .sdl sources (from the level zip) and returns {zip path: new bytes} plus the
PSCR entries to drop so the game recompiles them at load.

Behaviour (restricted zones = C1_4 "NoGo" boxes, scene int HitmanNotAllowedHere):
  - weapons / bodies / changing clothes / known target: unchanged, instant hostility
  - 47 trespassing in a suit or the wrong disguise: one guard approaches, warns (voice + HUD) and escorts him,
    following until he leaves the zone (20 s limit). 2nd strike = final warning. Ignoring it, or coming back after it = hostile (scene int RR_TrespassWarnings = 3).
    Stepping back in within 10 s of leaving is the same strike; 2 minutes out of all zones forgives the warnings
    (scene float RR_LeftAt). A save during a warning: the load goes on with that same warning (scene int RR_WarnStep).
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
NEW_VALIDATE = """		// R&R: a line of his that was cut short and has run its time comes off the screen (RRStopSaying)
		if (Com.GetSceneInt("RR_SubOwner") == iRefThis)
		{
			if (System.GetTime() - Com.GetSceneFloat("RR_SpeechUntil") > 0.5)
				RRStopSaying();
		}
		RREscortStale();
		// R&R: real threats first (weapon, body, clothes change, known target), then trespassing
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

# In-world lines (Dialog.ShowText ... sleep ... Dialog.RemoveText) end with the guard's own RemoveText, which a state
# switch skips: a guard killed, strangled or turned hostile mid-line left "Leave immediately!" on screen for good
# (playtest 004). The speaker stores his ref in scene int RR_SubOwner; this family's hooks that the base states call
# on the way out (being.sdl Killed/Strangulated -> OnDead/OnStrangulate, Guard.sdl AttackTarget/HuntTarget/Guard ->
# OnAttackTarget/OnHuntTarget/OnBeginGuard) and his next ValidateAttack after the line's time take it off.
# (Ahead of OnDead: the compiler is one-pass, functions must be defined before they are called.)
STOP_SAYING = """	// R&R: take this guard's in-world line off the screen if it is still up (rr_trespass.py)
	function RRStopSaying()
	{
		if (Com.GetSceneInt("RR_SubOwner") == iRefThis)
		{
			Com.SetSceneInt("RR_SubOwner", 0);
			Dialog.RemoveText();
		}
	}

	// R&R: his escort is over, however it ended. A shot, a body, a call for help or a fight took him out of the escort
	// states and left RR_Escorter = him: from then on no guard warned a trespasser any more, he himself neither.
	function RREscortOver()
	{
		if (bRREscorting)
		{
			bRREscorting = false;
			if (Com.GetSceneInt("RR_Escorter") == iRefThis)
			{
				Com.SetSceneInt("RR_Escorter", 0);
				Com.SetSceneInt("RR_WarnStep", 0);     // his warning is over too (see RREscortApproach)
			}
		}
	}

	// R&R: an escort that ran out of time without a word (the guard was drugged, or one of his states skips the hooks
	// below): any guard who sees 47 clears it. RR_EscortUntil is at most 90 s ahead; more = from before a load.
	function RREscortStale()
	{
		if (Com.GetSceneInt("RR_Escorter") != 0)
		{
			float fRREscLeft = Com.GetSceneFloat("RR_EscortUntil") - System.GetTime();
			if (fRREscLeft < 0.0)
				Com.SetSceneInt("RR_WarnStep", 0);     // (not after a load: the same warning goes on)
			if (fRREscLeft < 0.0 || fRREscLeft > 100.0)
				Com.SetSceneInt("RR_Escorter", 0);
		}
	}

	function OnStrangulate() {
		RRStopSaying();
		RREscortOver();
		TrackLinkObj.AimWeaponAtThreat(0);
		TrackLinkObj.SetFacing(0);
	}

	function OnAttackTarget() {
		RRStopSaying();
		RREscortOver();
	}

	function OnHuntTarget() {
		RRStopSaying();
		RREscortOver();
	}

	function OnBeginGuard() {
		RRStopSaying();
		RREscortOver();
	}

"""

SMITH_EVENT = "InEvent RRSmithNear;          // R&R: Agent Smith runs past (rr_smith_escape.py)\n"
SMITH_HANDLER = """		RRSmithNear:
		{
			int iRRSm = Com.GetSceneInt("RR_SmithRef");     // (a NIF result can't be passed straight to a NIF)
			float fRRNowS = System.GetTime();
			// not while he is already at it (each message would restart the state; 70 s = the state's longest run;
			// event code takes no assignments outside a Handler block)
			if (iStatus != 1 && (!bRRSmithShooting || fRRNowS - fRRSmithShootAt > 70.0))
			{
				if (iRRSm != 0)
				{
					if (TrackLinkObj.IsObjectInLineOfSight(iRRSm))
					{
						Handler {                         // (event code: state switches only in a Handler block)
							SwitchState(RRShootSmith);
						}
					}
				}
			}
		}

"""

MEMBERS = """	// R&R trespassing / escort
	bool  bRREscorting = false;
	bool  bRRSmithShooting = false;
	float fRRSmithShootAt = 0.0;
	float fRRStart = 0.0;
"""

FUNCTIONS = """	// R&R: decide what to do about a trespassing 47. Returns true when the guard should attack.
	function bool RRTrespassHostile()
	{
		if (iStatus == 1)
			return true;
		if (Com.GetSceneInt("RR_TrespassWarnings") >= 3)
			return true;
		// an escort is under way, his or another guard's (RREscortStale has cleared one that is over)
		if (Com.GetSceneInt("RR_Escorter") != 0)
			return false;
		// a restaurant guard is already warning 47, or the restaurant is closed for dinner and its own guards
		// throw him out: leave it to them (no double warnings)
		if (Com.GetSceneInt("WarningPending"))
			return false;
		if (Com.GetSceneInt("RR_RestaurantClosed") && Com.GetSceneInt("HitmanInRestaurant"))
			return false;
		float fRREscU = System.GetTime() + 90.0;
		Com.SetSceneFloat("RR_EscortUntil", fRREscU);
		Com.SetSceneInt("RR_Escorter", iRefThis);
		bRREscorting = true;
		SwitchState(RREscortApproach);
		return false;
	}

"""

STATES = """	// R&R: Agent Smith escapes (playtest 004: "guards who see him shoot on sight, the last one mutters 'not again!'").
	// The guards' vision only reports 47 and bodies (no ObjectVisible / ValidateAttack for him, measured), so while he
	// runs he sends RRSmithNear to every actor within 20 m (TrackLinkObj.MsgToAllActors, rr_smith_escape.py) and a
	// guard with him in line of sight (TrackLinkObj.IsObjectInLineOfSight: a ray test, HitmanDlc 0xfe01ae0) comes here:
	// shoot at him while he is near (25 m, at most 8 s, bursts only while in line of sight); the last guard to shoot at him curses once he is gone - the
	// game has no "not again" line, "Damn you!" (Action/12G) is the closest. He can't be hurt (rr_smith_escape.py).
	state RRShootSmith()
	{
		int iRRSmith = Com.GetSceneInt("RR_SmithRef");
		float fRRT0 = System.GetTime();
		float fRRTime;
		float fRRUntil;
		iStatus = 2;
		bRRSmithShooting = true;
		fRRSmithShootAt = fRRT0;
		// the curse is a male voice: a female bodyguard shoots but never becomes the one who curses
		if (!sGuardDress.contains("Female"))
			Com.SetSceneInt("RR_SmithShooter", iRefThis);
		System.print("RRSMITH shoot " # iRefThis);
		StopPath();
		DrawWeapon();
		LockAim(iRRSmith);
		LockFacing(iRRSmith);
		// (stops once he is out of the front door: then the curse)
		while (Com.GetSceneInt("RR_SmithRef") == iRRSmith && Com.GetSceneInt("RR_SmithOut") == 0 && System.GetTime() - fRRT0 < 8.0 && TrackLinkObj.GetDistanceToObject(iRRSmith) < 25.0)
		{
			if (TrackLinkObj.IsObjectInLineOfSight(iRRSmith))
				fire2shot();
			sleep(0.4);
		}
		UnlockAim();
		UnlockFacing();
		// the last one to shoot at him waits (up to 60 s) until he is out of the restaurant's front door (scene int
		// RR_SmithOut, rr_smith_escape.py; playtest 007: the curse came only when he vanished, ~100 s later) or gone,
		// then curses - once per escape (RR_SmithCursed)
		fRRT0 = System.GetTime();
		while (Com.GetSceneInt("RR_SmithRef") == iRRSmith && Com.GetSceneInt("RR_SmithOut") == 0 && Com.GetSceneInt("RR_SmithShooter") == iRefThis && System.GetTime() - fRRT0 < 60.0)
		{
			sleep(0.25);
		}
		if (Com.GetSceneInt("RR_SmithRef") == 0 || Com.GetSceneInt("RR_SmithOut") != 0)
		{
			if (Com.GetSceneInt("RR_SmithShooter") == iRefThis && Com.GetSceneInt("RR_SmithCursed") == 0)
			{
				Com.SetSceneInt("RR_SmithShooter", 0);
				Com.SetSceneInt("RR_SmithCursed", 1);
				while (System.GetTime() < Com.GetSceneFloat("RR_SpeechUntil")) {
					sleep(0.25);
				}
				// the dialog actor is global: set after the wait, another speaker may have set his own (Antigravity 12-25)
				Dialog.SetActorA(TrackLinkObj.Ref());
				Dialog.SetActorB(0);
				System.print("RRSAY AllLevels/GuardsChinese/Action/12G");
				fRRTime = Dialog.ShowText("AllLevels/GuardsChinese/Action/12G");
				fRRUntil = System.GetTime() + fRRTime;
				Com.SetSceneFloat("RR_SpeechUntil", fRRUntil);
				Com.SetSceneInt("RR_SubOwner", iRefThis);
				sleep(fRRTime);
				float fRRHold1 = 0.0;      // the subtitle stays a moment past the voice line (not once his hooks took it off)
				while (fRRHold1 < 1.5 && Com.GetSceneInt("RR_SubOwner") == iRefThis) {
					sleep(0.25);
					fRRHold1 = fRRHold1 + 0.25;
				}
				RRStopSaying();
			}
		}
		bRRSmithShooting = false;
		TrackLinkObj.LookAt(0);
		// as Alert.StandDown does: the patrol / body guard scripts' own Guard states leave both as they are, so those
		// men walked on with the gun in hand, status "investigating" (deaf to 47's steps and to calls for help)
		iStatus = 0;
		HolsterWeapon();
		GoToGuardPoint();
		SwitchAbsDerivedState(Guard);

		// the other guards' shots at Smith (Msg_Sound) sent him off to investigate before he could curse (playtest
		// 007: "commotion / gunshots"): a sound only counts while 47 himself is in view
		handleEvent(InEvent ev)
		{
			Msg_Sound:
			{
				if (bHitmanVisible)
				{
					parentHandler();
				}
			}
			UnknownEvent:
			{
				parentHandler();
			}
		}
	}

	// R&R: walk up to 47 and warn him
	state RREscortApproach()
	{
		iStatus = 0;
		Com.SetSceneInt("RR_Escorter", iRefThis);      // (again: a load enters this state anew and does not bring the old number back)
		float fRREscU = System.GetTime() + 90.0;
		Com.SetSceneFloat("RR_EscortUntil", fRREscU);
		// strikes: stepping straight back in (within 10 s of leaving) is the same strike, and 2 minutes out of
		// every restricted zone forgives the warnings (not hostility)
		// RR_LeftAt 0 = he has not left since the last warning (an escort that ran out): always the next strike
		// (Antigravity 12-25: an old or 0 RR_LeftAt counted as "2 minutes away" - after t = 120 s warning 1 forever)
		// RR_WarnStep: 0 a new warning, 1 this one is counted, 2 counted and spoken; back to 0 where an escort ends. A load
		// enters this state from the top: the same warning counted twice, F5 during the final one loaded into the shooting
		// (12-26). Not set to 0 where an escort begins: for some seconds after a load RR_Escorter is 0, and another guard
		// who sees 47 then would count it again
		int iRRStep = Com.GetSceneInt("RR_WarnStep");
		int iWarn = Com.GetSceneInt("RR_TrespassWarnings");
		float fRRLeftAt = Com.GetSceneFloat("RR_LeftAt");
		float fRRAway = System.GetTime() - fRRLeftAt;
		if (iRRStep == 0)
		{
			if (fRRLeftAt > 0.0)
			{
				if (iWarn > 0 && iWarn < 3 && fRRAway > 120.0)
					iWarn = 0;
				if (iWarn == 0 || fRRAway > 10.0)
					iWarn = iWarn + 1;
			}
			else
			{
				iWarn = iWarn + 1;
			}
			Com.SetSceneInt("RR_WarnStep", 1);
		}
		bRREscorting = true;                           // (a load may not bring it back; RREscortOver needs it)
		Com.SetSceneFloat("RR_LeftAt", 0.0);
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
		if (iRRStep == 2)
			SwitchState(RREscortFollow);               // loaded with his line said: straight to the full 20 s to leave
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
		// the warnings are male voices: a female bodyguard warns with the HUD text and the gesture only (playtest 007)
		if (sGuardDress.contains("Female"))
		{
			Com.SetSceneInt("RR_WarnStep", 2);
			SwitchState(RREscortFollow);
		}
		// one voice at a time: wait for any other in-world line to finish, then reserve the time of ours
		while (System.GetTime() < Com.GetSceneFloat("RR_SpeechUntil")) {
			sleep(0.25);
		}
		// only the speaking guard is a dialog actor (47 as actor B kept a talk loop - see rr_free_speech.py); set
		// after the wait, as the actor is global and another speaker may have set his own meanwhile (Antigravity 12-25)
		Dialog.SetActorA(TrackLinkObj.Ref());
		Dialog.SetActorB(0);
		System.print("RRSAY " # sLine);
		float fTime = Dialog.ShowText(sLine);
		float fUntil = System.GetTime() + fTime;
		Com.SetSceneFloat("RR_SpeechUntil", fUntil);
		Com.SetSceneInt("RR_SubOwner", iRefThis);
		sleep(fTime);
		Com.SetSceneInt("RR_WarnStep", 2);
		float fRRHold2 = 0.0;      // the subtitle stays a moment past the voice line (not once his hooks took it off)
		while (fRRHold2 < 1.5 && Com.GetSceneInt("RR_SubOwner") == iRefThis) {
			sleep(0.25);
			fRRHold2 = fRRHold2 + 0.25;
		}
		RRStopSaying();
		SwitchState(RREscortFollow);
	}

	// R&R: follow 47 until he leaves the restricted area
	state RREscortFollow()
	{
		Com.SetSceneInt("RR_Escorter", iRefThis);
		fRRStart = System.GetTime();
		float fRREscU = fRRStart + 90.0;
		Com.SetSceneFloat("RR_EscortUntil", fRREscU);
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
		Com.SetSceneInt("RR_WarnStep", 0);             // this warning is over: the next one counts (see RREscortApproach)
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
    s = _sub(s, "InEvent ProtectDoorOpen;\n", "InEvent ProtectDoorOpen;\n" + SMITH_EVENT)
    s = _sub(s, "	HandleEvent(InEvent ev)\n	{\n", "	HandleEvent(InEvent ev)\n	{\n" + SMITH_HANDLER)
    # one-pass compiler: functions must be defined before use, so put ours in front of ValidateAttack
    s = _sub(s, "	function int ValidateAttack(int rObject) {\n", FUNCTIONS + "	function int ValidateAttack(int rObject) {\n")
    s = _sub(s, "	function OnDead() {\n", STOP_SAYING + "	function OnDead() {\n		RRStopSaying();\n		RREscortOver();\n")
    s = _sub(s, "	function OnEndStandDown() {\n", "	function OnEndStandDown() {\n		RREscortOver();\n")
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
