"""Automated test: single cut lines (feature small_lines, tools/rr_small_lines.py).

Static: each target script in the release plays its line (Dialog.OneLiner("<res>")) and has no precompiled PSCR entry.
Live (compile check): C1_4, C3_1 and C5_1 run 15 s headless without script errors. The moments themselves (soup
poisoned, Lee Hong 20 s at dinner, leaving Wulff's room, antidote handed over) are playtest items; for Lee Hong,
tests/test_dinner.py's copy (dinner after 3 s, 47 at the table) shows RRSAY C1_4/Dialogs_1/LeeHong/1L about 20 s in.
"""
import os, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, pscr, rr_small_lines as M, c47spk as S

STOCK = "--stock" in sys.argv   # the static part reads the clean install's levels (small_lines is a level-script feature)
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (batch 11: tasks/notes/audit-batch11.md)   # static part only: the live part is a compile check
REL = os.path.join(C47, "Hitman Codename 47 GOG FRESH") if STOCK else os.path.join(C47, "build", "release")
LEVELS = {"C1_4": "C1_HongKong/C1_4.zip", "C3_1": "C3_BudapestHotel/C3_1.zip", "C5_1": "C5_Sanitarium/C5_1.zip"}
ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra))

def static():
    for tag, rel in LEVELS.items():
        p = os.path.join(REL, rel); z = zipfile.ZipFile(p)
        ver, ents = pscr.split(S.Level(p).root.find("RCSP").maindata)
        for spec in M.SPECS[tag]:
            base, res = spec[0], spec[3]
            n = [m for m in z.namelist() if m.lower().endswith("/" + base)][0]; t = z.read(n).decode("latin-1")
            check("%s %s says %s" % (tag, base, res), 'Dialog.OneLiner("%s");' % res in t)
            check("  no precompiled entry", not any(e[0].replace(chr(92), "/").lower().endswith("/" + base) for e in ents))

def live():
    for tag, rel in LEVELS.items():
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
        check("%s runs, no script errors" % tag, alive and not errs, "; ".join(errs[:3]))

if __name__ == "__main__":
    static()
    if "--static" not in sys.argv: live()
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
