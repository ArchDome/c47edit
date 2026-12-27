"""Automated test: alternative conversation takes and the clone orders (features dialog_variants, clone_orders:
tools/rr_dialog_variants.py, tools/rr_clone_orders.py).

Static: C3_1 FritzFuchs.sdl picks Dentist/1-3 in the sauna, C5_2 Scientist.sdl picks Professor/5-8 in FinalBattle,
neither script has a precompiled PSCR entry left (the game compiles them from the zip).
Live (compile check): load C3_1 and C5_2 headless for 15 s of game time each; the script log must show no compile
or run-time errors (a compile error in a script = that character has no AI and the log says why).
The variants themselves need the sauna chat / final battle: playtest.
"""
import os, re, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, pscr, c47spk as S

# the module switch (tests/mutate.py const): the static checks read the CLEAN install's levels (dialog_variants / clone_orders off) instead
# of build/release (the live part is a compile check of the TEST install either way)
STOCK = "--stock" in sys.argv
MUTATE = [("const", "STOCK", True)]
REL = os.path.join(C47, "Hitman Codename 47 GOG FRESH" if STOCK else os.path.join("build", "release"))
LEVELS = {"C3_BudapestHotel/C3_1.zip": ("fritzfuchs.sdl", ['"C3_1/Dialog/Dentist/2/"', '"C3_1/Dialog/Dentist/3/"']),
          "C5_Sanitarium/C5_2.zip": ("scientist.sdl", ['"C5_2/Dialog/Professor/5/1P"', '"C5_2/Dialog/Professor/6/1P"',
                                                       '"C5_2/Dialog/Professor/8/1P"', "RRCloneSay(iRRClone, sRRAnswer);"])}
ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra))

def static():
    for rel, (base, needles) in LEVELS.items():
        p = os.path.join(REL, rel); z = zipfile.ZipFile(p)
        n = [m for m in z.namelist() if m.lower().endswith("/" + base)][0]; t = z.read(n).decode("latin-1")
        check("%s %s has the variants" % (os.path.basename(rel), base), all(x in t for x in needles) and "iRRPick" in t)
        ver, ents = pscr.split(S.Level(p).root.find("RCSP").maindata)
        check("  no precompiled entry", not any(e[0].replace(chr(92), "/").lower().endswith("/" + base) for e in ents))

def live():
    for rel in LEVELS:
        errs = []
        g = headless.Game(rel, cmds=["god 1"], text=True, lock=True)
        try:
            g.capture_log()
            for _ in range(30):
                g.advance(0.5)
                errs += [l for l in g.take_log() if "rror" in l]
            alive = g.alive()
        finally:
            g.close()
        check("%s loads, no script errors" % rel, alive and not errs, "; ".join(errs[:3]))

if __name__ == "__main__":
    static()
    if "--static" not in sys.argv: live()
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
