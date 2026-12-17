"""Automated headless test: Ivan's cut lines and dead-body reaction (features ivan_lines, ivan_body_reaction, rr_ivan.py).

Static: the release's C2_1 Ivan.sdl has the four lines, the "!!" typo fixed, and no precompiled PSCR entry.
Live: C2_1 test copy whose Ivan drives to the deal right after load (his Init ends in DriveToWarehouse instead of
Guard; normally all six Dutch gang members must die first). 47 stays at the level start, out of sight, so Ivan
reaches the deal spot alone: expected RRSAY C2_1/Dialog/Ivan/3/1I (nobody here), no script errors.
Not covered here (playtest): line 5 (meet him without the case), line 4 (a body in view at the deal), line 2.
"""
import os, re, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, pscr, rr_ivan, c47spk as S

REL = os.path.join(C47, "build", "release")
LVL = os.path.join(REL, "C2_RotterdamHarbor", "C2_1.zip")
ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra))

def member(z):
    return [n for n in z.namelist() if n.lower().endswith(rr_ivan.MEMBER_GLOB)][0]

def static():
    z = zipfile.ZipFile(LVL); t = z.read(member(z)).decode("latin-1")
    check("Ivan lines in the script", all('"%s%d/1I"' % (rr_ivan.PFX, k) in t for k in (2, 3, 4, 5)))
    if "bLookingAtBody" in t: check("typo fixed", "!!bLookingAtBody" not in t and "if(!bLookingAtBody && bRRAtDeal" in t)
    else: print("skip typo fixed (ivan_body_reaction off)")
    ver, ents = pscr.split(S.Level(LVL).root.find("RCSP").maindata)
    check("no precompiled entry for Ivan", not any(e[0].replace(chr(92), "/").lower().endswith("/ivan.sdl") for e in ents))

def build(p):
    import testcopy
    z = zipfile.ZipFile(LVL); n = member(z); t = z.read(n).decode("latin-1")
    init = t[t.index("state Init()"):t.index("state WaitForWarehouse()")]
    assert init.count("SwitchState(Guard);") == 1
    t = t.replace(init, init.replace("SwitchState(Guard);", 'System.print("RRTEST drive"); SwitchState(DriveToWarehouse);'))
    testcopy.make(LVL, p, scripts={n: t.encode("latin-1")})

def live():
    path, rel = headless.cached_level("C2_RotterdamHarbor", build, key=("ivan", 1),
                                      depends=[LVL, os.path.join(TOOLS, "rr_ivan.py"), __file__])
    said = []; errs = []; drive = False
    try:
        g = headless.Game(rel, cmds=["god 1"], text=True, lock=True)
        try:
            g.capture_log()
            for _ in range(360):                                  # up to 180 s of game time (drive + walk in)
                g.advance(0.5)
                for l in g.take_log():
                    if os.environ.get("IVAN_DEBUG"): print(l)
                    if "RRTEST drive" in l: drive = True
                    m = re.search(r"\[\s*([\d.]+)\] : RRSAY (C2_1/Dialog/Ivan/\S+)", l)
                    if m: said.append((float(m.group(1)), m.group(2)))
                    if "rror" in l and "Unable to locate actor" not in l: errs.append(l)   # SetActorX(0) on our one-actor lines (harmless, by design)
                if said: break
            g.advance(3.0)
            for l in g.take_log():
                if "rror" in l and "Unable to locate actor" not in l: errs.append(l)   # SetActorX(0) on our one-actor lines (harmless, by design)
            alive = g.alive()
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)
    print("Ivan said:", said)
    check("test copy started Ivan's drive", drive or bool(said))   # its print can come before the log is attached
    check("Ivan called out at the empty deal spot (Ivan/3/1I)", any(s.endswith("/3/1I") for _, s in said))
    check("no script errors", not errs, "; ".join(errs[:3]))
    check("the game is still running", alive)

if __name__ == "__main__":
    static()
    if "--static" not in sys.argv: live()
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
