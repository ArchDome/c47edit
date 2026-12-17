"""Automated headless test: 47's cut mission-start lines in C1_1 and C4_1 (feature intro_lines, tools/rr_intro_lines.py).

Static: the host scripts (C1_1 Pedestrian.sdl, C4_1 C4_1_IndianChief.sdl) start in RRIntro and play the line.
Live: a test copy of each level whose line waits 8 s (DELAY: our System.print reaches the log only once capture_log has run); within 18 s of game time the script log must show RRSAY <the line> exactly once, and
no script errors in 15 s. (If C1_1's pedestrians only spawn later, the line is late: the timing is printed.)
"""
import os, re, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, rr_intro_lines as I

REL = os.path.join(C47, "build", "release")
LEVELS = {"C1_1": "C1_HongKong/C1_1.zip", "C4_1": "C4_ColombianRainForest/C4_1.zip"}
ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra))

def static():
    for tag, rel in LEVELS.items():
        z = zipfile.ZipFile(os.path.join(REL, rel)); base, res = I.TARGETS[tag]
        n = [m for m in z.namelist() if m.lower().endswith("/" + base)][0]; t = z.read(n).decode("latin-1")
        check("%s %s starts in RRIntro with %s" % (tag, base, res), "setStartState(RRIntro);" in t and 'Dialog.OneLiner("%s")' % res in t)

DELAY = 8.0     # test copy: the line waits 8 s, not 2 (System.print only reaches the log once capture_log has run,
                # and the level can be past 2 s by then: 2026-12-03 the engine's own "OneLiner:" entry was there, ours not)
def build(rel, p):
    import testcopy
    src = os.path.join(REL, rel); z = zipfile.ZipFile(src); base = I.TARGETS[os.path.basename(rel)[:4]][0]
    n = [m for m in z.namelist() if m.lower().endswith("/" + base)][0]; t = z.read(n).decode("latin-1")
    i = t.index("state RRIntro()"); j = t.index("sleep(2.0);", i)
    testcopy.make(src, p, scripts={n: (t[:j] + "sleep(%.1f);" % DELAY + t[j + len("sleep(2.0);"):]).encode("latin-1")})

def live():
    for tag, rel in LEVELS.items():
        res = I.TARGETS[tag][1]; said = []; errs = []
        path, crel = headless.cached_level(os.path.dirname(rel), lambda p, rel=rel: build(rel, p), key=("intro_lines", DELAY, rel),
                                           depends=[os.path.join(REL, rel), os.path.join(TOOLS, "rr_intro_lines.py"), __file__])
        g = headless.Game(crel, cmds=["god 1"], text=True, lock=True)
        try:
            g.capture_log()
            for _ in range(50):
                g.advance(0.5)
                for l in g.take_log():
                    m = re.search(r"\[\s*([\d.]+)\] : RRSAY (\S+)", l)
                    if m and m.group(2) == res: said.append(float(m.group(1)))
                    if "rror" in l and "Unable to locate actor" not in l: errs.append(l)   # SetActorX(0) on our one-actor lines (harmless, by design)
            alive = g.alive()
        finally:
            g.close()
            if os.path.exists(path): os.remove(path)
        print(tag, "line at", said)
        check("%s: the line played once, on time" % tag, len(said) == 1 and said[0] < DELAY + 10.0, str(said))
        check("%s: no script errors" % tag, alive and not errs, "; ".join(errs[:3]))

if __name__ == "__main__":
    static()
    if "--static" not in sys.argv: live()
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
