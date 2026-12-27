"""Remastered and Restored: guards speak their warnings in the world instead of in a dialog cutscene.

The original guard warnings ("You are not allowed in here", gate guards, mansion guards, ...) go through
being.sdl's DialogRun, which enters dialog mode: camera cut, player frozen until the lines end. This adds a
state RRSpeech to each script that plays the guard's lines (DialogPrefix, or DialogPrefix # i # DialogPostfixA)
with Dialog.ShowText only - no Dialog.Enter/ToggleCamera/Leave - so 47 keeps control, then removes the
subtitle and continues with the script's own DialogEnd, like DialogRun does. 47's reply lines are skipped.
Only the speaking NPC is set as dialog actor (actor B = 0): with two actors ShowText starts talk / listen animation
loops on both (gsc.dll 0xfbf2f89 -> actor vfuncs 0x6f0 Listening0x / 0x6f4 UB_Talking0x, HitmanDlc 0xfda5140 /
0xfda5180: play entry [+0x278 + i*4] / [+0x288 + i*4] of the character's animation table) and nothing but
Dialog.Leave (after Enter) ends them - 47 kept a talk loop after in-world warnings (playtest 2026-11-29 evening,
tests/test_door_guard.py).

Size limit: the stock script compiler (gsc.dll) gives each script a fixed 30000-byte code segment and fails with
"cannot allocate segment space" past it (~39.6 KB compiled image). Feature script_size_limit patches that to 128 KB;
then STATE_FULL is used (DialogRun's full behaviour incl. 47's reply lines). Without the patch, STATE is a cut-down
version that fits (+530 B on C1_2_BlueLotusMember): guard lines only, no Msg_Sound filtering.

transform(text) works on any script that calls switchState/switchAbsDerivedState(DialogRun).
"""
import re

# guard warning dialogs (story conversations keep their cutscenes)
TARGETS = {
    "C1_1": ["C1_1_BlueLotusMemberGate.sdl", "C1_1_BlueLotusMemberPark.sdl", "C1_1_BlueLotusMemberStairs.sdl"],
    "C1_2": ["C1_2_BlueLotusMember.sdl", "C1_2_RedDragonMember.sdl"],
    "C1_4": ["C1_4_DoorGuard.sdl", "C1_4_DoorGuardCia.sdl", "C1_4_SafeGuard.sdl",
             "C1_4_RestaurantGuard.sdl"],   # only with the raised size limit, see build_mod.TOO_BIG
    "C2_1": ["DutchGangMemberGuard01.sdl"],
    "C2_2": ["Enemy.sdl"],          # the gate guards' "leave" lines (owner 041: silent; rr_gate_lines.py)
    "C3_1": ["TerroristGuard01.sdl"],
    "C4_1": ["C4_1_IndianPairedGuard.sdl"],
    "C4_3": ["MansionGuard.sdl", "TowerGuard.sdl"],
}

STATE = """	// R&R: in-world speech - the guard's lines without the dialog camera; 47 keeps control
	state RRSpeech()
	{
		int iRRLine = DialogInitIdx();
		// only the speaking NPC is a dialog actor: Dialog.ShowText plays a talk / listen loop on BOTH actors when two
		// are set (gsc.dll 0xfbf2f89: actor vfuncs 0x6f0 = Listening0x, 0x6f4 = UB_Talking0x) and only Dialog.Leave
		// after Dialog.Enter stops them - with 47 as actor B he kept talking after in-world lines (playtest 2026-11-29)
		Dialog.SetActorA(TrackLinkObj.Ref());
		Dialog.SetActorB(0);
		TrackLinkObj.LookAt(iRefHitman);
		if (Dialog.ResourceExists(DialogPrefix)) {
			sleep(Dialog.ShowText(DialogPrefix));
		} else {
			while (Dialog.ResourceExists(DialogPrefix # iRRLine # DialogPostfixA)) {
				sleep(Dialog.ShowText(DialogPrefix # iRRLine # DialogPostfixA));
				iRRLine++;
			}
		}
		Dialog.RemoveText();
		switchAbsDerivedState(DialogEnd);

		handleEvent(inevent ev) {
			// warning boxes don't restart the lines; everything else goes to the normal handler
			CheckInsideEnter: {
				parentHandler(Handled);
			}
			CheckInsideLeave: {
				parentHandler(Handled);
			}
			UnknownEvent: {
				parentHandler();
			}
		}
	}

"""

STATE_FULL = """	// R&R: in-world speech - the lines DialogRun would play (guard and 47), without the dialog camera;
	// 47 keeps control. Needs the raised script size limit (feature script_size_limit).
	state RRSpeech()
	{
		int iRRLine = DialogInitIdx();
		string sRRText;
		bool bRRMore = true;
		float fRRTime;
		float fRRUntil;
		// only the speaking NPC is a dialog actor: Dialog.ShowText plays a talk / listen loop on BOTH actors when two
		// are set (gsc.dll 0xfbf2f89: actor vfuncs 0x6f0 = Listening0x, 0x6f4 = UB_Talking0x) and only Dialog.Leave
		// after Dialog.Enter stops them - with 47 as actor B he kept talking after in-world lines (playtest 2026-11-29)
		Dialog.SetActorA(TrackLinkObj.Ref());
		Dialog.SetActorB(0);
		if (DialogActorA == iRefThis) {
			TrackLinkObj.LookAt(DialogActorB);
		}
		if (DialogActorB == iRefThis) {
			TrackLinkObj.LookAt(DialogActorA);
		}
		// one voice at a time: wait while another in-world line is playing (scene float RR_SpeechUntil)
		while (System.GetTime() < Com.GetSceneFloat("RR_SpeechUntil")) {
			sleep(0.25);
		}
		if (Dialog.ResourceExists(DialogPrefix))
		{
			Dialog.SetActorA(TrackLinkObj.Ref());
			Dialog.SetActorB(0);
			System.print("RRSAY " # DialogPrefix);
			fRRTime = Dialog.ShowText(DialogPrefix);
			fRRUntil = System.GetTime() + fRRTime;
					Com.SetSceneFloat("RR_SpeechUntil", fRRUntil);
					Com.SetSceneInt("RR_SubOwner", iRefThis);
			sleep(fRRTime);
		}
		else
		{
			while (bRRMore && DialogRunIdx(iRRLine)) {
				bRRMore = false;
				sRRText = DialogPrefix # iRRLine # DialogPostfixA;
				if (Dialog.ResourceExists(sRRText)) {
					bRRMore = true;
					// a reply also waits for another conversation's line (Zun's warning, a second guard pair)
					while (System.GetTime() < Com.GetSceneFloat("RR_SpeechUntil")) {
						sleep(0.25);
					}
					// the dialog actor is global: another speaker may have set his own meanwhile
					Dialog.SetActorA(TrackLinkObj.Ref());
					Dialog.SetActorB(0);
					System.print("RRSAY " # sRRText);
					fRRTime = Dialog.ShowText(sRRText);
					fRRUntil = System.GetTime() + fRRTime;
					Com.SetSceneFloat("RR_SpeechUntil", fRRUntil);
					Com.SetSceneInt("RR_SubOwner", iRefThis);
					sleep(fRRTime);
				}
				sRRText = DialogPrefix # iRRLine # DialogPostfixB;
				if (Dialog.ResourceExists(sRRText)) {
					bRRMore = true;
					// a reply also waits for another conversation's line (Zun's warning, a second guard pair)
					while (System.GetTime() < Com.GetSceneFloat("RR_SpeechUntil")) {
						sleep(0.25);
					}
					// the dialog actor is global: another speaker may have set his own meanwhile
					Dialog.SetActorA(TrackLinkObj.Ref());
					Dialog.SetActorB(0);
					System.print("RRSAY " # sRRText);
					fRRTime = Dialog.ShowText(sRRText);
					fRRUntil = System.GetTime() + fRRTime;
					Com.SetSceneFloat("RR_SpeechUntil", fRRUntil);
					Com.SetSceneInt("RR_SubOwner", iRefThis);
					sleep(fRRTime);
				}
				iRRLine++;
			}
		}
		// the subtitle stays a moment past the voice line (not once his hooks took it off), then it comes off - but only
		// if it is still his: another speaker's line is not ours to wipe
		float fRRHold = 0.0;
		while (fRRHold < 1.5 && Com.GetSceneInt("RR_SubOwner") == iRefThis) {
			sleep(0.25);
			fRRHold = fRRHold + 0.25;
		}
		if (Com.GetSceneInt("RR_SubOwner") == iRefThis) {
			Com.SetSceneInt("RR_SubOwner", 0);
			Dialog.RemoveText();
		}
		switchAbsDerivedState(DialogEnd);

		handleEvent(inevent ev) {
			// same filtering as DialogRun: only critical events interrupt the lines. The line comes off only if it is his own:
			// while he waits for his turn, or after his line, the one on the screen is another speaker's (12-24)
			Msg_InstantDeath: {
				if (Com.GetSceneInt("RR_SubOwner") == iRefThis) { Com.SetSceneInt("RR_SubOwner", 0); Dialog.RemoveText(); }
				parentHandler();
			}
			SE_ProjectileHit: {
				if (Com.GetSceneInt("RR_SubOwner") == iRefThis) { Com.SetSceneInt("RR_SubOwner", 0); Dialog.RemoveText(); }
				parentHandler();
			}
			ReportNewTarget: {
				if (Com.GetSceneInt("RR_SubOwner") == iRefThis) { Com.SetSceneInt("RR_SubOwner", 0); Dialog.RemoveText(); }
				parentHandler();
			}
			LnkAnimEnd: {
				parentHandler();
			}
			Msg_Sound: {
				switch(ev.iSoundType) {
					case 2: {}
					case 4: {}
					case 5: {}
					case 8: { if (bHitmanVisible || ev.fDistance < 4.0) { if (Com.GetSceneInt("RR_SubOwner") == iRefThis) { Com.SetSceneInt("RR_SubOwner", 0); Dialog.RemoveText(); } parentHandler(); } }
					case 9: { if (bHitmanVisible || ev.fDistance < 4.0) { if (Com.GetSceneInt("RR_SubOwner") == iRefThis) { Com.SetSceneInt("RR_SubOwner", 0); Dialog.RemoveText(); } parentHandler(); } }
					default: {
						if (Com.GetSceneInt("RR_SubOwner") == iRefThis) { Com.SetSceneInt("RR_SubOwner", 0); Dialog.RemoveText(); }
						parentHandler();
					}
				}
			}
			CheckInsideEnter: {
				parentHandler(Handled);
			}
			CheckInsideLeave: {
				parentHandler(Handled);
			}
		}
	}

"""

CALL = re.compile(r"(switch(?:AbsDerived)?State\s*\(\s*)DialogRun(\s*\))", re.I)
MAIN_HANDLER = re.compile(r"\n\t[Hh]andle[Ee]vent\s*\(\s*[Ii]n[Ee]vent\s+ev\s*\)")

OWN_OFF = 'if (Com.GetSceneInt("RR_SubOwner") == iRefThis) { Com.SetSceneInt("RR_SubOwner", 0); Dialog.RemoveText(); }'

def transform(text, full=False, keep_line=False):
    """Returns (new_text, number_of_dialogs_switched). full=True: STATE_FULL (needs the raised size limit).
    keep_line=True: for a speaker whose own script ignores hits and sounds while he talks (C4_3's drug lord): he talks
    on, so his subtitle stays as well (47's shots at him are what he answers - each one took the text off)."""
    nl = "\r\n" if "\r\n" in text else "\n"
    text, n = CALL.subn(r"\1RRSpeech\2", text)
    if not n:
        return text, 0
    hs = list(MAIN_HANDLER.finditer(text))
    assert hs, "no script-level HandleEvent"
    i = hs[-1].start() + 1
    state = STATE_FULL if full else STATE
    if keep_line:
        a, z = state.index("\t\t\tSE_ProjectileHit: {"), state.index("\t\t\tCheckInsideEnter: {")
        assert state.count(OWN_OFF, a, z) == 5
        state = state[:a] + re.sub(r"(?m)^\t+$\n", "", state[a:z].replace(OWN_OFF, "")) + state[z:]
    return text[:i] + state.replace("\n", nl) + text[i:], n
