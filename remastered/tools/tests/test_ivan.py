"""Automated headless test: Ivan's cut lines and dead-body reaction (features ivan_lines, ivan_body_reaction, rr_ivan.py).

Static: the release's C2_1 Ivan.sdl has the four lines, the "!!" typo fixed, and no precompiled PSCR entry.
Live: C2_1 test copy whose Ivan drives to the deal right after load (his Init ends in DriveToWarehouse instead of
Guard; normally all six Dutch gang members must die first). 47 stays at the level start, out of sight, so Ivan
reaches the deal spot alone: expected RRSAY C2_1/Dialog/Ivan/3/1I (nobody here), no script errors.
Live 2 (2026-12-24): nobody comes, Ivan leaves (LeaveDeal; the 60 s wait cut to 2 s) and a dead gang member lies on his way to the
car: he must not turn back to it (no line 4), and the level must end as it does without a body. UNFIX (--unfix): bRRAtDeal stays set.
Not covered here (playtest): line 5 (meet him without the case), line 4 (a body in view at the deal), line 2.
"""
import os, re, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, pscr, rr_ivan, c47spk as S

STOCK = "--stock" in sys.argv   # the clean install's C2_1 (features ivan_lines / ivan_body_reaction off): expected FAIL
UNFIX = "--unfix" in sys.argv
MUTATE = [("const", "STOCK", True), ("const", "UNFIX", True)]   # tests/mutate.py (batch 6 notes: tasks/notes/test-audit-antigravity.md)
REL = os.path.join(C47, "Hitman Codename 47 GOG FRESH") if STOCK else os.path.join(C47, "build", "release")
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

def build_leave(p):
    import testcopy
    build(p); z = zipfile.ZipFile(p); n = member(z); t = z.read(n).decode("latin-1"); z.close()
    nl = "\r\n" if "\r\n" in t else "\n"; t = t.replace("\r\n", "\n")
    def sub(a, b):
        nonlocal t; assert t.count(a) == 1, a; t = t.replace(a, b)
    sub("\t\tsleep(60.0); // wait maximum one minut\n", "\t\tsleep(2.0);\n")
    sub("\t\t// Deal done - walk to car\n", '\t\tSystem.print("RRTEST leaves");\n\t\tsleep(3.0);\n')
    sub("\t\tTrackLinkObj.Hide();\n\t\tTrackLinkObj.SendCommand(IvanCar", '\t\tSystem.print("RRTEST in the car");\n\t\tTrackLinkObj.Hide();\n\t\tTrackLinkObj.SendCommand(IvanCar')
    sub("\t\t// Terminate level\n", '\t\tSystem.print("RRTEST level ends");\n')
    if UNFIX: t, k = re.subn(r"\t\tbRRAtDeal = false;\t\t// R&R: he is leaving[^\n]*\n", "", t); assert k == 1
    testcopy.make(p, p, scripts={n: t.replace("\n", nl).encode("latin-1")})

def leave():
    """The body: DutchGangMember01, put 2.5 m in front of Ivan when he starts to leave, and killed there."""
    from test_subtitle_clear import DIE
    from test_blend_in import put_char
    from test_hunt_ai import name_of
    from detection_rig import view_dir
    path, rel = headless.cached_level("C2_RotterdamHarbor", build_leave, key=("ivan_leave", UNFIX),
                                      depends=[LVL, os.path.join(TOOLS, "rr_ivan.py"), __file__])
    log = []; seen = {}
    try:
        g = headless.Game(rel, cmds=["god 1"], text=True, lock=True)   # not "invisible 1": with it nobody sees anything, bodies included
        try:
            g.capture_log(); names = {name_of(g, t): t for t in g.characters()}
            ivan = next(t for n, t in names.items() if n and "ivan" in n.lower())
            gang = sorted(n for n in names if n and "dutchgang" in n.lower())
            t0 = now = g.time(); spot = None
            while now - t0 < 330 and "level ends" not in seen:
                # his "level ends" comes with MSG_TerminateLevel in the same step, and a game started straight into a level
                # quits when it is over (the crash on "read failed at 3510d0", 2026-12-24): what he said last decides below
                gone = None
                try: g.advance(0.25); now = g.time()
                except (RuntimeError, OSError) as e: gone = e        # headless.GameGone (a RuntimeError), or the bare read error
                for l in g.take_log():
                    log.append((round(now - t0, 1), l.strip()))
                    for k in ("leaves", "in the car", "level ends"):
                        if "RRTEST " + k in l: seen.setdefault(k, now - t0)
                if gone:
                    print("the game is gone:", gone); print("\n".join("   %s %s" % x for x in log[-25:]))
                    if "level ends" not in seen: raise gone
                    break
                if "leaves" in seen and spot is None:
                    p = g.char_pos(ivan); fx, fz = view_dir(g, ivan)
                    spot = (p[0] + 250 * fx, p[1] + 20, p[2] + 250 * fz); v = names[gang[0]]
                    put_char(g, v, spot); g.remote.call(g.p.modules()["hitmandlc.dlc"] + (DIE - 0x0fcc0000), (), this=v); g.advance(0.5)
                    print("Ivan at %s, the body (%s, dead %s) at %s" % ([round(x) for x in p], gang[0], g.p.read(v + 0x76e, 1)[0], [round(x) for x in g.char_pos(v)]))
        finally: g.close()
    finally:
        if os.path.exists(path): os.remove(path)
    said = [(t, l[-24:]) for t, l in log if "RRSAY C2_1/Dialog/Ivan" in l]
    print("Ivan leaves:", {k: round(v, 1) for k, v in seen.items()}, "said", said)
    check("he leaves the deal", "leaves" in seen)
    check("no body turns him back once he leaves", not any("/4/1I" in l for _, l in said))
    check("he gets into the car and the level ends", "in the car" in seen and "level ends" in seen)

def live():
    path, rel = headless.cached_level("C2_RotterdamHarbor", build, key=("ivan", 1, STOCK),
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
    if "--static" not in sys.argv:
        if not UNFIX: live()
        if not STOCK: leave()
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
