"""Remastered and Restored: C1_4 - the two waiters' cut gossip about the American in the basement (switch `waiter_chat`).

Shipped voiced lines nothing plays (subtitles in Setup/locale.zip): C1_4/Dialogs_1/Waiter/WaiterWaiter/1A-5A, two
waiters joking that Tzun is using the captured American (the CIA agent in the basement) as a punching bag. C1_4 has
exactly two waiters (AsianWaiter_Yellow, AsianWaiter_Green), both running C1_4_Waiter.sdl.

Each waiter registers its ref at start (scene ints RR_WaiterA / RR_WaiterB). Between two jobs in DoWork a waiter checks:
the chat has not played yet (scene int RR_WaiterChat), 47 does not know about the agent yet (HitmanKnowsOfCIA, set by
the bartender's dialog), the other waiter is alive and within 4 m, 47 is within 10 m (someone to overhear it). Then the
5 lines play in-world (A lines by him as dialog actor A, B lines by the other waiter as dialog actor B; no dialog
camera, 47 keeps control), once per mission; then both carry on.

Both stand still for the whole chat (playtest 018: only the starter stopped, the other walked off mid-chat because
he was still in DoWork's waitForNifEvent(OBS_PATHFINISHED, WalkTo...)). The starter sends the other one the custom
event "RRWaiterJoin" (declared InEvent at the top, like C1_4_Lei's "GoToRoom" sent by Madame); a handler SwitchState
interrupts the walk at once. The other one stops, faces the starter, sets scene int RR_WaiterReady and stays in
RRWaiterListen until the chat ends (RR_WaiterChat = 2), or 2 s after the last line's audio if the starter is
interrupted (RR_SpeechUntil), or 12 s if no line ever starts. The starter walks up to about 1.4 m, stops, faces him,
waits (max 3 s) for RR_WaiterReady and 1 s for both to finish turning, then line 1.
"""
import re

PFX = "C1_4/Dialogs_1/Waiter/WaiterWaiter/"
LINES = ["1A", "2B", "3A", "4B", "5A"]

MEMBER_ANCHOR = "\tbool\tbDialogMode;\n"
MEMBERS = "\tint\t\tiRRWaiterOther = 0;\t// R&R waiter_chat: the other waiter\n"

EVENT_ANCHOR = "Script C1_4_Waiter extends Neutral\n"     # custom events are declared before the script (C1_4_Lei.sdl)
EVENT_NEW = "// R&R waiter_chat: sent by the waiter who starts the gossip to the other one\nInEvent RRWaiterJoin;\n\n"

HANDLER_ANCHOR = "\t\tStartDialog:\n\t\t{\n\t\t\tSwitchState( Dialog );\n\t\t}\n"
HANDLER_NEW = """		// R&R waiter_chat: the other waiter starts the gossip: stop and face him for the whole chat
		RRWaiterJoin:
		{
			if (bDialogMode) {		// (braces: a bare if in a handler does not compile)
				SwitchState( RRWaiterListen );
			}
		}

"""

START_ANCHOR = "\tstate StartingPoint()\n\t{\n"        # registration first in the state (declaration at the top)
START_NEW = """		// R&R waiter_chat: register (first waiter = A, second = B)
		int iRRMe = TrackLinkObj.Ref();
		if (Com.GetSceneInt("RR_WaiterA") == 0) {
			Com.SetSceneInt("RR_WaiterA", iRRMe);
		} else {
			Com.SetSceneInt("RR_WaiterB", iRRMe);
		}
"""

FUNCTION = """
	// R&R waiter_chat: start the gossip if the other waiter is close and 47 can overhear it (once per mission)
	function RRWaiterPoll() {
		if (Com.GetSceneInt("RR_WaiterChat") != 0)
			return;
		if (Com.GetSceneInt("HitmanKnowsOfCIA") != 0)
			return;
		if (System.GetTime() < Com.GetSceneFloat("RR_SpeechUntil"))
			return;
		int iRRMe = TrackLinkObj.Ref();
		iRRWaiterOther = Com.GetSceneInt("RR_WaiterA");
		if (iRRWaiterOther == iRRMe)
			iRRWaiterOther = Com.GetSceneInt("RR_WaiterB");
		if (iRRWaiterOther == 0)
			return;
		if (TrackLinkObj.IsDeadBody(iRRWaiterOther))
			return;
		if (TrackLinkObj.GetDistanceToObject(iRRWaiterOther) > 4.0)
			return;
		if (TrackLinkObj.GetDistanceToObject(iRefHitman) > 10.0)
			return;
		Com.SetSceneInt("RR_WaiterChat", 1);
		SwitchState( RRWaiterChat );
	}
"""

STATE = """	// R&R waiter_chat: the gossip, in-world (this waiter starts it and says the A lines)
	state RRWaiterChat()
	{
		int iRRMe = TrackLinkObj.Ref();
		float fRRT;
		float fRRU;
		float fRRT0;
		int iRRReady;
		int iRRF;
		TrackLinkObj.StopMoving();
		Com.SetSceneInt("RR_WaiterReady", 0);
		TrackLinkObj.SendCommand( iRRWaiterOther, "RRWaiterJoin" );
		System.print("RRWAIT start");
		fRRT0 = System.GetTime();
		while (TrackLinkObj.GetDistanceToObject(iRRWaiterOther) > 1.4 && System.GetTime() - fRRT0 < 10.0) {
			TrackLinkObj.WalkToRefLocation( iRRWaiterOther );
			sleep(0.25);
		}
		TrackLinkObj.StopMoving();
		TrackLinkObj.FaceObject( iRRWaiterOther );
		fRRT0 = System.GetTime();
		while (Com.GetSceneInt("RR_WaiterReady") == 0 && System.GetTime() - fRRT0 < 3.0) {
			sleep(0.1);
		}
		sleep(1.0);
		iRRReady = Com.GetSceneInt("RR_WaiterReady");	// (a call inside a # concatenation does not compile)
		System.print("RRWAIT placed " # iRRReady);
%(lines)s		// the subtitle comes off only if it is still ours (RR_SubOwner, as rr_trespass / rr_free_speech; Antigravity 12-25)
		if (Com.GetSceneInt("RR_SubOwner") == iRefThis) {
			Com.SetSceneInt("RR_SubOwner", 0);
			Dialog.RemoveText();
		}
		Com.SetSceneInt("RR_WaiterChat", 2);
		System.print("RRWAIT done");
		SwitchState( DoWork );
	}

	// R&R waiter_chat: the other waiter (B lines): stand still facing the starter until the chat is over
	state RRWaiterListen()
	{
		int iRRMe = TrackLinkObj.Ref();
		float fRRT0;
		int iRRN = 0;
		int iRRF = 0;
		iRRWaiterOther = Com.GetSceneInt("RR_WaiterA");
		if (iRRWaiterOther == iRRMe)
			iRRWaiterOther = Com.GetSceneInt("RR_WaiterB");
		TrackLinkObj.StopMoving();
		TrackLinkObj.FaceObject( iRRWaiterOther );
		Com.SetSceneInt("RR_WaiterReady", 1);
		System.print("RRWAIT listen");
		fRRT0 = System.GetTime();
		while (Com.GetSceneInt("RR_WaiterChat") == 1 && !TrackLinkObj.IsDeadBody(iRRWaiterOther) && (System.GetTime() - fRRT0 < 12.0 || System.GetTime() < Com.GetSceneFloat("RR_SpeechUntil") + 2.0)) {
			sleep(0.25);
			if (System.GetTime() - fRRT0 < 11.0)
				TrackLinkObj.FaceObject( iRRWaiterOther );
			iRRN = iRRN + 1;
			if (iRRN >= 4) {		// once a second: still facing him? (for the headless test)
				iRRN = 0;
				iRRF = 0;
				if (TrackLinkObj.IsFacingObject(iRRWaiterOther)) {
					iRRF = 1;
				}
				System.print("RRFACE L " # iRRF);
			}
		}
		System.print("RRWAIT listen end");
		SwitchState( DoWork );
	}

"""
LINE = """		if (!TrackLinkObj.IsDeadBody(iRRWaiterOther)) {
			Dialog.SetActorA(%(actor_a)s);
			Dialog.SetActorB(%(actor_b)s);
			iRRF = 0;
			if (TrackLinkObj.IsFacingObject(iRRWaiterOther)) {
				iRRF = 1;
			}
			System.print("RRFACE S " # iRRF);
			System.print("RRSAY %(res)s");
			fRRT = Dialog.ShowText("%(res)s");
			fRRU = System.GetTime() + fRRT;
			Com.SetSceneFloat("RR_SpeechUntil", fRRU);
			Com.SetSceneInt("RR_SubOwner", iRefThis);
			sleep(fRRT);
			sleep(0.2);
		}
"""

DOWORK_ANCHOR = "\t\tSleep( System.Random()*3+2 );\n\t}\n\n\tstate DoToilet()"
STATE_ANCHOR = "\tstate DoToilet()"

def patch_text(t):
    nl = "\r\n" if "\r\n" in t else "\n"
    t = t.replace("\r\n", "\n")
    if "RRWaiterChat" in t: return t.replace("\n", nl)
    t = re.sub(r"[ \t]+\n", "\n", t)
    for a in (EVENT_ANCHOR, MEMBER_ANCHOR, START_ANCHOR, DOWORK_ANCHOR, HANDLER_ANCHOR):
        assert t.count(a) == 1, "C1_4_Waiter.sdl not as expected: " + a.strip()[:50]
    t = t.replace(EVENT_ANCHOR, EVENT_NEW + EVENT_ANCHOR)
    t = t.replace(HANDLER_ANCHOR, HANDLER_NEW + HANDLER_ANCHOR)
    t = t.replace(MEMBER_ANCHOR, MEMBER_ANCHOR + MEMBERS)
    t = t.replace(START_ANCHOR, START_ANCHOR + START_NEW)
    c = t.index("Constructor()"); i = t.index("}", c) + 1                     # functions right after the constructor
    t = t[:i] + "\n" + FUNCTION + t[i:]
    t = t.replace(DOWORK_ANCHOR, "\t\tRRWaiterPoll();\n" + DOWORK_ANCHOR)
    # the resource's last letter names the dialog actor that speaks it (DialogScript.cpp: "Unable to locate actor B"
    # for a ...B line with actor B = 0, A2 run): A lines by him as actor A, B lines by the other waiter as actor B. One
    # actor per line (the other slot 0), so ShowText starts no talk / listen loop (rr_free_speech.py)
    lines = "".join(LINE % {"actor_a": "iRRMe" if l.endswith("A") else "0",
                            "actor_b": "iRRWaiterOther" if l.endswith("B") else "0", "res": PFX + l} for l in LINES)
    t = t.replace(STATE_ANCHOR, STATE % {"lines": lines} + STATE_ANCHOR, 1)
    return t.replace("\n", nl)

def patch(read, names):
    return {n: patch_text(read(n).decode("latin-1")).encode("latin-1")
            for n in names if n.lower().endswith("/c1_4_waiter.sdl")}
