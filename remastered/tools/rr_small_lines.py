"""Remastered and Restored: single cut lines put back at the moment they were written for (switch `small_lines`).

All are shipped voiced lines with subtitles (Setup/locale.zip) that no script plays. Each is played with
Dialog.OneLiner (voice + subtitle, cleared by the engine; C2_1/C2_2/C3_1 use it for 47's intro and guards' call-outs):
  C1_4  C1_4/Dialogs_1/Hitman/1/1H         47 on the soup ("needs something and it ain't salt") - C1_4_Chef.sdl
                                           PlayCutSeq_PoisonFood, right after the put-poison-in-the-soup cut sequence
  C1_4  C1_4/Dialogs_1/LeeHong/1L          Lee Hong threatens the kitchen for his food - C1_4_LeeHong.sdl SittingIdle,
                                           20 s after he sits down at dinner, once, if 47 is within 20 m
  C3_1  C3_1/Dialog/TerroristGuard/4/1TG   "And stay out!" - TerroristGuard01.sdl GuardDoorAgain (47 has left Wulff's
                                           room after the towel trick; the guard shuts the door again)
  C5_1  C5_1/Dialog/CIAAgent/GiveDoteCut/1C the CIA agent after his antidote shot - CIAAgent.sdl AntidoteDialog, after
                                           the cut sequence, before the thank-you dialog (which waits for it)
RR_SpeechUntil is pushed on by the line's rough length so in-world speakers that respect it don't talk over it.
"""
import re

# (script, anchor the code goes after, once-flag member or None, resource, rough length s, (wait s, 47 within m) or None
#  [, True = wait for the line before going on: a dialog follows])
SPECS = {
    "C1_4": [("c1_4_chef.sdl",
              '\t\tWaitForNifEvent(CutSequence_End, GeomObj.SendCommand_i( refCutSeqList_PoisonFood, "CutSequence_Start", r ));\n',
              None, "C1_4/Dialogs_1/Hitman/1/1H", 3.0, None),
             ("c1_4_leehong.sdl",
              '\t\tTrackLinkObj.PlayAnimLoop( "Sit_Chair_Impatient" );\n',
              "bRRFoodLine", "C1_4/Dialogs_1/LeeHong/1L", 7.5, ("20", "20.0"))],
    "C3_1": [("terroristguard01.sdl", "\tstate GuardDoorAgain() {\n", None, "C3_1/Dialog/TerroristGuard/4/1TG", 1.3, None)],
    "C5_1": [("ciaagent.sdl",
              "\t\twaitForEvent(CutSequence_End);\n\t\tDialogActorA = TrackLinkObj.Ref();\n",
              None, "C5_1/Dialog/CIAAgent/GiveDoteCut/1C", 4.5, None, True)],
}

CONSTRUCTOR = re.compile(r"\n\t[Cc]onstructor\s*\(")

def _say(res, length, ind):
    # NIF calls are type-checked strictly (no expression as an argument): the end time goes through a member
    return ("%(i)s// R&R small_lines: cut line %(res)s\n"
            "%(i)sSystem.print(\"RRSAY %(res)s\");\n"
            "%(i)sDialog.OneLiner(\"%(res)s\");\n"
            "%(i)sfRRSmallUntil = System.GetTime() + %(len).1f;\n"
            "%(i)sCom.SetSceneFloat(\"RR_SpeechUntil\", fRRSmallUntil);\n") % {"i": ind, "res": res, "len": length}

def patch_text(t, anchor, flag, res, length, cond, hold=False):
    nl = "\r\n" if "\r\n" in t else "\n"
    t = t.replace("\r\n", "\n")
    if '"%s"' % res in t: return t.replace("\n", nl)
    t = re.sub(r"[ \t]+\n", "\n", t)                 # some shipped files have trailing blanks
    assert t.count(anchor) == 1, "anchor not found for " + res
    c = CONSTRUCTOR.search(t); assert c, "no constructor"
    members = "\tfloat\tfRRSmallUntil;\t\t// R&R small_lines\n" if "fRRSmallUntil" not in t else ""
    if flag: members += "\tbool\t%s = false;\t// R&R small_lines: said once\n" % flag
    t = t[:c.start() + 1] + members + t[c.start() + 1:]         # members come before the constructor
    ind = "\t\t"
    if flag:
        code = (ind + "if (!%(f)s) {\n" + ind + "\tSleep(%(w)s);\n"
                + ind + "\tif (TrackLinkObj.GetDistanceToObject(iRefHitman) < %(d)s) {\n"
                + ind + "\t\tif (System.GetTime() > Com.GetSceneFloat(\"RR_SpeechUntil\")) {\n"      # nobody else speaking
                + ind + "\t\t\t%(f)s = true;\n" + _say(res, length, ind + "\t\t\t") + ind + "\t\t}\n"
                + ind + "\t}\n" + ind + "}\n") % {
                    "f": flag, "w": cond[0], "d": cond[1]}
    else:
        code = _say(res, length, ind)
    if hold:
        code += ind + "sleep(%.1f);\t// the dialog that follows would cut the line off\n" % length
    t = t.replace(anchor, anchor + code)
    return t.replace("\n", nl)

def patch(tag, read, names):
    """read(member) -> bytes. Returns {member: bytes}."""
    out = {}
    for spec in SPECS.get(tag, []):
        base = spec[0]
        for n in names:
            if n.lower().endswith("/" + base):
                cur = out[n] if n in out else read(n)
                out[n] = patch_text(cur.decode("latin-1"), *spec[1:]).encode("latin-1")
    return out
