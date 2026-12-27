"""Static test (no game, instant): the text edits of tools/rr_pair_death.py (switch pair_death), on tiny made-up paired-guard
scripts built from the module's own anchors (no game file is read).

  1. C4_1_ColumbianPairedGuard.sdl: patch_paired adds the member, RRPartnerDied + RRPartnerDown before `state Listen`,
     PartnerDeath calls RRPartnerDied, and both endless loops (Listen, WaitingToTalk) check for a dead partner - each
     once; the rest of the file is unchanged;
  2. C4_1_IndianPairedGuard.sdl: RRPartnerDown (with `Partner`, not iRRBody, and LookAt(0) after UnlockFacing) before
     `state Listening`, and the eating loop checks the talker;
  3. both with LF and with CRLF files: line ends kept, patching again refused, unpatch gives back the exact input;
  4. refused (None): any one anchor missing or doubled; unpatch of an unpatched file;
  5. patch() only touches the two paired-guard files (any folder / case) and only in C4_1.
Info only (printed, not judged): a file with MIXED line ends comes back with CRLF everywhere (_apply normalizes).
exit 0 = every check passes
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS)
import rr_pair_death as P

def columbian(nl="\n"):
    t = ("class ColumbianPairedGuard extends Guard {\n\tint rPartner;\n" + P.MEMBER_ANCHOR + "\tint iStatus;\n\n"
         + P.STATE_ANCHOR + "\t{\n\t\tLockFacing (rPartner);\n" + P.LOOPS[0] + "\t\t}\n\t}\n\n"
         "\tstate WaitingToTalk ()\n\t{\n" + P.LOOPS[1] + "\t\t}\n\t}\n\n"
         "\thandleEvent (inevent ev) {\n" + P.EVENT + "\t\t}\n\t}\n}\n")
    return t.replace("\n", nl)

INDIAN_ANCHOR = "\tstate Listening ()\n"
INDIAN_LOOP = "\t\twhile (true) {\n\t\t\tPlayAnimWait (\"UB_Smile\");"

def indian(nl="\n"):
    t = ("class IndianPairedGuard extends Guard {\n\tint Partner;\n\tint iStatus;\n\n" + INDIAN_ANCHOR +
         "\t{\n" + INDIAN_LOOP + "\n\t\t}\n\t}\n}\n")
    return t.replace("\n", nl)

def main():
    checks = {}
    for nl, kind in (("\n", "LF"), ("\r\n", "CRLF")):
        t = columbian(nl)
        p = P.patch_paired(t)
        checks["columbian %s: patched" % kind] = p is not None
        if p is not None:
            pl = p.replace("\r\n", "\n")
            checks["columbian %s: member, state, event, 2 loop checks once each" % kind] = (
                pl.count(P.MEMBER) == 1 and pl.count(P.STATE) == 1 and pl.count(P.EVENT_NEW) == 1 and pl.count(P.CHECK) == 2
                and pl.count("RRPartnerDied ();") == 3)
            checks["columbian %s: the state sits before `state Listen`" % kind] = pl.index(P.STATE) < pl.index(P.STATE_ANCHOR)
            checks["columbian %s: each loop's check is its first line" % kind] = all(
                l.replace("{\n", "{\n" + P.CHECK, 1) in pl for l in P.LOOPS)
            checks["columbian %s: line ends kept" % kind] = (p.count("\r\n") == p.count("\n")) if kind == "CRLF" else "\r" not in p
            checks["columbian %s: again refused" % kind] = P.patch_paired(p) is None
            checks["columbian %s: unpatch gives back the input" % kind] = P.unpatch(p) == t

        t = indian(nl)
        p = P.patch_paired(t, P.INDIAN_FILE)
        checks["indian %s: patched" % kind] = p is not None
        if p is not None:
            pl = p.replace("\r\n", "\n")
            down = pl[pl.index("\tstate RRPartnerDown ()"):pl.index(INDIAN_ANCHOR)]
            checks["indian %s: RRPartnerDown before `state Listening`, on Partner" % kind] = (
                "RRPartnerDown" in down and "iRRBody" not in down and "IsRecordedBody (Partner)" in down)
            checks["indian %s: LookAt (0) right after UnlockFacing" % kind] = "UnlockFacing ();\n\t\tLookAt (0);\n" in down
            checks["indian %s: the eating loop checks the talker" % kind] = (
                "IsDeadBody (Partner)" in pl[pl.index(INDIAN_LOOP.split("\n")[0], pl.index(INDIAN_ANCHOR)):])
            checks["indian %s: no columbian edits" % kind] = P.MEMBER not in pl and P.EVENT_NEW not in pl
            checks["indian %s: again refused" % kind] = P.patch_paired(p, P.INDIAN_FILE) is None
            checks["indian %s: unpatch gives back the input" % kind] = P.unpatch(p, P.INDIAN_FILE) == t

    t = columbian()
    for name, anchor in (("member", P.MEMBER_ANCHOR), ("state", P.STATE_ANCHOR), ("PartnerDeath", P.EVENT),
                         ("Listen loop", P.LOOPS[0]), ("WaitingToTalk loop", P.LOOPS[1])):
        checks["columbian: %s anchor missing -> refused" % name] = P.patch_paired(t.replace(anchor, "\t// gone\n")) is None
        checks["columbian: %s anchor twice -> refused" % name] = P.patch_paired(t.replace(anchor, anchor + anchor)) is None
    checks["indian: no `state Listening` -> refused"] = P.patch_paired(indian().replace(INDIAN_ANCHOR, "\tstate Eat ()\n"),
                                                                       P.INDIAN_FILE) is None
    checks["indian: no eating loop -> refused"] = P.patch_paired(indian().replace("UB_Smile", "UB_Eat"), P.INDIAN_FILE) is None
    checks["columbian text as the indian file -> refused"] = P.patch_paired(columbian(), P.INDIAN_FILE) is None
    checks["unpatch of unpatched files: None"] = P.unpatch(columbian()) is None and P.unpatch(indian(), P.INDIAN_FILE) is None

    files = {"Scripts\\C4_ColombianRainForest\\C4_1_ColumbianPairedGuard.sdl": columbian().encode("latin-1"),
             "Scripts/x/c4_1_indianpairedguard.SDL": indian().encode("latin-1"),
             "Scripts/x/Guard.sdl": columbian().encode("latin-1"),
             "Scripts/x/C4_1_ColumbianPairedGuard.sdl.bak": columbian().encode("latin-1")}
    out = P.patch("C4_1", files.__getitem__, list(files))
    checks["patch(): the two paired-guard files only"] = sorted(out) == sorted(list(files)[:2]) and all(
        P.MARK.encode() in v for v in out.values())
    checks["patch(): other levels untouched"] = P.patch("C4_2", files.__getitem__, list(files)) == {}

    mixed = columbian().replace(P.MEMBER_ANCHOR, P.MEMBER_ANCHOR.replace("\n", "\r\n"))
    mp = P.patch_paired(mixed)
    print("info: a mixed-line-end file comes back %s" % (
        "all CRLF" if mp and mp.count("\r\n") == mp.count("\n") else "with its own line ends" if mp else "refused"))

    for k, v in checks.items(): print("%-70s %s" % (k, "ok" if v else "FAIL"))
    ok = all(checks.values())
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
