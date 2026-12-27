"""Automated headless test: 47's cut mission-start line in C1_1 (and C4_1's stock line must survive) (feature intro_lines, tools/rr_intro_lines.py).

Static: the host script (C1_1 Pedestrian.sdl) starts in RRIntro and plays the line; C4_1 has none (stock plays it).
Live: a test copy of each level whose line waits 8 s (DELAY: our System.print reaches the log only once capture_log has run); within 18 s of game time the script log must show RRSAY <the line> exactly once, and
no script errors in 15 s. (If C1_1's pedestrians only spawn later, the line is late: the timing is printed.)
"""
import os, re, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, rr_intro_lines as I

STOCK = "--stock" in sys.argv   # the clean install's levels (feature intro_lines off): expected FAIL
REL = os.path.join(C47, "Hitman Codename 47 GOG FRESH") if STOCK else os.path.join(C47, "build", "release")
LEVELS = {"C1_1": "C1_HongKong/C1_1.zip"}
C41 = "C4_ColombianRainForest/C4_1.zip"; C41_LINE = "C4_1/Dialog/Hitman/1/1H"
ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra))

def static():
    for tag, rel in LEVELS.items():
        z = zipfile.ZipFile(os.path.join(REL, rel)); base, res = I.TARGETS[tag]
        n = [m for m in z.namelist() if m.lower().endswith("/" + base)][0]; t = z.read(n).decode("latin-1")
        check("%s %s starts in RRIntro with %s" % (tag, base, res), "setStartState(RRIntro);" in t and 'Dialog.OneLiner("%s")' % res in t)

def static_c41():
    """C4_1 must keep the STOCK arrival line only (its PSCR script C4_1_IntroSequence plays 1H at 11.6 s); our old extra
    line at 2 s (switchState right after the call) left the owner hearing nothing (playtests 030/031)."""
    z = zipfile.ZipFile(os.path.join(REL, C41))
    n = [m for m in z.namelist() if m.lower().endswith("/c4_1_indianchief.sdl")][0]
    check("C4_1 IndianChief has no RRIntro / extra 1H line", "RRIntro" not in z.read(n).decode("latin-1"))
    check("C4_1 stock IntroSequence script still in the pack", b"C4_1_IntroSequence.sdl" in z.read("Pack.SPK") and C41_LINE.encode() in z.read("Pack.SPK"))

def live_c41():
    """Engine log evidence: exactly one 'OneLiner: <1H>' within 20 s of the level start (from the stock script, ~11.6 s)."""
    n = 0
    g = headless.Game(C41.replace("/", os.sep), cmds=["god 1"], text=True, lock=True)
    try:
        g.capture_log()
        for _ in range(40):
            g.advance(0.5)
            n += sum(1 for l in g.take_log() if "OneLiner: " + C41_LINE in l)
    finally:
        g.close()
    check("C4_1: the arrival line is said once (engine log)", n == 1, "count %d" % n)

DELAY = 8.0     # test copy: the line waits 8 s, not 2 (System.print only reaches the log once capture_log has run,
                # and the level can be past 2 s by then: 2026-12-03 the engine's own "OneLiner:" entry was there, ours not)
LINE_BY_S = 18.0  # the line must be in the log before this game time: DELAY + 10 s slack (pedestrians spawning late);
                  # the run watches 25 s so a late line is seen and printed, not missed
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py: the clean C1_1 has no RRIntro (LINE_BY_S=8.0 only moved the pass line: batch 6 notes)
def build(rel, p):
    import testcopy
    src = os.path.join(REL, rel); z = zipfile.ZipFile(src); base = I.TARGETS[os.path.basename(rel)[:4]][0]
    n = [m for m in z.namelist() if m.lower().endswith("/" + base)][0]; t = z.read(n).decode("latin-1")
    if STOCK and "state RRIntro()" not in t: testcopy.make(src, p, scripts={}); return   # clean script: nothing to delay
    i = t.index("state RRIntro()"); j = t.index("sleep(2.0);", i)
    testcopy.make(src, p, scripts={n: (t[:j] + "sleep(%.1f);" % DELAY + t[j + len("sleep(2.0);"):]).encode("latin-1")})

def live():
    for tag, rel in LEVELS.items():
        res = I.TARGETS[tag][1]; said = []; errs = []
        path, crel = headless.cached_level(os.path.dirname(rel), lambda p, rel=rel: build(rel, p), key=("intro_lines", DELAY, rel, STOCK),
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
        check("%s: the line played once, on time" % tag, len(said) == 1 and said[0] < LINE_BY_S, "%s (limit %.1f s)" % (said, LINE_BY_S))
        check("%s: no script errors" % tag, alive and not errs, "; ".join(errs[:3]))

if __name__ == "__main__":
    static(); static_c41()
    if "--static" not in sys.argv: live(); live_c41()
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
