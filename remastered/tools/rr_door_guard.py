"""Remastered and Restored: C1_4 door guards' "leave immediately" gets teeth (switch `door_guard_teeth`).

Playtest 2026-11-29 evening: "I talked to a guard by the garden leading to the fountain area. He said leave immediately.
But I could still walk straight in and he did nothing." That is a C1_4_DoorGuard - in the garden two of them,
AsianBodyguard_YoungGardenNearMeetingRoom (door DDoor12_03 into the meeting room / VIP wing) and
AsianBodyguard_YoungGardenNearBackroomDooor. Stock behaviour: 47 entering the guard's warning box (CheckInsideEnter)
-> DenyAccess -> blocking gesture + a NoEntrance line ("Restricted area - leave immediately." / "Leave immediately!")
-> back to Guard. The only teeth were the OpenDoor2 event (attack if 47 opens the door while in the box), and no door
in C1_4 sends it - the doors are plain ZGROUP_DoubleDoor + MsgForwardToActors; only C1_4_HallRoomFlyerGuard sends
OpenDoor2 itself. Reproduced headless (`scratch/garden_guard_probe.py`): warned, opened the door, walked 2.6 m into
the meeting room, nothing happened.

Now, in the spirit of the trespass escort (rr_trespass.py: warning, final warning, hostile):
  - after his warning the guard keeps watching 47 (state RRDoorWatch, entered from DialogEnd if 47 isn't dressed up);
  - 47 at the door (1.5 m) or past the guard towards it (75 % of the way from the post, within 10 m of the door),
    or still in the doorway (2.3 m around the middle of post and door) 6 s after the warning
    -> final warning: "Leave immediately!" in-world + HUD "Final warning - leave now or the guards will open fire!";
  - still at / past the door or in the doorway 5 s later -> HUD "guards are hostile" and he attacks (as OpenDoor2 did);
  - 47 out of the warning box and away from the door (or over 6 m away) for 2 s -> the guard goes back to guarding
    (the box flag is kept current while he watches; during the in-world line RRSpeech swallows the box events, so a
    flag left stale by stepping out during the line only delays this until 47 is 6 m away or a minute has passed);
  - coming back into his warning box within 2 minutes of a final warning -> he attacks at once.
Positions are horizontal, from GetObjectPos (the door and post are plain objects - GetDistanceToObject only works for
characters). Door guards without a door (iRefDoor 0: AsianBodyguardRestHQGarden, ..._Rest2KitchenEntrance) keep the
stock behaviour. HUD lines are rr_trespass.LOCALE (needs guard_escort). GSC: no short-circuit && - no side effects in
any && here.
"""
MEMBER = "Scripts/C1_HongKong/C1_4_DoorGuard.sdl"

MEMBERS_OLD = "\tString szTmp;\n"
MEMBERS_NEW = """	String szTmp;
	// R&R door watch (rr_door_guard.py)
	int   iRRDoorStrikes = 0;
	float fRRDoorStrikeAt = 0.0;
"""

FUNCS_ANCHOR = "\tstate Behave() {\n"
FUNCS = """	// R&R: where is 47 relative to the door this guard keeps? 2 = at the door (1.5 m) or past the guard towards it
	// (75 % of the way from his post, within 10 m of the door), 1 = in the doorway (2.3 m around the middle of post and
	// door - the warning boxes are ~2 x 2 m), 0 = near, 3 = over 6 m from that middle
	// (GSC has no unary minus: `return -1` is a parse error). Horizontal distances in game units (cm). Callers check iRefDoor != 0 first.
	function int RRDoorWhere()
	{
		Vector vRRD = TrackLinkObj.GetObjectPos(iRefDoor);
		Vector vRRP = TrackLinkObj.GetObjectPos(GuardPoint);
		Vector vRRH = TrackLinkObj.GetObjectPos(iRefHitman);
		float fRRdx = vRRD.fx - vRRP.fx;
		float fRRdz = vRRD.fz - vRRP.fz;
		float fRRhx = vRRH.fx - vRRP.fx;
		float fRRhz = vRRH.fz - vRRP.fz;
		float fRRex = vRRH.fx - vRRD.fx;
		float fRRez = vRRH.fz - vRRD.fz;
		float fRRmx = fRRhx - fRRdx * 0.5;
		float fRRmz = fRRhz - fRRdz * 0.5;
		float fRRL2 = fRRdx * fRRdx + fRRdz * fRRdz;
		float fRRE2 = fRRex * fRRex + fRRez * fRRez;
		if (fRRE2 < 22500.0)
			return 2;
		if (fRRE2 < 1000000.0 && fRRhx * fRRdx + fRRhz * fRRdz > 0.75 * fRRL2)
			return 2;
		if (fRRmx * fRRmx + fRRmz * fRRmz < 52900.0)
			return 1;
		if (fRRmx * fRRmx + fRRmz * fRRmz > 360000.0)
			return 3;
		return 0;
	}

	// R&R: one in-world line from this guard (no dialog camera; only he is a dialog actor - see rr_free_speech.py)
	function RRDoorSay(string sRRLine)
	{
		float fRRTime;
		float fRRUntil;
		while (System.GetTime() < Com.GetSceneFloat("RR_SpeechUntil")) {
			sleep(0.25);
		}
		// the dialog actor is global: set after the wait, another speaker may have set his own (Antigravity 12-25)
		Dialog.SetActorA(TrackLinkObj.Ref());
		Dialog.SetActorB(0);
		System.print("RRSAY " # sRRLine);
		fRRTime = Dialog.ShowText(sRRLine);
		fRRUntil = System.GetTime() + fRRTime;
		Com.SetSceneFloat("RR_SpeechUntil", fRRUntil);
		Com.SetSceneInt("RR_SubOwner", iRefThis);         // cut short = taken off by RRStopSaying (rr_trespass.py)
		sleep(fRRTime);
		float fRRHold1 = 0.0;      // the subtitle stays a moment past the voice line (not once his hooks took it off)
		while (fRRHold1 < 1.5 && Com.GetSceneInt("RR_SubOwner") == iRefThis) {
			sleep(0.25);
			fRRHold1 = fRRHold1 + 0.25;
		}
		RRStopSaying();
	}

"""

DIALOGEND_OLD = """	state DialogEnd() {
		switchState(Guard);
	}
"""
DIALOGEND_NEW = """	state DialogEnd() {
		// R&R: the warning has teeth - keep an eye on 47 (rr_door_guard.py)
		if (iRefDoor != 0) {
			if (!HeroDressedUp())
				switchState(RRDoorWatch);
		}
		switchState(Guard);
	}
"""

DENY_OLD = """	state DenyAccess()
	{
"""
DENY_NEW = """	state DenyAccess()
	{
		// R&R: back in the doorway within 2 minutes of a final warning: no more talking (rr_door_guard.py)
		if (iRRDoorStrikes > 0) {
			if (System.GetTime() - fRRDoorStrikeAt < 120.0) {
				System.print("RRDOOR attack (came back)");
				TrackLinkObj.DisplayWarning("C1_4/Info/RRTrespassHostile", 1, 0.0, 0.0, 0.0);
				NewTarget(iRefHitman);
				SwitchState(AttackTarget);
			}
		}
"""

STATE = """	// R&R: after his warning the guard watches 47: on to the door, or still in the doorway after 6 s = final warning;
	// still there 5 s later = attack; out of his box and away (or 6 m off) for 2 s = back to guarding (rr_door_guard.py)
	state RRDoorWatch()
	{
		float fRRT0 = System.GetTime();
		float fRRFinalAt = 0.0;
		float fRRAwayAt = 0.0;
		int iRRWhere = 0;
		bool bRRWatch = true;
		System.print("RRDOOR watch " # RRDoorWhere());
		TrackLinkObj.LookAt(iRefHitman);
		while (bRRWatch) {
			sleep(0.25);
			if (HeroDressedUp()) {
				TrackLinkObj.LookAt(0);
				switchState(Guard);
			}
			iRRWhere = RRDoorWhere();
			if (iRRWhere == 0 || iRRWhere == 3) {
				if (fRRAwayAt == 0.0)
					fRRAwayAt = System.GetTime();
				if (bInsideWarningBox) {
					if (iRRWhere == 0) {
						if (System.GetTime() - fRRT0 < 60.0)
							fRRAwayAt = System.GetTime();   // still in his box: keep watching
					}
				}
				if (System.GetTime() - fRRAwayAt > 2.0) {
					System.print("RRDOOR left");
					TrackLinkObj.LookAt(0);
					switchState(Guard);
				}
			} else {
				fRRAwayAt = 0.0;
				if (fRRFinalAt == 0.0) {
					if (iRRWhere == 2 || System.GetTime() - fRRT0 > 6.0) {
						System.print("RRDOOR final " # iRRWhere);
						iRRDoorStrikes = 1;
						fRRDoorStrikeAt = System.GetTime();
						TrackLinkObj.DisplayWarning("C1_4/Info/RRTrespassFinal", 1, 0.0, 0.0, 0.0);
						FaceObject(iRefHitman);
						PlayAnim("Deny_access");
						RRDoorSay("AllLevels/GuardsChinese/NoEntrance/4G");
						fRRFinalAt = System.GetTime();
					}
				} else {
					if (System.GetTime() - fRRFinalAt > 5.0) {
						System.print("RRDOOR attack " # iRRWhere);
						TrackLinkObj.DisplayWarning("C1_4/Info/RRTrespassHostile", 1, 0.0, 0.0, 0.0);
						NewTarget(iRefHitman);
						SwitchState(AttackTarget);
					}
				}
			}
		}
		switchState(Guard);

		handleEvent(InEvent ev) {
			// keep the box flag current, but don't restart the warning while he watches
			CheckInsideEnter: {
				bInsideWarningBox = true;
			}
			CheckInsideLeave: {
				bInsideWarningBox = false;
			}
			UnknownEvent: {
				parentHandler();
			}
		}
	}

"""
STATE_ANCHOR = "\tHandleEvent(InEvent ev)\n\t{\n\t\tCheckInsideEnter:\n"

# his own OnBeginGuard replaces C1_4_AlarmGuard's: keep its "take a cut-short line off the screen" (rr_trespass.py)
BEGIN_OLD = "\tfunction OnBeginGuard()\n\t{\n\t\tGoToGuardPoint();\n"
BEGIN_NEW = "\tfunction OnBeginGuard()\n\t{\n\t\tRRStopSaying();\n\t\tGoToGuardPoint();\n"

def patch_text(t):
    nl = "\r\n" if "\r\n" in t else "\n"
    t = t.replace("\r\n", "\n")
    for old, new in ((MEMBERS_OLD, MEMBERS_NEW), (BEGIN_OLD, BEGIN_NEW), (DIALOGEND_OLD, DIALOGEND_NEW), (DENY_OLD, DENY_NEW),
                     (FUNCS_ANCHOR, FUNCS + FUNCS_ANCHOR), (STATE_ANCHOR, STATE + STATE_ANCHOR)):
        assert t.count(old) == 1, ("C1_4_DoorGuard.sdl not as expected", old[:40], t.count(old))
        t = t.replace(old, new)
    return t.replace("\n", nl)

def patch(read):
    """read(zip member) -> bytes. Returns {member: bytes}."""
    return {MEMBER: patch_text(read(MEMBER).decode("latin-1")).encode("latin-1")}
