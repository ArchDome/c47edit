"""Remastered and Restored: C2_1 - Ivan's cut lines (switch `ivan_lines`) and his dead-body reaction (switch
`ivan_body_reaction`).

Shipped voiced lines nothing plays (C2_1/Dialog/Ivan, subtitles in Setup/locale.zip):
  Ivan/2/1I  a laugh                                   -> as he leaves with the case after the deal
  Ivan/3/1I  "where is everybody", threatens to go      -> he reaches the deal spot and 47 is not in sight
  Ivan/4/1I  spots a dead body, wants out               -> his SawDeadGangMember state, after the Spot_Body anim
  Ivan/5/1I  no money: the case must turn up in 30 s    -> after the deal talk, if 47 carries no SuitcaseMoney; he
                                                           waits up to 30 s for it, then takes the level's case as
                                                           before (the shipped game silently used it)
Ivan.sdl's ObjectVisible handler starts SawDeadGangMember with `if(!!bLookingAtBody && ...)`: a double negation of a
flag that starts false, so Ivan never reacted to bodies (the state, its Spot_Body animation and the HUD info
C2_1/Info/IvanSawDeadGangmember were never seen). ivan_body_reaction makes it `!bLookingAtBody`, limited to Dutch
gang members' bodies and to after Ivan reached the deal spot (the state ends in LeaveDeal: he drives off and the
level ends - without the tracker, a failed mission, as designed).
In-world speech (no dialog camera): Dialog.SetActorA(Ivan), SetActorB(0), ShowText, RR_SpeechUntil turn taking.
"""
import re

MEMBER_GLOB = "/ivan.sdl"
PFX = "C2_1/Dialog/Ivan/"

MEMBER_ANCHOR = "\tbool\tbLookingAtBody;\n"
MEMBERS = "\tbool\tbRRAtDeal = false;\t\t// R&R: Ivan reached the deal spot\n\tbool\tbRRDealDone = false;\t// R&R: he has the case\n"

FUNC_ANCHOR = "\tfunction OnAttacked()\n"
FUNCTION = """	// R&R ivan_lines: one in-world line (no dialog camera), waits for other in-world speakers first (up to 4 s)
	function RRIvanSay(string sRRLine) {
		float fRRW = 0.0;
		while (System.GetTime() < Com.GetSceneFloat("RR_SpeechUntil") && fRRW < 4.0) {
			sleep(0.25);
			fRRW = fRRW + 0.25;
		}
		if (!Dialog.ResourceExists(sRRLine))
			return;
		Dialog.SetActorA(TrackLinkObj.Ref());
		Dialog.SetActorB(0);
		System.print("RRSAY " # sRRLine);
		float fRRT = Dialog.ShowText(sRRLine);
		float fRRU = System.GetTime() + fRRT;
		Com.SetSceneFloat("RR_SpeechUntil", fRRU);
		Com.SetSceneInt("RR_SubOwner", iRefThis);
		sleep(fRRT);
		if (Com.GetSceneInt("RR_SubOwner") == iRefThis) {
			Com.SetSceneInt("RR_SubOwner", 0);
			Dialog.RemoveText();
		}
	}

"""

# (old, new) pairs, each old must occur exactly once
DEAL_OLD = "\tstate CompleteDeal()\n\t{\n\t\tif(bHitmanVisible)\n\t\t{\n\t\t\tswitchState(CompleteDealWithHitman);\n\t\t}\n"
DEAL_NEW = ("\tstate CompleteDeal()\n\t{\n\t\tbRRAtDeal = true;\n\t\tif(bHitmanVisible)\n\t\t{\n\t\t\tswitchState(CompleteDealWithHitman);\n\t\t}\n"
            "\t\t// R&R: nobody here\n\t\tRRIvanSay(\"" + PFX + "3/1I\");\n")
BODY_OLD = '\t\tPlayAnimWait("Spot_Body");\n'
BODY_NEW = BODY_OLD + '\t\tRRIvanSay("' + PFX + '4/1I");\n'
CASE_OLD = "\t\tif(!rSuitCase)\n\t\t{\n\t\t\trSuitcase = SuitCase;\n\t\t}\n"
CASE_NEW = ("\t\tif(!rSuitCase)\n\t\t{\n"
            "\t\t\t// R&R: where is the money? 47 gets 30 s to bring the case\n"
            "\t\t\tfloat fRRCase = 0.0;\n"
            "\t\t\tRRIvanSay(\"" + PFX + "5/1I\");\n"
            "\t\t\twhile (fRRCase < 30.0 && !Item.GetRef(iRefHitman,\"SuitcaseMoney\")) {\n"
            "\t\t\t\tsleep(0.5);\n\t\t\t\tfRRCase = fRRCase + 0.5;\n\t\t\t}\n"
            "\t\t\trSuitcase = Item.GetRef(iRefHitman,\"SuitcaseMoney\");\n"
            "\t\t}\n"
            "\t\tif(!rSuitCase)\n\t\t{\n\t\t\trSuitcase = SuitCase;\n\t\t}\n")
DONE_OLD = "\t\tTrackingDevice = Item.Contents(rSuitcase);\n\t\tswitchState(LeaveDeal);\n"
DONE_NEW = "\t\tTrackingDevice = Item.Contents(rSuitcase);\n\t\tbRRDealDone = true;\n\t\tswitchState(LeaveDeal);\n"
LEAVE_OLD = "\tstate LeaveDeal()\n\t{\n"
LEAVE_NEW = LEAVE_OLD + "\t\tif (bRRDealDone) {\n\t\t\tRRIvanSay(\"" + PFX + "2/1I\");\n\t\t}\n"
TYPO_OLD = '\t\t\t\tif(!!bLookingAtBody && !Name.contains("Dober"))\n'
TYPO_NEW = ('\t\t\t\t// R&R ivan_body_reaction: the shipped test negated the flag twice (never true); only Dutch gang members, once at the deal\n'
            '\t\t\t\tif(!bLookingAtBody && bRRAtDeal && Name.contains("Dutch") && !Name.contains("Dober"))\n')

def _sub(t, old, new):
    assert t.count(old) == 1, "Ivan.sdl not as expected: " + old.strip()[:60]
    return t.replace(old, new)

def patch_text(t, lines=True, body=True):
    nl = "\r\n" if "\r\n" in t else "\n"
    t = t.replace("\r\n", "\n")
    if "bRRAtDeal" in t: return t.replace("\n", nl)
    t = re.sub(r"[ \t]+\n", "\n", t)          # the shipped file has trailing blanks on many lines
    t = _sub(t, MEMBER_ANCHOR, MEMBER_ANCHOR + MEMBERS)
    t = _sub(t, DEAL_OLD, DEAL_NEW if lines else DEAL_OLD.replace("{\n\t\tif(bHitmanVisible)", "{\n\t\tbRRAtDeal = true;\n\t\tif(bHitmanVisible)"))
    if lines:
        t = _sub(t, FUNC_ANCHOR, FUNCTION + FUNC_ANCHOR)
        t = _sub(t, BODY_OLD, BODY_NEW)
        t = _sub(t, CASE_OLD, CASE_NEW)
        t = _sub(t, DONE_OLD, DONE_NEW)
        t = _sub(t, LEAVE_OLD, LEAVE_NEW)
    if body:
        t = _sub(t, TYPO_OLD, TYPO_NEW)
        # once he leaves, no more: he rides hidden in the car, and a body reported to him there (the gang is
        # dead before he comes) would switch him to walking there, away from the ride that ends the level
        t = _sub(t, LEAVE_OLD, LEAVE_OLD + "\t\tbRRAtDeal = false;\t\t// R&R: he is leaving - no body stops him now\n")
    return t.replace("\n", nl)

def patch(read, names, lines=True, body=True):
    """read(member) -> bytes. Returns {member: bytes} for C2_1's Ivan.sdl."""
    out = {}
    for n in names:
        if n.lower().endswith(MEMBER_GLOB) and "c2_1" in n.lower():
            out[n] = patch_text(read(n).decode("latin-1"), lines, body).encode("latin-1")
    return out
