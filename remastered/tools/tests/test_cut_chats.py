"""Automated headless test: the casino barman's greeting and the SWAT radio dispatch (feature cut_chats,
tools/rr_cut_chats.py).

Static: the release's C3_1 Bartender.sdl and C5_1 SwatActivate.sdl carry the lines and have no precompiled PSCR entry.
Live (sound=False; the script prints "RRSAY <resource>" when it requests a line):
  C3_1 test copy: the barman's "47 within 3.5 m" opened up -> RRSAY Bartender/1/1B then /2H, once, no script errors.
  C5_1 test copy: SwatActivator's wait for the go code and for the cut sequence replaced by 1 s sleeps
  -> RRSAY SwatOfficer/Walkie/1S, 2S, 3S in order, >= 6 s apart, no script errors.
FINDING (2026-12-19): in a plain headless boot neither host script runs - Bartender.sdl (2nd-floor casino area) and
SwatActivator (C5_1, made only once the SWAT area is live) never print anything in 60-250 s of game time, so no
RRSAY appears. The request checks above therefore run only with env CUT_EXPECT=1 (use it once 47 is placed in the
casino / the SWAT area, e.g. with a hero teleport); by default the live part is a boot + compile smoke test.
Not covered (playtest): that 47 really passes within 3.5 m of the barman / the real cut sequence ends first; how it sounds.
`--static`: only the static checks.
"""
import os, re, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, pscr, rr_cut_chats as M, c47spk as S

REL = os.path.join(C47, "build", "release")
CASES = {"C3_BudapestHotel": ("C3_BudapestHotel/C3_1.zip", "bartender.sdl", [M.BAR_RES1, M.BAR_RES2]),
         "C5_Sanitarium": ("C5_Sanitarium/C5_1.zip", "swatactivate.sdl", M.SWAT_RES)}
if "C5_1" not in M.TARGETS: del CASES["C5_Sanitarium"]      # SWAT Walkie off until seen live (rr_cut_chats.py)
ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra))

def member(z, base): return [n for n in z.namelist() if n.lower().endswith("/" + base)][0]

def static():
    for lv, (rel, base, res) in CASES.items():
        p = os.path.join(REL, rel); z = zipfile.ZipFile(p); t = z.read(member(z, base)).decode("latin-1")
        check("%s %s has the lines" % (lv, base), all(('"%s"' % r) in t for r in res))
        ver, ents = pscr.split(S.Level(p).root.find("RCSP").maindata)
        check("  no precompiled entry", not any(e[0].replace(chr(92), "/").lower().endswith("/" + base) for e in ents))

def mk(lv):
    rel, base, res = CASES[lv]; src = os.path.join(REL, rel)
    def build(p):
        import testcopy
        z = zipfile.ZipFile(src); n = member(z, base); t = z.read(n).decode("latin-1").replace("\r\n", "\n")
        if lv.startswith("C3"):
            a = "GetDistanceToObject(iRefHitman) > 3.5"; assert t.count(a) == 1; t = t.replace(a, a.replace("3.5", "100000.0"))
            if os.environ.get("CUT_DEBUG"): t = t.replace("\tfunction RRBarPoll() {\n", "\tfunction RRBarPoll() {\n\t\tSystem.print(\"RRBAR poll\");\n")
        else:
            if os.environ.get("CUT_DEBUG"): t = t.replace("iRefThis = GeomObj.Ref();", "iRefThis = GeomObj.Ref(); System.print(\"RRDBG swat ctor\");")
            a = "waitForCondition(bGotGoCode);"; assert t.count(a) == 1; t = t.replace(a, "sleep(1.0);")
            a = "waitForEvent(CutSequence_End);"; assert t.count(a) == 1; t = t.replace(a, "sleep(1.0);")
            a = 'GeomObj.SendCommand_i(rCutSequence, "CutSequence_Start", irefThis);'; t = t.replace(a, "")
        testcopy.make(src, p, scripts={n: t.encode("latin-1")})
    return build, src

def live():
    for lv, (rel, base, res) in CASES.items():
        if os.environ.get("CUT_ONLY") and not lv.startswith(os.environ["CUT_ONLY"]): continue
        build, src = mk(lv)
        path, lrel = headless.cached_level(lv, build, key=("cut_chats", 1, bool(os.environ.get("CUT_DEBUG"))),
                                           depends=[src, os.path.join(TOOLS, "rr_cut_chats.py"), __file__])
        said = []; errs = []
        try:
            g = headless.Game(lrel, cmds=["god 1"], text=True, lock=True)
            try:
                g.capture_log()
                for _ in range(int(os.environ.get("CUT_STEPS", "120"))):
                    g.advance(0.5)
                    for l in g.take_log():
                        if os.environ.get("CUT_DEBUG"): print(l)
                        m = re.search(r"\[\s*([\d.]+)\] : RRSAY (\S+)", l)
                        if m: said.append((float(m.group(1)), m.group(2)))
                        if "rror" in l and "Unable to locate actor" not in l: errs.append(l)
                    if len(said) >= len(res): break
                g.advance(10.0)
                for l in g.take_log():
                    m = re.search(r"\[\s*([\d.]+)\] : RRSAY (\S+)", l)
                    if m: said.append((float(m.group(1)), m.group(2)))
                alive = g.alive()
            finally:
                g.close()
        finally:
            if os.path.exists(path): os.remove(path)
        print(lv, "said:", said)
        if os.environ.get("CUT_EXPECT"):      # only when the host script is alive (see the docstring)
            check("%s requests %s in order, once" % (lv, [r.split("/")[-1] for r in res]), [s for _, s in said] == res)
            if lv.startswith("C5"):
                check("  >= 6 s apart", all(b[0] - a[0] >= 6.0 for a, b in zip(said, said[1:])))
        else:
            check("%s: no unexpected RRSAY at level start (host scripts are area-gated)" % lv, not said)
        check("%s no script errors, game alive" % lv, not errs and alive, "; ".join(errs[:3]))

if __name__ == "__main__":
    static()
    if "--static" not in sys.argv: live()
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
