"""Remastered and Restored: C1_4 - the two waiters' cut gossip about the American in the basement (switch `waiter_chat`).

Shipped voiced lines nothing plays (subtitles in Setup/locale.zip): C1_4/Dialogs_1/Waiter/WaiterWaiter/1A-5A, two
waiters joking that Tzun is using the captured American (the CIA agent in the basement) as a punching bag. C1_4 has
exactly two waiters (AsianWaiter_Yellow, AsianWaiter_Green), both running C1_4_Waiter.sdl.

Each waiter registers its ref at start (scene ints RR_WaiterA / RR_WaiterB). Between two jobs in DoWork a waiter checks:
the chat has not played yet (scene int RR_WaiterChat), 47 does not know about the agent yet (HitmanKnowsOfCIA, set by
the bartender's dialog), the other waiter is alive and within 4 m, 47 is within 10 m (someone to overhear it). Then he
stops, faces the other one and the 5 lines play in-world (A lines by him, B lines with the other waiter as the dialog
actor; no dialog camera, 47 keeps control), once per mission; then both carry on.
"""
import re

PFX = "C1_4/Dialogs_1/Waiter/WaiterWaiter/"
LINES = ["1A", "2B", "3A", "4B", "5A"]

MEMBER_ANCHOR = "\tbool\tbDialogMode;\n"
MEMBERS = "\tint\t\tiRRWaiterOther = 0;\t// R&R waiter_chat: the other waiter\n"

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

STATE = """	// R&R waiter_chat: the gossip, in-world
	state RRWaiterChat()
	{
		int iRRMe = TrackLinkObj.Ref();
		float fRRT;
		float fRRU;
		TrackLinkObj.StopMoving();
		TrackLinkObj.FaceObject( iRRWaiterOther );
%(lines)s		Dialog.RemoveText();
		SwitchState( DoWork );
	}

"""
LINE = """		if (!TrackLinkObj.IsDeadBody(iRRWaiterOther)) {
			Dialog.SetActorA(%(actor)s);
			Dialog.SetActorB(0);
			System.print("RRSAY %(res)s");
			fRRT = Dialog.ShowText("%(res)s");
			fRRU = System.GetTime() + fRRT;
			Com.SetSceneFloat("RR_SpeechUntil", fRRU);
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
    for a in (MEMBER_ANCHOR, START_ANCHOR, DOWORK_ANCHOR):
        assert t.count(a) == 1, "C1_4_Waiter.sdl not as expected: " + a.strip()[:50]
    t = t.replace(MEMBER_ANCHOR, MEMBER_ANCHOR + MEMBERS)
    t = t.replace(START_ANCHOR, START_ANCHOR + START_NEW)
    c = t.index("Constructor()"); i = t.index("}", c) + 1                     # functions right after the constructor
    t = t[:i] + "\n" + FUNCTION + t[i:]
    t = t.replace(DOWORK_ANCHOR, "\t\tRRWaiterPoll();\n" + DOWORK_ANCHOR)
    lines = "".join(LINE % {"actor": "iRRMe" if l.endswith("A") else "iRRWaiterOther", "res": PFX + l} for l in LINES)
    t = t.replace(STATE_ANCHOR, STATE % {"lines": lines} + STATE_ANCHOR, 1)
    return t.replace("\n", nl)

def patch(read, names):
    return {n: patch_text(read(n).decode("latin-1")).encode("latin-1")
            for n in names if n.lower().endswith("/c1_4_waiter.sdl")}
