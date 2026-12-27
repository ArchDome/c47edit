"""Count "ZGeom.cpp:3386 Warning: unable to locate object 0" in a C4_1 jungle chase with the body_blame cooldown at 1 s.

Playtest 038: 7448 of these in C4_1. Cause (ab48528): the cooldown in IsTarget (tools/rr_body_blame.py) set iRefTarget = 0
on a guard still in AttackTarget, whose GetDistanceToObject / GetObjectPos / LockAim then polled object 0. ab48528's
headless repro (not kept): cooldown 1 s, 5 warnings before the fix, 0 after.
This probe: a private copy of the TEST install's C4_1 (headless.GAME: build it from the checkout under test) with
Guard.sdl's cooldown 120.0 -> 1.0 s, then test_jungle_chase's run per direction (paired guards triggered at 10 m, 47
runs 30 m off and stands 25 s; c47menu hunt AI on). Prints per direction and in total the object-0 lines and RRCOOLs.

python re/c41_object0_probe.py [--dirs=0,90,180,270] [--pre-ab48528]
  default dirs 0,90,180,270; exit 1 if any object-0 line. --pre-ab48528: the engaged-guard branch taken out of the copy
  (every guard sets iRefTarget = 0 when the clock has run out, seen or not = the code before ab48528): the "before" run.
"""
import os, shutil, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, testcopy, rr_body_blame as B
import test_jungle_chase as J

DIRS = (0, 90, 180, 270)
for _a in sys.argv[1:]:
    if _a.startswith("--dirs="): DIRS = tuple(int(v) for v in _a[7:].split(","))
COOLDOWN_S = 1.0
PRE = "--pre-ab48528" in sys.argv
counts = {"obj0": 0, "cool": 0}

def make_level(path):
    src = os.path.join(headless.GAME, "C4_ColombianRainForest", "C4_1.zip")
    zf = zipfile.ZipFile(src); n = [x for x in zf.namelist() if os.path.basename(x).lower() == "guard.sdl"][0]
    t = zf.read(n).decode("latin-1"); zf.close()
    old = "> %.1f) {" % B.COOLDOWN; assert t.count(old) == 1, "built Guard.sdl has no body_blame cooldown"
    t = t.replace(old, "> %.1f) {" % COOLDOWN_S)
    if PRE:
        eng = "if (iStatus == 1) {\r\n\t\t\t\t\t\t\tif (!bHitmanVisible) {" if "\r\n" in t else "if (iStatus == 1) {\n\t\t\t\t\t\t\tif (!bHitmanVisible) {"
        assert t.count(eng) == 1, "engaged branch not found"; t = t.replace(eng, eng.replace("iStatus == 1", "iStatus == 99"))
    testcopy.make(src, path, scripts={n: t.encode("latin-1")})

def main():
    orig = headless.Game.take_log
    def take_log(self, *a, **k):
        ls = orig(self, *a, **k)
        counts["obj0"] += sum(1 for l in ls if "unable to locate object 0" in l)
        counts["cool"] += sum(1 for l in ls if "RRCOOL" in l)
        return ls
    headless.Game.take_log = take_log
    path, rel = headless.private_level("C4_ColombianRainForest")
    make_level(path)
    per = []
    try:
        os.makedirs(J.PLUG, exist_ok=True)
        shutil.copy2(J.T.ASI, os.path.join(J.PLUG, "c47menu.asi"))
        with open(os.path.join(J.PLUG, "c47menu.ini"), "w") as f: f.write(J.T.INI)
        with open(os.path.join(J.PLUG, "c47hunt.ini"), "w") as f: f.write(J.T.H.ini_text(True, J.T.FRESH, ("C4_1",)))
        for k in DIRS:
            o0, c0 = counts["obj0"], counts["cool"]
            J.one(rel, k)
            per.append((k, counts["obj0"] - o0, counts["cool"] - c0))
            print("dir %3d: object-0 lines %d, RRCOOL %d" % per[-1], flush=True)
    finally:
        if os.path.exists(path):
            try: os.remove(path)
            except OSError: pass
    print("total: object-0 lines %d, RRCOOL %d over %d directions (cooldown %.1f s%s)" % (counts["obj0"], counts["cool"], len(DIRS), COOLDOWN_S,
                                                                               ", pre-ab48528 gate" if PRE else ""))
    sys.exit(1 if counts["obj0"] else 0)

if __name__ == "__main__":
    main()
