"""Remastered and Restored: C1_4 - Tzun's poisoned-soup cut sequence gets its cut voice lines (switch
`poison_cut_voice`, needs `tzun_warnings`: it patches that feature's Tzun script).

The game ships two voiced lines for the cut sequence where 47, dressed as a waiter, serves the poisoned soup:
C1_4/Dialogs_1/ZunPoisonCut/1/1L (Lee Hong likes the look of the soup, ~2.5 s) and /2Z (Tzun insists on tasting it
first, then chokes and tells his master to run, ~11.5 s). Subtitles are in Setup/locale.zip; nothing plays them.
The cut sequence itself (CutScenes/C1_HongKong/C1_4_PoisonZun.zip in C1_4's Pack.SPK: CutSequenceList with 36
ZLIST_CutSequenceSound entries = foley from the level's sound bank) has no speech channel, so it runs mute.

Tzun's state PlayCutSeq_PoisonZun did WaitForNifEvent(CutSequence_End, start the cut sequence). Now it starts the
cut sequence without waiting and waits for CutSequence_End through a state-level handler that sets a flag (no event
can be missed while the state sleeps).

The lines can't come from Tzun: an actor of a running cut sequence has his script frozen (2026-12-03 in game: his
sleep(1.0) after the start returned only when the 27.1 s cut sequence ended, so both lines were skipped, while other
guards went on talking). So Tzun raises scene int RR_PoisonCut = 1 (+ RR_PoisonT0 = start time) before the start
and 2 at the end, and a guard who is not in the cut sequence says the lines (in-world ShowText, no dialog actors: the
voice is not positional, the cut sequence animates Lee Hong and Tzun): RRPoisonPoll() runs at rr_small_talk's idle /
patrol hooks (RRBarkPoll, like rr_guard_chat - needs guard_small_talk); the first guard to see RR_PoisonCut = 1 claims
RR_PoisonHost, re-checks the claim 0.3 s later (if two claimed in one frame, the last writer keeps it) and speaks:
1L at DELAY1 s after the start, 2Z GAP s after it, nothing more once RR_PoisonCut = 2. Then he goes back to Guard.
Everything after the cut sequence (Lee Hong to his HQ, alarm, 47's gun, Tzun killed) is unchanged; if Tzun's line is
still running when the cut sequence ends, Tzun waits for it (RR_SpeechUntil, at most HOLD s) before that.

DELAY1 / GAP: the cut sequence is 27.1 s (measured); 1L ~2.5 s and 2Z ~11.5 s fit with room to spare.
"""
MEMBER = "Scripts/C1_HongKong/C1_4_Zun.sdl"
PREFIX = "C1_4/Dialogs_1/ZunPoisonCut/1/"
LINES = ["1L", "2Z"]

DELAY1 = 1.0      # s from the cut sequence's start to Lee Hong's line
GAP = 0.3         # s between the two lines
HOLD = 4.0        # s Tzun may finish his line after the cut sequence ends
TIMEOUT = 60.0    # s: never wait longer than this for CutSequence_End

OLD = 'WaitForNifEvent(CutSequence_End,GeomObj.SendCommand_i( rCutSeq, "CutSequence_Start",r ));'
STATE_HEAD = "state PlayCutSeq_PoisonZun()"
MEMBER_ANCHOR = "\tbool\tbZunInfoShown = false;\n"

MEMBERS = "\tbool\tbRRCutEnd = false;\t\t\t// R&R poison_cut_voice: CutSequence_End seen\n"

DECL = """		float	fRRCutT0;
		float	fRRCutT;
		float	fRRCutUntil;
		float	fRRCutHold;
"""

NEW = ("""// R&R poison_cut_voice: the cut sequence has no speech channel and freezes Tzun's script while it runs - start
		// it without waiting, let a guard say its cut lines (RR_PoisonCut, rr_poison_cut.GUARD_STATE), wait for
		// CutSequence_End (state handler below sets bRRCutEnd)
		bRRCutEnd = false;
		fRRCutT0 = System.GetTime();
		Com.SetSceneInt("RR_PoisonHost", 0);
		Com.SetSceneFloat("RR_PoisonT0", fRRCutT0);
		Com.SetSceneInt("RR_PoisonCut", 1);
		GeomObj.SendCommand_i( rCutSeq, "CutSequence_Start", r );
		System.print("RRCUT start");
		while (!bRRCutEnd && System.GetTime() - fRRCutT0 < %(to).1f) {
			sleep(0.1);
		}
		Com.SetSceneInt("RR_PoisonCut", 2);
		fRRCutT = System.GetTime() - fRRCutT0;
		System.print("RRCUT end " # fRRCutT);
		fRRCutHold = System.GetTime() + %(hold).1f;
		fRRCutUntil = Com.GetSceneFloat("RR_SpeechUntil");
		while (System.GetTime() < fRRCutUntil && System.GetTime() < fRRCutHold) {
			sleep(0.1);
		}
		if (Com.GetSceneInt("RR_PoisonHost") != 0) {
			if (Com.GetSceneInt("RR_SubOwner") == Com.GetSceneInt("RR_PoisonHost")) {
				Com.SetSceneInt("RR_SubOwner", 0);
				Dialog.RemoveText();
			}
		}""") % {"to": TIMEOUT, "hold": HOLD}

def _line(res):
    # one in-world line by the host guard; stops waiting early when the cut sequence ends
    return """		if (Com.GetSceneInt("RR_PoisonCut") == 1) {
			Dialog.SetActorA(0);
			Dialog.SetActorB(0);
			System.print("RRSAY %(res)s");
			fRRT = Dialog.ShowText("%(res)s");
			fRRU = System.GetTime() + fRRT;
			Com.SetSceneFloat("RR_SpeechUntil", fRRU);
			Com.SetSceneInt("RR_SubOwner", iRefThis);
			while (System.GetTime() < fRRU && Com.GetSceneInt("RR_PoisonCut") == 1) {
				sleep(0.1);
			}
		}
""" % {"res": res}

GUARD_FUNCTION = """
	// R&R poison_cut_voice: say the poisoned-soup cut sequence's lines for Tzun (frozen in it)
	function RRPoisonPoll() {
		if (Com.GetSceneInt("RR_PoisonCut") != 1)
			return;
		if (Com.GetSceneInt("RR_PoisonHost") != 0)
			return;
		Com.SetSceneInt("RR_PoisonHost", iRefThis);
		switchAbsDerivedState(RRPoisonVoice);
	}
"""
GUARD_STATE = ("""	// R&R poison_cut_voice: the cut sequence's two lines, in-world
	state RRPoisonVoice() {
		float fRRT;
		float fRRU;
		float fRRT0 = Com.GetSceneFloat("RR_PoisonT0");
		StopPath();
		sleep(0.3);
		if (Com.GetSceneInt("RR_PoisonHost") != iRefThis) {
			switchAbsDerivedState(Guard);
		}
		while (Com.GetSceneInt("RR_PoisonCut") == 1 && System.GetTime() - fRRT0 < %(d1).1f) {
			sleep(0.1);
		}
""" + _line(PREFIX + LINES[0]) + """		if (Com.GetSceneInt("RR_PoisonCut") == 1) {
			sleep(%(gap).1f);
		}
""" + _line(PREFIX + LINES[1]) + """		switchAbsDerivedState(Guard);
	}
""") % {"d1": DELAY1, "gap": GAP}

HANDLER = """
		handleEvent(InEvent ev)
		{
			CutSequence_End:
			{
				bRRCutEnd = true;
			}
			UnknownEvent:
			{
				parentHandler();
			}
		}
"""

def _state_span(t, head):
    """(index of the state's opening brace, index of its closing brace)."""
    i = t.index("{", t.index(head)); depth = 0
    for j in range(i, len(t)):
        if t[j] == "{": depth += 1
        elif t[j] == "}":
            depth -= 1
            if depth == 0: return i, j
    raise ValueError("unbalanced " + head)

# saves (2026-12-03, test_saves_poison_dinner): after a load, 47's SoupBowl can be the replay's copy from the template
# (the level's own hidden SuperBowl is no item 47 can pick up), which the cut does not take (it takes refSuperBowl
# only) - so 47 kept a bowl after serving. Take any other SoupBowl from him too.
SOUP_AT = "Item.SetOwner( 0, refSuperBowl );"
SOUP_ALSO = (SOUP_AT + "\n\t\t// R&R saves: also a SoupBowl a load gave back from its template"
             "\n\t\tint rRRSoup = Item.GetRef( iRefHitman, \"SoupBowl\" );"
             "\n\t\tif ( rRRSoup ) { Item.DetachRHand( iRefHitman, rRRSoup ); GeomObj.HideObject( rRRSoup ); Item.SetOwner( 0, rRRSoup ); }")

def soup_text(t):
    if "rRRSoup" in t: return t
    assert t.count(SOUP_AT) == 1, "Tzun's SoupBowl removal not as expected"
    return t.replace(SOUP_AT, SOUP_ALSO)

def patch_text(t):
    nl = "\r\n" if "\r\n" in t else "\n"
    t = t.replace("\r\n", "\n")
    t = soup_text(t)
    if "bRRCutEnd" in t: return t.replace("\n", nl)
    assert t.count(OLD) == 1 and t.count(STATE_HEAD) == 1 and t.count(MEMBER_ANCHOR) == 1, \
        "Tzun's PlayCutSeq_PoisonZun not as expected (tzun_warnings script changed?)"
    a, b = _state_span(t, STATE_HEAD)
    body = t[a + 1:b]
    assert OLD in body
    body = body.replace(OLD, NEW)
    body = "\n" + DECL + body.lstrip("\n").rstrip() + "\n" + HANDLER + "\t"
    t = t[:a + 1] + body + t[b:]
    t = t.replace(MEMBER_ANCHOR, MEMBER_ANCHOR + MEMBERS)
    return t.replace("\n", nl)

def patch(read):
    """read(zip member) -> bytes. Returns {member: bytes}."""
    return {MEMBER: patch_text(read(MEMBER).decode("latin-1")).encode("latin-1")}

def patch_guards(tag, read, names):
    """C1_4, after rr_small_talk: Guard.sdl gets RRPoisonPoll + RRPoisonVoice; every script that calls RRBarkPoll()
    calls RRPoisonPoll() first. {} when small talk's hooks are not there (then the cut sequence stays mute)."""
    if tag != "C1_4": return {}
    import rr_guard_chat as GC
    out = {}
    for n in names:
        if not n.lower().endswith(".sdl"): continue
        t0 = read(n).decode("latin-1")
        if "RRPoisonPoll" in t0 or "RRBarkPoll();" not in t0 and not n.lower().endswith("/guard.sdl"): continue
        nl = "\r\n" if "\r\n" in t0 else "\n"; t = t0.replace("\r\n", "\n")
        if n.lower().endswith("/guard.sdl"):
            if "function RRBarkPoll()" not in t: return {}
            k = GC._after_constructor(t)
            t = t[:k] + GUARD_FUNCTION + t[k:]
            hs = list(GC.MAIN_HANDLER.finditer(t)); assert hs, "Guard main handleEvent"
            i = hs[-1].start() + 1
            t = t[:i] + GUARD_STATE + t[i:]
        t = t.replace("RRBarkPoll();", "RRPoisonPoll(); RRBarkPoll();")
        out[n] = t.replace("\n", nl).encode("latin-1")
    return out
