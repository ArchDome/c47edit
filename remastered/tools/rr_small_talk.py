"""Remastered and Restored: cut guard small talk.

The game ships voiced guard barks that no script ever plays (Sounds/Speech has them for the Chinese, European and
South American guard voices): Provocation ("Nice haircut Kojak!", "Nice suit stud... is it bulletproof?"),
Repel ("Don't stand so close to me!") and GoAway ("Move it buddy!").

This adds them to the shared Guard.sdl of a level:
  - RRBarkPoll() runs when a relaxed guard hears 47's footsteps (Guard.sdl main Msg_Sound handler), idles
    (RelaxedLookout_var, only a few loops after each Guard state start), steps through a patrol animation (every
    PlayAnimWait("Patrol_Relaxed...") statement in guard scripts) or walks to the next waypoint inside a Guard /
    Patrol* state (WalkToRefLocationWait statements there; not in alert / warning states).
  - If 47 is visible and has stayed within 2.5 m for 3 s (so a guarded doorway gets its warning, not banter): Repel / GoAway when he is closer than 1.4 m, otherwise Provocation if he is
    in his own suit (the lines are about his suit, tie and head). Disguised and not too close: nothing.
  - Not while the guard is alerted / attacking (iStatus), during trespass warnings or escorts, while 47 changes
    clothes or drags a body. Only real guard outfits (no tribesmen, animals or named characters).
  - Each guard waits 45-90 s between remarks; 15 s between any two remarks in the level; waits for other
    in-world lines (scene float RR_SpeechUntil).
  - RRBark state: the guard stops, looks at 47, says the line (in-world, no dialog camera), then resumes his
    Guard state.
Needs the raised script size limit (every guard script grows by ~1.5 KB).
"""
import os, re

VOICE = {"C1": "GuardsChinese", "C2": "GuardsEuropeans", "C3": "GuardsEuropeans",
         "C4": "GuardsSouthAmerican", "C5": "GuardsEuropeans"}

# guard outfits that bark (substrings of the guard's own suit name, see AllLevels/Info/FoundDeadDress)
OUTFITS = ["Bodyguard", "RedDragon", "BlueLotus", "TriadSoldier", "Columbian", "DutchGang", "Harbour",
           "Terrorist", "Hotel_Guard", "Police", "SWAT", "Sanitarium"]

MEMBERS = """
	// R&R: guard small talk (cut Provocation / Repel / GoAway lines)
	float      fRRBarkNext = 0.0;
	float      fRRNearSince = 0.0;
	string     sRRBark;
"""

FUNCTION = """
	// R&R: guard small talk - a relaxed guard remarks on 47 when he comes close
	function RRBarkPoll() {
		if (iStatus != 0 || !bHitmanVisible)
			return;
		float fRRNow = System.GetTime();
		if (fRRNow < fRRBarkNext)
			return;
		if (fRRNow < Com.GetSceneFloat("RR_BarkNext"))
			return;
		if (fRRNow < Com.GetSceneFloat("RR_SpeechUntil"))
			return;
		if (Com.GetSceneInt("HitmanNotAllowedHere") || Com.GetSceneInt("RR_Escorter"))
			return;
		bool bRROutfit = %(outfits)s;
		if (!bRROutfit)
			return;
		// the barks are male voices only (no female guard set in Sounds/Speech): C1_4's female bodyguards
		// (suit AsianBodyguard_Female) keep quiet (playtest 007)
		if (sGuardDress.contains("Female"))
			return;
		float fRRDist = TrackLinkObj.GetDistanceToObject(iRefHitman);
		if (fRRDist > 2.5)
		{
			fRRNearSince = 0.0;
			return;
		}
		// only when 47 lingers (3 s): walking into a guarded doorway gets the door warning, not banter
		if (fRRNearSince == 0.0)
			fRRNearSince = fRRNow;
		if (fRRNow - fRRNearSince < 3.0)
			return;
		if (TrackLinkObj.IsChangingClothes(iRefHitman) || TrackLinkObj.IsDraggingBody(iRefHitman))
			return;
		int iRRLine;
		int iRRNum;
		if (fRRDist < 1.4)
		{
			iRRLine = System.random() * 14.0;
			if (iRRLine < 9)
			{
				iRRNum = iRRLine + 1;
				sRRBark = "AllLevels/%(voice)s/Repel/" # iRRNum # "G";
			}
			else
			{
				iRRNum = iRRLine - 8;
				sRRBark = "AllLevels/%(voice)s/GoAway/" # iRRNum # "G";
			}
		}
		else
		{
			string sRRSuit = TrackLinkObj.GetSuit(iRefHitman);
			if (sRRSuit != "Hero")
				return;
			iRRLine = System.random() * 6.0;
			iRRNum = iRRLine + 1;
			sRRBark = "AllLevels/%(voice)s/Provocation/" # iRRNum # "G";
		}
		fRRBarkNext = fRRNow + 45.0 + System.random() * 45.0;
		float fRRGap = fRRNow + 15.0;
		Com.SetSceneFloat("RR_BarkNext", fRRGap);
		switchAbsDerivedState(RRBark);
	}
"""

STATE = """	// R&R: guard small talk - stop, look at 47, say the line in-world, carry on
	state RRBark() {
		StopPath();
		TrackLinkObj.LookAt(iRefHitman);
		// one voice at a time (up to 6 s: a bark is not worth a long wait)
		float fRRW = 0.0;
		while (System.GetTime() < Com.GetSceneFloat("RR_SpeechUntil") && fRRW < 6.0) {
			sleep(0.25);
			fRRW = fRRW + 0.25;
		}
		// the dialog actor is global: set it right before the line, after any wait
		Dialog.SetActorA(TrackLinkObj.Ref());
		Dialog.SetActorB(0);       // no second actor: ShowText would start a talk loop on him (rr_free_speech.py)
		System.print("RRSAY " # sRRBark);
		float fRRT = Dialog.ShowText(sRRBark);
		float fRRU = System.GetTime() + fRRT;
		Com.SetSceneFloat("RR_SpeechUntil", fRRU);
		Com.SetSceneInt("RR_SubOwner", iRefThis);
		sleep(fRRT);
		float fRRHold = 0.0;      // the subtitle stays a moment past the voice line (not once his hooks took it off)
		while (fRRHold < 1.5 && Com.GetSceneInt("RR_SubOwner") == iRefThis) {
			sleep(0.25);
			fRRHold = fRRHold + 0.25;
		}
		if (Com.GetSceneInt("RR_SubOwner") == iRefThis) {
			Com.SetSceneInt("RR_SubOwner", 0);
			Dialog.RemoveText();
		}
		TrackLinkObj.LookAt(0);
		switchAbsDerivedState(Guard);
	}

"""

PATROL = re.compile(r'^([ \t]*)(PlayAnimWait\(\s*"Patrol_Relaxed[^"]*"\s*\);)', re.M)
MAIN_HANDLER = re.compile(r"\n\t[Hh]andle[Ee]vent\s*\(\s*[Ii]n[Ee]vent\s+ev\s*\)")

def _prev_code_line(text, pos):
    """The last non-blank, non-comment line before pos (stripped)."""
    for line in reversed(text[:pos].splitlines()):
        s = line.split("//")[0].strip()
        if s: return s
    return ""

def hook_patrols(text):
    """Put RRBarkPoll(); before each patrol-animation statement that stands on its own line. Returns (text, n)."""
    out = []; last = 0; n = 0
    for m in PATROL.finditer(text):
        prev = _prev_code_line(text, m.start())
        if not prev.endswith((";", "{", "}")):        # e.g. after "if (x)" without braces: leave alone
            continue
        out.append(text[last:m.start()]); out.append(m.group(1) + "RRBarkPoll(); " + m.group(2)); last = m.end(); n += 1
    out.append(text[last:])
    return "".join(out), n

WALK = re.compile(r'^([ \t]*)(WalkToRefLocationWait\([^;\n]*\);)', re.M)
STATE_HEAD = re.compile(r'\bstate\s+(Guard|Patrol\w*)\s*\(\s*\)\s*\{')

def hook_waypoints(text):
    """RRBarkPoll(); before WalkToRefLocationWait statements inside Guard / Patrol* states. Returns (text, n)."""
    spans = []
    for m in STATE_HEAD.finditer(text):
        i = m.end() - 1; depth = 0
        for j in range(i, len(text)):
            if text[j] == "{": depth += 1
            elif text[j] == "}":
                depth -= 1
                if depth == 0: spans.append((i, j)); break
    out = []; last = 0; n = 0
    for m in WALK.finditer(text):
        if not any(a < m.start() < b for a, b in spans): continue
        if not _prev_code_line(text, m.start()).endswith((";", "{", "}")): continue
        out.append(text[last:m.start()]); out.append(m.group(1) + "RRBarkPoll(); " + m.group(2)); last = m.end(); n += 1
    out.append(text[last:])
    return "".join(out), n

def patch_guard(text, voice):
    """Add members, RRBarkPoll, RRBark and the idle hook to Guard.sdl."""
    nl = "\r\n" if "\r\n" in text else "\n"
    fix = lambda s: s.replace("\n", nl)
    a = re.search(r"\n\tint\s+rDeadBody;[^\n]*\n", text); assert a, "rDeadBody member"
    text = text[:a.end()] + fix(MEMBERS) + text[a.end():]
    c = text.index("constructor()"); i = text.index("{", c); depth = 0
    for j in range(i, len(text)):
        if text[j] == "{": depth += 1
        elif text[j] == "}":
            depth -= 1
            if depth == 0: break
    outfits = " || ".join('sGuardDress.contains("%s")' % o for o in OUTFITS)
    text = text[:j + 1] + fix(FUNCTION % {"voice": voice, "outfits": outfits}) + text[j + 1:]
    r = re.search(r"function RelaxedLookout_var\(\)\s*\{", text); assert r, "RelaxedLookout_var"
    text = text[:r.end()] + nl + "\t\tRRBarkPoll();" + text[r.end():]
    hs = list(MAIN_HANDLER.finditer(text)); assert hs, "Guard handleEvent"
    k = hs[-1].start() + 1
    text = text[:k] + fix(STATE) + text[k:]
    # 47's footsteps (main handler only: the last FOOTSTEP case in the file)
    # (case 4 = footstep in Msg_Sound; older Guard.sdl versions have no //FOOTSTEP comment)
    h = list(MAIN_HANDLER.finditer(text))[-1].start()
    f = list(re.finditer(r"case 4:\s*\{[^\n]*\n", text[h:])); assert f, "footstep case"
    e = h + f[-1].end()
    return text[:e] + fix("\t\t\t\t\t\t\t\tif (ev.rOwner == iRefHitman) { RRBarkPoll(); }\n") + text[e:]

def patch(tag, read, names):
    """read(member) -> bytes (current content), names = zip members. Returns {member: bytes} or {} if no voice."""
    voice = VOICE.get(tag[:2])
    if not voice: return {}
    sdl = [n for n in names if n.lower().endswith(".sdl")]
    guard = [n for n in sdl if os.path.basename(n).lower() == "guard.sdl"]
    if not guard: return {}
    inc = {}
    for n in sdl:
        t = read(n).decode("latin-1")
        inc[os.path.basename(n).lower()] = [os.path.basename(m.replace(chr(92), "/")).lower() for m in re.findall(r'#include\s+"([^"]+)"', t)]
    def is_guard(b, seen=()):
        return b == "guard.sdl" or any(is_guard(i, seen + (b,)) for i in inc.get(b, []) if i not in seen)
    out = {}
    for n in sdl:
        b = os.path.basename(n).lower()
        if not is_guard(b): continue
        t = read(n).decode("latin-1")
        if b == "guard.sdl": t = patch_guard(t, voice)
        t, k = hook_patrols(t)
        t, k2 = hook_waypoints(t)
        if b == "guard.sdl" or k or k2: out[n] = t.encode("latin-1")
    return out
