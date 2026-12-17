"""Remastered and Restored: 47's cut mission-start monologues in C1_1 and C4_1 (switch `intro_lines`).

C2_1 and C3_1 open with a line of 47's own voice-over (HitmanStartDialog.sdl / C3_1_IntroSequence.sdl: sleep 0.2 s,
then Dialog.OneLiner("<level>/Dialog/Hitman/1/1H")). C1_1 and C4_1 ship the same kind of line - voiced, with subtitles
in Setup/locale.zip - but C1_1 has no script that plays it (C4_1 does: see TARGETS):
  C1_1/Dialogs_1/Hitman/1/1H   arriving in Hong Kong (~11.5 s)
C1_1 has no intro script object, so a script that runs from level start hosts it: a new start state RRIntro
(the first instance plays the line once, gated by scene int RR_Intro; every instance then goes on to its original
start state). Hosts: C1_1 Pedestrian.sdl (street pedestrians, start state walk), C4_1 C4_1_IndianChief.sdl
(start state Initialize). The line starts 2 s into the level (not 0.2 s like C2_1 / C3_1): the screen has faded in,
and the headless test's log capture is attached by then (A2's first run saw no line at 0.2 s).
"""
import re

# C4_1 is NOT a target (2026-12-17): its stock PSCR script C4_1_IntroSequence.sdl already plays 1H 11.6 s into the
# arrival cut sequence (sleep 11.6, Dialog.OneLiner, wait). Our extra line at 2 s (host script switching state
# right after the call) was the only difference from stock and the owner heard nothing (playtests 030/031).
TARGETS = {"C1_1": ("pedestrian.sdl", "C1_1/Dialogs_1/Hitman/1/1H")}

START = re.compile(r"(?i)setStartState\s*\(\s*(\w+)\s*\)\s*;")
MAIN_HANDLER = re.compile(r"\n\t[Hh]andle[Ee]vent\s*\(\s*[Ii]n[Ee]vent\s+ev\s*\)")

STATE = """	// R&R intro_lines: 47's cut mission-start line (once per level, whichever instance starts first)
	state RRIntro() {
		if (Com.GetSceneInt("RR_Intro") == 0) {
			Com.SetSceneInt("RR_Intro", 1);
			sleep(2.0);
			System.print("RRSAY %(res)s");
			Dialog.OneLiner("%(res)s");
		}
		switchState(%(orig)s);
	}

"""

def patch_text(t, res):
    nl = "\r\n" if "\r\n" in t else "\n"
    t = t.replace("\r\n", "\n")
    if "RRIntro" in t: return t.replace("\n", nl)
    m = list(START.finditer(t)); assert len(m) == 1, "expected one setStartState"
    orig = m[0].group(1)
    t = t[:m[0].start()] + "setStartState(RRIntro);" + t[m[0].end():]
    hs = list(MAIN_HANDLER.finditer(t)); assert hs, "no script-level handleEvent"
    i = hs[-1].start() + 1
    t = t[:i] + STATE % {"res": res, "orig": orig} + t[i:]
    return t.replace("\n", nl)

def patch(tag, read, names):
    if tag not in TARGETS: return {}
    base, res = TARGETS[tag]
    return {n: patch_text(read(n).decode("latin-1"), res).encode("latin-1")
            for n in names if n.lower().endswith("/" + base)}
