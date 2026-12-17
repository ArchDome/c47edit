"""Remastered and Restored: 47's cut combat one-liners (switches `hitman_oneliners`, `hitman_pain_voice`).

The game ships 47's voiced quips that nothing plays (subtitles in Setup/locale.zip, voice in English.bin):
  AllLevels/Hitman/OnelineFight/1H-18H        taunts during a fight (1.3-3.2 s)
  AllLevels/Hitman/OnelineAfterFight/1H-22H   remarks after a kill (1.3-4 s)
  AllLevels/Hitman/Shot/1H-6H, wound/1H-6H    pain grunts (0.4-0.8 s, subtitle "Arrghh!")
gsc.dll has Dialog.OneLiner(text) for 47's own voice-over lines (shipped uses: C2_1 HitmanStartDialog.sdl,
C3_1 C3_1_IntroSequence.sdl, C2_2 Enemy.sdl's combat call-outs); no script or DLL names these folders.

This patches the shared Guard.sdl (the same file in every level) and so every guard script that includes it:
  - fight: state AttackTarget (a guard starts attacking; it already plays the guard's own "*Attack*" bark) ->
    if the target is 47: 25 % chance of an OnelineFight line.
  - kill: a new SE_ProjectileHit case in Guard's main handler lets the inherited handler (being.sdl) apply the
    damage first, then: the guard was engaged (iStatus 1) before the hit, has no hitpoints left now, and the hit's
    owner is 47 -> 50 % chance of an OnelineAfterFight line (once per guard). Not OnDead(): level scripts override it.
  - pain (hitman_pain_voice, off by default: the engine may already play a hero pain sound): Guard's HitObject
    feedback (the guard's own shot hit something) with the object = 47 -> 40 % chance of a Shot / wound grunt, at
    most one every 4 s.
  Quips share one level-wide cooldown (scene float RR_QuipNext, 40-80 s; grunts RR_PainNext, 2-4 s) and never start while another in-world
  line is running (RR_SpeechUntil); afterwards RR_SpeechUntil is pushed ~3 s on so guards don't talk over 47.
Needs the raised script size limit (every guard script grows by ~1 KB).
"""
import os, re

MEMBERS = """
	// R&R: 47's cut combat one-liners
	bool       bRRQuipFighting = false;
	bool       bRRQuipDone = false;
"""

FUNCTION = """
	// R&R: 47's cut combat one-liners - one line of AllLevels/Hitman/<set>/<1..n>H, level-wide cooldown
	function RRQuip(string sRRSet, float fRRCount, float fRRChance, float fRRCool, string sRRKey) {
		float fRRNow = System.GetTime();
		if (fRRNow < Com.GetSceneFloat(sRRKey))
			return;
		if (fRRNow < Com.GetSceneFloat("RR_SpeechUntil"))
			return;
		if (System.random() > fRRChance)
			return;
		int iRRNum = System.random() * fRRCount;
		iRRNum = iRRNum + 1;
		string sRRQuip = "AllLevels/Hitman/" # sRRSet # "/" # iRRNum # "H";
		if (!Dialog.ResourceExists(sRRQuip))
			return;
		float fRRNext = fRRNow + fRRCool + System.random() * fRRCool;
		Com.SetSceneFloat(sRRKey, fRRNext);
		// a quip (not a grunt) holds other in-world speakers back a moment
		if (fRRCool > 10.0) {
			float fRRBusy = fRRNow + 3.0;
			Com.SetSceneFloat("RR_SpeechUntil", fRRBusy);
		}
		System.print("RRSAY " # sRRQuip);
		Dialog.OneLiner(sRRQuip);
	}
"""

# (set, count, chance, cooldown base s: the next quip waits base..2*base)
FIGHT = 'RRQuip("OnelineFight", 18.0, 0.25, 40.0, "RR_QuipNext");'
AFTER = 'RRQuip("OnelineAfterFight", 22.0, 0.5, 40.0, "RR_QuipNext");'
PAIN_SHOT = 'RRQuip("Shot", 6.0, 0.4, 2.0, "RR_PainNext");'
PAIN_WOUND = 'RRQuip("wound", 6.0, 0.4, 2.0, "RR_PainNext");'

ATTACK_ANCHOR = "\t\tOnAttackTargetPlaySound();\n"
ATTACK_NEW = ATTACK_ANCHOR + "\t\tif (iRefTarget == iRefHitman) {\n\t\t\t" + FIGHT + "\n\t\t}\n"

KILL_CASE = """		// R&R: 47's after-fight one-liner (the inherited handler applies the hit first)
		SE_ProjectileHit: {
			bRRQuipFighting = false;
			if (iStatus == 1) {
				bRRQuipFighting = true;
			}
			InheritedHandler();
			if (bRRQuipFighting && !bRRQuipDone) {
				if (iHitPoints <= 0) {
					System.print("RRQUIPKILL " # ev.owner # " " # iRefHitman);
					if (ev.owner == iRefHitman) {
						bRRQuipDone = true;
						""" + AFTER + """
					}
				}
			}
		}
"""

HITOBJ_ANCHOR = "\t\tHitObject: {\n\t\t\tHandler {\n"
PAIN = """				// R&R: 47's pain grunts when this guard's shot hits him
				if (ev.iRefObject == iRefHitman) {
					if (System.random() < 0.5) {
						%s
					} else {
						%s
					}
				}
""" % (PAIN_SHOT, PAIN_WOUND)

MAIN_HANDLER = re.compile(r"\n\t[Hh]andle[Ee]vent\s*\(\s*[Ii]n[Ee]vent\s+ev\s*\)\s*\{\n")

def _after_constructor(t):
    c = t.index("constructor()"); i = t.index("{", c); depth = 0
    for j in range(i, len(t)):
        if t[j] == "{": depth += 1
        elif t[j] == "}":
            depth -= 1
            if depth == 0: return j + 1
    raise ValueError("constructor")

def patch_guard(t, pain=False):
    """Guard.sdl text -> patched text."""
    nl = "\r\n" if "\r\n" in t else "\n"
    t = t.replace("\r\n", "\n")
    if "function RRQuip(" in t: return t.replace("\n", nl)
    a = re.search(r"\n\tint\s+rDeadBody;[^\n]*\n", t); assert a, "rDeadBody member"
    t = t[:a.end()] + MEMBERS + t[a.end():]
    k = _after_constructor(t)
    t = t[:k] + FUNCTION + t[k:]
    assert t.count(ATTACK_ANCHOR) == 1, "AttackTarget's OnAttackTargetPlaySound()"
    t = t.replace(ATTACK_ANCHOR, ATTACK_NEW)
    hs = list(MAIN_HANDLER.finditer(t)); assert hs, "Guard main handleEvent"
    t = t[:hs[-1].end()] + KILL_CASE + t[hs[-1].end():]
    if pain:
        assert t.count(HITOBJ_ANCHOR) == 1, "Guard HitObject handler"
        t = t.replace(HITOBJ_ANCHOR, HITOBJ_ANCHOR + PAIN)
    return t.replace("\n", nl)

def patch(tag, read, names, pain=False):
    """read(member) -> bytes (current content). Returns {member: bytes} for every level's Guard.sdl (its includers
    are recompiled by build_mod.replace_scripts)."""
    out = {}
    for n in names:
        if os.path.basename(n).lower() == "guard.sdl":
            out[n] = patch_guard(read(n).decode("latin-1"), pain).encode("latin-1")
    return out
