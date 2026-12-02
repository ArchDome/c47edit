"""Remastered and Restored: C1_4 - Tzun's poisoned-soup cut sequence gets its cut voice lines (switch
`poison_cut_voice`, needs `tzun_warnings`: it patches that feature's Tzun script).

The game ships two voiced lines for the cut sequence where 47, dressed as a waiter, serves the poisoned soup:
C1_4/Dialogs_1/ZunPoisonCut/1/1L (Lee Hong likes the look of the soup, ~2.5 s) and /2Z (Tzun insists on tasting it
first, then chokes and tells his master to run, ~11.5 s). Subtitles are in Setup/locale.zip; nothing plays them.
The cut sequence itself (CutScenes/C1_HongKong/C1_4_PoisonZun.zip in C1_4's Pack.SPK: CutSequenceList with 36
ZLIST_CutSequenceSound entries = foley from the level's sound bank) has no speech channel, so it runs mute.

Tzun's state PlayCutSeq_PoisonZun did WaitForNifEvent(CutSequence_End, start the cut sequence). Now it starts the
cut sequence without waiting, says the two lines over it (in-world ShowText, no dialog actors: Lee Hong and Tzun are
animated by the cut sequence, and a dialog actor gets a talk loop - see rr_free_speech.py), and waits for
CutSequence_End through a state-level handler that sets a flag (no event can be missed while the state sleeps).
Everything after the cut sequence (Lee Hong to his HQ, alarm, 47's gun, Tzun killed) is unchanged; if Tzun's line
is still running when the cut sequence ends, it may finish (at most HOLD s) before that. RR_SpeechUntil is set so
in-world speakers that respect it wait for the lines.

DELAY1 / GAP are first guesses until the cut sequence's length is measured (tests/test_poison_cut.py logs it:
"RRCUT start" / "RRCUT end" in the script log).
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

def _line(res):
    # one in-world line; stops waiting early when the cut sequence ends (fRRCutUntil stays the line's end)
    return """			Dialog.SetActorA(0);
			Dialog.SetActorB(0);
			System.print("RRSAY %(res)s");
			fRRCutT = Dialog.ShowText("%(res)s");
			fRRCutUntil = System.GetTime() + fRRCutT;
			Com.SetSceneFloat("RR_SpeechUntil", fRRCutUntil);
			Com.SetSceneInt("RR_SubOwner", iRefThis);
			while (System.GetTime() < fRRCutUntil && !bRRCutEnd) {
				sleep(0.1);
			}
""" % {"res": res}

NEW = ("""// R&R poison_cut_voice: the cut sequence has no speech channel - start it without waiting, say its cut lines
		// over it, wait for CutSequence_End (state handler below sets bRRCutEnd)
		bRRCutEnd = false;
		fRRCutUntil = 0.0;
		fRRCutT0 = System.GetTime();
		GeomObj.SendCommand_i( rCutSeq, "CutSequence_Start", r );
		System.print("RRCUT start");
		sleep(%(d1).1f);
		if (!bRRCutEnd) {
""" + _line(PREFIX + LINES[0]) + """			if (!bRRCutEnd) {
				sleep(%(gap).1f);
			}
		}
		if (!bRRCutEnd) {
""" + _line(PREFIX + LINES[1]) + """		}
		while (!bRRCutEnd && System.GetTime() - fRRCutT0 < %(to).1f) {
			sleep(0.1);
		}
		fRRCutT = System.GetTime() - fRRCutT0;
		System.print("RRCUT end " # fRRCutT);
		fRRCutHold = System.GetTime() + %(hold).1f;
		while (System.GetTime() < fRRCutUntil && System.GetTime() < fRRCutHold) {
			sleep(0.1);
		}
		if (Com.GetSceneInt("RR_SubOwner") == iRefThis) {
			Com.SetSceneInt("RR_SubOwner", 0);
			Dialog.RemoveText();
		}""") % {"d1": DELAY1, "gap": GAP, "to": TIMEOUT, "hold": HOLD}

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

def patch_text(t):
    nl = "\r\n" if "\r\n" in t else "\n"
    t = t.replace("\r\n", "\n")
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
