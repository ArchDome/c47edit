"""Static test (no game, instant): the text edits of tools/rr_dodge.py (switch dodge_cooldown), on a tiny made-up Guard.sdl
built from the module's own anchors (no game file is read).

  1. patch_guard adds the member, the RRMayDodge function and the guarded EvadeLeftRight, each once, in that order of
     the file; everything else is left as it was;
  2. line ends: an LF file, a CRLF file and a MIXED file (the built Guard.sdl mixes them) each get the line ends of the
     spot an edit lands on; unpatch gives back the exact input in all three;
  3. refused (None): a file already patched, a file missing one anchor, a file with an anchor twice; unpatch of an
     unpatched file;
  4. patch() only touches guard.sdl (any folder, any case) and only in C4_1.
exit 0 = every check passes
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS)
import rr_dodge as D

OLD_HEAD = "\t\t\t\t\tif (bHitmanVisible) {\n"

def guard(nl="\n", mixed=False):
    """A made-up Guard.sdl holding the three anchors. mixed: the member and function parts CRLF, the rest LF."""
    head = "class Guard {\n\tint        iRefTarget;\n" + D.MEMBER_ANCHOR + "\tbool       bHitmanVisible;\n\n"
    func = "\tfunction Other() {\n\t}\n\n" + D.FUNC_ANCHOR + "\t\tSystem.print(\"begin\");\n\t}\n\n"
    tail = ("\tstate AttackTarget() {\n\t\thandleEvent(inevent ev) {\n\t\t\tMSG_RequestPointerOptions: {\n" + D.OLD +
            "\t\t\t\t\t\t}\n\t\t\t\t\t}\n\t\t\t\t}\n\t\t\t}\n\t\t}\n\t}\n}\n")
    if mixed: return (head + func).replace("\n", "\r\n") + tail
    return (head + func + tail).replace("\n", nl)

def main():
    checks = {}
    for kind, text in (("LF", guard()), ("CRLF", guard("\r\n")), ("mixed", guard(mixed=True))):
        p = D.patch_guard(text)
        ok = p is not None
        checks["%s: patched" % kind] = ok
        if not ok: continue
        crlf = kind == "CRLF"
        m = D.MEMBER.replace("\n", "\r\n") if kind != "LF" else D.MEMBER
        f = D.FUNC.replace("\n", "\r\n") if kind != "LF" else D.FUNC
        n = D.NEW.replace("\n", "\r\n") if crlf else D.NEW
        checks["%s: member, function, guarded dodge each once" % kind] = p.count(m) == 1 and p.count(f) == 1 and p.count(n) == 1
        checks["%s: the stock dodge line is gone" % kind] = "\t\t\t\t\t\tswitchState(EvadeLeftRight);" not in p
        checks["%s: member after its anchor, function before OnBeginGuard" % kind] = (
            p.index(m) > p.index(D.MEMBER_ANCHOR.rstrip("\n")) and p.index(f) < p.index(D.FUNC_ANCHOR.rstrip("\n")))
        checks["%s: line ends as the spot had them" % kind] = (
            (kind == "LF" and "\r" not in p) or (crlf and p.replace("\r\n", "").count("\n") == 0) or
            (kind == "mixed" and p.count("\r\n") == text.count("\r\n") + m.count("\r\n") + f.count("\r\n")
             and p.endswith("}\n}\n") and not p.endswith("\r\n")))
        checks["%s: patching again is refused" % kind] = D.patch_guard(p) is None
        u = D.unpatch(p)
        checks["%s: unpatch gives back the input exactly" % kind] = u == text
    checks["the function numbers are the module's (%.1f m, %.1f s + %.1f s)" % (D.DODGE_M, D.DODGE_S, D.DODGE_RND)] = (
        "< %.1f)" % D.DODGE_M in D.FUNC and "fRRNow + %.1f + System.random() * %.1f;" % (D.DODGE_S, D.DODGE_RND) in D.FUNC)

    t = guard()
    checks["no member anchor: refused"] = D.patch_guard(t.replace(D.MEMBER_ANCHOR, "")) is None
    checks["no OnBeginGuard: refused"] = D.patch_guard(t.replace(D.FUNC_ANCHOR, "\tfunction OnBegin() {\n")) is None
    checks["no stock dodge: refused"] = D.patch_guard(t.replace(D.OLD, OLD_HEAD + "\t\t\t\t\t\tFire();\n")) is None
    checks["member anchor twice: refused"] = D.patch_guard(t.replace(D.MEMBER_ANCHOR, D.MEMBER_ANCHOR * 2)) is None
    checks["unpatch of an unpatched file: None"] = D.unpatch(t) is None
    checks["empty text: refused"] = D.patch_guard("") is None

    files = {"Scripts\\AllLevels\\Std\\Guard.sdl": guard().encode("latin-1"), "Scripts/x/GUARD.SDL": guard().encode("latin-1"),
             "Scripts/x/Guard2.sdl": guard().encode("latin-1"), "Scripts/x/NotGuard.sdl": guard().encode("latin-1")}
    out = D.patch("C4_1", files.__getitem__, list(files))
    checks["patch(): C4_1 guard.sdl in any folder / case, nothing else"] = sorted(out) == sorted(
        ["Scripts\\AllLevels\\Std\\Guard.sdl", "Scripts/x/GUARD.SDL"]) and all(D.MARK.encode() in v for v in out.values())
    checks["patch(): other levels untouched"] = D.patch("C4_2", files.__getitem__, list(files)) == {} and \
        D.patch("C1_1", files.__getitem__, list(files)) == {}

    for k, v in checks.items(): print("%-70s %s" % (k, "ok" if v else "FAIL"))
    ok = all(checks.values())
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
