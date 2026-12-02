"""Remastered and Restored: C4 - the Colombian soldiers' cut Spanish combat curses (switch `guard_curses`).

C4_1/Dialog/Guard/5/1G-12G are short voiced Spanish curses and shouts (1-1.8 s, subtitles in Setup/locale.zip) that no
script plays. The speech resources are global (English.bin), so every C4 level can use them. Guard.sdl's
OnAttackTargetPlaySound() (called as a guard starts attacking) plays the sound bank's "*Attack*" bark; in C4_1-C4_3,
for guards in a Colombian outfit, it now plays one of the curses instead (35 %, level-wide cooldown 8-16 s, not over
another in-world line), through Dialog.OneLiner like C2_2's Enemy.sdl combat call-outs (a voice line with its subtitle,
cleared by the engine).
"""
import re

LEVELS = ("C4_1", "C4_2", "C4_3")
PFX = "C4_1/Dialog/Guard/5/"
COUNT = 12

OLD = """	function OnAttackTargetPlaySound() {
		if (!Mute) {
			TrackLinkObj.PlaySound("*Attack*");
		}
	}
"""
NEW = """	function OnAttackTargetPlaySound() {
		if (!Mute) {
			if (!RRCurse()) {
				TrackLinkObj.PlaySound("*Attack*");
			}
		}
	}
"""
FUNCTION = """
	// R&R guard_curses: a Colombian soldier's cut Spanish curse instead of the attack bark now and then. Returns 1 if said.
	function int RRCurse() {
		if (!sGuardDress.contains("Columbian"))
			return 0;
		float fRRNow = System.GetTime();
		if (fRRNow < Com.GetSceneFloat("RR_CurseNext"))
			return 0;
		if (fRRNow < Com.GetSceneFloat("RR_SpeechUntil"))
			return 0;
		if (System.random() > 0.35)
			return 0;
		int iRRNum = System.random() * %(n)d.0;
		iRRNum = iRRNum + 1;
		string sRRCurse = "%(pfx)s" # iRRNum # "G";
		if (!Dialog.ResourceExists(sRRCurse))
			return 0;
		float fRRNext = fRRNow + 8.0 + System.random() * 8.0;
		Com.SetSceneFloat("RR_CurseNext", fRRNext);
		System.print("RRSAY " # sRRCurse);
		Dialog.OneLiner(sRRCurse);
		return 1;
	}
""" % {"n": COUNT, "pfx": PFX}

def _after_constructor(t):
    c = t.index("constructor()"); i = t.index("{", c); depth = 0
    for j in range(i, len(t)):
        if t[j] == "{": depth += 1
        elif t[j] == "}":
            depth -= 1
            if depth == 0: return j + 1
    raise ValueError("constructor")

def patch_guard(t):
    nl = "\r\n" if "\r\n" in t else "\n"
    t = t.replace("\r\n", "\n")
    if "RRCurse" in t: return t.replace("\n", nl)
    assert t.count(OLD) == 1, "Guard.sdl OnAttackTargetPlaySound not as expected"
    k = _after_constructor(t)
    t = t[:k] + FUNCTION + t[k:]
    return t.replace(OLD, NEW).replace("\n", nl)

def patch(tag, read, names):
    if tag not in LEVELS: return {}
    return {n: patch_guard(read(n).decode("latin-1")).encode("latin-1")
            for n in names if n.lower().endswith("/guard.sdl")}
