"""Automated test: the Colombian soldiers' Spanish curses (feature guard_curses, tools/rr_guard_curses.py).

Static: C4_1-C4_3's Guard.sdl has RRCurse in OnAttackTargetPlaySound; other levels' Guard.sdl does not.
Live (compile check): C4_1 headless with god mode for 40 s of game time, 47 walks nowhere; the script log must show no
errors. If a soldier happens to attack, any RRSAY C4_1/Dialog/Guard/5/<n>G line is printed (n 1..12).
The curse itself in a fight: playtest (get spotted by soldiers in C4_1).
"""
import glob, os, re, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, rr_guard_curses as C

STOCK = "--stock" in sys.argv   # the clean install's levels (feature guard_curses off): expected FAIL (static part)
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (batch 5 proofs: tasks/notes/test-audit-antigravity.md)
REL = os.path.join(C47, "Hitman Codename 47 GOG FRESH") if STOCK else os.path.join(C47, "build", "release")
ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra))

def static():
    for z in sorted(glob.glob(os.path.join(REL, "C*", "C?_?.zip"))):
        tag = os.path.basename(z)[:4]; zi = zipfile.ZipFile(z)
        g = [n for n in zi.namelist() if n.lower().endswith("/guard.sdl")]
        if not g: continue
        has = "function int RRCurse()" in zi.read(g[0]).decode("latin-1")
        check("%s Guard.sdl %s RRCurse" % (tag, "has" if tag in C.LEVELS else "has no"), has == (tag in C.LEVELS))

def live():
    errs = []; said = []
    g = headless.Game("C4_ColombianRainForest/C4_1.zip", cmds=["god 1"], text=True, lock=True)
    try:
        g.capture_log()
        for _ in range(80):
            g.advance(0.5)
            for l in g.take_log():
                if "rror" in l: errs.append(l)
                m = re.search(r"RRSAY (C4_1/Dialog/Guard/5/\d+G)", l)
                if m: said.append(m.group(1))
        alive = g.alive()
    finally:
        g.close()
    print("curses heard:", said)
    check("C4_1 runs, no script errors", alive and not errs, "; ".join(errs[:3]))

if __name__ == "__main__":
    static()
    if "--static" not in sys.argv: live()
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
