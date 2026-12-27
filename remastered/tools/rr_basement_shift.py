"""Remastered and Restored: C1_4 - the guard at Agent Smith's door is relieved every minute (switch `basement_shift`).

Owner, 2026-12-25: "Every minute a guard will relieve the door guard of his duty with a code phrase. When this other guard
approaches, the door guard takes a few steps away from the door. [...] the newly arriving guard is still looking parallel
down the hallway. But if I throw a coin at the right time they both turn around and 47 sneaking in a suit can get through".

The two men are there already: RedDragonMemberBsmtCorr03 (C1_4_DoorGuardCia, the door guard) and
RedDragonMemberBsmtPrisonBlockPtrl (C1_4_PatrolRedDragon, walks the prison block next door). They swap roles for ever: one
keeps the door, the other walks the prison block. The cut voice lines C1_4/Dialogs_1/BasementGuard/GuardShift 1A and 2B are
the relief and the answer (said when 47 is within 20 m; their subtitle would show anywhere in the level).

One change (scene int RR_ShPhase):
  1  the man on his round leaves the prison block's corner for TALK_B; the door guard steps from the door to TALK_A
  2  they face each other (the new man looks along the hallway, over the door): the new man says 1A
  3  the door guard says 2B
  4  they swap (RR_ShDuty), phase 0
The coin (Msg_Sound 21, coin.rs / throw_any.rs) in phases 2 and 3 makes both turn to where it landed and walk STEP towards it,
until LOOK seconds after the landing (turn and steps included), once per change. They turn TO THE NOISE: a coin on the hallway side makes them look at the hallway. At any other time the man on
the door does not leave it for a coin while his mate is alive; without a mate he goes and looks, as any guard.
Nobody sees less than the engine gives him: 47 in view is the level's trespass warning (rr_trespass.py), as everywhere.
The warning box at the door (TortureEntrance) reports to the first door guard only and also when he is not there: his
event is swallowed and both men test the same box themselves, only while on the door and only with 47 in view.

State is in scene values and in the members below, in steps of a fifth of a second, no step waits: a load, an alert or a
missing man leaves nothing half done. Each man stamps RR_ShBeat1 / 2; a mate without a fresh stamp (dead, asleep, fighting,
warning 47) ends the change and the door guard goes back to the door. No change while Agent Smith runs (RR_SmithRef).
GSC (tasks/notes/basement-shift/script-rules.md): no && short-circuit, only names, fields and plain numbers as arguments of a script function, braces after every if in an event handler,
functions before use, a call's result into a variable before # joins it.
Patched after rr_trespass (RRStopSaying, RREscortOver) and rr_free_speech; needs the raised script size.
"""
D = "Scripts/C1_HongKong/"
DOOR, PATROL, ALARM = D + "C1_4_DoorGuardCia.sdl", D + "C1_4_PatrolRedDragon.sdl", D + "C1_4_AlarmGuard.sdl"
CIA = D + "C1_4_CIAAgent.sdl"
MEN = {1: "BsmtCorr03", 2: "BsmtPrisonBlockPtrl"}

EVERY, FIRST, LOOK, HEAR = 60.0, 30.0, 15.0, 25.0        # s between changes, s to the first, s they look away, m for the voices
                                                          # (LOOK counts from the landing: turning round is part of it)
STEP = 150.0                                              # cm they walk towards the coin
LONE = 1.5                                                # s without a sign of the other man (on top of the 3 s his stamp counts) that end a change
SAY = 4.0                                                 # s a line takes when 47 is too far away to hear it
POST = (1935.0, -598.0, 2365.0)                           # the door guard's own GuardPoint (he looks north, +z)
TALK_A, TALK_B = (1700.0, -500.0, 2575.0), (1650.0, -500.0, 2700.0)   # searched for an honest, bouncing coin: basement_shift.py
# the round: the prison block's stock points 1, 2, 3, 0 (4, the far west end, is left out: no time for it). He waits at the last.
ROUND = [(1262.0, -496.0, 2373.0), (971.0, -496.0, 3142.0), (2165.0, -496.0, 3137.0), (1680.0, -496.0, 2829.0)]
BOX = (1703.0, 2003.0, 2251.0, 2371.0)                    # TortureEntrance: x from, to, z from, to (47's height is not tested)
LINE = "C1_4/Dialogs_1/BasementGuard/GuardShift/"

# basement_way: his post, the way he looks there (degrees, 0 = +z, 90 = +x), the way he walks, the way he looks at its end, s after the END OF
# THE ANSWER he sets off, s he stands there. (basement_route.py; after a change nobody could make he goes by himself, OWN s after his last round)
WAY_STAIRS = ((2962.0, -400.0, 2644.0), 130.0, [(2690.0, -400.0, 2700.0), (2690.0, -400.0, 3400.0)], 0.0, 4.0, 12.0)
WAY_HALL = ((3298.0, 10.0, 2597.0), 240.0, [(2880.0, 10.0, 2600.0)], 270.0, 42.0, 12.0)
OWN = 75.0
EMPTY = (1540.0, -496.0, 3060.0)                          # where the man on duty stands once the cell is empty
REST_YAW = 290.0                                          # the way the waiting man looks (his stock guard point's)

MEMBERS = """	// R&R basement shift (rr_basement_shift.py)
	int    iRRShMe = 0;           // 1 = the first door guard, 2 = the prison block's patrol, 0 = neither
	int    iRRShOwn = 0;          // his own ref
	int    iRRShTo = 0;           // the point he walks to or stands on: 1 the door, 2 / 3 the talk, 4.. his round (0 = none)
	int    iRRShAt = 0;           // 1 = he is there
	int    iRRShLeg = 0;          // of his round
	int    iRRShDoor = 0;         // 1 = he had the door a moment ago
	int    iRRShPh = 0;           // the phase his flags below belong to
	int    iRRShSaid = 0;         // his line: 0 not yet, 1 speaking, 2 done
	int    iRRShFaced = 0;
	int    iRRShLooked = 0;
	int    iRRShBox = 0;
	float  fRRShSayEnd = 0.0;
	float  fRRShBoxT = 0.0;
	float  fRRShIdle = 0.0;
	float  fRRShMoveT = 0.0;      // when he last got on
	float  fRRShLone = 0.0;       // since when his mate gives no sign (0 = he does)
	Position tRRShGo;             // the point's place
	Position tRRShWas;            // where he was at fRRShMoveT
	Position tRRShSpot;           // where he stands to look at the noise
"""

FUNCTIONS = """	// R&R: 1 = the other man is on his feet and in this routine too
	function int RRShMate()
	{
		int iRRR = Com.GetSceneInt("lRRShRef1");
		float fRRB = Com.GetSceneFloat("RR_ShBeat1");
		if (iRRShMe == 1)
		{
			iRRR = Com.GetSceneInt("lRRShRef2");
			fRRB = Com.GetSceneFloat("RR_ShBeat2");
		}
		if (iRRR == 0)
			return 0;
		if (TrackLinkObj.IsDeadBody(iRRR))
			return 0;
		if (TrackLinkObj.IsDeadBody(iRefThis))
			return 0;                                    // he is the dead one himself: his script goes on (measured), he starts nothing
		fRRB = System.GetTime() - fRRB;
		if (fRRB > 3.0)
			return 0;
		if (fRRB < 0.0)
			return 0;
		return 1;
	}

	function int RRShMateRef()
	{
		int iRRR = Com.GetSceneInt("lRRShRef1");
		if (iRRShMe == 1)
			iRRR = Com.GetSceneInt("lRRShRef2");
		return iRRR;
	}

	// R&R: 1 = the door is his
	function int RRShDuty()
	{
		int iRRD = Com.GetSceneInt("RR_ShDuty");
		if (iRRD == 0)
			iRRD = 1;
		if (iRRD == iRRShMe)
			return 1;
		return 0;
	}

	// R&R: 1 = Agent Smith has fled: nobody keeps an empty cell (switch basement_way)
	function int RRShGone()
	{
%(gone)s		return 0;
	}

	// R&R: 1 = Smith is running through here: no change
	function int RRShRuns()
	{
		if (Com.GetSceneInt("RR_SmithRef") == 0)
			return 0;
		if (RRShGone() && Com.GetSceneInt("RR_SmithOut") != 0)       // out in the street by now
			return 0;
		return 1;
	}

	function RRShPhase(int iRRP)
	{
		float fRRT = System.GetTime();
		Com.SetSceneFloat("RR_ShPhaseAt", fRRT);     // first: the other man may read between the two
		Com.SetSceneInt("RR_ShPhase", iRRP);
		System.print("RRSHIFT phase " # iRRP # " by " # iRRShMe);
	}

	// R&R: back into the routine from the start, an alert or a load: nothing of an old walk or line counts
	function RRShBegin()
	{
		RRStopSaying();
		RREscortOver();
		iStatus = 0;
		HolsterWeapon();
		TrackLinkObj.SetFacing(0);
		TrackLinkObj.LookAt(0);
		iRRShTo = 0;
		iRRShAt = 0;
		iRRShPh = 0;
		iRRShSaid = 0;
		iRRShFaced = 0;
		iRRShLooked = 0;
	}

	// R&R: he is alive and here; his post follows his role, so every alert sends him back to the right place
	function RRShTick()
	{
		float fRRT = System.GetTime();
		float fRRL = 0.0;
		int iRRP = Com.GetSceneInt("RR_ShPhase");
		int iRRG = 0;
		if (iRRShMe == 1)
		{
			Com.SetSceneFloat("RR_ShBeat1", fRRT);
		}
		else
		{
			Com.SetSceneFloat("RR_ShBeat2", fRRT);
		}
		iRRG = Com.GetSceneInt("lRRShRefRest");
		if (RRShDuty() && !RRShGone())
			iRRG = Com.GetSceneInt("lRRShRefPost");
		if (iRRG != 0)
			GuardPoint = iRRG;
		if (Com.GetSceneFloat("RR_ShNext") == 0.0)
		{
			fRRT = fRRT + %(first).1f;
			Com.SetSceneFloat("RR_ShNext", fRRT);
		}
		if (Com.GetSceneFloat("RR_ShNext") > System.GetTime() + %(every).1f + 5.0)
		{
			fRRT = System.GetTime() + %(every).1f;       // another clock (a load)
			Com.SetSceneFloat("RR_ShNext", fRRT);
		}
		fRRT = System.GetTime();
		if (RRShMate())
			fRRShLone = 0.0;
		else
		{
			if (fRRShLone == 0.0 || fRRShLone > fRRT)
				fRRShLone = fRRT;
			fRRL = fRRT - fRRShLone;
		}
		if (iRRP != 0)
		{
			// a load alone must not end a change: the mate has to be missing for %(lone).1f s
			fRRT = fRRT - Com.GetSceneFloat("RR_ShPhaseAt");
			if (fRRL > %(lone).1f || RRShRuns() || fRRT > 30.0 || fRRT < -5.0)      // (a little below 0: the other man has just set it)
			{
				RRStopSaying();
				RRShPhase(0);
				iRRP = 0;
				if (!RRShDuty())
					iRRShLeg = 3;
			}
		}
		if (iRRP != iRRShPh)
		{
			iRRShPh = iRRP;
			iRRShSaid = 0;
			if (iRRP < 2)
			{
				iRRShFaced = 0;
				iRRShLooked = 0;
			}
		}
	}

	// R&R: turn to a place: a turning movement for a wide angle, then exactly (FaceObject is one jump, HitmanDlc 0fe02080)
	function RRShTurn(float fRRX, float fRRZ)
	{
		Position tRRMe = TrackLinkObj.GetPosition();
		int iRRG = TrackLinkObj.SetMoveGeom(fRRX, tRRMe.fy, fRRZ);
		float fRRA = TrackLinkObj.GetAngleToObject(iRRG);           // degrees, > 0: to his right
		if (fRRA > 135.0 || fRRA < -135.0)
			PlayAnimWait("turn_180_quick");
		else
		{
			if (fRRA > 50.0)
				PlayAnimWait("Turn_90_Right");
			if (fRRA < -50.0)
				PlayAnimWait("Turn_90_Left");
		}
		TrackLinkObj.FaceObject(iRRG);
		PlayAnimLoop("Stand_Relaxed");
	}

	// R&R: round to a noise or his mate at once: the turning movements take 3 s (measured), this well under one
	function RRShSpin(float fRRX, float fRRZ)
	{
		Position tRRMe = TrackLinkObj.GetPosition();
		int iRRG = TrackLinkObj.SetMoveGeom(fRRX, tRRMe.fy, fRRZ);
		TrackLinkObj.LookAt(0);
		TrackLinkObj.SetFacing(iRRG);
		System.print("RRSHIFT spin " # iRRShMe);
		PlayAnim("Stand_Relaxed");
		sleep(0.7);
		TrackLinkObj.SetFacing(0);
		TrackLinkObj.FaceObject(iRRG);
	}

	function RRShFaceMate()
	{
		int iRRR = RRShMateRef();
		Vector vRRM = TrackLinkObj.GetObjectPos(iRRR);
		RRShSpin(vRRM.fx, vRRM.fz);
		PlayAnimLoop("Stand_Relaxed");
	}

	// R&R: be on the way to point iRRK or stand there (1 = he stands there). A walk that gets nowhere for 2 s is given again.
	function int RRShWalk(int iRRK)
	{
		Position tRRMe = TrackLinkObj.GetPosition();
		float fRRT = System.GetTime();
		float fRRdx;
		float fRRdz;
		if (iRRShTo != iRRK)
		{
			iRRShTo = iRRK;
			iRRShAt = 0;
%(points)s			tRRShWas.fx = tRRMe.fx;
			tRRShWas.fz = tRRMe.fz;
			fRRShMoveT = fRRT;
			TrackLinkObj.SetFacing(0);
			StartPath();
			TrackLinkObj.WalkToAbsolute(tRRShGo.fx, tRRShGo.fy, tRRShGo.fz);
			return 0;
		}
		if (iRRShAt)
			return 1;
		fRRdx = tRRShGo.fx - tRRMe.fx;
		fRRdz = tRRShGo.fz - tRRMe.fz;
		if (iRRK == 2)
		{
			if (fRRdx * fRRdx + fRRdz * fRRdz < 22500.0)
			{
				int iRRF = RRShMateRef();
				TrackLinkObj.SetFacing(iRRF);        // the end of a walk swings him 45 degrees round, and he saw 47 in the niche (measured)
			}
		}
		int iRRD = 0;
		if (IsPathDone())
			iRRD = 1;
		if (iRRK == 2)
			iRRD = 1;
		if (iRRD)
		{
			if (fRRdx * fRRdx + fRRdz * fRRdz < 2500.0)
			{
				if (iRRK == 2)
				{
					StopPath();
					TrackLinkObj.StopMoving();
				}
				iRRShAt = 1;
				if (iRRK == 7)
				{
					fRRdx = tRRShGo.fx %(rx)s;       // his stock guard point's direction
					fRRdz = tRRShGo.fz %(rz)s;
					RRShTurn(fRRdx, fRRdz);
				}
				if (iRRK == 1 || iRRK == 8)
				{
					fRRdz = tRRShGo.fz + 300.0;      // his back to the door
					RRShTurn(tRRShGo.fx, fRRdz);
				}
				return 1;
			}
		}
		fRRdx = tRRShWas.fx - tRRMe.fx;
		fRRdz = tRRShWas.fz - tRRMe.fz;
		if (fRRdx * fRRdx + fRRdz * fRRdz > 400.0)
		{
			tRRShWas.fx = tRRMe.fx;
			tRRShWas.fz = tRRMe.fz;
			fRRShMoveT = fRRT;
		}
		if (fRRT - fRRShMoveT > 2.0)
			iRRShTo = 0;
		if (fRRT < fRRShMoveT)
			iRRShTo = 0;
		return 0;
	}

	// R&R: his line of the change (1 = said). iRRW: 1 = the relief, 2 = the answer
	function int RRShSay(int iRRW)
	{
		float fRRT = System.GetTime();
		float fRRL = %(say).1f;
		float fRRU;
		string sRRL = "%(line)s1A";
		if (iRRW == 2)
			sRRL = "%(line)s2B";
		if (iRRShSaid == 2)
			return 1;
		if (iRRShSaid == 0)
		{
			Vector vRRHm = TrackLinkObj.GetObjectPos(iRefHitman);
			if (TrackLinkObj.GetDistanceToObject(iRefHitman) < %(hear).1f && vRRHm.fy < 0.0 - 50.0)     // not through the floor
			{
				if (fRRT < Com.GetSceneFloat("RR_SpeechUntil"))      // somebody else is speaking
					return 0;
				if (iRRW == 2)
				{
					Dialog.SetActorA(0);
					Dialog.SetActorB(TrackLinkObj.Ref());
				}
				else
				{
					Dialog.SetActorA(TrackLinkObj.Ref());
					Dialog.SetActorB(0);
				}
				System.print("RRSAY " # sRRL);
				fRRL = Dialog.ShowText(sRRL);
				fRRU = fRRT + fRRL;
				Com.SetSceneFloat("RR_SpeechUntil", fRRU);
				Com.SetSceneInt("RR_SubOwner", iRefThis);
			}
			fRRShSayEnd = fRRT + fRRL + 0.5;
			iRRShSaid = 1;
			return 0;
		}
		if (fRRT < fRRShSayEnd && fRRShSayEnd - fRRT < 20.0)
			return 0;
		RRStopSaying();
		iRRShSaid = 2;
		return 1;
	}

	// R&R: he stands: a guard's small movements, started without waiting for them
	function RRShStand()
	{
		float fRRT = System.GetTime();
		if (fRRShIdle > fRRT + 40.0)
			fRRShIdle = 0.0;
		if (fRRT < fRRShIdle)
			return;
		PlayAnim("Stand_Relaxed");
		switchDist(System.random()) {
			upto 0.60: { TrackLinkObj.PlayAnim("UB_LookAround"); }
			upto 0.80: { TrackLinkObj.PlayAnim("UB_StandGuard01"); }
			upto 1.00: { TrackLinkObj.PlayAnim("UB_StandGuard02"); }
		}
		fRRShIdle = fRRT + 22.0;
	}

	// R&R: 47 steps into the box at the door while its guard stands there: "no entrance" - once he sees him
	function RRShBoxCheck()
	{
		Vector vRRH = TrackLinkObj.GetObjectPos(iRefHitman);
		float fRRT = System.GetTime();
		float fRRL;
		float fRRU;
		int iRRIn = 0;
		if (vRRH.fx > %(bx0).1f && vRRH.fx < %(bx1).1f && vRRH.fz > %(bz0).1f && vRRH.fz < %(bz1).1f)
		{
			if (TrackLinkObj.GetDistanceToObject(iRefHitman) < 4.0)
				iRRIn = 1;
		}
		if (iRRIn == 0)
		{
			if (iRRShBox)
			{
				iRRShBox = 0;
				RRStopSaying();
				fRRL = tRRShGo.fz + 300.0;
				RRShTurn(tRRShGo.fx, fRRL);
			}
			return;
		}
		if (iRRShBox)
			return;
		if (!bHitmanVisible)
			return;                          // behind his back
		iRRShBox = 1;
		if (fRRT - fRRShBoxT < 6.0 && fRRT > fRRShBoxT)
			return;
		fRRShBoxT = fRRT;
		System.print("RRSHIFT no entrance");
		FaceObject(iRefHitman);
		PlayAnim("Deny_access");
		if (fRRT >= Com.GetSceneFloat("RR_SpeechUntil"))
		{
			Dialog.SetActorA(TrackLinkObj.Ref());
			Dialog.SetActorB(0);
			System.print("RRSAY AllLevels/GuardsChinese/NoEntrance/1G");
			fRRL = Dialog.ShowText("AllLevels/GuardsChinese/NoEntrance/1G");
			fRRU = fRRT + fRRL;
			Com.SetSceneFloat("RR_SpeechUntil", fRRU);
			Com.SetSceneInt("RR_SubOwner", iRefThis);
		}
	}

	// R&R: a coin or a thrown thing landed and he cannot see 47: 1 = dealt with, 0 = as any guard (he goes and looks)
	function int RRShHeard(float fRRX, float fRRZ)
	{
		float fRRT = System.GetTime();
		int iRRP = Com.GetSceneInt("RR_ShPhase");
		if (!RRShMate())
			return 0;
		if (iRRP == 0 && (!RRShDuty() || RRShGone()))
			return 0;
		if (iRRP == 2 || iRRP == 3)
		{
			// it is theirs: nobody else comes for it (rr_lure.py's claim)
			Com.SetSceneFloat("RR_LureAt", fRRT);
			Com.SetSceneFloat("RR_LureX", fRRX);
			Com.SetSceneFloat("RR_LureZ", fRRZ);
			Com.SetSceneInt("RR_LureBy", iRefThis);
			if (Com.GetSceneInt("RR_ShTricked") == 0)
			{
				Com.SetSceneInt("RR_ShTricked", 1);
				fRRT = fRRT + %(look).1f;
				Com.SetSceneFloat("RR_ShLook", fRRT);
				Com.SetSceneFloat("RR_ShLookX", fRRX);
				Com.SetSceneFloat("RR_ShLookZ", fRRZ);
				System.print("RRSHIFT coin");
			}
			return 1;
		}
		System.print("RRSHIFT stays");
		return 1;
	}

	// R&R: square root (the scripts have none): Newton, exact to a mm between 50 cm and 30 m. No loop: every pass of a while waits for
	// the next step of the scripts (0.1 s), a loop of 14 kept both men standing for 1.4 s after the coin
	function float RRShRoot(float fRRV)
	{
		float fRRR = 500.0;
		if (fRRV < 2500.0)
			return 50.0;
		fRRR = (fRRR + fRRV / fRRR) * 0.5;
		fRRR = (fRRR + fRRV / fRRR) * 0.5;
		fRRR = (fRRR + fRRV / fRRR) * 0.5;
		fRRR = (fRRR + fRRV / fRRR) * 0.5;
		fRRR = (fRRR + fRRV / fRRR) * 0.5;
		fRRR = (fRRR + fRRV / fRRR) * 0.5;
		fRRR = (fRRR + fRRV / fRRR) * 0.5;
		fRRR = (fRRR + fRRV / fRRR) * 0.5;
		return fRRR;
	}

	// R&R: 1 = the noise has his attention
	function int RRShLooks()
	{
		float fRRL = Com.GetSceneFloat("RR_ShLook") - System.GetTime();
		float fRRX = Com.GetSceneFloat("RR_ShLookX");
		float fRRZ = Com.GetSceneFloat("RR_ShLookZ");
		if (Com.GetSceneInt("RR_ShTricked") != 0 && fRRL > 0.0 && fRRL <= %(look).1f)
		{
			Position tRRMe = TrackLinkObj.GetPosition();
			// a noise down the hallway: both look along the hallway, away from the cell's door, wherever it lay exactly (looking right at
			// it left the second man 114 degrees off 47, and he saw him: measured 2026-12-25)
			if (fRRX < 1700.0)
			{
				fRRX = 1000.0;
				fRRZ = tRRMe.fz + 150.0;
			}
			if (iRRShLooked == 0)
			{
				float fRRdx = fRRX - tRRMe.fx;
				float fRRdz = fRRZ - tRRMe.fz;
				float fRRQ = fRRdx * fRRdx + fRRdz * fRRdz;
				float fRRD = RRShRoot(fRRQ);
				float fRRS = fRRD - 70.0;
				iRRShLooked = 1;
				System.print("RRSHIFT hears " # iRRShMe);
				if (iRRShSaid == 1)
				{
					RRStopSaying();              // cut short; it is not said again
					iRRShSaid = 2;
				}
				if (fRRS > %(step).1f)
					fRRS = %(step).1f;
				if (fRRS < 0.0)
					fRRS = 0.0;
				if (fRRD < 1.0)
					fRRD = 1.0;
				tRRShSpot.fx = tRRMe.fx + fRRdx / fRRD * fRRS;
				tRRShSpot.fy = tRRMe.fy;
				tRRShSpot.fz = tRRMe.fz + fRRdz / fRRD * fRRS;
				RRShSpin(fRRX, fRRZ);
				System.print("RRSHIFT looks " # iRRShMe);
				return 1;
			}
			if (iRRShLooked == 1)
			{
				if (RRShWalk(9))
				{
					iRRShLooked = 2;
					RRShTurn(fRRX, fRRZ);
				}
			}
			return 1;
		}
		if (iRRShLooked == 1 || iRRShLooked == 2)
		{
			iRRShLooked = 3;
			iRRShFaced = 0;                          // back to his mate, and face him again
			fRRL = System.GetTime();
			Com.SetSceneFloat("RR_ShPhaseAt", fRRL);
			System.print("RRSHIFT back " # iRRShMe);
		}
		return 0;
	}

	// R&R: a fifth of a second of the man on the door
	function RRShOnDoor(int iRRP)
	{
		if (iRRP == 0)
		{
			if (RRShGone())
			{
				if (RRShWalk(8))
					RRShStand();
				return;
			}
			if (RRShWalk(1))
			{
				RRShBoxCheck();
				if (iRRShBox == 0)
					RRShStand();
			}
			return;
		}
		if (iRRP == 2 || iRRP == 3)
		{
			if (RRShLooks())
				return;
		}
		if (iRRP < 4)
		{
			if (!RRShWalk(2))
				return;
			if (iRRShFaced == 0)
			{
				iRRShFaced = 1;
				RRShFaceMate();
			}
		}
		if (iRRP == 3)
		{
			if (RRShSay(2))
				RRShPhase(4);
		}
	}

	// R&R: and of the man on his round
	function RRShOnRound(int iRRP)
	{
		float fRRT = System.GetTime();
		int iRRK = 4 + iRRShLeg;
		if (iRRP == 0)
		{
			if (!RRShWalk(iRRK))
				return;
			if (iRRShLeg < 3)
			{
				iRRShLeg = iRRShLeg + 1;
				return;
			}
			if (fRRT < Com.GetSceneFloat("RR_ShNext"))
			{
				RRShStand();
				return;
			}
			if (RRShMate() && !RRShRuns() && Com.GetSceneInt("RR_Escorter") == 0)
			{
				fRRT = fRRT + %(every).1f;
				Com.SetSceneFloat("RR_ShNext", fRRT);
				Com.SetSceneInt("RR_ShTricked", 0);
				RRShPhase(1);
				return;
			}
			iRRShLeg = 0;                                // nobody to relieve: round again
			return;
		}
		if (iRRP == 4)
		{
			// the phase first, the duty after it, and asked again: between two lines the other man's script may run. He read "4" just
			// before, then that he is off duty, and took the door straight back (measured: the third change of three)
			if (Com.GetSceneInt("RR_ShPhase") != 4)
				return;
			RRShPhase(0);
			Com.SetSceneInt("RR_ShDuty", iRRShMe);
			Com.SetSceneFloat("RR_ShDone", fRRT);        // the small rounds start from here (RRWay)
			iRRShLeg = 0;
			System.print("RRSHIFT door " # iRRShMe);
			return;
		}
		if (iRRP > 1)
		{
			if (RRShLooks())
				return;
		}
		if (!RRShWalk(3))
			return;
		if (iRRShFaced == 0)
		{
			iRRShFaced = 1;
			RRShFaceMate();
		}
		if (iRRP == 1)
		{
			int iRRR = RRShMateRef();
			if (TrackLinkObj.GetDistanceToObject(iRRR) < 1.9)
				RRShPhase(2);
			return;
		}
		if (iRRP == 2)
		{
			if (RRShSay(1))
				RRShPhase(3);
		}
	}

"""

STATE = """	// R&R: the routine of the two men, in steps of a fifth of a second
	state RRShift()
	{
		int iRRP;
		while (1)          // (a state that ends is begun again only after a second or so: measured, 1.1 s from the coin to the first look)
		{
			if (iStatus != 0)
				switchState(Guard);           // something left him alarmed: through RRShBegin again
			RRShTick();
			iRRP = Com.GetSceneInt("RR_ShPhase");
			if (iRRP == 0 || fRRShLone == 0.0)      // in a change and no mate: he waits (RRShTick ends it)
			{
				if (RRShDuty())
				{
					iRRShDoor = 1;
					RRShOnDoor(iRRP);
				}
				else
				{
					if (iRRShDoor)
						iRRShLeg = 0;        // relieved just now: the whole round
					iRRShDoor = 0;
					RRShOnRound(iRRP);
				}
			}
			sleep(0.2);
		}

		handleEvent(InEvent ev) {
			// the box at the door: RRShBoxCheck, for whoever stands there
			CheckInsideEnter: {
				parentHandler(HANDLED);
			}
			Msg_Sound: {
				if (ev.iSoundType == 21) {
					if (!bHitmanVisible) {
						if (RRShHeard(ev.fx, ev.fz)) {
							parentHandler(HANDLED);      // ends the handler (script-rules.md)
						}
					}
				}
				parentHandler();
			}
			UnknownEvent: {
				parentHandler();
			}
		}
	}

"""

NAME = """		if (szNameThis.contains("%s")) {
			iRRShMe = %d;
%s		}
"""
# l...Ref...: object refs. A load writes scene ints back, but never one named so (saves.rs engine_ref): the ref of the level before
# the load names nothing now. Each man writes his own in his constructor, at every start of the level (never the other's: either may be first)
OWN_REFS = """			iRRShOwn = TrackLinkObj.Ref();
			Com.SetSceneInt("lRRShRef%d", iRRShOwn);
			Com.SetSceneInt("lRRShRef%s", GuardPoint);
"""
RESET = "".join('\t\t\tCom.SetSceneInt("%s", 0);\n' % k for k in ("RR_ShDuty", "RR_ShPhase", "RR_ShTricked", "RR_ShFreed")) + \
        '\t\t\tCom.SetSceneFloat("RR_ShNext", 0.0);\n\t\t\tCom.SetSceneFloat("RR_ShLook", 0.0);\n\t\t\tCom.SetSceneFloat("RR_ShDone", 0.0);\n'


def points():
    pts = [(1, POST), (2, TALK_A), (3, TALK_B), (8, EMPTY)] + [(4 + i, p) for i, p in enumerate(ROUND)]
    look = "\t\t\tif (iRRK == 9)\n\t\t\t{\n" + "".join("\t\t\t\ttRRShGo.f%s = tRRShSpot.f%s;\n" % (a, a) for a in "xyz") + "\t\t\t}\n"
    return "".join("\t\t\tif (iRRK == %d)\n\t\t\t{\n%s\t\t\t}\n" % (k, "".join("\t\t\t\ttRRShGo.f%s = %.1f;\n" % (a, v) for a, v in zip("xyz", p)))
                   for k, p in pts) + look


GONE = """		if (Com.GetSceneInt("RR_ShFreed") != 0)
			return 1;
"""
FREED = "\t\tbFree = true;\n"                              # C1_4_CIAAgent.sdl PlayCutSequence, stock: right after the cut sequence


def ahead(yaw, d=300.0):
    """The point d cm ahead of somebody who looks `yaw`: (x, z) as script text to add to his place."""
    import math
    return tuple("%s %.1f" % ("+" if v >= 0 else "-", abs(v)) for v in (d * math.sin(math.radians(yaw)), d * math.cos(math.radians(yaw))))


def code(way=False):
    rx, rz = ahead(REST_YAW)
    return FUNCTIONS % {"gone": GONE if way else "", "rx": rx, "rz": rz, "first": FIRST, "every": EVERY, "look": LOOK, "lone": LONE, "step": STEP, "hear": HEAR, "say": SAY, "line": LINE, "points": points(),
                        "bx0": BOX[0], "bx1": BOX[1], "bz0": BOX[2], "bz1": BOX[3]}


def _once(t, old, new):
    return t.replace(old, new) if t.count(old) == 1 else None


def _patch(t, edits):
    nl = "\r\n" if "\r\n" in t else "\n"; t = t.replace("\r\n", "\n")
    for old, new in edits:
        t = _once(t, old, new)
        if t is None: return None
    return t.replace("\n", nl)


def patch_door(t, way=False):
    return _patch(t, [
        ("\tint   iWarnings = 0;\n", MEMBERS + "\tint   iWarnings = 0;\n"),
        ("\t\tsetStartState(Behave);\n", NAME % (MEN[1], 1, RESET + OWN_REFS % (1, "Post")) + "\t\tsetStartState(Behave);\n"),
        ("\tfunction OnBeginGuard()\n\t{\n\t\tGoToGuardPoint();\n\t}\n", code(way) +
         "\tfunction OnBeginGuard()\n\t{\n\t\tif (iRRShMe)\n\t\t{\n\t\t\tRRShBegin();\n\t\t\tswitchState(RRShift);\n\t\t}\n\t\tGoToGuardPoint();\n\t}\n"),
        ("\tstate DenyAccess()\n", STATE + "\tstate DenyAccess()\n")])


def patch_patrol(t, way=False):
    return _patch(t, [
        ("\tconstructor() {\n", MEMBERS + "\n\tconstructor() {\n"),
        ("\t\tsetStartState(Patrol);\n\t}\n", NAME % (MEN[2], 2, OWN_REFS % (2, "Rest")) + "\t\tsetStartState(Guard);\n\t}\n\n" + code(way)),
        ("\tstate Guard() {\n\t\tswitchState(Patrol);\n\t}\n", STATE +
         "\tstate Guard() {\n\t\tif (iRRShMe)\n\t\t{\n\t\t\tRRShBegin();\n\t\t\tiRRShLeg = 3;\n\t\t\tswitchState(RRShift);\n\t\t}\n\t\tswitchState(Patrol);\n\t}\n")])


def patch(read, way=False):
    """read(zip member) -> bytes. Returns {member: bytes}; {} when a script is not the expected one (both or neither)."""
    if b"function RRStopSaying()" not in read(ALARM) or b"function RREscortOver()" not in read(ALARM): return {}   # guard_escort off
    a, b = patch_door(read(DOOR).decode("latin-1"), way), patch_patrol(read(PATROL).decode("latin-1"), way)
    out = {DOOR: a, PATROL: b}
    if way:                                               # his own word that he is free: with or without smith_escape
        out[CIA] = _patch(read(CIA).decode("latin-1"), [(FREED, FREED + '\t\tCom.SetSceneInt("RR_ShFreed", 1);      // R&R basement shift: the cell is empty\n')])
    return {k: v.encode("latin-1") for k, v in out.items()} if all(out.values()) else {}


AT_DOOR = """	// R&R: 47 is right at Agent Smith's door and this is one of its two guards (rr_basement_shift.py, basement_door_attack)
	function int RRShAtDoor()
	{
		Vector vRRH = TrackLinkObj.GetObjectPos(iRefHitman);
		if (vRRH.fx < 1780.0 || vRRH.fx > 1920.0 || vRRH.fz < 2200.0 || vRRH.fz > 2330.0)
			return 0;
		if (vRRH.fy > %(top).1f)
			return 0;
		if (szNameThis.contains("%(a)s") || szNameThis.contains("%(b)s"))
			return 1;
		return 0;
	}

"""


def patch_door_attack(read):
    """{AlarmGuard.sdl: bytes}: who of the two sees 47 there in the wrong clothes attacks at once instead of warning him."""
    head = "\tfunction bool RRTrespassHostile()\n\t{\n"
    code_ = AT_DOOR % {"top": -400.0, "a": MEN[1], "b": MEN[2]}
    t = _patch(read(ALARM).decode("latin-1"), [(head, code_ + head + "\t\tif (RRShAtDoor())\n\t\t\treturn true;\n")])
    return {ALARM: t.encode("latin-1")} if t else {}


# ---------------------------------------------------------------- basement_way: two standing men stretch their legs
# RedDragonMember_sf_strg_BsmtStairs2 stands in the only passage from the hall room's stairs, AsianBodyguard_Young_sf_strg_HallRBsmtStrs2
# 2 m from those stairs' only door. Once a minute each walks a few metres and looks round there. The first one goes when the code phrase
# has been answered: 47 on the stairs hears that. After his escape Smith's cell is empty and neither of the two men of the change stands at it.
RED, HALLG = D + "C1_4_RedDragonGuard.sdl", D + "C1_4_DoorGuard.sdl"
WAY_MEMBERS = """	// R&R small round (rr_basement_shift.py, basement_way)
	int    iRRWyMe = 0;
	int    iRRWyTo = 0;           // 0 = his post, 1.. = the points of his round
	int    iRRWyAt = 0;           // 1 = he is there
	int    iRRWyBack = 0;
	float  fRRWyUsed = 0.0;       // the change he went for last
	float  fRRWyLast = 0.0;       // when he set off last
	float  fRRWyStand = 0.0;
	float  fRRWyMoveT = 0.0;
	float  fRRShIdle = 0.0;
	Position tRRWyGo;
	Position tRRWyWas;
"""
WAY_FUNCTIONS = """	// R&R: set off for point iRRK of his round
	function RRWyGo(int iRRK)
	{
		Position tRRMe = TrackLinkObj.GetPosition();
		iRRWyTo = iRRK;
		iRRWyAt = 0;
%(points)s		tRRWyWas.fx = tRRMe.fx;
		tRRWyWas.fz = tRRMe.fz;
		fRRWyMoveT = System.GetTime();
		StartPath();
		TrackLinkObj.WalkToAbsolute(tRRWyGo.fx, tRRWyGo.fy, tRRWyGo.fz);
	}

	// R&R: from wherever he is, an alert or a load: first to his post
	function RRWyBegin()
	{
		RRStopSaying();
		RREscortOver();
		iStatus = 0;
		HolsterWeapon();
		TrackLinkObj.LookAt(0);
		iRRWyBack = 0;
		RRWyGo(0);
	}

	// R&R: a fifth of a second of his minute
	function RRWyStep()
	{
		Position tRRMe = TrackLinkObj.GetPosition();
		float fRRT = System.GetTime();
		float fRRD = Com.GetSceneFloat("RR_ShDone");
		float fRRdx = tRRWyGo.fx - tRRMe.fx;
		float fRRdz = tRRWyGo.fz - tRRMe.fz;
		int iRRGo = 0;
		if (iRRWyAt == 0)
		{
			if (IsPathDone())
			{
				if (fRRdx * fRRdx + fRRdz * fRRdz < 2500.0)
				{
					iRRWyAt = 1;
					fRRWyStand = fRRT;
					if (iRRWyTo == 0)
					{
						fRRdx = tRRWyGo.fx %(px)s;
						fRRdz = tRRWyGo.fz %(pz)s;
						RRShTurn(fRRdx, fRRdz);
					}
					if (iRRWyTo == %(last)d)
					{
						fRRdx = tRRWyGo.fx %(ex)s;
						fRRdz = tRRWyGo.fz %(ez)s;
						RRShTurn(fRRdx, fRRdz);
					}
					return;
				}
			}
			fRRdx = tRRWyWas.fx - tRRMe.fx;
			fRRdz = tRRWyWas.fz - tRRMe.fz;
			if (fRRdx * fRRdx + fRRdz * fRRdz > 400.0)
			{
				tRRWyWas.fx = tRRMe.fx;
				tRRWyWas.fz = tRRMe.fz;
				fRRWyMoveT = fRRT;
			}
			if (fRRT - fRRWyMoveT > 2.0 || fRRT < fRRWyMoveT)
				RRWyGo(iRRWyTo);                     // the walk got nowhere: given again
			return;
		}
		if (iRRWyTo == 0)
		{
			if (fRRWyLast > fRRT)
				fRRWyLast = fRRT;                    // another clock (a load)
			if (fRRD != fRRWyUsed && fRRT - fRRD >= %(leave).1f && fRRT >= fRRD)
				iRRGo = 1;
			if (fRRT - fRRWyLast > %(own).1f)
				iRRGo = 1;
			if (Com.GetSceneInt("RR_SmithRef") != 0 && Com.GetSceneInt("RR_SmithOut") == 0)
				iRRGo = 0;
			if (iRRGo == 0)
			{
				RRShStand();
				return;
			}
			fRRWyUsed = fRRD;
			fRRWyLast = fRRT;
			iRRWyBack = 0;
			System.print("RRWAY goes " # iRRWyMe);
			RRWyGo(1);
			return;
		}
		if (iRRWyTo == %(last)d && iRRWyBack == 0)
		{
			if (fRRT - fRRWyStand < %(stand).1f && fRRT >= fRRWyStand)
			{
				RRShStand();
				return;
			}
			iRRWyBack = 1;
			System.print("RRWAY back " # iRRWyMe);
		}
		if (iRRWyBack)
			iRRGo = iRRWyTo - 1;
		else
			iRRGo = iRRWyTo + 1;
		RRWyGo(iRRGo);
	}

"""
WAY_STATE = """	// R&R: his post and his small round, in steps of a fifth of a second; every alert leaves it and comes back through Guard
	state RRWay()
	{
		while (1)
		{
			if (iStatus != 0)
				switchState(Guard);
			RRWyStep();
			sleep(0.2);
		}

		handleEvent(InEvent ev) {
			UnknownEvent: {
				parentHandler();
			}
		}
	}

"""


def _function(name):
    """One function of FUNCTIONS with the comment above it."""
    i = FUNCTIONS.index("function %s(" % name); a = FUNCTIONS.rindex("\n\n", 0, i) + 2; return FUNCTIONS[a:FUNCTIONS.index("\n\t}\n", i) + 4] + "\n"


def patch_small(t, man, me, spec, begin, state_before):
    post, yaw, via, look, leave, stand = spec; pts = [post] + via; (px, pz), (ex, ez) = ahead(yaw), ahead(look)
    c = _function("RRShTurn") + _function("RRShStand") + WAY_FUNCTIONS % {"px": px, "pz": pz, "ex": ex, "ez": ez, "last": len(via), "leave": leave, "own": OWN, "stand": stand,
        "points": "".join("\t\tif (iRRK == %d)\n\t\t{\n%s\t\t}\n" % (k, "".join("\t\t\ttRRWyGo.f%s = %.1f;\n" % (a, v) for a, v in zip("xyz", p))) for k, p in enumerate(pts))}
    head = "\tfunction OnBeginGuard()\n\t{\n"; start = "\t\tsetStartState(Behave);\n"
    ctor = "\tconstructor() {\n" if "\tconstructor() {" in t else "\tConstructor()\n"
    return _patch(t, [(ctor, WAY_MEMBERS + "\n" + ctor), (start, "\t\tif (szNameThis.contains(\"%s\")) {\n\t\t\tiRRWyMe = %d;\n\t\t}\n" % (man, me) + start),
                      (head + begin, c + head + "\t\tif (iRRWyMe)\n\t\t{\n\t\t\tRRWyBegin();\n\t\t\tswitchState(RRWay);\n\t\t}\n" + begin), (state_before, WAY_STATE + state_before)])


def patch_way(read):
    """{RedDragonGuard.sdl, DoorGuard.sdl: bytes}; {} when a script is not the expected one."""
    if b"function RRStopSaying()" not in read(ALARM) or b"function RREscortOver()" not in read(ALARM): return {}
    a = patch_small(read(RED).decode("latin-1"), "BsmtStairs2", 1, WAY_STAIRS, "\t\tGoToGuardPoint();\n", "\tstate Behave() {\n")
    b = patch_small(read(HALLG).decode("latin-1"), "HallRBsmtStrs2", 2, WAY_HALL, "\t\tRRStopSaying();\n\t\tGoToGuardPoint();\n", "\tstate Behave() {\n")
    return {RED: a.encode("latin-1"), HALLG: b.encode("latin-1")} if a and b else {}
