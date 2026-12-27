"""Remastered and Restored: two more voiced cut conversations put back (switch `cut_chats`).

Shipped voiced lines with subtitles (Setup/locale.zip) that no script plays:
  C3_1  Bartender/1   1B "Hello there. What's your poison?"  2H "Arsenic, but Scotch will do."
        The casino barman (Bartender.sdl, behind the bar on the 2nd floor): between two of his idle animations, if 47
        is within 3.5 m and nobody else is speaking, he says 1B in-world and 47 answers 2H (Dialog.OneLiner), once.
  C5_1  SwatOfficer/Walkie/1S-3S  radio dispatch: bald male Caucasian in a black suit / armed and dangerous /
        secure a perimeter, take out the target on sight. SwatActivator (SwatActivate.sdl): right after the SWAT
        cut sequence ends and the teams get their go code, the three lines play one after the other (Dialog.OneLiner).
        (ShowID / Yell stay unused: they need per-officer challenge logic.)
Every line goes through System.print("RRSAY <resource>") so the headless test can see the request.
RR_SpeechUntil is set so other in-world speakers wait.

NESTED_CALL (Q62, 2026-12-23): the game's script compiler fails a script that passes a native call's result straight
into another native call's arguments: Com.SetSceneFloat("RR_SpeechUntil", System.GetTime() + fRRT + 4.0) made
Bartender.sdl fail to compile at load from 12-19 on, so the C3_1 barman had no AI and never spoke
(re/compile_check.py C3_1: MISSING 1). Read System.GetTime() into a local first. Proof in tasks/notes/q62-c3-1-compile.md.
"""
import re

BAR_RES1, BAR_RES2 = "C3_1/Dialog/Bartender/1/1B", "C3_1/Dialog/Bartender/1/2H"
SWAT_RES = ["C5_1/Dialog/SwatOfficer/Walkie/%dS" % i for i in (1, 2, 3)]
SWAT_LEN = [6.5, 7.0, 6.5]

BAR_MEMBER = "\tbool\tbRRBarChat = false;\t// R&R cut_chats: said once\n"
BAR_FUNC = """	// R&R cut_chats: the barman greets 47 (once, 47 within 3.5 m, nobody else speaking)
	function RRBarPoll() {
		if (bRRBarChat)
			return;
		if (TrackLinkObj.GetDistanceToObject(iRefHitman) > 3.5)
			return;
		if (System.GetTime() < Com.GetSceneFloat("RR_SpeechUntil"))
			return;
		bRRBarChat = true;
		int iRRMe = TrackLinkObj.Ref();
		Dialog.SetActorA(iRRMe);
		Dialog.SetActorB(0);
		System.print("RRSAY %(r1)s");
		float fRRT = Dialog.ShowText("%(r1)s");
		float fRRNow = System.GetTime();
		Com.SetSceneFloat("RR_SpeechUntil", fRRNow + fRRT + 4.0);
		Com.SetSceneInt("RR_SubOwner", iRRMe);
		sleep(fRRT);
		// the subtitle comes off only if it is still ours (RR_SubOwner, as rr_trespass / rr_free_speech; Antigravity 12-25)
		if (Com.GetSceneInt("RR_SubOwner") == iRRMe) {
			Com.SetSceneInt("RR_SubOwner", 0);
			Dialog.RemoveText();
		}
		sleep(0.4);
		System.print("RRSAY %(r2)s");
		Dialog.OneLiner("%(r2)s");
		sleep(3.0);
	}

""" % {"r1": BAR_RES1, "r2": BAR_RES2}
BAR_ANCHOR = "\tstate Idle() {\n"

SWAT_ANCHOR = '\t\t\tGeomObj.SendScriptCommand(SwatControl,   "SwatGoCode");\n'

def _lines(t):
    nl = "\r\n" if "\r\n" in t else "\n"
    return t.replace("\r\n", "\n"), nl

def patch_bar(t):
    t, nl = _lines(t)
    if "RRBarPoll" in t: return t.replace("\n", nl)
    assert t.count(BAR_ANCHOR) == 1, "Bartender.sdl Idle not as expected"
    t = re.sub(r"[ \t]+\n", "\n", t)
    t = t.replace(BAR_ANCHOR, BAR_FUNC + BAR_ANCHOR)
    for a in ("Special00", "Special01", "Special02"):
        old = '\t\tTrackLinkObj.PlayAnim("%s");\n' % a
        assert t.count(old) == 1, a
        t = t.replace(old, "\t\tRRBarPoll();\n" + old)
    c = re.search(r"\n\tconstructor\s*\(", t); assert c
    t = t[:c.start() + 1] + BAR_MEMBER + t[c.start() + 1:]
    return t.replace("\n", nl)

def patch_swat(t):
    t, nl = _lines(t)
    if "RRSAY" in t: return t.replace("\n", nl)
    assert t.count(SWAT_ANCHOR) == 1, "SwatActivate.sdl go code not as expected"
    code = "\t\t\t// R&R cut_chats: the dispatcher's radio call (SwatOfficer/Walkie 1-3)\n\t\t\tfloat fRRSwNow;\n"
    for r, n in zip(SWAT_RES, SWAT_LEN):          # time read into a local first: see NESTED_CALL above
        code += ('\t\t\tSystem.print("RRSAY %s");\n\t\t\tDialog.OneLiner("%s");\n\t\t\tfRRSwNow = System.GetTime();\n'
                 '\t\t\tCom.SetSceneFloat("RR_SpeechUntil", fRRSwNow + %.1f);\n\t\t\tsleep(%.1f);\n' % (r, r, n, n))
    return t.replace(SWAT_ANCHOR, SWAT_ANCHOR + code).replace("\n", nl)

# C5_1 SWAT Walkie is OFF until seen live (coordinator 2026-12-19): its 20 s of sleeps sit right after the raid's
# go code in SwatActivator and were never run; add ("C5_1": ("swatactivate.sdl", patch_swat)) back once a test reaches it.
TARGETS = {"C3_1": ("bartender.sdl", patch_bar)}

def patch(tag, read, names):
    if tag not in TARGETS: return {}
    base, fn = TARGETS[tag]
    return {n: fn(read(n).decode("latin-1")).encode("latin-1") for n in names if n.lower().endswith("/" + base)}
