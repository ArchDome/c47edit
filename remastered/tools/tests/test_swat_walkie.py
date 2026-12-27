"""Automated headless test: C5_1's dispatcher radio call after the SWAT raid starts (mod/features.ini [levels]
swat_walkie = yes by default; build_mod puts tools/rr_cut_chats.patch_swat into SwatActivate.sdl). The three cut lines
SwatOfficer/Walkie/1S-3S ("bald male Caucasian in a black suit / armed and dangerous / take out the target on sight")
play one after the other right after the go code. Note: rr_cut_chats.py says the C5_1 walkie stays OFF "until seen
live" (TARGETS has only C3_1, so test_cut_chats skips C5_1), but the swat_walkie switch ships it anyway: this test is
that first live look.

Static (always, and alone with `--static`; skipped when the switch is off): the built C5_1's SwatActivate.sdl requests
the three lines (RRSAY ... + Dialog.OneLiner) after the SwatGoCode line, and the level has no precompiled PSCR entry
for it (it compiles at load).
Live: a test copy of the built C5_1 (the patch applied here when the build has it off; `--stock` = the clean
install's SwatActivate.sdl, expected FAIL), with one test-only line: System.print("RRSW gocode") just before the go
code is sent. god 1, no plugins, muted, text hook on. The route of test_c5_swat_search.py: 40 s for the arrival, then
47 (invisible) is put at TriggerSwat (2nd floor), which starts the raid; the SWAT cut sequence plays as in the game.
The test then waits up to RAID_WAIT s for the go code and LINES_WAIT s more for the lines, and samples the SWAT men
(world positions) to see the raid go on.
PASS: static checks; "RRSW gocode" seen; RRSAY 1S, 2S, 3S in that order, once each, the first within FIRST_S s of the
go code and each next >= GAP_S s after the one before (they must not talk over each other); the engine logs each line
being played ("OneLiner: <key>", DialogScript.cpp, as test_intro_lines judges); a SWAT man moved > 2 m from where he stood at the go code within
LINES_WAIT s (the raid still runs); no script errors.
About 3-5 minutes (C5_1 load, ~40 s arrival, the raid's cut sequence, ~25 s of lines). Not RUN_ALONE: no keys, no
mouse, no menus, private level copy.
Not covered: how the radio sounds (sound=False) and whether the lines suit every disguise.
The subtitles' locale keys (capture_text) are printed, not judged: the 12-24 full run (first live run) had the three
lines requested and played but no key looked up in this muted test game; no other test shows that a Dialog line's
subtitle goes through that lookup.
"""
import configparser, os, re, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import numpy as np
import rr_cut_chats as M

REL = os.path.join(C47, "build", "release")
FRESH = os.path.join(C47, "Hitman Codename 47 GOG FRESH")
LEVEL = os.path.join("C5_Sanitarium", "C5_1.zip")
BASE = "swatactivate.sdl"
STOCK = "--stock" in sys.argv          # the clean install's SwatActivate.sdl: a module switch for mutate.py
STATIC_ONLY = "--static" in sys.argv
MUTATE = [("const", "STOCK", True)]
GO_OLD = '\t\t\tGeomObj.SendScriptCommand(rProfAss,      "SwatGoCode");\n'
GO_NEW = '\t\t\tSystem.print("RRSW gocode");\n' + GO_OLD
P0 = (931.0, 600.0, 2138.0)            # TriggerSwat (test_c5_swat_search.py): starts the raid
ARRIVAL = 40.0
RAID_WAIT = 120.0
LINES_WAIT = 35.0
FIRST_S = 2.0
GAP_S = 6.0

cp = configparser.ConfigParser(inline_comment_prefixes=(";",)); cp.read(os.path.join(C47, "mod", "features.ini"))
def on(k, default=True):
    for s in cp.sections():
        if cp.has_option(s, k): return cp.get(s, k).strip().lower() in ("yes", "true", "1", "on")
    return default

def member(z, base): return [n for n in z.namelist() if n.lower().endswith("/" + base)][0]

def static_checks():
    import pscr, c47spk as S
    p = os.path.join(REL, LEVEL); z = zipfile.ZipFile(p); t = z.read(member(z, BASE)).decode("latin-1").replace("\r\n", "\n")
    go = t.find(M.SWAT_ANCHOR)
    after = [t.find('"RRSAY %s"' % r) for r in M.SWAT_RES]
    ver, ents = pscr.split(S.Level(p).root.find("RCSP").maindata)
    return [("SwatActivate.sdl requests the three Walkie lines after the go code, in order",
             go >= 0 and all(a > go for a in after) and after == sorted(after) and all(('Dialog.OneLiner("%s")' % r) in t for r in M.SWAT_RES), ""),
            ("no precompiled PSCR entry for it", not any(e[0].replace(chr(92), "/").lower().endswith("/" + BASE) for e in ents), "")]

def source(stock):
    import headless
    z = zipfile.ZipFile(os.path.join(headless.GAME, LEVEL)); n = member(z, BASE); t = z.read(n).decode("latin-1"); z.close()
    if stock:
        zc = zipfile.ZipFile(os.path.join(FRESH, LEVEL)); t = zc.read(member(zc, BASE)).decode("latin-1"); zc.close()
    elif "RRSAY" not in t: t = M.patch_swat(t)
    nl = "\r\n" if "\r\n" in t else "\n"; t = t.replace("\r\n", "\n")
    assert t.count(GO_OLD) == 1, "SwatActivate.sdl go code not as expected"
    return n, t.replace(GO_OLD, GO_NEW).replace("\n", nl)

def build(p, stock):
    import headless, testcopy
    n, t = source(stock)
    testcopy.make(os.path.join(headless.GAME, LEVEL), p, drop=("",), scripts={n: t.encode("latin-1")})

def d2(a, b): return float(np.linalg.norm((np.asarray(a) - np.asarray(b))[[0, 2]]))

def run(stock):
    import headless
    from test_suspicion import place
    from test_c5_swat_search import world_spots
    path, rel = headless.cached_level("C5_Sanitarium", lambda p: build(p, stock), key=("swat_walkie", stock, source(stock)[1]),
        depends=[os.path.join(headless.GAME, LEVEL), os.path.join(TOOLS, "rr_cut_chats.py")])
    r = dict(go=None, said=[], played={}, errs=[], moved=None, keys={})
    try:
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], text=True, lock=True, timeout=300)
        try:
            g.capture_log()
            name = lambda t: g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60)
            def swat():
                cs = [c for c in g.characters() if name(c).startswith("Police SWAT")]
                return list(zip(cs, world_spots(g, cs)))
            def log():
                for l in g.take_log():
                    if "RRSW gocode" in l and r["go"] is None: r["go"] = g.time()
                    m = re.search(r"RRSAY (\S+)", l)
                    if m: r["said"].append((g.time(), m.group(1)))
                    for res in M.SWAT_RES:
                        if "OneLiner: " + res in l: r["played"].setdefault(res, []).append(g.time())
                    if "rror" in l and "Unable to locate actor" not in l: r["errs"].append(l.strip()[:150])
                for t, k, s in g.take_text():
                    for res in M.SWAT_RES:
                        if k.strip("/").lower().endswith(res.split("/", 2)[2].lower()): r["keys"].setdefault(res, t)
            g.advance(ARRIVAL); log()
            g.cmd("invisible 1"); place(g, P0, 0.0); g.advance(1.0); log()
            while r["go"] is None and g.time() < ARRIVAL + RAID_WAIT:
                g.advance(0.5); log()
            if r["go"] is not None:
                at_go = dict(swat()); t_end = g.time() + LINES_WAIT
                while g.time() < t_end:
                    g.advance(0.5); log()
                    if r["moved"] is None and any(d2(p, at_go.get(c, p)) > 200 for c, p in swat()): r["moved"] = round(g.time() - r["go"], 1)
            r["alive"] = g.alive()
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)
    return r

def main():
    ok = True
    if on("swat_walkie") and not STOCK:
        for nm, good, extra in static_checks():
            print("%-4s static: %s %s" % ("ok" if good else "FAIL", nm, extra)); ok &= good
    else: print("static: skipped (%s)" % ("--stock" if STOCK else "swat_walkie = no: the live part applies the patch itself"))
    if STATIC_ONLY:
        print("PASS (static only)" if ok else "FAIL (static only)"); return 0 if ok else 1
    r = run(STOCK)
    go = r["go"]
    print("go code at %s s (47 put at TriggerSwat at %.0f s)" % (None if go is None else round(go, 1), ARRIVAL))
    print("lines requested: %s" % [(round(t - go, 1) if go else round(t, 1), s.split("/")[-1]) for t, s in r["said"]])
    print("played (engine 'OneLiner:' lines): %s" % {k.split("/")[-1]: [round(t - (go or 0), 1) for t in v] for k, v in r["played"].items()})
    print("locale keys looked up (shown, not judged): %s" % {k.split("/")[-1]: round(t, 1) for k, t in r["keys"].items()})
    print("a SWAT man moved > 2 m %s s after the go code; script errors: %d %s" % (r["moved"], len(r["errs"]), r["errs"][:3]))
    said = [s for t, s in r["said"]]; ts = [t for t, s in r["said"]]
    good = (go is not None and said == M.SWAT_RES and ts and ts[0] - go <= FIRST_S
            and all(b - a >= GAP_S for a, b in zip(ts, ts[1:])) and all(len(r["played"].get(k, [])) == 1 for k in M.SWAT_RES)
            and r["moved"] is not None and not r["errs"] and r.get("alive", False))
    ok = ok and good
    print("%s (%s): %d of 3 Walkie lines in order, %d played once each" % ("PASS" if ok else "FAIL", "stock" if STOCK else "fixed",
          sum(1 for a, b in zip(said, M.SWAT_RES) if a == b), sum(1 for k in M.SWAT_RES if len(r["played"].get(k, [])) == 1)))
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
