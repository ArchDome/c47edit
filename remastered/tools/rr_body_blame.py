"""Remastered and Restored: a guard who finds a body with 47 standing next to it blames him; a known target is
forgotten after a while (switch `body_blame`, every mission; needs script_size_limit like the noise lure).

Playtest 004: "A guard heard a commotion, found the bodies, saw 47 next to them unarmed, and walked away. He should
blame 47. The danger alert cools down over time."
Stock (AllLevels/Std/Guard.sdl, shared by every guard): ApproachDeadBody -> ExamineBody(rBody) shows "Guard found a
dead ..." and only makes 47 the target when the body is stripped ("Nude": NewTarget + broadcast, still no attack);
then OnEndExamineBodyForGuard looks round twice and the guard goes back to guarding - 47 beside the body is ignored.
Now (plain nested ifs: GSC's && evaluates every operand):
  - at the end of ExamineBody and after each look-round turn: 47 visible (bHitmanVisible) and within 5 m of the body or
    4 m of the guard -> "suspect behaviour" HUD line, NewTarget(47) + broadcast of his outfit (what the stock help
    request does), AttackTarget. ("RRBLAME" in the log.)
  - cooldown: NewTarget(47) by a guard who sees him and every IsTarget(47) that holds (a guard recognises him) stamp
    scene float RR_ThreatSeenAt (broadcasts reach guards who can't see him: those don't stamp); IsTarget(47) more than COOLDOWN s after the last stamp forgets him (iRefTarget 0: that guard no
    longer attacks 47 on sight in that outfit). Each guard forgets on his own next check. ("RRCOOL" in the log.)
    An engaged guard (iStatus 1, AttackTarget) forgets only on a check while he does not see 47, and then keeps
    iRefTarget and only loses the outfit name (object-0 spam, playtest 038 / ab48528).
Positions: GetObjectPos (cm), horizontal distance; GetDistanceToObject (m) guard -> 47.
"""
import os

COOLDOWN = 120.0

FUNCS_ANCHOR = "\tfunction ExamineBody(int rBody) {\n"
FUNCS = """	// R&R body blame (rr_body_blame.py): 47 seen right by the body he was examining -> blame and attack
	// (NewTarget comes later in the file and the compiler is one-pass: its 47 branch is done here by hand)
	function bool RRBlameNearBody(int rBody) {
		Vector vRRB;
		Vector vRRH;
		float fRRx;
		float fRRz;
		float fRRNow = System.GetTime();
		string sRRMsg;
		bool bRRNear = false;
		if (!bHitmanVisible)
			return false;
		if (iStatus == 1)
			return false;
		vRRB = TrackLinkObj.GetObjectPos(rBody);
		vRRH = TrackLinkObj.GetObjectPos(iRefHitman);
		fRRx = vRRH.fx - vRRB.fx;
		fRRz = vRRH.fz - vRRB.fz;
		if (fRRx * fRRx + fRRz * fRRz < 250000.0)
			bRRNear = true;
		if (TrackLinkObj.GetDistanceToObject(iRefHitman) < 4.0)
			bRRNear = true;
		if (!bRRNear)
			return false;
		System.print("RRBLAME");
		iRefTarget = iRefHitman;
		sTargetDressName = TrackLinkObj.GetSuit(iRefHitman);
		bTargetRecognized = true;
		Com.SetSceneFloat("RR_ThreatSeenAt", fRRNow);
		TrackLinkObj.DisplayInfo("AllLevels/Info/SuspectBehaviour", 1, 0.0, 0.0, 0.0);
		sRRMsg = "AllLevels/Warnings/DressWarnings/" # sTargetDressName;
		Ctrl.BroadCastTargetMsg(iRefThis, iRefTarget, sTargetDressName, sRRMsg);
		return true;
	}

"""

EXAMINE_END_OLD = """
		OnEndExamineBody(rBody);
	}
"""
EXAMINE_END_NEW = """
		if (RRBlameNearBody(rBody)) {
			switchAbsDerivedState(AttackTarget);
		}
		OnEndExamineBody(rBody);
	}
"""

LOOK_OLD = """	function OnEndExamineBodyForGuard(int rBody) {
		LookAt(0);
		PlayAnim("Turn_180_Quick");
		TrackLinkObj.playAnim("UB_LookAround");
		waitForLastAnim();
		PlayAnim("Turn_180_Slow");
		TrackLinkObj.playAnim("UB_LookAround");
		waitForLastAnim();
"""
LOOK_NEW = """	function OnEndExamineBodyForGuard(int rBody) {
		LookAt(0);
		PlayAnim("Turn_180_Quick");
		TrackLinkObj.playAnim("UB_LookAround");
		waitForLastAnim();
		if (RRBlameNearBody(rBody)) {
			switchAbsDerivedState(AttackTarget);
		}
		PlayAnim("Turn_180_Slow");
		TrackLinkObj.playAnim("UB_LookAround");
		waitForLastAnim();
		if (RRBlameNearBody(rBody)) {
			switchAbsDerivedState(AttackTarget);
		}
"""

NEWTARGET_OLD = """		if (rObject && rObject == iRefHitman) { // odd behavior results in this temporary hack
			iRefTarget = rObject;
"""
NEWTARGET_NEW = """		float fRRNow = System.GetTime();
		if (rObject && rObject == iRefHitman) { // odd behavior results in this temporary hack
			if (bHitmanVisible) {
				Com.SetSceneFloat("RR_ThreatSeenAt", fRRNow);   // R&R cooldown (rr_body_blame.py): seen by this guard
			}
			iRefTarget = rObject;
"""

ISTARGET_OLD = """	function bool IsTarget(int rObject) {
		if (rObject == iRefTarget) {
			string cmp = TrackLinkObj.GetSuit(rObject);
//			system.print("dress = " # cmp);
			if (cmp == sTargetDressName) {
				return true;
			}
		}
		return false;
	}
"""
ISTARGET_NEW = """	function bool IsTarget(int rObject) {
		float fRRNow = System.GetTime();
		if (rObject == iRefTarget) {
			string cmp = TrackLinkObj.GetSuit(rObject);
//			system.print("dress = " # cmp);
			if (cmp == sTargetDressName) {
				// R&R cooldown (rr_body_blame.py): nobody has recognised 47 for COOLDOWN s -> forget him
				if (rObject == iRefHitman) {
					float fRRSeen = Com.GetSceneFloat("RR_ThreatSeenAt");
					if (fRRSeen <= 0.0) {                // never stamped (a broadcast target nobody saw): the clock starts now
						fRRSeen = fRRNow;
						Com.SetSceneFloat("RR_ThreatSeenAt", fRRNow);
					}
					if (fRRNow - fRRSeen > %.1f) {
						// An engaged guard (iStatus 1, AttackTarget) forgets only while he does not see 47, and keeps iRefTarget
						// (he only loses the outfit): iRefTarget 0 under a running attack made every GetDistanceToObject /
						// GetObjectPos / LockAim in AttackTarget log "unable to locate object 0" (7448 times in playtest 038)
						// and broadcast target 0 to the other guards (ab48528). A guard not engaged forgets him even on sight
						// (a guard who never checks while 47 is out of sight would otherwise know him for good).
						if (iStatus == 1) {
							if (!bHitmanVisible) {
								System.print("RRCOOL");
								sTargetDressName = "";
								return false;
							}
						}
						else {
							System.print("RRCOOL");
							iRefTarget = 0;
							return false;
						}
					}
					// only a guard who SEES him keeps the clock running (an unseen lure shot must not)
					if (bHitmanVisible) {
						Com.SetSceneFloat("RR_ThreatSeenAt", fRRNow);
					}
				}
				return true;
			}
		}
		return false;
	}
""" % COOLDOWN

PAIRS = ((FUNCS_ANCHOR, FUNCS + FUNCS_ANCHOR), (EXAMINE_END_OLD, EXAMINE_END_NEW), (LOOK_OLD, LOOK_NEW),
         (NEWTARGET_OLD, NEWTARGET_NEW), (ISTARGET_OLD, ISTARGET_NEW))

def patch_guard(text):
    nl = "\r\n" if "\r\n" in text else "\n"
    t = text.replace("\r\n", "\n")
    for old, new in PAIRS:
        assert t.count(old) == 1, ("Guard.sdl not as expected", old[:50], t.count(old))
        t = t.replace(old, new)
    return t.replace("\n", nl)

def patch(tag, read, names):
    """read(member) -> bytes (current content, e.g. after small talk / lure). Returns {Guard.sdl member: bytes}."""
    out = {}
    for n in names:
        if os.path.basename(n).lower() == "guard.sdl":
            t = read(n).decode("latin-1")
            if "R&R body blame" not in t: out[n] = patch_guard(t).encode("latin-1")
    return out
