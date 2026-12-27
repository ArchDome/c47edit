"""Automated test: 47's cut lines to guard dogs (feature dog_lines, tools/rr_dog_lines.py).

Static: C2_1 and C2_2's GuardDog.sdl call RRDogLine() in BiteHitman; no precompiled entry is left for a dog script.
Live (compile check): C2_1 and C2_2 run 15 s headless without script errors. The lines themselves: playtest (let a
Doberman in C2_1's dog yards go for 47).
"""
import os, re, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, pscr, c47spk as S

# the module switch (tests/mutate.py const): the static checks read the CLEAN install's levels (dog_lines off) instead
# of build/release (the live part is a compile check of the TEST install either way)
STOCK = "--stock" in sys.argv
MUTATE = [("const", "STOCK", True)]
REL = os.path.join(C47, "Hitman Codename 47 GOG FRESH" if STOCK else os.path.join("build", "release"))
LEVELS = ["C2_RotterdamHarbor/C2_1.zip", "C2_RotterdamHarbor/C2_2.zip"]
ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra))

def static():
    for rel in LEVELS:
        p = os.path.join(REL, rel); z = zipfile.ZipFile(p)
        n = [m for m in z.namelist() if m.lower().endswith("/guarddog.sdl")][0]; t = z.read(n).decode("latin-1")
        check("%s GuardDog.sdl hooked" % os.path.basename(rel), "function RRDogLine()" in t and "OnBiteHitman();\n\t\tRRDogLine();" in t.replace("\r\n", "\n"))
        sdl = [m for m in z.namelist() if m.lower().endswith(".sdl")]
        dogs = {os.path.basename(m).lower() for m in sdl if "guarddog.sdl" in z.read(m).decode("latin-1").lower() or m.lower().endswith("/guarddog.sdl")}
        ver, ents = pscr.split(S.Level(p).root.find("RCSP").maindata)
        left = [e[0] for e in ents if e[0].replace(chr(92), "/").split("/")[-1].lower() in dogs]
        check("  no precompiled dog scripts", not left, ", ".join(left))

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
        check("%s runs, no script errors" % rel, alive and not errs, "; ".join(errs[:3]))

if __name__ == "__main__":
    static()
    if "--static" not in sys.argv: live()
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
