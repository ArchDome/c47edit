"""Remastered and Restored: C1_4 brothel door patdown (switch `brothel_patdown`).

The game has a guard patdown - animations Frisk_Search / Frisk_Search_Ok (Skeleton_07.mor, in every level) and the
generic voice sets AllLevels/Guards<Chinese|Europeans>/Frisk/1-3 + FriskNoAlarm/1 (Sounds/Speech/English.idx) - but
uses it once: C1_3's C1_3_FrontDoorGuard (Cheung Chau club) searches 47 in a Red Dragon / Blue Lotus suit
(PlayAnimWait("Frisk_Search"), SendCommand(rMyGuy, "MSG_REMOVEWEAPONSFROMINVENTORY"), PlayAnimWait("Frisk_Search_Ok"),
its own line C1_3/Dialog/FrontDoorGuard/1/1G). The generic Frisk voice sets are never played by any script.

C1_4 stock: PimpDaddy (C1_4_Pimp.sdl, post PimpGuardPoint 3269,0,1770; door DDoor01_00 = iRefDoor = BrothelDoor;
box CheckInsideBoxes/BrothelEntrance) keeps the brothel's street door locked (ProtectDoor). 47 in his box ->
WarnHitman: invitation (Item.GetRef(iRefHitman, "BrothelInvitation")) -> DialogFriendly unlocks the door for good;
none -> DialogHostile (3 escalating lines). Disguises make no difference.

Now (owner's design, 2026-12-01):
  - 47 in a guard disguise (suit contains "BodyGuard" or "RedDragon", same rule as C1_4_DoorGuard.HeroDressedUp):
    "Okay - move on." (FriskNoAlarm), the door unlocks, no invitation needed, no search.
  - invitation, no disguise: "Please hold. I'll have to search you." (Frisk/2) + HUD prompt. 47 walks away (leaves
    the box or gets 3.5 m off) within 3 s of the line = no search, door stays locked, HUD "No search, no entry.";
    asked again next time. Stays = the search: controls off (as C1_3), the pimp steps up (1.5 m), Frisk_Search,
    every gun, melee weapon and syringe (and the sniper case) goes into the pimp's pocket (Item.TransferItem - killing him
    later drops nothing special, but they are his now), Frisk_Search_Ok, controls back, door unlocked for good.
    Fibre wire stays (it avoids detection). Something found -> HUD "The pimp confiscated your weapons." + his
    stock welcome line; nothing -> "Okay - move on."
  - no invitation, no disguise: stock (hostile lines, door locked).
Why not MSG_REMOVEWEAPONSFROMINVENTORY (what C1_3 sends): probed in C1_4 (tools/scratch/patdown_probe.py) it takes
the fibre wire too, once it also cleared the invitation / binoculars / sniper case / poison, and a wire given back
with Item.SetOwner was not in the inventory again (Item.GetRef 0 while Item.GetOwner still said 47).
Item.DestroyItem on a carried item aborts the script ("Irregular runtime error" -> "Invalid script opcode").
Item.TransferItem(from, to, item) needs plain int variables (GeomObj.Ref() in a variable, as C1_4_HerbShopOwner).
Speech is in-world (Dialog.ShowText, no camera) and takes turns via scene float RR_SpeechUntil / RR_SubOwner
like rr_free_speech / rr_trespass. GSC: `#` cannot concatenate a bool (signature mismatch for System.print).
"""
import rr_weapon_names

MEMBER = "Scripts/C1_HongKong/C1_4_Pimp.sdl"

# every weapon item of C1_4 (ZITEMGROUPWEAPON) except the fibre wire, plus the sniper case (test_patdown checks this
# list against the level)
WIRE = "CloseCombatPianoWire"
CONFISCATE = ["GunHardBaller", "GunBeretta92", "GunBeretta92_Silenced", "GunDeserteagle", "GunDerringer",
              "GunSawnOffShotgun", "SubUzi", "RifleKalashnikovAK47", "RifleM16A2", "RiflePersuaderWood",
              "RifleR93Tactical", "SuitcaseSniper", "CloseCombatChineseSword", "CloseCombatKnifeKitchen",
              "CloseCombatKnifeMeatCleaver", "CloseCombatKnifeOyabun",
              "PoisonInjection"]                        # the syringe: in every mission since the shops sell it (12-23)

LINE_ASK = "AllLevels/GuardsChinese/Frisk/2/1G"          # "Please hold. I'll have to search you."
LINE_CLEAN = "AllLevels/GuardsChinese/FriskNoAlarm/1/1G"  # "Okay - move on."
LINE_WELCOME = "C1_4/Dialogs_1/Pimp/Friendly1_1P"         # "Welcome, honorable guest. Every pleasure is available inside."

# HUD lines (C1_4/Info/...), added to the locale by build_mod.patch_locale
LOCALE = [("RRPatdownAsk", "The pimp wants to search you - wait to be searched, or walk away."),
          ("RRPatdownRefused", "No search, no entry."),
          ("RRPatdownTaken", "The pimp confiscated your weapons.")]

MEMBERS_OLD = "\tbool\tbDoorProtected;\n"
MEMBERS_NEW = """	bool	bDoorProtected;
	// R&R brothel patdown (rr_patdown.py)
	bool	bRRPatLeft = false;
	bool	bRRPatFrozen = false;
"""

ONDEAD_OLD = """	function OnDead() {
"""
ONDEAD_NEW = """	function OnDead() {
		RRPatRelease();
"""

def _confiscate(items):
    body = []
    for n in items:
        for _ in range(2):               # two of a kind (a picked-up second pistol)
            body.append('\t\trRRi = Item.GetRef(iRefHitman, "%s");\n\t\tif (rRRi) {\n'
                        '\t\t\tItem.TransferItem(iRefHitman, rRRme, rRRi);\n\t\t\tiRRn = iRRn + 1;\n'
                        '\t\t\tSystem.print("RRPAT took %s");\n\t\t}\n' % (n, n))
    return "".join(body)

FUNCS = """	// R&R patdown: controls back to 47 (the search turns them off, as C1_3's FrontDoorGuard does)
	function RRPatRelease()
	{
		if (bRRPatFrozen) {
			bRRPatFrozen = false;
			TrackLinkObj.SendCommand(iRefHitman, "msg_EnableControls");
		}
	}

	// R&R patdown: one in-world line (voice + subtitle, no dialog camera; takes turns with other R&R speech)
	function RRPatSay(string sRRLine)
	{
		float fRRTime;
		float fRRUntil;
		Dialog.SetActorA(TrackLinkObj.Ref());
		Dialog.SetActorB(0);
		while (System.GetTime() < Com.GetSceneFloat("RR_SpeechUntil")) {
			sleep(0.25);
		}
		System.print("RRSAY " # sRRLine);
		fRRTime = Dialog.ShowText(sRRLine);
		fRRUntil = System.GetTime() + fRRTime;          // (an expression as the argument: signature mismatch)
		Com.SetSceneFloat("RR_SpeechUntil", fRRUntil);
		Com.SetSceneInt("RR_SubOwner", iRefThis);
		sleep(fRRTime);
		float fRRHold1 = 0.0;      // the subtitle stays a moment past the voice line (not once his hooks took it off)
		while (fRRHold1 < 1.5 && Com.GetSceneInt("RR_SubOwner") == iRefThis) {
			sleep(0.25);
			fRRHold1 = fRRHold1 + 0.25;
		}
		if (Com.GetSceneInt("RR_SubOwner") == iRefThis) {
			Com.SetSceneInt("RR_SubOwner", 0);
			Dialog.RemoveText();
		}
	}

	// R&R patdown: a guard disguise gets waved through (same outfits as C1_4_DoorGuard.HeroDressedUp)
	function bool RRPatDisguised()
	{
		string sRRSuit = TrackLinkObj.GetSuit(iRefHitman);
		if (sRRSuit.contains("BodyGuard") || sRRSuit.contains("RedDragon"))
			return true;
		return false;
	}

	// R&R patdown: the brothel door opens for 47 from now on (what DialogFriendly did)
	function RRPatOpenDoor()
	{
		if (bDoorProtected)
		{
			System.print("RRPAT door open");
			TrackLinkObj.SendCommand_sz(iRefDoor, "ChangeOpenMsg", "OpenDoor2");
			UnprotectDoor(BrothelDoor);
			bDoorProtected=false;
		}
	}

	// R&R patdown: every gun and melee weapon 47 carries goes into the pimp's pocket; the fibre wire is never found.
	// Returns how many items were taken.
	function int RRPatConfiscate()
	{
		int iRRn = 0;
		int rRRi;
		int rRRme;
		rRRme = GeomObj.Ref();
%(confiscate)s		return iRRn;
	}

"""

WARN_OLD = """		int rInvitation = Item.GetRef(iRefHitman, "BrothelInvitation");
"""
WARN_NEW = """		int rInvitation = Item.GetRef(iRefHitman, "BrothelInvitation");

		// R&R patdown: a guard disguise needs no invitation (rr_patdown.py)
		if ( !bHasSeenInvitation )
		{
			if ( RRPatDisguised() )
			{
				SwitchState(RRPatWaveThrough);
			}
		}

"""

FRIENDLY_OLD = """			bHasSeeninvitation = true;
			SwitchState(DialogFriendly);
"""
FRIENDLY_NEW = """			// R&R patdown: the invitation gets 47 a search, not the door (rr_patdown.py)
			SwitchState(RRPatAsk);
"""

STATES_ANCHOR = "\tstate DialogHostile()\n"
STATES = """	// R&R patdown: disguised as one of Lee Hong's men - waved through, no search
	state RRPatWaveThrough()
	{
		System.print("RRPAT disguise");
		bHasSeenInvitation = true;
		RRPatOpenDoor();
		TrackLinkObj.LookAt(iRefHitman);
		RRPatSay("%(clean)s");
		TrackLinkObj.LookAt(0);
		SwitchState(Guard);
	}

	// R&R patdown: he asks to search 47; walking away (out of his box, or 3.5 m off) within 3 s of the line = no
	state RRPatAsk()
	{
		float fRRT0;
		bRRPatLeft = false;
		System.print("RRPAT ask");
		TrackLinkObj.StopMoving();
		TrackLinkObj.FaceObject(iRefHitman);
		TrackLinkObj.LookAt(iRefHitman);
		RRPatSay("%(ask)s");
		if (GeomObj.GetDistanceToObject(iRefHitman) > 3.5)
			bRRPatLeft = true;
		if (!bRRPatLeft)
			TrackLinkObj.DisplayInfo("C1_4/Info/RRPatdownAsk", 1, 0.0, 0.0, 0.0);
		fRRT0 = System.GetTime();
		while (System.GetTime() - fRRT0 < 3.0) {
			sleep(0.25);
			if (GeomObj.GetDistanceToObject(iRefHitman) > 3.5)
				bRRPatLeft = true;
			if (bRRPatLeft) {
				System.print("RRPAT refused");
				TrackLinkObj.LookAt(0);
				TrackLinkObj.DisplayInfo("C1_4/Info/RRPatdownRefused", 1, 0.0, 0.0, 0.0);
				SwitchState(Guard);
			}
		}
		SwitchState(RRPatSearch);

		HandleEvent(InEvent ev)
		{
			CheckInsideEnter:
			{
			}
			CheckInsideLeave:
			{
				bRRPatLeft = true;
			}
			UnknownEvent:
			{
				ParentHandler();
			}
		}
	}

	// R&R patdown: the search (C1_3_FrontDoorGuard's moves); 47 keeps the fibre wire
	state RRPatSearch()
	{
		float fRRT0;
		float fRRDist = GeomObj.GetDistanceToObject(iRefHitman);   // (metres, like every script distance)
		int iRRTaken;
		System.print("RRPAT search, metres " # fRRDist);
		bRRPatFrozen = true;
		TrackLinkObj.SendCommand(iRefHitman, "msg_DisableControls");
		fRRT0 = System.GetTime();
		while (GeomObj.GetDistanceToObject(iRefHitman) > 1.5 && System.GetTime() - fRRT0 < 5.0) {
			TrackLinkObj.WalkToRefLocation(iRefHitman);
			sleep(0.1);
		}
		TrackLinkObj.StopMoving();
		TrackLinkObj.FaceObject(iRefHitman);
		fRRDist = GeomObj.GetDistanceToObject(iRefHitman);
		System.print("RRPAT stepped up, metres " # fRRDist);
		fRRT0 = System.GetTime();
		PlayAnimWait("Frisk_Search");
		System.print("RRPAT anim Frisk_Search " # iPlayAnimIdWait # " " # (System.GetTime() - fRRT0));
		iRRTaken = RRPatConfiscate();
		fRRT0 = System.GetTime();
		PlayAnimWait("Frisk_Search_Ok");
		System.print("RRPAT anim Frisk_Search_Ok " # iPlayAnimIdWait # " " # (System.GetTime() - fRRT0));
		RRPatRelease();
		bHasSeenInvitation = true;
		RRPatOpenDoor();
		if (iRRTaken > 0) {
			TrackLinkObj.DisplayInfo("C1_4/Info/RRPatdownTaken", 1, 0.0, 0.0, 0.0);
			RRPatSay("%(welcome)s");
		} else {
			RRPatSay("%(clean)s");
		}
		System.print("RRPAT done " # iRRTaken);
		TrackLinkObj.LookAt(0);
		SwitchState(Guard);

		// only critical events, like DialogRun (being.sdl): 47 must get his controls back if this is cut short
		HandleEvent(InEvent ev)
		{
			Msg_InstantDeath:
			{
				RRPatRelease();
				ParentHandler();
			}
			SE_ProjectileHit:
			{
				RRPatRelease();
				ParentHandler();
			}
			ReportNewTarget:
			{
				RRPatRelease();
				ParentHandler();
			}
			LnkAnimEnd:
			{
				ParentHandler();
			}
			Msg_Sound:
			{
				switch(ev.iSoundType) {
					case 2: {}
					case 4: {}
					case 5: {}
					case 8: { if (bHitmanVisible || ev.fDistance < 4.0) { RRPatRelease(); ParentHandler(); } }
					case 9: { if (bHitmanVisible || ev.fDistance < 4.0) { RRPatRelease(); ParentHandler(); } }
					default: {
						RRPatRelease();
						ParentHandler();
					}
				}
			}
			CheckInsideEnter:
			{
			}
			CheckInsideLeave:
			{
			}
		}
	}

"""

def _sub(text, old, new):
    if text.count(old) != 1:
        raise SystemExit("rr_patdown: anchor found %d times in %s: %r" % (text.count(old), MEMBER, old[:60]))
    return text.replace(old, new)

def patch_text(t, on=None):
    """Stock C1_4_Pimp.sdl text (\\n line ends) -> patched text. on(key): the build's switches - weapons the new
    Silverballers, second pistols and the Armory add are taken too (rr_weapon_names.py); None = the stock level's."""
    items = rr_weapon_names.with_features(CONFISCATE, on) if on else CONFISCATE
    t = _sub(t, MEMBERS_OLD, MEMBERS_NEW)
    t = _sub(t, ONDEAD_OLD, ONDEAD_NEW)
    i = t.index("\tfunction OnDead()")
    t = t[:i] + FUNCS % {"confiscate": _confiscate(items)} + t[i:]
    t = _sub(t, WARN_OLD, WARN_NEW)
    t = _sub(t, FRIENDLY_OLD, FRIENDLY_NEW)
    t = _sub(t, STATES_ANCHOR, STATES % {"ask": LINE_ASK, "clean": LINE_CLEAN, "welcome": LINE_WELCOME} + STATES_ANCHOR)
    return t

def patch(read, on=None):
    """read(zip member) -> bytes. Returns {member: new bytes}."""
    t = read(MEMBER).decode("latin-1").replace("\r\n", "\n")
    return {MEMBER: patch_text(t, on).replace("\n", "\r\n").encode("latin-1")}
