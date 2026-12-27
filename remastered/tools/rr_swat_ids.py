"""Remastered and Restored: C5_1 SWAT ID checks by disguise (switch `swat_id_checks`, Q57 part B, owner 12-23).
Applied on top of rr_swat.py (needs `swat_fair_search`: RRHold, bRRLive / bRRAlert, the root-handler anchors).

Stock: a SWAT man who sees 47 in another outfit than the one he wore at the start (TeamCtrl TargetSpottedDisguised)
ignores him for good - any disguise is a free pass. The game has four voiced, never-played SWAT challenge lines
(C5_1/Dialog/SwatOfficer/ShowID/1S-4S: "Stop right there! Show me an ID!") and no ID logic.

Now (owner's design):
  - own suit ("Hero"): unchanged - shot on sight (the dispatch radio describes the black suit: swat_walkie).
  - orderly (Sanitarium), Dr. Kovacs (Scientist_Assistant; checked half as often), patient (Madman*: only when alone -
    no calm patient within 2 m, c47menu spotting.rs scene int RR_Blend - or running), SWAT (only when he is within 3 m
    of a squad man): the man who sees him (within 15 m) asks his squad (RRIdWant). TeamCtrl allows one check at a time
    per squad and one squad at a time (scene float RR_SwatIdUntil), not during contact, not in the cooldown.
  - the check (SwatBase Shared.RRIdCheck): he walks up (to ~2 m, max 8 s), aims at 47, says a ShowID line, HUD
    "stand still", then ~3 s (he frisks him - Frisk_Search if his skeleton has it). Fails, and 47 is the target for
    every squad (as the stock "saw him change clothes"), "Take him down!" (Yell 1, swat_yell):
      - a gun in 47's inventory (every gun of C5_1; the SWAT outfit may carry the MP5) - "gun";
      - 47 walks away (his distance changes > 1.2 m, or he runs) - "walked";
      - Kovacs's outfit after a SWAT man has seen Kovacs's body (scene int RR_KovacsFound) - "kovacs".
    Passes: HUD "ID checked - move along.", this squad won't check him again for 90 s; the point man resumes.
    47 out of sight before the line = no result, 15 s cooldown.
  - The point man holds (RRHold) while one of his men checks.
  - Yell 3 ("GIVE YOURSELF UP") from the point man when his squad searches a last known spot (swat_yell).
Prints: RRSWAT idwant / idgo / idcheck ... / iddone <result> (0 pass, 1 gun, 2 walked, 3 kovacs, 4 lost him).
DIALOG_SHARED (12-24): all scripts seem to share ONE set of dialog actors (from the runs + gsc.dll read, not traced). RRSay used to call Dialog.SetActorA(me) /
SetActorB(0) as rr_patdown does; a squad that searched Kovacs's office yelled while Kovacs still had 47 in his dialog, and
Kovacs's own Dialog.Leave (gsc.dll 0fbf2adb, reads actor B unchecked) then crashed on the empty actor: 3 x "Irregular
runtime error". Now: silent while a dialog runs, and actor B is left alone (Leave empties it, so outside a dialog it is 0
anyway; a dialog that is just about to open, 0.3 s between its SetActorB and Enter, keeps its second actor).
Not done: a SWAT-outfit 47 who stands near a squad for a while without being newly seen (the check runs on a new
sighting only: ObjectVisible).
"""
import re
import rr_swat, rr_weapon_names

GUNS = ["GunBeretta92", "GunDeserteagle", "GunHardBaller", "RifleFranchiPA3Pumpgun", "RifleM16A2", "RiflePersuaderWood",
        "RifleWaltherWA2000", "SubHKMP5", "SubUzi"]          # C5_1's ZITEMGROUPWEAPON items that are guns
SWAT_GUN = "SubHKMP5"
SHOWID = ["C5_1/Dialog/SwatOfficer/ShowID/%dS" % i for i in (1, 2, 3, 4)]
YELL_ATTACK = "C5_1/Dialog/SwatOfficer/Yell/1S"     # "Take him down!"
YELL_GIVEUP = "C5_1/Dialog/SwatOfficer/Yell/3S"     # "GIVE YOURSELF UP - RESISTANCE IS FUTILE!"

# HUD lines (C5_1/Info/..., a folder the stock locale has not got: build_mod.patch_locale adds it)
LOCALE = [("RRIdAsk", "SWAT ID check - stand still."),
          ("RRIdPass", "ID checked - move along.")]

_sub, _resub = rr_swat._sub, rr_swat._resub

# ---------------------------------------------------------------- SwatBase
BASE_EVENTS_OLD = "InEvent RRLkp {\n"
BASE_EVENTS_NEW = """// R&R ID checks (rr_swat_ids.py): TeamCtrl lets this man check 47's ID (iKind: 1 orderly, 2 Kovacs, 3 patient, 4 SWAT)
InEvent RRIdGo {
	int iKind;
}
InEvent RRLkp {
"""

BASE_VARS_OLD = "\tfloat     fLastTargetShotTime = 0.0;\n"
BASE_VARS_NEW = """	float     fLastTargetShotTime = 0.0;

	// R&R ID checks (rr_swat_ids.py)
	bool      bRRIdOn = false;
	int       iRRIdKind = 0;
"""

def _gun_lookup(guns):
    out = []
    for n in guns:
        body = ('\t\trRRi = Item.GetRef(iRefHitman, "%s");\n\t\tif (rRRi) {\n\t\t\tSystem.print("RRSWAT id gun %s");\n'
                '\t\t\treturn 1;\n\t\t}\n' % (n, n))
        if n == SWAT_GUN:
            body = "\t\tif (iRRKind != 4) {\n" + "".join("\t" + l + "\n" for l in body.rstrip("\n").split("\n")) + "\t\t}\n"
        out.append(body)
    return "".join(out)

BASE_FUNCS = """	// R&R ID checks: which disguise 47 wears (0 other, 1 orderly, 2 Kovacs, 3 patient, 4 SWAT)
	function int RRIdDress() {
		string sRRs = TrackLinkObj.GetSuit(iRefHitman);
		if (sRRs.contains("SWAT")) {
			return 4;
		}
		if (sRRs.contains("Scientist")) {
			return 2;
		}
		if (sRRs.contains("Sanitarium")) {
			return 1;
		}
		if (sRRs.contains("Mad")) {
			return 3;
		}
		return 0;
	}

	// R&R ID checks: a gun in 47's inventory (the frisk finds it); the SWAT outfit may carry the MP5
	function int RRIdGun(int iRRKind) {
		int rRRi;
%(guns)s		return 0;
	}

	// R&R ID checks: Kovacs's body seen by a SWAT man -> his outfit no longer passes
	function RRBodySeen(int rObject) {
		if (Com.GetSceneInt("RR_KovacsFound") == 0) {
			string sRRb1 = GeomObj.NameForObject(rObject);
			string sRRb2 = GeomObj.NameForParentObject(rObject);
			if (sRRb1.contains("Scientist") || sRRb2.contains("Scientist")) {
				Com.SetSceneInt("RR_KovacsFound", 1);
				System.print("RRSWAT kovacs body found " # iTeamRank);
			}
		}
	}

	// R&R ID checks: one in-world line (voice + subtitle, no dialog camera; takes turns via RR_SpeechUntil, rr_patdown).
	// Not while 47 is in a dialog (HitmanDisabled), and never Dialog.SetActorB(0): see DIALOG_SHARED in rr_swat_ids.py
	function RRSay(string sRRLine) {
		float fRRTime;
		float fRRUntil;
		int iRRMe = TrackLinkObj.Ref();   // (no native call inside another's arguments: the game's compiler drops the script, Q62)
		float fRRW = 0.0;
		while (System.GetTime() < Com.GetSceneFloat("RR_SpeechUntil")) {
			if (fRRW > 3.0) {
				break;
			}
			sleep(0.25);
			fRRW = fRRW + 0.25;
		}
		if (Com.GetSceneInt("HitmanDisabled")) {
			System.print("RRSWAT say skipped, 47 is in a dialog: " # sRRLine);
			return;
		}
		Dialog.SetActorA(iRRMe);
		System.print("RRSAY " # sRRLine);
		fRRTime = Dialog.ShowText(sRRLine);
		fRRUntil = System.GetTime() + fRRTime;
		Com.SetSceneFloat("RR_SpeechUntil", fRRUntil);
		Com.SetSceneInt("RR_SubOwner", iRefThis);
		sleep(fRRTime);
		if (Com.GetSceneInt("RR_SubOwner") == iRefThis) {
			Com.SetSceneInt("RR_SubOwner", 0);
			if (Com.GetSceneInt("HitmanDisabled") == 0) {   // (a dialog that began meanwhile has its own line up)
				Dialog.RemoveText();
			}
		}
	}

	// R&R ID checks: this man sees 47 in a disguise - ask the squad for a check (TeamCtrl decides)
	function RRIdSaw() {
		if (bRRIdOn) {
			return;
		}
		int iRRk = RRIdDress();
		float fRRd = TrackLinkObj.GetDistanceToObject(iRefHitman);
		if (fRRd > 15.0) {
			return;
		}
		if (iRRk == 3) {     // a patient among patients is left alone, unless he runs
			if (Com.GetSceneInt("RR_Blend")) {
				if (!TrackLinkObj.IsObjectRunning(iRefHitman)) {
					return;
				}
			}
		}
		if (iRRk == 4) {     // in SWAT gear only when he is right among them
			if (fRRd > 3.0) {
				return;
			}
		}
		System.print("RRSWAT idwant " # iTeamRank # " kind " # iRRk # " at " # fRRd);
		GeomObj.SendScriptCommand_ii(iRefTeamCtrl, "RRIdWant", iTeamRank, iRRk);
	}

	// R&R ID checks: failed - 47 is the target for every squad now (as the stock "saw him change clothes")
	function RRIdBlown() {
		NewTarget(iRefHitman);
		GeomObj.SendScriptCommand(CenCtrl, "TargetRecognized");
		GeomObj.SendScriptCommand_ii(iRefTeamCtrl, "SpotTarget", iTeamRank, 1);
	}

"""

BASE_FUNC_ANCHOR = rr_swat.BASE_FUNC_ANCHOR

# A check cut short (the man dies, takes cover, attacks) must still tell TeamCtrl, or bRRIdBusy stays set and that squad
# never asks for an ID again. RRIdStop goes in OnDead, RRIdCheck's TakeCover handler and at the start of the two fight states.
ONDEAD_OLD = """	function OnDead() {
		GeomObj.SendScriptCommand_i(iRefTeamCtrl, "Died", iRefThis);
"""
ONDEAD_NEW = """	// R&R ID checks: a check cut short - no result (4), so the squad may check again later
	function RRIdStop() {
		if (bRRIdOn) {
			bRRIdOn = false;
			System.print("RRSWAT idstop " # iTeamRank);
			GeomObj.SendScriptCommand_ii(iRefTeamCtrl, "RRIdDone", iTeamRank, 4);
		}
	}

	function OnDead() {
		RRIdStop();
		GeomObj.SendScriptCommand_i(iRefTeamCtrl, "Died", iRefThis);
"""
FIGHT_STATES = ("\t\tstate takecover() {\n", "\t\tstate AttackTarget() {\n")

DEADBODY_OLD = "\t\tif (TrackLinkObj.IsDeadBody(rObject)) {\n"
DEADBODY_NEW = "\t\tif (TrackLinkObj.IsDeadBody(rObject)) {\n\t\t\tRRBodySeen(rObject);   // R&R ID checks: Kovacs found?\n"

STATE_ANCHOR = "\t\tstate LostTarget() {\n"
STATE = """		// R&R ID checks: walk up, "show me an ID", 47 must stand still ~3 s with no gun on him
		state RRIdCheck() {
			bRRIdOn = true;
			int iRRRes = 0;
			float fRRT0 = System.GetTime();
			UnLockAim();
			UnLockFacing();
			System.print("RRSWAT idcheck start " # iTeamRank # " kind " # iRRIdKind);
			TrackLinkObj.SetStopDistance2(1.8);
			while (TrackLinkObj.GetDistanceToObject(iRefHitman) > 2.4) {
				if ((System.GetTime() - fRRT0) > 8.0) {
					break;
				}
				WalkToRefLocation(iRefHitman);
				sleep(0.5);
			}
			TrackLinkObj.StopMoving();
			if (!bHitmanVisible) {
				iRRRes = 4;
			}
			if (iRRRes == 0) {
				LockAim(iRefHitman);
				LockFacing(iRefHitman);
				PlayAnimLoop("Shoot_pose_Standing");
				switchDist(System.Random()) {
					upto 0.25: { RRSay("%(id1)s"); }
					upto 0.5:  { RRSay("%(id2)s"); }
					upto 0.75: { RRSay("%(id3)s"); }
					upto 1.0:  { RRSay("%(id4)s"); }
				}
				TrackLinkObj.DisplayInfo("C5_1/Info/RRIdAsk", 1, 0.0, 0.0, 0.0);
				float fRRd0 = TrackLinkObj.GetDistanceToObject(iRefHitman);
				System.print("RRSWAT idcheck asked " # iTeamRank # " at " # fRRd0);
				if (iRRIdKind == 2) {
					if (Com.GetSceneInt("RR_KovacsFound")) {
						iRRRes = 3;
					}
				}
				float fRRT1 = System.GetTime();
				int iRRFrisk = 0;
				while (iRRRes == 0) {
					if ((System.GetTime() - fRRT1) > 3.0) {
						break;
					}
					sleep(0.25);
					float fRRd = TrackLinkObj.GetDistanceToObject(iRefHitman);
					if ((fRRd - fRRd0) > 1.2) {
						iRRRes = 2;
					}
					if ((fRRd0 - fRRd) > 1.2) {
						iRRRes = 2;
					}
					if (TrackLinkObj.IsObjectRunning(iRefHitman)) {
						iRRRes = 2;
					}
					if (iRRFrisk == 0) {
						if (fRRd < 2.6) {
							iRRFrisk = 1;
							TrackLinkObj.PlayAnim("Frisk_Search");
						}
					}
				}
				if (iRRRes == 0) {
					if (RRIdGun(iRRIdKind)) {
						iRRRes = 1;
					}
				}
			}
			System.print("RRSWAT iddone " # iTeamRank # " " # iRRRes);
			GeomObj.SendScriptCommand_ii(iRefTeamCtrl, "RRIdDone", iTeamRank, iRRRes);
			bRRIdOn = false;
			if (iRRRes == 0) {
				TrackLinkObj.DisplayInfo("C5_1/Info/RRIdPass", 1, 0.0, 0.0, 0.0);
			}
			if (iRRRes > 0) {
				if (iRRRes < 4) {
					RRIdBlown();
%(yell_attack)s					switchState(AttackTarget);
				}
			}
			UnLockAim();
			UnLockFacing();
			// back to the squad through the stock events (SwatBase cannot name SwatMember's Control / Active states)
			if (iTeamRank) {
				GeomObj.SendScriptCommand_i(iRefThis, "PMCommand", 1);
			}
			else {
				GeomObj.SendScriptCommand(iRefThis, "ResumeMission");
			}
			PlayAnimLoop("Shoot_pose_Standing");
			while (1) {
				sleep(1.0);
			}

			handleEvent(InEvent ev) {
				ObjectNotVisible: {
					parentHandler(HANDLED);    // (the root handler would drop into LostTarget)
				}
				TakeCover: {
					RRIdStop();
					parentHandler();
				}
				UnknownEvent: {
					parentHandler();
				}
			}
		}

"""

BASE_ROOT_OLD = "\t\tRRLkp: {   // R&R fair search"
BASE_ROOT_NEW = """		RRIdGo: {   // R&R ID checks (TeamCtrl RRIdWant)
			if (!bRRIdOn) {
				iRRIdKind = ev.iKind;
				switchAbsDerivedState(Shared.RRIdCheck);
			}
		}
		RRLkp: {   // R&R fair search"""

def patch_base(t, yell=True, on=None):
    # on(key): the build's switches - guns the Armory, the new Silverballers and second pistols add count too (rr_weapon_names.py)
    guns = rr_weapon_names.with_features(GUNS, on, guns_only=True) if on else GUNS
    t = _sub(t, BASE_EVENTS_OLD, BASE_EVENTS_NEW, what="id events")
    t = _sub(t, BASE_VARS_OLD, BASE_VARS_NEW, what="id vars")
    t = _sub(t, BASE_FUNC_ANCHOR, BASE_FUNCS % {"guns": _gun_lookup(guns)} + BASE_FUNC_ANCHOR, what="id funcs")
    t = _sub(t, DEADBODY_OLD, DEADBODY_NEW, what="dead body")
    ya = '\t\t\t\t\tRRSay("%s");\n' % YELL_ATTACK if yell else ""
    t = _sub(t, STATE_ANCHOR, STATE % {"id1": SHOWID[0], "id2": SHOWID[1], "id3": SHOWID[2], "id4": SHOWID[3],
                                       "yell_attack": ya} + STATE_ANCHOR, what="id state")
    t = _sub(t, BASE_ROOT_OLD, BASE_ROOT_NEW, what="id root")
    t = _sub(t, ONDEAD_OLD, ONDEAD_NEW, what="id stop on death")
    for a in FIGHT_STATES: t = _sub(t, a, a + "\t\t\tRRIdStop();   // R&R ID checks\n", what="id stop in a fight")
    return t

# ---------------------------------------------------------------- SwatMember
DISGUISED = r'(\t+)(GeomObj\.SendScriptCommand_sz\(iRefTeamCtrl, "TargetSpottedDisguised", locDress\);\n)'
DISGUISED_NEW = r"\1\2\1RRIdSaw();   // R&R ID checks (rr_swat_ids.py)\n"

GIVEUP_OLD = """			PlayAnimLoop("Shoot_Pose_kneeling");
			sleep(6.0);
"""
GIVEUP_NEW = """			PlayAnimLoop("Shoot_Pose_kneeling");
			if (System.Random() < 0.5) {   // R&R (swat_yell): the point man calls out at the last known spot
				RRSay("%s");
			}
			sleep(6.0);
""" % YELL_GIVEUP

def patch_member(t, yell=True):
    t = _resub(t, DISGUISED, DISGUISED_NEW, 2, "disguised sightings")
    if yell: t = _sub(t, GIVEUP_OLD, GIVEUP_NEW, what="give up yell")
    return t

# ---------------------------------------------------------------- TeamCtrl
TEAM_EVENTS_OLD = "InEvent RRSeen {\n"
TEAM_EVENTS_NEW = """InEvent RRIdWant {   // R&R ID checks (rr_swat_ids.py)
	int iMemberRank;
	int iKind;
}
InEvent RRIdDone {
	int iMemberRank;
	int iResult;
}
InEvent RRSeen {
"""

TEAM_VARS_OLD = "\tfloat    fRRNoiseTime = -100.0;\n"
TEAM_VARS_NEW = """	float    fRRNoiseTime = -100.0;
	bool     bRRIdBusy  = false;   // R&R ID checks: one of ours is checking 47
	float    fRRIdNext  = -100.0;  // no new check before this time (cooldown)
"""

TEAM_HANDLERS_ANCHOR = "\t\t\tRRNoise: {"
TEAM_HANDLERS = """			RRIdWant: {   // R&R ID checks: one check at a time per squad, one squad at a time, none in contact / cooldown
				if (bRRLive) {
					if (!bRRAlert) {
						if (!bRRIdBusy) {
							float fRRnow = system.getTime();
							if (fRRnow > fRRIdNext) {
								if (fRRnow > Com.GetSceneFloat("RR_SwatIdUntil")) {
									bool bRRGo = true;
									if (ev.iKind == 2) {          // Dr. Kovacs: checked half as often
										if (System.Random() < 0.5) {
											bRRGo = false;
											fRRIdNext = fRRnow + 20.0;
											System.print("RRSWAT idskip kovacs");
										}
									}
									if (bRRGo) {
										bRRIdBusy = true;
										Com.SetSceneFloat("RR_SwatIdUntil", fRRnow + 25.0);
										System.print("RRSWAT idgo " # ev.iMemberRank # " kind " # ev.iKind);
										eMember = iRefMembers[ev.iMemberRank];
										GeomObj.SendScriptCommand_i(eMember, "RRIdGo", ev.iKind);
										if (ev.iMemberRank) {
											pm = iRefMembers[0];
											GeomObj.SendScriptCommand(pm, "RRHold");
										}
									}
								}
							}
						}
					}
				}
			}
			RRIdDone: {
				bRRIdBusy = false;
				Com.SetSceneFloat("RR_SwatIdUntil", 0.0);
				if (ev.iResult == 0) {
					fRRIdNext = system.getTime() + 90.0;
				}
				if (ev.iResult == 4) {
					fRRIdNext = system.getTime() + 15.0;
				}
				if (ev.iMemberRank) {
					if (!bRRAlert) {
						pm = iRefMembers[0];
						GeomObj.SendScriptCommand(pm, "ResumeMission");
					}
				}
			}
"""

# stock: the first sighting of a new outfit sends every member TargetDisguisedResponse (the point man kneels 7 s);
# with ID checks the squad's reaction is the check (RRIdWant), so that reset no longer runs
DISG_OLD = """				if (ev.dressname != sTargetDisGuiseDressName) {
					sTargetDisGuiseDressName = ev.dressname;
"""
DISG_NEW = """				if (ev.dressname == "RR never") {   // R&R ID checks: the squad checks him instead (RRIdWant)
					sTargetDisGuiseDressName = ev.dressname;
"""

def patch_team(t):
    t = _sub(t, TEAM_EVENTS_OLD, TEAM_EVENTS_NEW, what="id team events")
    t = _sub(t, TEAM_VARS_OLD, TEAM_VARS_NEW, what="id team vars")
    t = _sub(t, TEAM_HANDLERS_ANCHOR, TEAM_HANDLERS + TEAM_HANDLERS_ANCHOR, what="id team handlers")
    t = _sub(t, DISG_OLD, DISG_NEW, what="disguised response")
    return t

def patch_texts(texts, yell=True, on=None):
    """{member name: text after rr_swat (\\n line ends)} -> same with the ID checks."""
    out = {}
    for n, t in texts.items():
        b = n.replace("\\", "/").split("/")[-1].lower()
        if b == "swatbase.sdl": out[n] = patch_base(t, yell, on)
        elif b == "swatmember.sdl": out[n] = patch_member(t, yell)
        elif b == "teamctrl.sdl": out[n] = patch_team(t)
    if len(out) != 3: raise SystemExit("rr_swat_ids: %d of the 3 SWAT scripts" % len(out))
    return out

def patch_swap(swap, yell=True, on=None):
    """swap {member: bytes} holding rr_swat's output -> the same members with the ID checks (line ends kept)."""
    ns = [n for n in swap if "swat_final" in n.lower()]
    texts = {}
    for n in ns:
        t = swap[n].decode("latin-1"); texts[n] = t
    nl = {n: ("\r\n" if "\r\n" in t else "\n") for n, t in texts.items()}
    out = patch_texts({n: t.replace("\r\n", "\n") for n, t in texts.items()}, yell, on)
    return {n: t.replace("\n", nl[n]).encode("latin-1") for n, t in out.items()}
