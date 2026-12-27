"""Static test (no game, instant): rr_talk_anims.transform / patch_swap (switch talk_anims: a speaker plays an upper-body
talk animation before each of our in-world lines), on tiny made-up scripts (no game file is read).

  1. a `System.print("RRSAY ...")` line followed by an assigned Dialog.ShowText (`float fRRT = ...`, `fRRTime = ...`,
     `float fDiaTime=...`) gets `TrackLinkObj.PlayAnim("UB_Talking0n");` on the next line, with the same indent; the
     animations go 01, 02, 03, 04, 01 ... through a script, and the count is returned;
  2. left alone: a line whose RRSAY is followed by something else (a OneLiner, a bare sleep(Dialog.ShowText(...))), a line
     right after Dialog.SetActorA(0) (the other actor speaks), 47's reply (DialogPostfixB since the previous print),
     and a line in SKIP (ZunPoisonCut: spoken over a cut sequence);
  3. CRLF lines get a CRLF line, LF lines an LF line; a second transform adds nothing;
  4. patch_swap changes only .sdl members (any case) that have such a line, as latin-1 bytes, and returns the total.
exit 0 = every check passes
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS)
import rr_talk_anims as T

def say(res, show="float fRRT = Dialog.ShowText(sRRLine);", ind="\t\t", pre=""):
    return pre + ind + 'System.print("RRSAY %s");\n' % res + ind + show + "\n" + ind + "sleep(fRRT);\n"

def anim(i, ind="\t\t"): return ind + 'TrackLinkObj.PlayAnim("UB_Talking0%d");' % i

def main():
    checks = {}
    t = ("state RRSay()\n{\n" + say("A/1") + say("A/2", "fRRTime = Dialog.ShowText(sRRLine);", "\t\t\t") +
         say("A/3", "float fDiaTime=Dialog.ShowText(sRRProf);") + say("A/4") + say("A/5") + "}\n")
    out, n = T.transform(t)
    checks["5 lines, count 5"] = n == 5 and out.count("TrackLinkObj.PlayAnim(") == 5
    checks["each animation right after its RRSAY line, same indent"] = all(
        ('System.print("RRSAY A/%d");\n%s\n' % (k, anim((k - 1) % 4 + 1, "\t\t\t" if k == 2 else "\t\t"))) in out
        for k in range(1, 6))
    checks["animations cycle 01..04 then 01"] = [out.count(anim(i)[2:]) for i in (1, 2, 3, 4)] == [2, 1, 1, 1]
    checks["nothing else changed"] = "\n".join(l for l in out.split("\n") if "PlayAnim" not in l) == t
    again, n2 = T.transform(out)
    checks["second transform: unchanged, 0"] = again == out and n2 == 0

    skip = ("state X()\n{\n" +
            say("B/1", "OneLiners.Play(sRRLine);") +
            say("B/2", "sleep(Dialog.ShowText(sRRLine));") +
            say("B/3", pre="\t\tDialog.SetActorA(0);\n") +
            say("B/4", pre='\t\tsLine = DialogPrefix # i # DialogPostfixB;\n') +
            say("AllLevels/ZunPoisonCut/1") + "}\n")
    so, sn = T.transform(skip)
    checks["OneLiner, bare sleep(ShowText), SetActorA(0), DialogPostfixB, SKIP: all left alone"] = so == skip and sn == 0
    far = say("C/1", pre="\t\tDialog.SetActorA(0);\n" + "\t\t// filler line to push the call back\n" * 6)
    fo, fn = T.transform(far)
    checks["SetActorA(0) more than 120 characters back: line animated"] = fn == 1
    reply_then_own = say("D/1", pre="\t\tsLine = DialogPostfixB;\n") + say("D/2")
    ro, rn = T.transform(reply_then_own)
    checks["DialogPostfixB counts only up to the next print"] = rn == 1 and ('RRSAY D/2");\n' + anim(1)) in ro

    c = ("state RRSay()\n{\n" + say("E/1") + "}\n").replace("\n", "\r\n")
    co, cn = T.transform(c)
    checks["CRLF line gets a CRLF line"] = cn == 1 and (anim(1) + "\r\n") in co and co.count("\n") == co.count("\r\n")
    checks["LF line gets an LF line"] = "\r" not in out

    swap = {"Scripts/A.sdl": ("x\n" + say("F/1") + say("F/2")).encode("latin-1"),
            "Scripts/B.SDL": ("y\n" + say("F/3")).encode("latin-1"),
            "Scripts/C.sdl": b"z\n\t\tsleep(1.0);\n",
            "Scripts/D.txt": say("F/4").encode("latin-1"),
            "Scripts/E.sdl": ("\t\tSystem.print(\"RRSAY \xe9\");\n\t\tfloat fRRT = Dialog.ShowText(s);\n").encode("latin-1")}
    before = dict(swap)
    k = T.patch_swap(swap)
    checks["patch_swap: 4 lines in A, B and E, total returned"] = k == 4
    checks["patch_swap: C (no line) and D (not .sdl) untouched"] = swap["Scripts/C.sdl"] is before["Scripts/C.sdl"] and \
        swap["Scripts/D.txt"] is before["Scripts/D.txt"]
    checks["patch_swap: bytes out, latin-1 kept"] = all(isinstance(v, bytes) for v in swap.values()) and \
        b"\xe9" in swap["Scripts/E.sdl"] and b"PlayAnim" in swap["Scripts/E.sdl"]

    for k2, v in checks.items(): print("%-80s %s" % (k2, "ok" if v else "FAIL"))
    ok = all(checks.values())
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
