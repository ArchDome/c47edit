"""Remastered and Restored: C5_1 hospital SWAT search made fair (switch `swat_fair_search`, Q57 part A, owner 12-23).

Stock (C5_1 Scripts/C5_Sanitarium/5_1/SWAT_FINAL: SwatBase / SwatMember / TeamCtrl / CenCtrl) the SWAT read 47's TRUE
position while none of them sees or hears him:
  1. SwatBase takecover: tTargetPos = GetObjectPos(iRefTarget) -> CenCtrl RequestCornerLoc -> SwatCorners.GetAttackCorner
     nearest 47, re-read every 1.7 s (takecover's wait loop re-enters itself), also on a failed path, after AttackTarget /
     SprayAroundCorner, on TakeCover and on PM command 2. A member that loses 47 sends PromptAction; the point man
     (CoordAttack) answers with PMCommand 2 = takecover again. That loop is the homing: every squad closes in on 47
     through walls, for ever. takecover also turned the man to face / aim at 47 through the wall ("Target behind me").
  2. TeamCtrl ActOnTargetLost: with 47 neither seen nor heard -> PrepareCoordAttack (= the loop above).
  3. SwatMember bullet impact (sound type 6): BulletHit sent 47's position, not the impact's (ev.fx, commented out).
  4. TeamCtrl HeardTarget: sent TakeCover / PrepareCoordAttack to a stale eMember (whoever the last loop left there).
  5. SwatBase ValidateAttackForSwat: IsDraggingBody(iRefHitman) was asked for EVERY living object a SWAT man saw, so
     47 dragging a body anywhere made any sighting (a patient) an attack on 47.
  6. CenCtrl TeamSpottedTarget: one squad's first sighting sent every other squad PrepareCoordAttack (the homing loop).
  The coin (sound type 21, c47menu coin.rs) and the noise lure (type 6 off a silenced shot) did nothing to them.

Now (all in the scripts, no plugin change):
  - Last known spot (LKP): TeamCtrl keeps one per squad, set only when a member SEES 47 (SpotTarget, takecover while
    visible: RRSeen), when the last viewer loses him (stock LostTarget moment), or when one HEARS him (shot / running
    feet: the noise comes from where he is then). Every change goes to the members (RRLkp). Another squad's sighting is
    radioed as that spot (scene floats RR_SwatSeen*), not as a live track.
  - Members aim / pick cover from tTargetPos = 47 while they see him, else the LKP (RRTgtPos; RRSWAT prints).
  - Search: lost and not heard for 6 s (or ActOnTargetLost with nothing seen / heard) -> the stock CheckOutLastTgtSpot:
    every member runs to an attack corner near the LKP (each asks CenCtrl for its own: they spread over the nearby
    corners), the point man holds there 6 s, then ResumeMission = back on the waypoint sweep. RRSWAT search prints.
  - Bullet impacts report the impact spot. Calm squad (sweeping, no contact): a coin or an impact = one member (coin)
    or two (impact) walk over and look ~5 s while the point man holds; then the sweep resumes (RRSWAT noise /
    investigate prints). A squad in contact treats an impact as a new LKP and searches there.
  - The unhide code (SwatMember WaitForGoAhead) reads 47's angle / distance only to appear out of his view: left alone.
Text anchors are asserted (count) so a changed source fails the build instead of patching the wrong place.
"""
import re

BASE = "SwatBase.sdl"
MEMBER = "SwatMember.sdl"
TEAM = "TeamCtrl.sdl"

def _sub(t, old, new, n=1, what=""):
    c = t.count(old)
    if c != n:
        raise SystemExit("rr_swat: anchor %s found %d times (want %d): %r" % (what, c, n, old[:70]))
    return t.replace(old, new)

def _resub(t, pat, new, n, what=""):
    out, c = re.subn(pat, new, t)
    if c != n:
        raise SystemExit("rr_swat: pattern %s matched %d times (want %d)" % (what, c, n))
    return out

# ---------------------------------------------------------------- SwatBase
BASE_EVENTS_OLD = "InEvent BreatheSound;\n"
BASE_EVENTS_NEW = """InEvent BreatheSound;

// R&R fair search (rr_swat.py): the squad's last known spot of 47
InEvent RRLkp {
	float fx, fy, fz, time;
}
"""

# after IsTarget(): GSC cannot call a value-returning function defined further down (compiles as an unknown
# "Parent" method: "Invalid method/function indexed: 'Parent' is undefined", the whole script is dropped)
BASE_FUNC_ANCHOR = "\tfunction int ValidateAttackForSwat(int rObject) { \n"
BASE_FUNC = """	// R&R fair search (rr_swat.py): 47's position only while this man sees him (and tells the squad); otherwise the
	// squad's last known spot (RRLkp). Stock read GetObjectPos(iRefTarget) here through walls.
	function RRTgtPos() {
		if (bHitmanVisible) {
			if (IsTarget(iRefTarget)) {
				tTargetPos = TrackLinkObj.GetObjectPos(iRefTarget);
				fTargetPosTime = system.getTime();
				GeomObj.SendScriptCommand_ffff(iRefTeamCtrl, "RRSeen", tTargetPos.fx, tTargetPos.fy, tTargetPos.fz, fTargetPosTime);
				System.print("RRSWAT tgt " # iTeamRank # " seen " # tTargetPos.fx # " " # tTargetPos.fy # " " # tTargetPos.fz);
				return;
			}
		}
		System.print("RRSWAT tgt " # iTeamRank # " lkp " # tTargetPos.fx # " " # tTargetPos.fy # " " # tTargetPos.fz);
	}

"""

# takecover's own 0.5 s refresh of the real position
TAKECOVER_OLD = """			if ((system.getTime() - fTargetPosTime) > 0.5) {
				tTargetPos = TrackLinkObj.GetObjectPos(iRefTarget);
			}
"""
TAKECOVER_NEW = """			RRTgtPos();   // R&R fair search: seen -> 47, else the last known spot
"""

# at a cover corner, 47 unseen: stock turned round to him ("Target behind me !") and aimed / faced him through the wall
BEHIND_OLD = """								if (!bHitmanVisible) {
									angle = TrackLinkObj.GetAngleToObject(iRefTarget);
									if (angle > 90.0 || angle < -90.0) {
										//debugMsg("Target behind me !");
										PlayAnimWait("Turn_180_Quick");
									}
								}
								LockAim(iRefTarget);
								LockFacing(iRefTarget);
"""
BEHIND_NEW = """								if (!bHitmanVisible) {
									// R&R fair search: cover the last known spot, not 47 through the wall
									LockAimAtPos(tTargetPos.fx, tTargetPos.fy, tTargetPos.fz);
								}
								else {
									LockAim(iRefTarget);
									LockFacing(iRefTarget);
								}
"""

DRAG_OLD = "if (TrackLinkObj.IsChangingClothes(rObject) || TrackLinkObj.IsDraggingBody(iRefHitman)) {"
DRAG_NEW = ("if (TrackLinkObj.IsChangingClothes(rObject) || RRDragging(rObject)) {   "
            "// R&R: only if it is 47 he sees dragging (stock: any sighting while 47 dragged anywhere)")
DRAG_FUNC = """	// R&R fair search: 47 dragging a body counts only when the object this man sees is 47
	function int RRDragging(int rObject) {
		if (rObject == iRefHitman) {
			if (TrackLinkObj.IsDraggingBody(iRefHitman)) {
				return 1;
			}
		}
		return 0;
	}

"""

REREAD = r"tTargetPos = TrackLinkObj\.GetObjectPos\(iRefTarget\);[ \t]*"
REREAD_NEW = "RRTgtPos();   // R&R fair search (stock: 47's real position)"

BASE_ROOT_OLD = """	handleEvent (InEvent ev) {
		BreatheSound: {"""
BASE_ROOT_NEW = """	handleEvent (InEvent ev) {
		RRLkp: {   // R&R fair search: the squad's last known spot (not while this man sees 47 himself)
			if (!bHitmanVisible) {
				tTargetPos.fx = ev.fx;
				tTargetPos.fy = ev.fy;
				tTargetPos.fz = ev.fz;
				fTargetPosTime = ev.time;
			}
		}
		BreatheSound: {"""

# Review 12-23 (tests/test_c5_swat_lockup.py): heard / contact during a search left the point man in CoordAttack with
# nobody seeing 47 = the squad stood still for ever. False = the merged 12-23 patch without that fix (the test's mutate).
LOCKFIX = True
SPOTCLEAR = True   # review 12-23: 47 seen again before TeamCtrl's loop sent a queued search / sweep order -> drop that order
HEARD_FIX = "\t\t\t\tbRRSearch = false;   // (review 12-23: a stale search flag blocked every later search -> lock-up)\n"

TC_AIM_OLD = """				LockAim(iRefHitman);
				float angle2 = TrackLinkObj.GetAngleToObject(iRefCornerLoc);
"""
TC_AIM_NEW = """				if (bHitmanVisible) {   // R&R fair search: no aim at him through the wall
					LockAim(iRefHitman);
				}
				float angle2 = TrackLinkObj.GetAngleToObject(iRefCornerLoc);
"""

TC_RUN_OLD = """						else {
							UnLockAim();
						}
					}
				}
				//str = "Path Status2 :"""
TC_RUN_NEW = """						else {
							UnLockAim();
						}
					}
					else {   // R&R fair search: out of sight -> no aim lock on him (stock kept the last one)
						UnLockAim();
					}
				}
				//str = "Path Status2 :"""

def patch_base(t):
    t = _sub(t, TAKECOVER_OLD, TAKECOVER_NEW, what="takecover refresh")
    t = _resub(t, REREAD, REREAD_NEW, 4, "base re-reads")      # takecover path fail / 1.7 s, AttackTarget, Spray
    t = _sub(t, BASE_EVENTS_OLD, BASE_EVENTS_NEW, what="base events")
    t = _sub(t, BASE_FUNC_ANCHOR, BASE_FUNC + DRAG_FUNC + BASE_FUNC_ANCHOR, what="base funcs")
    t = _sub(t, BEHIND_OLD, BEHIND_NEW, what="target behind me")
    t = _sub(t, DRAG_OLD, DRAG_NEW, what="dragging")
    t = _sub(t, BASE_ROOT_OLD, BASE_ROOT_NEW, what="base root handler")
    if LOCKFIX:
        t = _sub(t, TC_AIM_OLD, TC_AIM_NEW, what="takecover aim")
        t = _sub(t, TC_RUN_OLD, TC_RUN_NEW, what="takecover run aim")
    return t

# ---------------------------------------------------------------- SwatMember
MEMBER_EVENTS_OLD = "InEvent TargetDisguisedResponse;\n"
MEMBER_EVENTS_NEW = """InEvent TargetDisguisedResponse;

// R&R fair search (rr_swat.py): a noise to look at (coin / bullet impact), the point man holds meanwhile
InEvent RRInvestigate {
	float fx, fy, fz, time;
}
InEvent RRHold;
"""

MEMBER_VARS_OLD = "\tbool bTeamReady = false;\n"
MEMBER_VARS_NEW = """	bool bTeamReady = false;

	// R&R fair search (rr_swat.py): the noise spot this man goes to look at
	float fRRNx = 0.0;
	float fRRNy = 0.0;
	float fRRNz = 0.0;
"""

IMPACT_OLD = """								Position hmpos = GeomObj.GetObjectPos(iRefTarget);
								GeomObj.SendScriptCommand_ffff(iRefTeamCtrl, "BulletHit", hmpos.fx, hmpos.fy, hmpos.fz, tt);//ev.fx, ev.fy, ev.fz, tt);
"""
IMPACT_NEW = """								// R&R fair search: where the bullet hit, not where 47 is
								System.print("RRSWAT impact " # iTeamRank # " " # ev.fx # " " # ev.fy # " " # ev.fz);
								GeomObj.SendScriptCommand_ffff(iRefTeamCtrl, "BulletHit", ev.fx, ev.fy, ev.fz, tt);
"""

COIN_OLD = """				case 6: { // BULLET IMPACT
					Handler {"""
COIN_NEW = """				case 21: { // R&R coin (c47menu coin.rs): the squad sends someone to look, if 47 is not in sight
					if (!bHitmanVisible) {
						System.print("RRSWAT coin " # iTeamRank # " " # ev.fx # " " # ev.fy # " " # ev.fz);
						GeomObj.SendScriptCommand_ffff(iRefTeamCtrl, "RRNoise", ev.fx, ev.fy, ev.fz, 1.0);
					}
				}
				case 28: {} // R&R coin: stop looking (guards only)
				case 6: { // BULLET IMPACT
					Handler {"""

# the point man: holds while members look at a noise; investigators: walk over, look, rejoin
PM_STATES_ANCHOR = """		state TargetSpotted() {
			//debugMsg("PM act on contact");"""
PM_STATES = """		// R&R fair search: hold here while one or two members look at a noise (TeamCtrl sends ResumeMission after)
		state RRHold() {
			UnlockAim();
			UnLockFacing();
			System.print("RRSWAT hold " # iTeamRank);
			PlayAnimLoop("Shoot_pose_kneeling");
			sleep(25.0);
			switchState(SweepPremises);
		}

"""
MEMBER_STATES_ANCHOR = """		state MoveHot() {
			UnLockAim();"""
MEMBER_STATES = """		// R&R fair search: walk over to the noise, weapon on it, look ~5 s, then back to the squad
		state RRInvestigate() {
			UnLockAim();
			UnLockFacing();
			System.print("RRSWAT investigate " # iTeamRank # " " # fRRNx # " " # fRRNy # " " # fRRNz);
			LockAimAtPos(fRRNx, fRRNy, fRRNz);
			TrackLinkObj.SetStopDistance2(1.0);
			RunToAbsLocationWait(fRRNx, fRRNy, fRRNz);
			PlayAnimLoop("Shoot_pose_Standing");
			sleep(5.0);
			UnLockAim();
			System.print("RRSWAT investigate done " # iTeamRank);
			GeomObj.SendScriptCommand_i(iRefTeamCtrl, "RRNoiseDone", iTeamRank);
			iCommand = 1;
			switchState(MoveHot);
		}

"""

MEMBER_ROOT_OLD = """		SE_ProjectileHit: {
"""
MEMBER_ROOT_NEW = """		RRInvestigate: {   // R&R fair search (TeamCtrl RRNoise)
			if (iTeamRank) {
				fRRNx = ev.fx;
				fRRNy = ev.fy;
				fRRNz = ev.fz;
				switchAbsDerivedState(Active.RRInvestigate);
			}
		}
		RRHold: {
			if (!iTeamRank) {
				switchAbsDerivedState(Control.RRHold);
			}
		}

		SE_ProjectileHit: {
"""

def patch_member(t):
    t = _sub(t, MEMBER_EVENTS_OLD, MEMBER_EVENTS_NEW, what="member events")
    t = _sub(t, MEMBER_VARS_OLD, MEMBER_VARS_NEW, what="member vars")
    t = _sub(t, IMPACT_OLD, IMPACT_NEW, what="bullet impact")
    t = _sub(t, COIN_OLD, COIN_NEW, what="coin case")
    t = _sub(t, PM_STATES_ANCHOR, PM_STATES + PM_STATES_ANCHOR, what="PM states")
    t = _sub(t, MEMBER_STATES_ANCHOR, MEMBER_STATES + MEMBER_STATES_ANCHOR, what="member states")
    t = _sub(t, MEMBER_ROOT_OLD, MEMBER_ROOT_NEW, what="member root")
    t = _resub(t, REREAD, REREAD_NEW, 3, "member re-reads")    # Control TakeCover, Active case 2, Active TakeCover
    # (lock-up fix v3 polled scene variables in the point man's CoordAttack: dead code, his state never gets
    #  past its own send. TeamCtrl's Control loop sends the order now: CTRL_NEW.)
    return t

# ---------------------------------------------------------------- TeamCtrl
TEAM_EVENTS_OLD = "InEvent UpdateTarget;\n"
TEAM_EVENTS_NEW = """InEvent UpdateTarget;

// R&R fair search (rr_swat.py)
InEvent RRSeen {
	float fx, fy, fz, time;
}
InEvent RRNoise {
	float fx, fy, fz, kind;
}
InEvent RRNoiseDone {
	int iMemberRank;
}
"""

TEAM_VARS_OLD = "\tstring  sTargetDisGuiseDressName = \"\";\n"
TEAM_VARS_NEW = """	string  sTargetDisGuiseDressName = "";

	// R&R fair search (rr_swat.py): the squad's last known spot of 47 and its search / noise state
	Position tRRLkp;
	float    fRRLkpTime = -100.0;
	bool     bRRAlert   = false;   // contact since the last sweep order
	bool     bRRSearch  = false;   // CheckOutLastTgtSpot sent, not back on the sweep yet
	bool     bRRLive    = false;   // the point man asked for a sweep spot (the squad is out, not hidden)
	int      iRRInv     = 0;       // members still looking at a noise
	float    fRRNoiseTime = -100.0;
	int      iRRCoordCmd = 0;      // lock-up fix: point man order left by CoordAttack (1 search, 2 sweep, 3 cover, 4 fire)
"""

TEAM_FUNCS_ANCHOR = "\tfunction PrintTeamStatus() {\n"
TEAM_FUNCS = """	// R&R fair search: a new last known spot for the squad (seen / heard / radioed), told to every member
	function RRSetLkp(float x, float y, float z) {
		tRRLkp.fx = x;
		tRRLkp.fy = y;
		tRRLkp.fz = z;
		fRRLkpTime = system.getTime();
		int k = 0;
		while (k < iNumActive) {
			int rRRm = iRefMembers[k];
			GeomObj.SendScriptCommand_ffff(rRRm, "RRLkp", x, y, z, fRRLkpTime);
			k++;
		}
	}

	// R&R fair search: lost and not heard - everyone to the last known spot (attack corners near it), the point man
	// holds there, then back on the sweep (stock CheckOutLastTgtSpot). Stock sent PrepareCoordAttack = homing on 47.
	function RRSearch() {
		if (!bRRLive) {
			return;
		}
		bRRSearch = true;
		System.print("RRSWAT search " # tRRLkp.fx # " " # tRRLkp.fy # " " # tRRLkp.fz);
		int k = 0;
		while (k < iNumActive) {
			int rRRm = iRefMembers[k];
			GeomObj.SendScriptCommand_ffff(rRRm, "CheckOutLastTgtSpot", tRRLkp.fx, tRRLkp.fy, tRRLkp.fz, fRRLkpTime);
			k++;
		}
	}

	// R&R fair search: a calm squad hears a coin (kind 1) or an impact (kind 2): one / two members go and look, the
	// point man holds. Returns 1 if someone went.
	function int RRNoiseCheck(float x, float y, float z, float kind) {
		if (!bRRLive) {
			return 0;
		}
		if (bRRAlert) {
			return 0;
		}
		if (iRRInv > 0) {
			return 0;
		}
		if (iNumActive < 2) {
			return 0;
		}
		fRRNoiseTime = system.getTime();
		System.print("RRSWAT noise " # kind # " " # x # " " # y # " " # z);
		int rRRpm = iRefMembers[0];
		GeomObj.SendScriptCommand(rRRpm, "RRHold");
		int iRRWant = 1;
		if (kind > 1.5) {
			iRRWant = 2;
		}
		int k = 1;
		iRRInv = 0;
		while (k < iNumActive) {
			if (iRRInv < iRRWant) {
				int rRRm = iRefMembers[k];
				GeomObj.SendScriptCommand_ffff(rRRm, "RRInvestigate", x, y, z, fRRNoiseTime);
				iRRInv++;
			}
			k++;
		}
		return 1;
	}

"""

LOST_OLD = """					tLastTargetViewedPos = GeomObj.GetObjectPos(iRefHitman); // hmmm...hardcode!
					fLastTgtViewPosTime = system.getTime();
"""
LOST_NEW = """					tLastTargetViewedPos = GeomObj.GetObjectPos(iRefHitman); // hmmm...hardcode!
					fLastTgtViewPosTime = system.getTime();
					// R&R fair search: the moment the last viewer lost him = the last known spot
					RRSetLkp(tLastTargetViewedPos.fx, tLastTargetViewedPos.fy, tLastTargetViewedPos.fz);
"""

HEARD_OLD = """				tLastTargetAudioPos = GeomObj.GetObjectPos(iRefHitman); // hmmm...hardcode!
				if (!iNumVisible) {
					if (ev.iMemberRank) {"""
HEARD_NEW = """				tLastTargetAudioPos = GeomObj.GetObjectPos(iRefHitman); // hmmm...hardcode!
				// R&R fair search: heard now (a shot / running feet: the noise is where he is) = the last known spot.
				// eMember was stale (whoever the last loop left in it): now the member who heard him.
				bRRAlert = true;
				bRRSearch = false;   // (review 12-23: a stale search flag blocked every later search -> lock-up)
				RRSetLkp(tLastTargetAudioPos.fx, tLastTargetAudioPos.fy, tLastTargetAudioPos.fz);
				eMember = iRefMembers[ev.iMemberRank];
				if (!iNumVisible) {
					if (ev.iMemberRank) {"""

ACTLOST_OLD = """					else {
						eMember = iRefMembers[0];
						//system.print("TC: last target viewed time " # (system.getTime() - fLastTgtViewPosTime));
						GeomObj.SendScriptCommand(eMember, "PrepareCoordAttack");
"""
ACTLOST_NEW = """					else {
						// R&R fair search: nobody sees or hears him - search the last known spot (stock: PrepareCoordAttack,
						// which sent the squad after his real position)
						if (!bRRSearch) {
							RRSearch();
						}
"""

PROMPT_OLD = """			PromptAction: {
				eMember = iRefMembers[ev.iMemberRank];"""
PROMPT_NEW = """			PromptAction: {
				// R&R fair search: members waiting in cover for 6 s with 47 unseen and unheard -> search the last known spot
				if (bRRAlert) {
					if (!bRRSearch) {
						if (!iNumVisible) {
							if (!TgtRecentlyAudible(3.0)) {
								if ((system.getTime() - fRRLkpTime) > 6.0) {
									RRSearch();
								}
							}
						}
					}
				}
				eMember = iRefMembers[ev.iMemberRank];"""

SPOT_OLD = """			SpotTarget: {
				iTgtVisible[ev.iMemberRank] = 1;
				iNumVisible++;
"""
SPOT_NEW = """			SpotTarget: {
				iTgtVisible[ev.iMemberRank] = 1;
				iNumVisible++;
				if (ev.iIsTarget) {   // R&R fair search: seen = contact, a fresh last known spot, radioed to the other squads
					bRRAlert = true;
					bRRSearch = false;
					tLastTargetViewedPos = GeomObj.GetObjectPos(iRefHitman);
					RRSetLkp(tLastTargetViewedPos.fx, tLastTargetViewedPos.fy, tLastTargetViewedPos.fz);
					Com.SetSceneFloat("RR_SwatSeenX", tLastTargetViewedPos.fx);
					Com.SetSceneFloat("RR_SwatSeenY", tLastTargetViewedPos.fy);
					Com.SetSceneFloat("RR_SwatSeenZ", tLastTargetViewedPos.fz);
				}
"""

TSR_OLD = """				if (!iNumVisible) {
					eMember = iRefMembers[0];
					GeomObj.SendScriptCommand(eMember, "PrepareCoordAttack");
				}
"""
TSR_NEW = """				if (!iNumVisible) {
					// R&R fair search: another squad saw him - check the spot they radioed (stock: PrepareCoordAttack,
					// which homed this squad on his real position from anywhere in the building)
					if (bRRLive) {
						bRRAlert = true;
						float fRRsx = Com.GetSceneFloat("RR_SwatSeenX");   // (a call as an argument: signature mismatch)
						float fRRsy = Com.GetSceneFloat("RR_SwatSeenY");
						float fRRsz = Com.GetSceneFloat("RR_SwatSeenZ");
						RRSetLkp(fRRsx, fRRsy, fRRsz);
						RRSearch();
					}
				}
"""

BULLET_OLD = """			BulletHit: {
				if (!iNumVisible && (ev.time - fLastTgtViewPosTime) > 4.0)  {
"""
BULLET_NEW = """			BulletHit: {
				// R&R fair search: a calm squad sends two men to look at the impact; in contact it is a new spot to search
				if (!iNumVisible) {
					if (!RRNoiseCheck(ev.fx, ev.fy, ev.fz, 2.0)) {
						if (bRRAlert) {
							RRSetLkp(ev.fx, ev.fy, ev.fz);
						}
					}
				}
				if (bRRAlert && !iNumVisible && (ev.time - fLastTgtViewPosTime) > 4.0)  {
					bRRSearch = true;
"""

SWEEPLOC_OLD = """			RequestSweepLoc: {
				SendPMICOrder();
"""
SWEEPLOC_NEW = """			RequestSweepLoc: {
				SendPMICOrder();
				bRRLive = true;   // R&R fair search: the squad is out on its sweep
"""

PMCMD_OLD = """			PMCommand: {
				SendPMICOrder();
"""
PMCMD_NEW = """			PMCommand: {
				SendPMICOrder();
				if (ev.iCommand == 1) {   // R&R fair search: back on the sweep = calm again
					if (bRRAlert || bRRSearch) {
						System.print("RRSWAT resume");
					}
					bRRAlert = false;
					bRRSearch = false;
					iRRInv = 0;
				}
"""

CONTACT_OLD = """			ActOnTargetContact: {
"""
CONTACT_NEW = """			ActOnTargetContact: {
				bRRSearch = false;   // R&R fair search: contact ends a search (CoordAttack restarts one if nobody sees him)
"""

SPOTCLR_OLD = """					bRRSearch = false;
					tLastTargetViewedPos = GeomObj.GetObjectPos(iRefHitman);
"""
SPOTCLR_NEW = """					bRRSearch = false;
					if (iRRCoordCmd == 1) {   // R&R fair search (lock-up fix): a queued search / sweep order is stale now
						iRRCoordCmd = 0;
					}
					if (iRRCoordCmd == 2) {
						iRRCoordCmd = 0;
					}
					tLastTargetViewedPos = GeomObj.GetObjectPos(iRefHitman);
"""

CTRL_OLD = '\t\twhile(1) {\t\t\t\n\t\t\tsleep(0.4 + system.random());\n'
CTRL_NEW = '\t\twhile(1) {\t\t\t\n\t\t\tsleep(0.4 + system.random());\n\t\t\tif (iRRCoordCmd) {   // R&R fair search (lock-up fix): the point man\'s CoordAttack order, sent from here\n\t\t\t\tint iRRc = iRRCoordCmd;\n\t\t\t\tiRRCoordCmd = 0;\n\t\t\t\tint rRRpm = iRefMembers[0];\n\t\t\t\tSystem.print("RRSWAT coord order " # iRRc);\n\t\t\t\tif (iRRc == 1) {\n\t\t\t\t\tRRSearch();\n\t\t\t\t}\n\t\t\t\tif (iRRc == 2) {\n\t\t\t\t\tGeomObj.SendScriptCommand(rRRpm, "ResumeMission");\n\t\t\t\t}\n\t\t\t\tif (iRRc == 3) {\n\t\t\t\t\tGeomObj.SendScriptCommand(rRRpm, "TakeCover");\n\t\t\t\t}\n\t\t\t\tif (iRRc == 4) {\n\t\t\t\t\tGeomObj.SendScriptCommand(rRRpm, "FireCover");\n\t\t\t\t}\n\t\t\t}\n'

COORD_OLD = """							i++;
						}						
					}
				}
			}
			
			TeamSpottedTargetResponse: {
"""
COORD_NEW = """							i++;
						}						
					}
				}
				// R&R fair search (lock-up fix): this handler runs inside the point man's own CoordAttack send, and a command
				// sent to him from here is lost (12-23 tests: his state never got past that send either). So leave his order in
				// iRRCoordCmd; the Control loop below sends it from TeamCtrl's own thread a moment later.
				// mindist > 15: no command went out at all (nobody sees him, only past 15 m, a stale / not-47 sighting slot):
				// search the last known spot (stock: the squad stood still for ever).
				if (mindist > 15.0) {
					System.print("RRSWAT coord unseen " # iNumVisible);
					if (bRRLive && fRRLkpTime > 0.0) {   // (no spot yet: back on the sweep)
						iRRCoordCmd = 1;
					}
					else {
						bRRSearch = false;
						iRRCoordCmd = 2;
					}
				}
				else {
					pm = iRefMembers[0];
					if (mindist <= 12.0 && mdtm == pm) {
						iRRCoordCmd = 4;
					}
					else {
						iRRCoordCmd = 3;
					}
				}
			}
			
			TeamSpottedTargetResponse: {
"""

NOISE_ANCHOR = """			UpdateTarget: {
				i=0;"""
NOISE = """			RRNoise: {   // R&R fair search: a coin heard by a member
				RRNoiseCheck(ev.fx, ev.fy, ev.fz, ev.kind);
			}
			RRNoiseDone: {
				if (iRRInv > 0) {
					iRRInv--;
					if (!iRRInv) {
						if (!bRRAlert) {
							System.print("RRSWAT noise done");
							eMember = iRefMembers[0];
							GeomObj.SendScriptCommand(eMember, "ResumeMission");
						}
					}
				}
			}
			RRSeen: {   // R&R fair search: a member sees 47 (takecover / attack)
				RRSetLkp(ev.fx, ev.fy, ev.fz);
			}

"""

def patch_team(t):
    t = _sub(t, TEAM_EVENTS_OLD, TEAM_EVENTS_NEW, what="team events")
    t = _sub(t, TEAM_VARS_OLD, TEAM_VARS_NEW, what="team vars")
    t = _sub(t, TEAM_FUNCS_ANCHOR, TEAM_FUNCS + TEAM_FUNCS_ANCHOR, what="team funcs")
    t = _sub(t, LOST_OLD, LOST_NEW, what="lost target")
    t = _sub(t, HEARD_OLD, HEARD_NEW, what="heard target")
    t = _sub(t, ACTLOST_OLD, ACTLOST_NEW, what="act on target lost")
    t = _sub(t, PROMPT_OLD, PROMPT_NEW, what="prompt action")
    t = _sub(t, SPOT_OLD, SPOT_NEW, what="spot target")
    t = _sub(t, TSR_OLD, TSR_NEW, what="team spotted target response")
    t = _sub(t, BULLET_OLD, BULLET_NEW, what="bullet hit")
    t = _sub(t, SWEEPLOC_OLD, SWEEPLOC_NEW, what="sweep loc")
    t = _sub(t, PMCMD_OLD, PMCMD_NEW, what="pm command")
    t = _sub(t, NOISE_ANCHOR, NOISE + NOISE_ANCHOR, what="noise handlers")
    if LOCKFIX:
        t = _sub(t, CONTACT_OLD, CONTACT_NEW, what="act on target contact")
        t = _sub(t, COORD_OLD, COORD_NEW, what="coord attack")
        t = _sub(t, CTRL_OLD, CTRL_NEW, what="coord order loop")
        if SPOTCLEAR:
            t = _sub(t, SPOTCLR_OLD, SPOTCLR_NEW, what="spot clears the queued order")
    else:
        t = _sub(t, HEARD_FIX, "", what="heard fix (off)")
    return t

PATCHERS = {BASE.lower(): patch_base, MEMBER.lower(): patch_member, TEAM.lower(): patch_team}

def patch_text(base, t):
    """Stock text (\\n line ends) of one SWAT script -> patched text."""
    return PATCHERS[base.lower()](t)

def patch(tag, read, names):
    """read(member) -> bytes. Returns {member: new bytes} for C5_1's SWAT scripts, {} elsewhere."""
    if tag != "C5_1": return {}
    out = {}
    for n in names:
        b = n.replace("\\", "/").split("/")[-1].lower()
        if b in PATCHERS and "swat_final" in n.lower():
            t = read(n).decode("latin-1")
            nl = "\r\n" if "\r\n" in t else "\n"
            out[n] = patch_text(b, t.replace("\r\n", "\n")).replace("\n", nl).encode("latin-1")
    if len(out) != 3:
        raise SystemExit("rr_swat: found %d of the 3 SWAT scripts in C5_1" % len(out))
    return out
