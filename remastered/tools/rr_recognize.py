"""Remastered and Restored: a guard who "recognises" 47 in his own outfit attacks him (switch `suspicion`, every
mission; needs script_size_limit like the other guard patches; c47menu suspicion.rs recog()).

Stock: a guard in the same outfit as 47's disguise never reacts to the sight of him (Guard.sdl ValidateAttackForGuard
only attacks an armed 47, a body, ...). Contracts' guards do: examined long enough (Hint_Recognized) they turn hostile
(tasks/notes/re-contracts-disguise.md). The plugin's disguise meter (suspicion.rs) fills the same way; when it is full
it sets scene int RR_Recognized = 1 as that guard's sight of 47 goes through. ValidateAttackForGuard (shared by every
guard script, called from ObjectVisible) reads it, clears it and returns 47 as the target: ValidateAttack makes him the
target and the guard attacks. ("RRRECOG attack" in the log.) The plugin clears a flag nobody took within 2 s.
GSC: plain nested ifs (&& evaluates every operand).
"""
import os

ANCHOR = "\t\tstring curdress = TrackLinkObj.GetSuit(rObject);\n\t\tif (TrackLinkObj.IsObjectArmed(rObject) && !IsPriorityDress(curdress)) {\n"
NEW = """		// R&R recognised (rr_recognize.py): the plugin's disguise meter is full for this guard
		if (rObject == iRefHitman) {
			if (Com.GetSceneInt("RR_Recognized")) {
				Com.SetSceneInt("RR_Recognized", 0);
				System.print("RRRECOG attack");
				return rObject;
			}
		}
"""

def patch_guard(text):
    nl = "\r\n" if "\r\n" in text else "\n"
    t = text.replace("\r\n", "\n")
    if t.count(ANCHOR) != 1: return None
    return t.replace(ANCHOR, NEW + ANCHOR).replace("\n", nl)

def patch(tag, read, names):
    """read(member) -> bytes (current content). Returns {Guard.sdl member: bytes} (none where the anchor is missing)."""
    out = {}
    for n in names:
        if os.path.basename(n).lower() == "guard.sdl":
            t = read(n).decode("latin-1")
            if "RRRECOG" in t: continue
            r = patch_guard(t)
            if r: out[n] = r.encode("latin-1")
    return out
