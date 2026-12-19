"""Remastered and Restored: hunting AI (switch `hunt_ai`; c47menu hunt.rs; notes tasks/notes/hunt-ai.md).

Owner, playtest 034: "an enemy would spot me and rush towards me. But if I broke line of sight they would just give up
the search. They should close in on my last known position and keep up the pressure ... team up and flank me."

What stock does (AllLevels/Std/Guard.sdl, the same text in all 13 levels):
  - AttackTarget's ObjectNotVisible (47 out of sight) stores 47's position as tLastSuspectPos and goes to
    Alert.HuntTarget.
  - HuntTarget runs to that spot once (RunToAbsLocationWait), plays Stand_Alert and goes straight to Alert.StandDown:
    5 s Stand_Alert, holster, walk back to his post. A path error (jungle) ends the run at once, so he stands down on
    the spot. Nobody else is told where 47 went.
Now (Guard.sdl only; classes that override HuntTarget keep theirs: C4_1 tower / bridge guards, C4_3 TowerGuard, C2_2
Boris / Ivan / sniper...):
  - HuntTarget: weapon out, alert sight. The guard who lost 47 sets scene int RR_HuntReq = his ref; c47menu hunt.rs
    then sends Msg_Sound type 31 (spot = 47's position when sight was lost) to the nearest characters within
    [Hunt] JoinCm and writes three flank points (left, right, behind the spot seen from the caller) as scene ints.
  - case 31 in the main handler: a guard who is not fighting (iStatus != 1), can't see 47 and already knows him as the
    threat (IsTarget: the stock Ctrl.BroadCastTarget told his group when the fight began; a changed outfit = not him)
    joins while fewer than RR_HuntCap have: HuntTarget with a slot; slots 1-3 run to their flank point first.
  - Then everyone runs to the spot (time-limited, a path error no longer ends the hunt) and searches around it for
    RR_HuntSearchS s (spots picked in a radius that grows), walking with the gun out and looking around. 47 closer than
    RR_HuntSenseCm (RR_HuntRunSenseCm if he runs) moves the search to him (a few m off) and adds time, up to
    RR_HuntMaxS. 47 farther than RR_HuntLoseCm cuts the search short; a new outfit (IsTarget false) ends it.
    Seeing 47 again is the stock ObjectVisible -> AttackTarget (iStatus 2 is not "engaged").
  - Give up = the stock Alert.StandDown.
  - C4_1: the soldiers' BackOff (47 crossed the river) sets scene int RR_HuntOff, so hunt.rs calls nobody after it.
  - C4_1: patrol / pair orders from a partner (WalkToLeader, WalkToWayPoint, FinishedWalkingToLeader, StopListening,
    StartTalking) no longer pull a fighting / hunting soldier back to his patrol or chat (C41_ORDERS) - in stock a
    follower reaching his officer made the officer drop the fight for "Patrol".
Log lines: RRHUNT lost / join N / flank N / at lkp / sense / far / outfit / give up.
GSC: plain nested ifs, locals declared at the top of the state, int -> float through a float variable.
"""
import os, re
import rr_small_talk

MARK = "R&R hunt AI"
SOUND_TYPE = 31                      # c47menu hunt.rs HUNT_TYPE

MEMBER_ANCHOR = r"\n\tint\s+rDeadBody;[^\n]*\n"
MEMBER = ("\tint        iRRHuntJoin = 0;   // R&R hunt AI: 1 = HuntTarget entered from a hunt call, 2 = came along with a caller (rr_hunt_ai.py)\n"
          "\tfloat      fRRHuntUntil = 0.0; // R&R hunt AI: busy hunting until this game time (no calls taken)\n"
          "\tint        iRRHuntSlot = 0;   // R&R hunt AI: flank slot reserved when he took the call\n"
          "\tPosition   tRRHeroPos;        // R&R hunt AI: where 47 is (distance checks)\n"
          "\tint        iRRHuntKeep = 0;   // R&R hunt AI: 1 = the next RRHuntGo leaves him running on arrival (chained moves)\n"
          "\tint        iRRHuntWasDir = 0; // R&R hunt AI: the last move ended in direct mode (no path there): the next one within 20 s starts direct\n"
          "\tfloat      fRRDirT = 0.0;     // R&R hunt AI: last time a direct run was under way (iRRHuntWasDir)\n"
          "\tfloat      fRRSpX = 0.0;      // R&R hunt AI: his own offset from every goal (cm), so the squad spreads out\n"
          "\tfloat      fRRSpZ = 0.0;      // R&R hunt AI: (see fRRSpX)\n")

FUNC_ANCHOR = "\tfunction OnHuntTarget() {}\n"
FUNC = """
	// R&R hunt AI (rr_hunt_ai.py): go to (x, y, z) running or walking, and keep the momentum. Returns 1 (there or within
	// 2.5 m / 1 m in direct mode), -1 (path error and no direct run possible), 3 (stuck) or 0 (timed out).
	// Off the trails the pathfinder has no path (OBS_PathError). The first version ran 6 m legs with the pathfinder off and
	// RemovePath + pathfinder on after each one: every leg ended in a standstill (playtest 038: "run and then stop"). Now a
	// path error switches to DIRECT mode for the rest of the move: pathfinder off, one run straight at the point (no leg
	// limit, no RemovePath in between). A tree / rock in the way (a run that moved < 2 m in 0.6 s) is rounded by a 3 m diagonal side
	// point (alternating sides, at most 5) and the run goes on from there. iRRHuntKeep = 1 before a call (a flank, then the
	// spot) leaves him running on arrival; the next call within 20 s of a direct run (iRRHuntWasDir / fRRDirT) starts in direct mode at once instead of
	// stopping to ask the pathfinder again. fRRSpX / fRRSpZ: his own offset (+-3 m) from every goal, so the squad does not
	// pile up on one point.
	function int RRHuntGo(float x, float y, float z, bool bRun, float fMax) {
		float fRRGoEnd = System.GetTime() + fMax;
		int iRRKeep = iRRHuntKeep;
		int iRRDir = 0;
		int iRRGoRes = 0;
		int iRRGoSide = 0;
		int iRRGoCar = 0;
		float fRRGoSg = 1.0;
		float fRRGx = x;
		float fRRGz = z;
		float fRRCarX = 0.0;
		float fRRCarZ = 0.0;
		float fRRCarEnd = 0.0;
		float fRRGoDx = 0.0;
		float fRRGoDz = 0.0;
		float fRRGoL = 0.0;
		float fRRGoVx = 0.0;
		float fRRGoVz = 0.0;
		float fRRStuckX = 0.0;
		float fRRStuckZ = 0.0;
		float fRRStuckT = System.GetTime() + 1.0;
		float fRRStuckD = 10000.0;
		float fRRStuckW = 2.5;
		Position tRRMe = TrackLinkObj.GetPosition();
		iRRHuntKeep = 0;
		UnLockFacing();
		UnLockAim();
		if (iRRHuntWasDir == 1) {
			if (System.GetTime() - fRRDirT < 20.0) {
				if (Com.GetSceneInt("RR_HuntDirect") != 2) {
					iRRDir = 1;
					fRRGx = x + fRRSpX;
					fRRGz = z + fRRSpZ;
					fRRStuckD = 1600.0;
					fRRStuckW = 0.6;
					if (bRun) {
						fRRStuckD = 40000.0;
					}
					TrackLinkObj.EnablePathFinder(0);
				}
			}
		}
		if (iRRDir == 0) {
			TrackLinkObj.RemovePath();
			TrackLinkObj.EnablePathFinder(1);
			sleep(0.1);
		}
		if (System.Random() < 0.5) {
			fRRGoSg = 0.0 - 1.0;
		}
		fRRStuckX = tRRMe.fx;
		fRRStuckZ = tRRMe.fz;
		iPathResult = 2;
		while (iRRGoRes == 0) {
			tRRMe = TrackLinkObj.GetPosition();
			fRRGoDx = tRRMe.fx - fRRGx;
			fRRGoDz = tRRMe.fz - fRRGz;
			fRRGoL = fRRGoDx * fRRGoDx + fRRGoDz * fRRGoDz;
			if (iRRDir == 1) {
				fRRDirT = System.GetTime();
				if (fRRGoL < 10000.0) {
					iRRGoRes = 1;
				}
			}
			else {
				if (fRRGoL < 62500.0) {
					iRRGoRes = 1;
				}
			}
			if (iRRGoRes == 0) {
				fRRGoDx = tRRMe.fx - fRRStuckX;
				fRRGoDz = tRRMe.fz - fRRStuckZ;
				if (fRRGoDx * fRRGoDx + fRRGoDz * fRRGoDz > fRRStuckD) {
					fRRStuckX = tRRMe.fx;
					fRRStuckZ = tRRMe.fz;
					fRRStuckT = System.GetTime();
				}
				if (System.GetTime() - fRRStuckT > fRRStuckW) {
					if (iRRDir == 0) {
						iRRGoRes = 3;
					}
					else {
						iRRGoSide = iRRGoSide + 1;
						if (iRRGoSide > 8) {
							iRRGoRes = 3;
						}
						else {
							// a side point 3 m off, a little ahead: round the trunk, then on to the goal
							fRRGoVx = fRRGx - tRRMe.fx;
							fRRGoVz = fRRGz - tRRMe.fz;
							fRRGoL = fRRGoVx * fRRGoVx + fRRGoVz * fRRGoVz;
							while (fRRGoL > 90000.0) {
								fRRGoVx = fRRGoVx * 0.5;
								fRRGoVz = fRRGoVz * 0.5;
								fRRGoL = fRRGoL * 0.25;
							}
							fRRGoSg = 0.0 - fRRGoSg;
							fRRCarX = tRRMe.fx + fRRGoVx + fRRGoVz * fRRGoSg;
							fRRCarZ = tRRMe.fz + fRRGoVz - fRRGoVx * fRRGoSg;
							fRRCarEnd = System.GetTime() + 1.6;
							iRRGoCar = 1;
							iPathResult = 2;
							fRRStuckX = tRRMe.fx;
							fRRStuckZ = tRRMe.fz;
							fRRStuckT = System.GetTime() + 0.6;
						}
					}
				}
			}
			if (iRRGoRes == 0) {
				if (iRRGoCar == 1) {
					if (System.GetTime() > fRRCarEnd) {
						iRRGoCar = 0;
						iPathResult = 2;
					}
				}
				if (iPathResult < 0) {
					if (iRRDir == 0) {
						// no path (off the trail): switch to a direct run, unless switched off or he would jump off a cliff
						fRRGoDx = y - tRRMe.fy;
						if (Com.GetSceneInt("RR_HuntDirect") == 2) {
							iRRGoRes = 0 - 1;
						}
						if (fRRGoDx * fRRGoDx > 90000.0) {
							iRRGoRes = 0 - 1;
						}
						if (iRRGoRes == 0) {
							iRRDir = 1;
							fRRGx = x + fRRSpX;
							fRRGz = z + fRRSpZ;
							fRRStuckD = 1600.0;
							fRRStuckW = 0.6;
							if (bRun) {
								fRRStuckD = 40000.0;
							}
							fRRStuckX = tRRMe.fx;
							fRRStuckZ = tRRMe.fz;
							fRRStuckT = System.GetTime() + 1.0;
							TrackLinkObj.EnablePathFinder(0);
							fRRDirT = System.GetTime();
						}
					}
					iPathResult = 2;
				}
				if (iPathResult == 1) {
					if (iRRGoCar == 1) {
						iRRGoCar = 0;
						iPathResult = 2;
					}
					else {
						iRRGoRes = 1;
					}
				}
			}
			if (iRRGoRes == 0) {
				if (iPathResult > 1) {
					// new or cancelled: (re)issue the move, to the side point while rounding a trunk
					StartPath();
					if (iRRGoCar == 1) {
						fRRGoVx = fRRCarX;
						fRRGoVz = fRRCarZ;
					}
					else {
						fRRGoVx = fRRGx;
						fRRGoVz = fRRGz;
					}
					if (bRun) {
						TrackLinkObj.RunToAbsolute(fRRGoVx, y, fRRGoVz);
					}
					else {
						TrackLinkObj.WalkToAbsolute(fRRGoVx, y, fRRGoVz);
					}
				}
				if (System.GetTime() > fRRGoEnd) {
					iRRGoRes = 2;
				}
			}
			if (iRRGoRes == 0) {
				sleep(0.2);
			}
		}
		if (iRRGoRes == 2) {
			iRRGoRes = 0;
		}
		iRRHuntWasDir = iRRDir;
		if (iRRDir == 1) {
			fRRDirT = System.GetTime();
		}
		if (iRRDir == 1) {
			if (iRRKeep == 1) {
				if (iRRGoRes != 1) {
					TrackLinkObj.RemovePath();
					TrackLinkObj.EnablePathFinder(1);
				}
			}
			else {
				TrackLinkObj.RemovePath();
				TrackLinkObj.EnablePathFinder(1);
			}
		}
		else {
			if (iRRGoRes != 1) {
				StopPath();
			}
		}
		return iRRGoRes;
	}

	// R&R hunt AI: closing in on 47 with no path (AttackTargetNoPath): a direct run of at most fLeg m at the point, left
	// running (the state that follows asks the pathfinder again). Returns what RRHuntGo returns.
	function int RRHuntLeg(float x, float y, float z, bool bRun, float fLeg, float fMax) {
		Position tRRLg = TrackLinkObj.GetPosition();
		float fRRLx = x - tRRLg.fx;
		float fRRLz = z - tRRLg.fz;
		float fRRLd = fRRLx * fRRLx + fRRLz * fRRLz;
		float fRRLm = fLeg * 100.0;
		int iRRLRes = 0 - 1;
		float fRRLy = y - tRRLg.fy;
		if (fRRLy * fRRLy > 90000.0) {
			return iRRLRes;
		}
		while (fRRLd > fRRLm * fRRLm) {
			// no square root in GSC: halve until the leg is at most fLeg m (so it is fLeg / 2 .. fLeg)
			fRRLx = fRRLx * 0.5;
			fRRLz = fRRLz * 0.5;
			fRRLd = fRRLd * 0.25;
		}
		fRRDirT = System.GetTime();
		iRRHuntWasDir = 1;
		iRRHuntKeep = 1;
		fRRLx = tRRLg.fx + fRRLx - fRRSpX;
		fRRLz = tRRLg.fz + fRRLz - fRRSpZ;
		iRRLRes = RRHuntGo(fRRLx, y, fRRLz, bRun, fMax);
		return iRRLRes;
	}

	// R&R hunt AI: a scene int setting written by c47menu hunt.rs, or the default when it is 0 / unset
	function float RRHuntCfg(string sName, float fDef) {
		int iRRV = Com.GetSceneInt(sName);
		float fRRV = fDef;
		if (iRRV > 0) {
			fRRV = iRRV;
		}
		return fRRV;
	}
"""

HUNT_HEAD = "\t\tstate HuntTarget() {\n"
HUNT_TAIL = "\t\t\tswitchAbsDerivedState(Alert.StandDown);\n"
# the stock state, for reference (replaced from HUNT_HEAD through the first HUNT_TAIL)
STOCK_HUNT = """		state HuntTarget() {
			iStatus = 2;
			OnHuntTarget();
			if (IsAiming() && TrackLinkObj.GetDistanceToObject(iRefTarget) < 4.0) {
				switchAbsDerivedState(Alert.SlowApproachAiming);
			}

			UnLockAim();
			UnLockFacing();

			//StopPath();
			TrackLinkObj.SetStopDistance2(0.2);
			RunToAbsLocationWait(tLastSuspectPos.fx, tLastSuspectPos.fy, tLastSuspectPos.fz);
			Ctrl.QueryAttackTarget(iRefThis);
			PlayAnimWait("Stand_Alert");

			switchAbsDerivedState(Alert.StandDown);
"""

NEW_HUNT = """		state HuntTarget() {
			iStatus = 2;
			OnHuntTarget();
			// R&R hunt AI (rr_hunt_ai.py; c47menu hunt.rs): call the others, go to where 47 was last seen, search there
			float fRRCx = tLastSuspectPos.fx;
			float fRRCy = tLastSuspectPos.fy;
			float fRRCz = tLastSuspectPos.fz;
			int iRRSlot = 0;
			int iRRFx = 0;
			int iRRFz = 0;
			float fRRFx = 0.0;
			float fRRFz = 0.0;
			float fRRNow = 0.0;
			float fRRT0 = 0.0;
			float fRREnd = 0.0;
			float fRRMaxEnd = 0.0;
			float fRRD = 0.0;
			float fRRSense = 0.0;
			float fRRRad = 0.0;
			float fRRx = 0.0;
			float fRRz = 0.0;
			int iRRGo = 1;
			int iRRRes = 0;
			float fRRSearch = RRHuntCfg("RR_HuntSearchS", 30.0);
			float fRRMax = RRHuntCfg("RR_HuntMaxS", 90.0);
			float fRRSenseWalk = RRHuntCfg("RR_HuntSenseCm", 800.0);
			float fRRSenseRun = RRHuntCfg("RR_HuntRunSenseCm", 2000.0);
			float fRRLose = RRHuntCfg("RR_HuntLoseCm", 5000.0);
			float fRRRad0 = RRHuntCfg("RR_HuntRadiusCm", 600.0);
			fRRSenseWalk = fRRSenseWalk / 100.0;
			fRRSenseRun = fRRSenseRun / 100.0;
			fRRLose = fRRLose / 100.0;
			fRRNow = System.GetTime();
			fRRHuntUntil = fRRNow + fRRMax + 30.0;
			if (iRRHuntJoin == 0) {
				if (IsAiming() && TrackLinkObj.GetDistanceToObject(iRefTarget) < 4.0) {
					switchAbsDerivedState(Alert.SlowApproachAiming);
				}
				fRRD = Com.GetSceneFloat("RR_HuntCallT");
				if (fRRNow - fRRD < 6.0) {
					// another guard lost him a moment ago and called: come along on a flank instead of the same line
					iRRHuntJoin = 2;
				}
				else {
					Com.SetSceneFloat("RR_HuntCallT", fRRNow);
					Com.SetSceneInt("RR_HuntJoined", 0);
					iRRFx = fRRCx;
					iRRFz = fRRCz;
					Com.SetSceneInt("RR_HuntSpotX", iRRFx);
					Com.SetSceneInt("RR_HuntSpotZ", iRRFz);
					Com.SetSceneInt("RR_HuntReq", iRefThis);
					System.print("RRHUNT lost" # " @" # iRefThis);
				}
			}
			if (iRRHuntJoin == 2) {
				iRRHuntSlot = Com.GetSceneInt("RR_HuntJoined") + 1;
				Com.SetSceneInt("RR_HuntJoined", iRRHuntSlot);
			}
			if (iRRHuntJoin > 0) {
				sleep(0.3);   // c47menu hunt.rs writes the flank points the frame after the call
				iRRSlot = iRRHuntSlot;
				if (iRRHuntJoin == 1) {
					System.print("RRHUNT join " # iRRSlot # " @" # iRefThis);
				}
				else {
					System.print("RRHUNT pack " # iRRSlot # " @" # iRefThis);
				}
			}
			iRRHuntJoin = 0;
			UnLockAim();
			UnLockFacing();
			DrawWeapon();
			TrackLinkObj.SetVisRange(fAlertVisRange, fAlertVisSpeed);
			if (iRRSlot == 1) {
				iRRFx = Com.GetSceneInt("RR_HuntF1X");
				iRRFz = Com.GetSceneInt("RR_HuntF1Z");
			}
			if (iRRSlot == 2) {
				iRRFx = Com.GetSceneInt("RR_HuntF2X");
				iRRFz = Com.GetSceneInt("RR_HuntF2Z");
			}
			if (iRRSlot == 3) {
				iRRFx = Com.GetSceneInt("RR_HuntF3X");
				iRRFz = Com.GetSceneInt("RR_HuntF3Z");
			}
			if (iRRSlot > 0) {
				if (iRRSlot < 4) {
					// a flank: come at the spot from the side / from behind, seen from the guard who lost him
					fRRFx = iRRFx;
					fRRFz = iRRFz;
					TrackLinkObj.SetStopDistance2(1.5);
					iRRHuntKeep = 1;
					iRRRes = RRHuntGo(fRRFx, fRRCy, fRRFz, true, 20.0);
					if (iRRRes < 0) {
						// no path there (bushes, water): a flank half as wide
						fRRFx = (fRRFx + fRRCx) * 0.5;
						fRRFz = (fRRFz + fRRCz) * 0.5;
						iRRHuntKeep = 1;
						iRRRes = RRHuntGo(fRRFx, fRRCy, fRRFz, true, 8.0);
					}
					System.print("RRHUNT flank " # iRRSlot # " path " # iRRRes # " @" # iRefThis);
				}
			}
			TrackLinkObj.SetStopDistance2(1.0);
			iRRFx = Com.GetSceneInt("RR_HuntSnapX");
			iRRFz = Com.GetSceneInt("RR_HuntSnapZ");
			if (iRRSlot > 0) {
				if (iRRRes == 1) {
					// came off a flank: straight on to the spot, no stop to ask the pathfinder
					iRRFx = 0;
					iRRFz = 0;
					iRRHuntWasDir = 1;
					fRRDirT = System.GetTime();
				}
			}
			if (iRRFx != 0) {
				// the spot is in the bushes: the pathfinder takes him to the nearest trail point (hunt.rs writes it), then a direct run
				fRRFx = iRRFx;
				fRRFz = iRRFz;
				iRRHuntKeep = 1;
				iRRRes = RRHuntGo(fRRFx, fRRCy, fRRFz, true, 20.0);
				System.print("RRHUNT snap path " # iRRRes # " @" # iRefThis);
				if (iRRRes == 1) {
					iRRHuntWasDir = 1;
					fRRDirT = System.GetTime();
				}
			}
			iRRRes = RRHuntGo(fRRCx, fRRCy, fRRCz, true, 25.0);
			System.print("RRHUNT at lkp path " # iRRRes # " @" # iRefThis);
			Ctrl.QueryAttackTarget(iRefThis);
			PlayAnimWait("Stand_Alert");
			fRRT0 = System.GetTime();
			fRREnd = fRRT0 + fRRSearch;
			fRRMaxEnd = fRRT0 + fRRMax;
			while (iRRGo) {
				fRRNow = System.GetTime();
				if (fRRNow > fRREnd) {
					iRRGo = 0;
				}
				if (fRRNow > fRRMaxEnd) {
					iRRGo = 0;
				}
				if (!IsTarget(iRefHitman)) {
					System.print("RRHUNT outfit" # " @" # iRefThis);
					iRRGo = 0;
				}
				if (iRRGo) {
					fRRD = TrackLinkObj.GetDistanceToObject(iRefHitman);
					fRRSense = fRRSenseWalk;
					if (TrackLinkObj.IsObjectRunning(iRefHitman)) {
						fRRSense = fRRSenseRun;
					}
					if (fRRD < fRRSense) {
						// close by: they hear him - the search moves to where he is, a few m off, and lasts longer
						tRRHeroPos = TrackLinkObj.GetObjectPos(iRefHitman);
						fRRCx = tRRHeroPos.fx + (System.Random() - 0.5) * 300.0;
						fRRCy = tRRHeroPos.fy;
						fRRCz = tRRHeroPos.fz + (System.Random() - 0.5) * 300.0;
						fRREnd = fRRNow + fRRSearch;
						System.print("RRHUNT sense" # " @" # iRefThis);
						TrackLinkObj.SetStopDistance2(1.0);
						RRHuntGo(fRRCx, fRRCy, fRRCz, true, 6.0);
					}
					else {
						tRRHeroPos = TrackLinkObj.GetObjectPos(iRefHitman);
						fRRx = tRRHeroPos.fx - fRRCx;
						fRRz = tRRHeroPos.fz - fRRCz;
						if (fRRx * fRRx + fRRz * fRRz > fRRLose * fRRLose * 10000.0) {
							// he got well away: the trail goes cold soon
							if (fRREnd > fRRNow + 6.0) {
								System.print("RRHUNT far" # " @" # iRefThis);
								fRREnd = fRRNow + 6.0;
							}
						}
						// check a spot around the search centre; the circle grows the longer they look
						fRRRad = fRRRad0 + (fRRNow - fRRT0) * 25.0;
						if (fRRRad > fRRRad0 * 2.5) {
							fRRRad = fRRRad0 * 2.5;
						}
						fRRx = fRRCx + (System.Random() - 0.5) * 2.0 * fRRRad;
						fRRz = fRRCz + (System.Random() - 0.5) * 2.0 * fRRRad;
						TrackLinkObj.SetStopDistance2(1.0);
						RRHuntGo(fRRx, fRRCy, fRRz, false, 7.0);
						PlayAnim("Stand_Tense");
						TrackLinkObj.PlayAnim("UB_Look_Left_Right");
						sleep(1.0 + System.Random() * 1.5);
					}
				}
			}
			System.print("RRHUNT give up" # " @" # iRefThis);
			fRRHuntUntil = 0.0;
			switchAbsDerivedState(Alert.StandDown);
"""

STOCK_NOPATH = """		state AttackTargetNoPath() {
			LockAim(iRefTarget);
			LockFacing(iRefTarget);
			PlayAnimLoop("Shoot_Pose_standing");
			float time = system.getTime() + 3.0;
			while(time > system.getTime()) {
				PrepareStdGuardAttack();
				sleep(system.random()*1.5);
			}
			switchAbsDerivedState(AttackTarget);
		}
"""
# AttackTarget's OBS_PathError (no path to 47: in the jungle, any spot off the trail) -> the stock state stands and shoots
# for 3 s and tries the same path again: he never comes closer (playtest 035: "Dist15Meters > AttackTargetNoPath" over
# and over). Now, 47 farther than 6 m: a short burst, then straight legs of up to 12 m at him, one after the other (RRHuntLeg).
NEW_NOPATH = """		state AttackTargetNoPath() {
			LockAim(iRefTarget);
			LockFacing(iRefTarget);
			PlayAnimLoop("Shoot_Pose_standing");
			float time = system.getTime() + 3.0;
			// R&R hunt AI (rr_hunt_ai.py): no path to 47 - shoot a moment, then close in on a straight leg
			int iRRNp = 0;
			int iRRNpGo = 0;
			float fRRNpEnd = 0.0;
			float fRRNpD = TrackLinkObj.GetDistanceToObject(iRefTarget);
			if (fRRNpD > 6.0) {
				if (Com.GetSceneInt("RR_HuntDirect") != 2) {
					time = system.getTime() + 0.4 + system.random() * 0.6;
					iRRNp = 1;
				}
			}
			while(time > system.getTime()) {
				PrepareStdGuardAttack();
				sleep(system.random()*0.7);
			}
			if (iRRNp) {
				UnLockFacing();
				tRRHeroPos = TrackLinkObj.GetObjectPos(iRefTarget);
				// leg after leg without a stop (each stop = the pathfinder asked again, 1-2 s standing) until he is within 8 m
				fRRNpEnd = system.getTime() + 14.0;
				iRRNpGo = 1;
				while (iRRNpGo) {
					tRRHeroPos = TrackLinkObj.GetObjectPos(iRefTarget);
					iRRNp = RRHuntLeg(tRRHeroPos.fx, tRRHeroPos.fy, tRRHeroPos.fz, true, 12.0, 4.0);
					System.print("RRHUNT nopath leg " # iRRNp # " @" # iRefThis);
					if (iRRNp != 1) {
						iRRNpGo = 0;
					}
					fRRNpD = TrackLinkObj.GetDistanceToObject(iRefTarget);
					if (fRRNpD < 8.0) {
						iRRNpGo = 0;
					}
					if (system.getTime() > fRRNpEnd) {
						iRRNpGo = 0;
					}
				}
			}
			switchAbsDerivedState(AttackTarget);
		}
"""

# RRHuntLeg turns the pathfinder off for a leg; a state switch in the middle of one (he sees 47 again) would leave it off:
# back on whenever a fight, a hunt or a stand-down starts
PF_LINE = "TrackLinkObj.EnablePathFinder(1);   // R&R hunt AI: on again after a straight leg (rr_hunt_ai.py)\n"
PF_ANCHORS = (("\n\t\tOnAttackTarget();\n", "\t\t"),   # after it: rr_stats / rr_disarm anchor on "state AttackTarget() {" + this line
              ("\n\t\tstate StandDown() {\n", "\t\t\t"))

CASE = """						case 31: { // R&R hunt AI: a guard who lost 47 calls the others (c47menu hunt.rs)
							if (iStatus != 1) {
								if (System.GetTime() > fRRHuntUntil) {
								if (!bHitmanVisible) {
									if (IsTarget(iRefHitman)) {
										if (Com.GetSceneInt("RR_HuntCaller") != iRefThis) {
											if (Com.GetSceneInt("RR_HuntJoined") < Com.GetSceneInt("RR_HuntCap")) {
												tLastSuspectPos.fx = ev.fx;
												tLastSuspectPos.fy = ev.fy;
												tLastSuspectPos.fz = ev.fz;
												iRRHuntJoin = 1;
												iRRHuntSlot = Com.GetSceneInt("RR_HuntJoined") + 1;
												Com.SetSceneInt("RR_HuntJoined", iRRHuntSlot);
												if (!Mute) {
													if (Com.GetSceneInt("RR_HuntBarked") == 0) {
														Com.SetSceneInt("RR_HuntBarked", 1);
														TrackLinkObj.PlaySound("*Attack*");
													}
												}
												TrackLinkObj.RemovePath();
												switchAbsDerivedState(Alert.HuntTarget);
												musthandle = true;
											}
										}
									}
								}
								}
							}
						}
"""

C41_BACKOFF = "\t\tTrackLinkObj.SetVisRange (1.0, 2.0);\n"
C41_LINE = "\t\tCom.SetSceneInt(\"RR_HuntOff\", 1);   // R&R hunt AI: 47 crossed the river - nobody is called after him (rr_hunt_ai.py)\n"


# C4_1: the patrol / pair scripts switch state on their partner's orders whatever the soldier is doing - a follower
# who finishes "WalkToLeader" makes his officer drop a fight or a hunt for "Patrol"; a talking partner's "StopListening"
# puts the other back to "Guard". Those orders now wait until the soldier is idle (iStatus 0) again.
C41_ORDERS = {"c4_1_columbianpatrolsoldier.sdl": ("FinishedWalkingToLeader", "WalkToLeader", "WalkToWayPoint"),
              "c4_1_columbianpatrolofficer.sdl": ("FinishedWalkingToLeader",),
              "c4_1_columbianpairedguard.sdl": ("StopListening", "StartTalking")}
ORDER_NOTE = "// R&R hunt AI: orders wait while he fights / hunts (rr_hunt_ai.py)"

def patch_orders(text, events):
    """The handlers' switchState(...) for these events only while iStatus == 0. None if a handler is missing."""
    if ORDER_NOTE in text: return None
    nl = "\r\n" if "\r\n" in text else "\n"
    t = text.replace("\r\n", "\n")
    for ev in events:
        m = re.search(r"\n(\t\t)" + ev + r"\s*:\s*\{\n(.*?)\n\t\t\}", t, re.S)
        if not m or "switchState" not in m.group(2): return None
        body = re.sub(r"(switchState\s*\([^)]*\)\s*;)", r"if (iStatus == 0) { \1 }   " + ORDER_NOTE, m.group(2))
        t = t[:m.start(2)] + body + t[m.end(2):]
    return t.replace("\n", nl)


def patch_guard(text):
    """Guard.sdl text with the hunt AI (None if an anchor is missing / already patched)."""
    if MARK in text: return None
    nl = "\r\n" if "\r\n" in text else "\n"
    t = text.replace("\r\n", "\n")
    if t.count(FUNC_ANCHOR) != 1: return None
    i = t.find(HUNT_HEAD)
    if i < 0 or t.find(HUNT_HEAD, i + 1) >= 0: return None
    j = t.find(HUNT_TAIL, i)
    if j < 0 or "RunToAbsLocationWait(tLastSuspectPos.fx" not in t[i:j] or "handleEvent" in t[i:j]: return None
    t = t[:i] + NEW_HUNT + t[j + len(HUNT_TAIL):]
    if t.count(STOCK_NOPATH) != 1: return None
    t = t.replace(STOCK_NOPATH, NEW_NOPATH)
    for a, ind in PF_ANCHORS:
        if t.count(a) != 1: return None
        t = t.replace(a, a + ind + PF_LINE)
    a = re.search(MEMBER_ANCHOR, t)
    if not a: return None
    t = t[:a.end()] + MEMBER + t[a.end():]
    t = t.replace(FUNC_ANCHOR, FUNC_ANCHOR + FUNC)
    hs = list(rr_small_talk.MAIN_HANDLER.finditer(t))
    if not hs: return None
    h = hs[-1].start()
    m = re.search(r"\n([ \t]*)case 9:\s*\{", t[h:])
    if not m: return None
    e = h + m.start() + 1
    t = t[:e] + CASE + t[e:]
    return t.replace("\n", nl)


def patch_c41(text):
    if MARK in text: return None
    nl = "\r\n" if "\r\n" in text else "\n"
    t = text.replace("\r\n", "\n")
    if t.count(C41_BACKOFF) != 1: return None
    return t.replace(C41_BACKOFF, C41_BACKOFF + C41_LINE).replace("\n", nl)


def unpatch(text):
    """Tests (test_hunt_ai --stock): a patched Guard.sdl / C4_1_ColumbianGuard.sdl back to the stock hunt, everything
    else (the other guard patches) kept. None if a piece is not found as written."""
    nl = "\r\n" if "\r\n" in text else "\n"
    t = text.replace("\r\n", "\n")
    if C41_LINE in t: return t.replace(C41_LINE, "").replace("\n", nl)
    if ORDER_NOTE in t:
        return re.sub(r"if \(iStatus == 0\) \{ (switchState\s*\([^)]*\)\s*;) \}   " + re.escape(ORDER_NOTE), r"\1", t).replace("\n", nl)
    for a, ind in PF_ANCHORS:
        if t.count(a + ind + PF_LINE) != 1: return None
        t = t.replace(a + ind + PF_LINE, a)
    for piece, back in ((NEW_HUNT, STOCK_HUNT), (NEW_NOPATH, STOCK_NOPATH), (CASE, ""), (FUNC, ""), (MEMBER, "")):
        if t.count(piece) != 1: return None
        t = t.replace(piece, back)
    return t.replace("\n", nl)


def patch(tag, read, names):
    """read(member) -> bytes (current content after the other guard patches). Returns {member: bytes}."""
    out = {}
    for n in names:
        b = os.path.basename(n.replace("\\", "/")).lower()
        if b == "guard.sdl":
            r = patch_guard(read(n).decode("latin-1"))
            if r: out[n] = r.encode("latin-1")
        elif tag == "C4_1" and b == "c4_1_columbianguard.sdl":
            r = patch_c41(read(n).decode("latin-1"))
            if r: out[n] = r.encode("latin-1")
        elif tag == "C4_1" and b in C41_ORDERS:
            r = patch_orders(read(n).decode("latin-1"), C41_ORDERS[b])
            if r: out[n] = r.encode("latin-1")
    return out


# ------------------------------------------------------------------ flank cells (c47menu hunt.rs)
CELL_M = 10                     # one point per CELL_M x CELL_M metres and 3 m of height
CELL_LEVELS = ("C0_1", "C1_1", "C1_2", "C1_3", "C1_4", "C2_1", "C2_2", "C3_1", "C4_1", "C4_2", "C4_3", "C5_1", "C5_2")
_CELL_CACHE = {}

def flank_cells(zip_path):
    """Walkable pathfinder cells of a level (levelmap.pf_cells, world cm), thinned to one per CELL_M metres: [(x, z, y)] in m."""
    import numpy as np
    here = os.path.dirname(os.path.abspath(__file__))
    import sys
    if here not in sys.path: sys.path.insert(0, here)
    if os.path.join(here, "re") not in sys.path: sys.path.insert(0, os.path.join(here, "re"))
    import levelmap as LM
    cells, _ = LM.pf_cells(LM.Level(zip_path))
    if len(cells) == 0: return []
    k = np.c_[np.floor(cells[:, 0] / (CELL_M * 100)), np.floor(cells[:, 2] / (CELL_M * 100)), np.floor(cells[:, 1] / 300)].astype(int)
    _, idx = np.unique(k, axis=0, return_index=True)
    return [(int(round(cells[i][0] / 100)), int(round(cells[i][2] / 100)), int(round(cells[i][1] / 100))) for i in sorted(idx)]

def ini_text(enabled, fresh, levels=CELL_LEVELS):
    """[Hunt_<tag>] sections: the level's walkable points (metres), 40 per key, for the flank slots (hunt.rs picks the
    points left / right / behind the last known spot from them, so the flankers can reach them)."""
    import glob
    if not enabled: return ""
    s = ""
    for tag in levels:
        if tag not in _CELL_CACHE:
            zs = glob.glob(os.path.join(fresh, "C*", tag + ".zip"))
            try: _CELL_CACHE[tag] = flank_cells(zs[0]) if zs else []
            except Exception as e:
                print("hunt flank cells %s: %s" % (tag, e)); _CELL_CACHE[tag] = []
        pts = _CELL_CACHE[tag]
        if not pts: continue
        s += "[Hunt_%s]\nCells=%d\n" % (tag, len(pts))
        for i in range(0, len(pts), 40):
            s += "C%d=%s\n" % (i // 40 + 1, ";".join("%d,%d,%d" % p for p in pts[i:i + 40]))
    return s

if __name__ == "__main__":
    import sys
    fresh = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Hitman Codename 47 GOG FRESH")
    t = ini_text(True, fresh, tuple(sys.argv[1:]) or CELL_LEVELS)
    sys.stdout.write("%d bytes\n" % len(t))
