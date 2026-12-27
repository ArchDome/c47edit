"""Static test (no game): C2_2's pier gets a climb guide for its second ladder (switch pier_ladder, tools/rr_pier_ladder.py;
playtest 030 snapshot 015 "a ladder 47 can't climb").
The pier's platforms PierPlatform6_00 / _01 (and their ladders) are copies 9600 apart in z; the clean level has the ladder guide
ZSHAPE T1Guide_Stairs_01 (90 units in front of Ladder6_00) but none for Ladder6_01. After rr_pier_ladder.apply, saved and reloaded:
  - a ZSHAPE T1Guide_Stairs_02 sits in C2-2_Pier_01 at the first guide's position + 9600 in z (so 90 units in front of Ladder6_01),
    same routine (ZSHAPE_T1GuideControler), the first guide did not move, exactly one object more, no other object's position changed;
  - applying again changes nothing; other levels (C2_1) are untouched.
`--stock` = the clean level (expected FAIL: no guide in front of the second ladder).
usage: python test_pier_ladder.py [--stock]"""
import os, struct, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import c47spk as S, rr_pier_ladder as P

FRESH = os.path.join(os.path.dirname(TOOLS), "Hitman Codename 47 GOG FRESH")
STOCK = "--stock" in sys.argv
MUTATE = [("const", "STOCK", True)]       # the clean level: no second guide

def place(lv, o): return struct.unpack_from("<3f", lv.root.find("SOPP").maindata, lv.header(o.hoff)[4])
def find(lv, name, parent):
    r = [o for o in lv.objects if o.name == name and o.path[-1:] == [parent]]
    return r[0] if r else None

def main():
    lv = S.Level(os.path.join(FRESH, "C2_RotterdamHarbor", "C2_2.zip"))
    g1 = find(lv, P.SRC, P.GROUP); assert g1 is not None and find(lv, P.NEW, P.GROUP) is None
    lad = {o.name: place(lv, o) for o in lv.objects if o.name in ("Ladder6_00", "Ladder6_01")}
    plat = {o.name: place(lv, o) for o in lv.objects if o.name in ("PierPlatform6_00", "PierPlatform6_01")}
    gap = plat["PierPlatform6_01"][2] - plat["PierPlatform6_00"][2]          # the copies' distance (group positions)
    before = {(o.name, tuple(o.path)): place(lv, o) for o in lv.objects}
    n0 = len(lv.objects); p1 = place(lv, g1)
    done = 0 if STOCK else P.apply(lv, "C2_2")
    again = 0 if STOCK else P.apply(lv, "C2_2")
    os.makedirs(os.path.join(TOOLS, "test-results"), exist_ok=True)       # (not the C: temp folder: nothing on C:)
    out = os.path.join(TOOLS, "test-results", "pier_ladder_test.zip"); lv.dirty.add(lv.objects[0]); lv.save(out)
    l2 = S.Level(out); os.remove(out)
    g1b = find(l2, P.SRC, P.GROUP); g2 = find(l2, P.NEW, P.GROUP)
    ok = abs(gap - P.DZ) < 1 and len(lad) == 2
    ok = ok and g1b is not None and place(l2, g1b) == p1 and len(l2.objects) == n0 + (0 if STOCK else 1)
    ok = ok and g2 is not None and g2.classname == "ZSHAPE" and g2.get("Routs") == g1b.get("Routs")
    if g2 is not None and ok:
        p2 = place(l2, g2)       # the first guide's place + the copies' distance: as far in front of Ladder6_01 as the first is of Ladder6_00
        ok = abs(p2[0] - p1[0]) < 0.01 and abs(p2[1] - p1[1]) < 0.01 and abs(p2[2] - p1[2] - gap) < 0.01
    moved = [k for o in l2.objects for k in [(o.name, tuple(o.path))] if k in before and k != (P.NEW, tuple(g2.path) if g2 else ()) and place(l2, o) != before[k]]
    ok = ok and not moved and (STOCK or (done == 1 and again == 0))
    c1 = S.Level(os.path.join(FRESH, "C2_RotterdamHarbor", "C2_1.zip"))
    ok = ok and P.apply(c1, "C2_1") == 0
    print("  guides in front of the ladders: %s; objects %d -> %d, moved: %d, second apply: %d" % (
        "yes" if g2 else "NO second guide", n0, len(l2.objects), len(moved), again))
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
