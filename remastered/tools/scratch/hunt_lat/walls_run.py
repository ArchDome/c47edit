"""test_hunt_walls with one start delay, one plugin and the side offset on or off: python walls_run.py <delay s> <c47menu.asi or "built"> <offset|plain>
plain = the same scripts with fRRSpX / fRRSpZ kept 0 (rr_hunt_ai.py RRHuntLeg). Last line: RESULT json."""
import json, os, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); T0 = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [os.path.join(T0, "tests"), T0, os.path.join(T0, "re")]
DELAY, ASI, OFFS = float(sys.argv[1]), sys.argv[2], sys.argv[3]; sys.argv = [sys.argv[0], "--track"]
import headless, testcopy, test_hunt_walls as W
W.DELAY = DELAY
if ASI != "built": W.ASI = os.path.abspath(ASI)
def level(path):
    src = os.path.join(headless.GAME, "C1_HongKong", W.LEVEL + ".zip"); new = {}
    with zipfile.ZipFile(src) as z:
        for n in z.namelist():
            if not n.lower().endswith("/guard.sdl"): continue
            t = z.read(n).decode("latin-1")
            if "fRRSide" not in t: continue
            if OFFS == "plain":
                for a, b in (("fRRSpX = 0.0 - fRRLz * fRRSide;", "fRRSpX = 0.0;"), ("fRRSpZ = fRRLx * fRRSide;", "fRRSpZ = 0.0;")):
                    assert t.count(a) == 1, a
                    t = t.replace(a, b)
            new[n] = t.encode("latin-1")
    assert new, "no guard script with the offset"
    testcopy.make(src, path, scripts=new)
W.level = level
W.DUMP = os.path.join(T0, 'test-results', 'walls_%s_%s_%s.json' % (os.path.basename(ASI).split('_')[0], OFFS, DELAY))
import io, contextlib
class Tee(io.StringIO):
    def write(self, s): sys.__stdout__.write(s); sys.__stdout__.flush(); return super().write(s)
buf = Tee()
with contextlib.redirect_stdout(buf): hunted, crossed = W.main()
bad = [c for c in crossed if any(w in c[2] for w in ("Hunt", "Dist", "NoPath", "Attack"))]
import math                                   # dashes: more than 60 cm in one frame (18 m/s) by hunting guards; jumps over 6 m = placed
ds = [math.dist(t[3], t[4]) for t in json.load(open(W.DUMP)) if any(w in t[2] for w in ("Hunt", "Dist", "NoPath", "Attack"))]
print("dashes over 60 cm in a frame: %d of %d moves, longest %.0f cm" % (sum(1 for d in ds if 60 < d < 600), len(ds), max([d for d in ds if d < 600] or [0])))
print("RESULT " + json.dumps(dict(delay=DELAY, asi=os.path.basename(ASI), offset=OFFS, hunted=len(hunted), bad=len(bad), all=len(crossed), legs=buf.getvalue().count("nopath leg"),
      steps=buf.getvalue().split("steps ")[1].split(",")[0], where=[(round(c[0], 1), c[1], [round(v) for v in c[3]], [round(v) for v in c[4]], [round(v) for v in c[5]]) for c in bad])))
