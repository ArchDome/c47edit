"""Static test (no game, instant): the maths and the SNDC walk of tools/rr_steps.py (switches step_even / step_reach), on
made-up numbers and a tiny made-up SNDC chunk (no game file is read; tests/test_footstep_audibility.py checks the built
levels).

  1. surface(): Steps_Concrete_L1 -> Concrete, Steps_Metal_Grid_R3 -> Metal_Grid (both feet share a set);
  2. evened(): one variant, or all equal = unchanged; an odd count moves towards the middle value, an even count towards
     the geometric mean of the two middle ones; each moves STRENGTH of the way in dB, at most CAP_DB; strength 0 =
     unchanged; 0 / negative volumes stay; the spread in dB never grows; results rounded to 2 decimals;
  3. even_steps / step_reach / table / restore on a made-up chunk: only Steps_ sounds are read, sets are grouped by
     surface over both feet, a value is written only when it moves more than 0.005, p2 below REACH_M is raised and
     above it kept, the level is marked dirty only when something changed, restore() puts a table back; a chunk with
     more entries than its count is refused (ValueError), one with fewer raises too (no partial table).
Info only (printed, not judged): what evened() does with an empty list and with a surface whose middle volume is 0.
exit 0 = every check passes
"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS)
import rr_steps as R

def db(a, b): return 20 * math.log10(a / b)
def near(a, b, e=0.006): return abs(a - b) <= e

class Chunk:
    def __init__(self, tag, multidata=None): self.tag, self.multidata, self.subchunks = tag, multidata, []
class Root:
    def __init__(self, sdna): self.sdna = sdna
    def find(self, name): return self.sdna if name == "SDNA" else None
class Level:
    def __init__(self, sounds, extra=0):
        m = [b"\0" * 4, struct.pack("<I", len(sounds) + extra)]
        for name, vol, p2 in sounds:
            m += [b"wave", name.encode("latin-1") + b"\0junk", b"", struct.pack("<f", vol), struct.pack("<f", p2), b"", b"\0" * 4]
        self.sndc = Chunk(struct.unpack(">I", b"CDNS")[0], m)
        sdna = Chunk(0); sdna.subchunks = [Chunk(struct.unpack(">I", b"XXXX")[0], []), self.sndc]
        self.root, self.objects, self.dirty = Root(sdna), ["obj0"], set()

SOUNDS = [("Steps_Concrete_L1", 40.0, 1.7), ("Steps_Concrete_L2", 80.0, 1.7), ("Steps_Concrete_R1", 60.0, 1.7),
          ("Steps_Carpet_L1", 50.0, 1.7), ("Steps_Carpet_R1", 50.0, 5.0), ("Door_Open", 10.0, 1.0)]

def main():
    checks = {}
    checks["surface: Concrete / Metal_Grid / Bare-foot"] = (R.surface("Steps_Concrete_L1") == "Concrete" and
        R.surface("Steps_Metal_Grid_R3") == "Metal_Grid" and R.surface("Steps_Bare-foot_L2") == "Bare-foot")

    checks["evened: one variant unchanged"] = R.evened([37.5]) == [37.5]
    checks["evened: all equal unchanged"] = R.evened([60.0, 60.0, 60.0]) == [60.0, 60.0, 60.0]
    e = R.evened([40.0, 80.0, 60.0])
    checks["evened: odd count moves half the dB way to the middle (60)"] = (
        near(e[0], 40 * 10 ** (db(60, 40) / 2 / 20)) and near(e[1], 80 * 10 ** (db(60, 80) / 2 / 20)) and e[2] == 60.0)
    g = math.sqrt(40 * 80)
    e = R.evened([40.0, 80.0])
    checks["evened: even count moves towards the geometric mean of the middle two"] = (
        near(e[0], 40 * 10 ** (db(g, 40) / 2 / 20)) and near(e[1], 80 * 10 ** (db(g, 80) / 2 / 20)))
    e = R.evened([10.0, 100.0, 100.0])
    checks["evened: a move is capped at %.0f dB" % R.CAP_DB] = near(e[0], 10 * 10 ** (R.CAP_DB / 20)) and e[1:] == [100.0, 100.0]
    e = R.evened([100.0, 10.0, 10.0])
    checks["evened: the cap works downwards too"] = near(e[0], 100 * 10 ** (-R.CAP_DB / 20))
    checks["evened: strength 0 = unchanged"] = R.evened([40.0, 80.0, 60.0], strength=0) == [40.0, 80.0, 60.0]
    e = R.evened([40.0, 80.0, 60.0], strength=1, cap_db=99)
    checks["evened: strength 1, no cap = all at the middle"] = all(near(v, 60.0) for v in e)
    checks["evened: 0 and negative volumes stay"] = R.evened([0.0, -5.0, 50.0, 70.0, 60.0])[:2] == [0.0, -5.0]
    spreads = []
    for vols in ([12.0, 30.0, 70.0], [5.0, 100.0], [33.0, 34.0, 90.0, 91.0], [1.0, 2.0, 3.0, 4.0, 100.0]):
        new = R.evened(vols)
        spreads.append(db(max(new), min(new)) <= db(max(vols), min(vols)) + 1e-9)
    checks["evened: the spread in dB never grows"] = all(spreads)
    checks["evened: 2-decimal results"] = all(round(v, 2) == v for v in R.evened([12.345, 67.891, 40.0]))

    lv = Level(SOUNDS)
    tab = R.table(lv)
    checks["table: the 5 step sounds, not Door_Open"] = sorted(tab) == sorted(n for n, _, _ in SOUNDS if n.startswith("Steps_"))
    msg = R.even_steps(lv)
    after = R.table(lv)
    checks["even_steps: Concrete L1 / L2 moved (2 writes), R1 and Carpet kept"] = (
        msg == "step variants evened x2" and after["Steps_Concrete_R1"] == tab["Steps_Concrete_R1"] and
        after["Steps_Carpet_L1"] == tab["Steps_Carpet_L1"] and after["Steps_Concrete_L1"][0] > 40 and after["Steps_Concrete_L2"][0] < 80)
    checks["even_steps: both feet are one set (L/R grouped)"] = near(
        after["Steps_Concrete_L1"][0], round(40 * 10 ** (db(60, 40) / 2 / 20), 2), 0.01)
    checks["even_steps: level marked dirty"] = lv.dirty == {"obj0"}
    lv2 = Level([(n, v, p) for n, v, p in SOUNDS if "Carpet" in n])
    checks["even_steps: nothing to change -> '' and not dirty"] = R.even_steps(lv2) == "" and lv2.dirty == set()

    lv = Level(SOUNDS)
    msg = R.step_reach(lv)
    t = R.table(lv)
    checks["step_reach: p2 1.7 -> %.1f (4 sounds), 5.0 kept, Door_Open untouched" % R.REACH_M] = (
        msg == "step reach %.1f m x4" % R.REACH_M and all(near(t[n][1], R.REACH_M, 1e-6) for n in t if n != "Steps_Carpet_R1")
        and t["Steps_Carpet_R1"][1] == 5.0 and struct.unpack("<f", lv.sndc.multidata[2 + 5 * 7 + 4])[0] == 1.0)
    checks["step_reach: again = nothing"] = R.step_reach(lv) == ""

    lv = Level(SOUNDS); R.even_steps(lv); R.step_reach(lv)
    n = R.restore(lv, tab)
    checks["restore: the stock table back"] = n == 4 and R.table(lv) == tab

    try:
        R.table(Level(SOUNDS, extra=-1)); refused = False
    except ValueError:
        refused = True
    checks["a chunk with more entries than its count: ValueError"] = refused
    try:
        R.table(Level(SOUNDS, extra=1)); refused = False
    except (ValueError, IndexError):
        refused = True
    checks["a chunk with fewer entries than its count: refused (an exception)"] = refused
    empty = Level([]); empty.root.sdna.subchunks = empty.root.sdna.subchunks[:1]
    checks["no SNDC chunk: '' / {} / no change"] = R.even_steps(empty) == "" and R.step_reach(empty) == "" and R.table(empty) == {}

    for vols in ([], [0.0, 0.0, 50.0]):
        try: r = repr(R.evened(vols))
        except Exception as ex: r = "%s (%s)" % (type(ex).__name__, ex)
        print("info: evened(%r) -> %s" % (vols, r))

    for k, v in checks.items(): print("%-80s %s" % (k, "ok" if v else "FAIL"))
    ok = all(checks.values())
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
