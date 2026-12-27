"""Remastered and Restored: C5_2 - the Professor's orders to his clones (switch `clone_orders`).

Shipped voiced lines nothing plays (subtitles in Setup/locale.zip): C5_2/Dialog/Clone/4..7, each the Professor's order
(1P, 3.4-7.9 s: make me proud / that's your wicked brother out there / rid me of that renegade / go snap the intruder's
neck) and the clone's answer (2C, 1.4-3 s). (Clone/1-3 are mostly deprecated subtitles: left out.)
Scientist.sdl ReleaseClones lets a clone into the scan room (cut sequence, door opens and closes), then sends it
MSG_CLONEACTIVATE. Now, for the first four clones, the Professor gives order k and the clone answers (in-world speech,
no dialog camera) between the door closing and the activation; later clones come out silent as before.
"""
import re

PFX = "C5_2/Dialog/Clone/"
FIRST_SET = 4
SETS = 4

FUNCTION = """	// R&R clone_orders: one in-world line by iRRActor (no dialog camera), waits for other in-world speakers (up to 4 s)
	function RRCloneSay(int iRRActor, string sRRLine) {
		float fRRW = 0.0;
		while (System.GetTime() < Com.GetSceneFloat("RR_SpeechUntil") && fRRW < 4.0) {
			sleep(0.25);
			fRRW = fRRW + 0.25;
		}
		if (!Dialog.ResourceExists(sRRLine))
			return;
		Dialog.SetActorA(iRRActor);
		Dialog.SetActorB(0);
		System.print("RRSAY " # sRRLine);
		float fRRT = Dialog.ShowText(sRRLine);
		float fRRU = System.GetTime() + fRRT;
		Com.SetSceneFloat("RR_SpeechUntil", fRRU);
		Com.SetSceneInt("RR_SubOwner", iRefThis);
		sleep(fRRT);
		// the subtitle comes off only if it is still ours (RR_SubOwner, as rr_trespass / rr_free_speech; Antigravity 12-25)
		if (Com.GetSceneInt("RR_SubOwner") == iRefThis) {
			Com.SetSceneInt("RR_SubOwner", 0);
			Dialog.RemoveText();
		}
		sleep(0.3);
	}

"""

ANCHOR = "\t\t\tif(IsScanDoor1AwayFromHitman())\n"
ORDERS = """			// R&R clone_orders: the Professor's order and the clone's answer (first %(n)d clones)
			if (iCurClone < %(n)d) {
				int iRRSet = iCurClone + %(first)d;
				string sRRSet = "%(pfx)s" # iRRSet # "/";
				string sRROrder = sRRSet # "1P";
				string sRRAnswer = sRRSet # "2C";
				int iRRClone = iRefCloneArray[iCurClone];	// script-function arguments must be plain variables
				int iRRMe = iRefThis;
				RRCloneSay(iRRMe, sRROrder);
				RRCloneSay(iRRClone, sRRAnswer);
			}
""" % {"n": SETS, "first": FIRST_SET, "pfx": PFX}

STATE = re.compile(r"\n\t[Ss]tate ")

def patch_text(t):
    nl = "\r\n" if "\r\n" in t else "\n"
    t = t.replace("\r\n", "\n")
    if "RRCloneSay" in t: return t.replace("\n", nl)
    assert t.count(ANCHOR) == 1, "Scientist.sdl ReleaseClones not as expected"
    m = STATE.search(t); assert m, "Scientist.sdl: no state"
    t = t[:m.start() + 1] + FUNCTION + t[m.start() + 1:]          # functions before the first state (one-pass compiler)
    t = t.replace(ANCHOR, ORDERS + ANCHOR)
    return t.replace("\n", nl)

def patch(tag, read, names):
    if tag != "C5_2": return {}
    return {n: patch_text(read(n).decode("latin-1")).encode("latin-1")
            for n in names if n.lower().endswith("/scientist.sdl")}
