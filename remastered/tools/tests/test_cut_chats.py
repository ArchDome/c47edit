"""Automated headless test: the casino barman's greeting and the SWAT radio dispatch (feature cut_chats,
tools/rr_cut_chats.py).

Static: the release's C3_1 Bartender.sdl and C5_1 SwatActivate.sdl carry the lines and have no precompiled PSCR entry.
Live (sound=False; the script prints "RRSAY <resource>" when it requests a line):
  C3_1 as built, scripts untouched: 47 at his start (far from the casino) for 20 s -> silence; 47 then put within
  3.5 m of the barman -> RRSAY Bartender/1/1B then /2H; 30 s more -> nothing again (once), no script errors.
  C5_1 (only while rr_cut_chats.TARGETS has it): SwatActivator's waits replaced by 1 s sleeps; the lines are checked
  with env CUT_EXPECT=1 only, because SwatActivator is made only once the SWAT area is live.
Until 2026-12-24 the default C3_1 run EXPECTED silence ("the host script never runs, area-gated", 12-19). That silence
was the Q62 bug (Bartender.sdl did not compile at load, so the barman had no AI): with the fix he runs from the start.
Not covered (playtest): a real walk up to the bar, the "nobody else is speaking" gate, how it sounds.
`--stock`: the clean install's C3_1 (no lines: expected FAIL). `--old-call`: the built barman with Q62's nested call put
back (does not compile: expected FAIL).
`--static`: only the static checks.
"""
import math, os, re, struct, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, pscr, rr_cut_chats as M, c47spk as S

REL = os.path.join(C47, "build", "release")
STOCK = "--stock" in sys.argv          # module switches for tests/mutate.py: the live barman check must go red
OLD_CALL = "--old-call" in sys.argv
MUTATE = [("const", "STOCK", True), ("const", "OLD_CALL", True)]
FRESH = os.path.join(C47, "Hitman Codename 47 GOG FRESH")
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
    rel, base, res = CASES[lv]; src = os.path.join(FRESH if STOCK else REL, rel)
    def build(p):
        import testcopy
        z = zipfile.ZipFile(src); n = member(z, base); t = z.read(n).decode("latin-1").replace("\r\n", "\n")
        if lv.startswith("C3"):
            if OLD_CALL:
                a = 'fRRNow + fRRT + 4.0'; assert t.count(a) == 1; t = t.replace(a, 'System.GetTime() + fRRT + 4.0')
        else:
            if os.environ.get("CUT_DEBUG"): t = t.replace("iRefThis = GeomObj.Ref();", "iRefThis = GeomObj.Ref(); System.print(\"RRDBG swat ctor\");")
            a = "waitForCondition(bGotGoCode);"; assert t.count(a) == 1; t = t.replace(a, "sleep(1.0);")
            a = "waitForEvent(CutSequence_End);"; assert t.count(a) == 1; t = t.replace(a, "sleep(1.0);")
            a = 'GeomObj.SendCommand_i(rCutSequence, "CutSequence_Start", irefThis);'; t = t.replace(a, "")
        testcopy.make(src, p, scripts={n: t.encode("latin-1")})
    return build, src

def dist(a, b): return math.dist(a, b) / 100.0        # world units are cm; the script's distances are metres

def barman(g):
    name = lambda t: g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60)
    found = [c for c in g.characters() if "bartender" in name(c).lower()]
    assert len(found) == 1, [name(c) for c in g.characters()]
    return found[0]

def put_hero(g, pos):
    """Teleport 47 (HeroObj vtable 0x5a0: set matrix + position, as test_npc_collision.place_hero_live)."""
    h = g.hero(); m = struct.pack("<9f", 1, 0, 0, 0, 1, 0, 0, 0, -1)
    g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (g.remote.alloc(m + bytes(16)), g.remote.alloc(struct.pack("<3f", *pos) + bytes(4))), this=h)

def run(g, secs, said, errs):
    for _ in range(int(secs * 2)):
        g.advance(0.5)
        for l in g.take_log():
            if os.environ.get("CUT_DEBUG"): print(l)
            m = re.search(r"\[\s*([\d.]+)\] : RRSAY (\S+)", l)
            if m: said.append((float(m.group(1)), m.group(2)))
            if "rror" in l and "Unable to locate actor" not in l: errs.append(l)

def live_bar(g, res, said, errs):
    run(g, 20.0, said, errs)
    bpos = g.char_pos(barman(g)); start = dist(g.hero_pos(), bpos)
    print("     barman at %s, 47 starts %.1f m away, said so far %s" % ([round(v) for v in bpos], start, said))
    check("  silent while 47 is far from the bar", start > 3.5 and not said, "(%.1f m, %s)" % (start, said))
    # a spot near him that holds (the bar counter may push 47 away from some sides)
    for off in ((150, 0, 0), (-150, 0, 0), (0, 0, 150), (0, 0, -150), (60, 0, 0)):
        put_hero(g, [bpos[0] + off[0], bpos[1] + off[1], bpos[2] + off[2]]); run(g, 1.0, said, errs)
        near = dist(g.hero_pos(), g.char_pos(barman(g)))
        if near < 3.0: break
    print("     47 put %.1f m from the barman" % near)
    check("  47 stands within 3.5 m of the barman", near < 3.5)
    for _ in range(60):                     # he looks between two idle animations
        if len(said) >= len(res): break
        run(g, 1.0, said, errs)
    run(g, 30.0, said, errs)                # 47 still there: no second greeting
    check("C3 barman says %s in order, once" % [r.split("/")[-1] for r in res], [s for _, s in said] == res, str(said))

def live():
    for lv, (rel, base, res) in CASES.items():
        if os.environ.get("CUT_ONLY") and not lv.startswith(os.environ["CUT_ONLY"]): continue
        build, src = mk(lv)
        path, lrel = headless.cached_level(lv, build, key=("cut_chats", 2, STOCK, OLD_CALL, bool(os.environ.get("CUT_DEBUG"))),
                                           depends=[src, os.path.join(TOOLS, "rr_cut_chats.py"), __file__])
        said = []; errs = []
        try:
            g = headless.Game(lrel, cmds=["god 1"], text=True, lock=True)
            try:
                g.capture_log()
                if lv.startswith("C3"):
                    live_bar(g, res, said, errs)
                else:
                    run(g, 70.0, said, errs)
                    if os.environ.get("CUT_EXPECT"):
                        check("C5 requests the radio lines in order, once", [s for _, s in said] == res, str(said))
                        check("  >= 6 s apart", all(b[0] - a[0] >= 6.0 for a, b in zip(said, said[1:])))
                    else:
                        check("C5: silent at level start (SwatActivator is area-gated)", not said, str(said))
                alive = g.alive()
            finally:
                g.close()
        finally:
            if os.path.exists(path): os.remove(path)
        print(lv, "said:", said)
        check("%s no script errors, game alive" % lv, not errs and alive, "; ".join(errs[:3]))

if __name__ == "__main__":
    if not STOCK: static()
    if "--static" not in sys.argv: live()
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
