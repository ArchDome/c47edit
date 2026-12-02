"""Remastered and Restored: 47 talks to the guard dogs (switch `dog_lines`).

C2_1/Dialog/Dogs/1/1H-3H are 47's voiced lines to a dog going for him (trying to calm it, telling it to get down,
asking what he ever did to it; subtitles in Setup/locale.zip; 4H's subtitle is deprecated: left out). No script plays
them. The shared GuardDog.sdl (every level with Dobermans) calls OnBiteHitman() as a dog lunges at 47 (state
BiteHitman); right after it, RRDogLine() now says one of the three lines through Dialog.OneLiner (47's own voice-over
route) - 50 %, at most one every 20-40 s level-wide (scene float RR_DogNext), not over another in-world line.
"""
import re

PFX = "C2_1/Dialog/Dogs/1/"

FUNCTION = """
	// R&R dog_lines: 47's cut lines to a dog that goes for him
	function RRDogLine() {
		float fRRNow = System.GetTime();
		if (fRRNow < Com.GetSceneFloat("RR_DogNext"))
			return;
		if (fRRNow < Com.GetSceneFloat("RR_SpeechUntil"))
			return;
		if (System.random() > 0.5)
			return;
		int iRRNum = System.random() * 3.0;
		iRRNum = iRRNum + 1;
		string sRRDog = "%(pfx)s" # iRRNum # "H";
		if (!Dialog.ResourceExists(sRRDog))
			return;
		float fRRNext = fRRNow + 20.0 + System.random() * 20.0;
		Com.SetSceneFloat("RR_DogNext", fRRNext);
		float fRRBusy = fRRNow + 3.0;
		Com.SetSceneFloat("RR_SpeechUntil", fRRBusy);
		System.print("RRSAY " # sRRDog);
		Dialog.OneLiner(sRRDog);
	}
""" % {"pfx": PFX}

FUNC_ANCHOR = "\tfunction HitByWeapon() {\n"
CALL_ANCHOR = "\t\tOnBiteHitman();\n"

def patch_text(t):
    nl = "\r\n" if "\r\n" in t else "\n"
    t = t.replace("\r\n", "\n")
    if "RRDogLine" in t: return t.replace("\n", nl)
    t = re.sub(r"[ \t]+\n", "\n", t)
    assert t.count(FUNC_ANCHOR) == 1 and t.count(CALL_ANCHOR) == 1, "GuardDog.sdl not as expected"
    t = t.replace(FUNC_ANCHOR, FUNCTION.lstrip("\n") + "\n" + FUNC_ANCHOR)
    t = t.replace(CALL_ANCHOR, CALL_ANCHOR + "\t\tRRDogLine();\n")
    return t.replace("\n", nl)

def patch(tag, read, names):
    return {n: patch_text(read(n).decode("latin-1")).encode("latin-1")
            for n in names if n.lower().endswith("/guarddog.sdl")}
