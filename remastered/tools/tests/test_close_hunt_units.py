"""Static test (no game, instant): the Guard.sdl edit of tools/rr_close_hunt.py (C4_1, needs hunt_ai), on a tiny made-up
Guard.sdl built from the module's own anchors (no game file is read).

  1. patch_guard puts BLOCK once between the walk to 47's last seen spot (ANCHOR) and the stock aim / Stand_Tense (NEXT);
     the rest is unchanged;
  2. it needs the hunt AI's RRHuntGo function in the file (rr_hunt_ai runs first): without it, None;
  3. LF and CRLF files keep their line ends; patching again is refused; unpatch gives back the exact input;
  4. refused (None): ANCHOR + NEXT missing, or there twice; unpatch of an unpatched file;
  5. patch() only touches guard.sdl (any folder / case) and only in C4_1.
Info only (printed, not judged): a file with MIXED line ends comes back with CRLF everywhere.
exit 0 = every check passes
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS)
import rr_close_hunt as C

HUNT = "\tfunction int RRHuntGo(float fx, float fy, float fz, bool bPath, float fSpeed) {\n\t\treturn 1;\n\t}\n\n"

def guard(nl="\n", hunt=True, site=1):
    t = ("class Guard {\n" + (HUNT if hunt else "") +
         "\tstate SlowApproachAiming() {\n" + (C.ANCHOR + C.NEXT) * site + "\t\t\tsleep(10.0);\n\t}\n}\n")
    return t.replace("\n", nl)

def main():
    checks = {}
    for nl, kind in (("\n", "LF"), ("\r\n", "CRLF")):
        t = guard(nl)
        p = C.patch_guard(t)
        checks["%s: patched" % kind] = p is not None
        if p is None: continue
        pl = p.replace("\r\n", "\n")
        checks["%s: BLOCK once, between the walk and the aim" % kind] = pl.count(C.BLOCK) == 1 and (C.ANCHOR + C.BLOCK + C.NEXT) in pl
        checks["%s: nothing else changed" % kind] = pl.replace(C.BLOCK, "") == t.replace("\r\n", "\n")
        checks["%s: line ends kept" % kind] = (p.count("\n") == p.count("\r\n")) if kind == "CRLF" else "\r" not in p
        checks["%s: again refused" % kind] = C.patch_guard(p) is None
        checks["%s: unpatch gives back the input" % kind] = C.unpatch(p) == t
    checks["no RRHuntGo (hunt_ai not applied): refused"] = C.patch_guard(guard(hunt=False)) is None
    checks["no walk + aim site: refused"] = C.patch_guard(guard(site=0)) is None
    checks["the site twice: refused"] = C.patch_guard(guard(site=2)) is None
    checks["walk without the stock aim after it: refused"] = C.patch_guard(guard().replace(C.NEXT, "\t\t\tFire();\n")) is None
    checks["unpatch of an unpatched file: None"] = C.unpatch(guard()) is None

    files = {"Scripts\\AllLevels\\Std\\Guard.sdl": guard().encode("latin-1"), "Scripts/x/guard.SDL": guard().encode("latin-1"),
             "Scripts/x/MansionGuard.sdl": guard().encode("latin-1")}
    out = C.patch("C4_1", files.__getitem__, list(files))
    checks["patch(): C4_1 guard.sdl in any folder / case, nothing else"] = sorted(out) == sorted(list(files)[:2]) and all(
        C.MARK.encode() in v for v in out.values())
    checks["patch(): other levels untouched"] = C.patch("C4_3", files.__getitem__, list(files)) == {}

    mixed = guard().replace(HUNT, HUNT.replace("\n", "\r\n"))
    mp = C.patch_guard(mixed)
    print("info: a mixed-line-end file comes back %s" % (
        "all CRLF" if mp and mp.count("\r\n") == mp.count("\n") else "with its own line ends" if mp else "refused"))

    for k, v in checks.items(): print("%-70s %s" % (k, "ok" if v else "FAIL"))
    ok = all(checks.values())
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
