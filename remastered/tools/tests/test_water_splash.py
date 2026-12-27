"""Static test (no game): switch water_splash (tools/rr_water_walls.open_floor): in a copy of the built C2_2 every harbour water sheet
(WaterTop_/WaterBottom_ under C2-2_HarbourSection_/C2-2_Pier_) is Background 0 after a save and reload, nothing else changed (Background of all
other objects, object count), and the C2_1 water was Background 0 already (open_floor changes nothing there).
`--stock` = the unedited level (expected FAIL: the sheets are still Background 1).
Game half (queued, tasks/notes/water-splash-eax.md): tools/scratch/water_drop_probe.py C2_2 over a water tile: the item must fall below the old surface."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, c47spk as S, rr_water_walls as W
RUN_ALONE = False
FRESH = os.path.join(os.path.dirname(TOOLS), "Hitman Codename 47 GOG FRESH")   # read only
STOCK = "--stock" in sys.argv   # the unedited level (open_floor not run): expected FAIL
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (batch 13 notes: tasks/notes/audit-batch13.md)

def bg(o):
    try: return o.get("Background")
    except KeyError: return None

def main():
    stock = STOCK
    # the clean install's C2_2: the test install is built with water_splash on (default since playtest 030), its sheets are open already
    src = os.path.join(FRESH, "C2_RotterdamHarbor", "C2_2.zip")
    lv = S.Level(src)
    before = {i: bg(o) for i, o in enumerate(lv.objects)}
    sheets = [i for i, o in enumerate(lv.objects) if W.harbour_floor("C2_2", o)]
    n = 0 if stock else W.open_floor(lv, "C2_2")
    # under test-results, not the C: temp folder (lesson 20); a unique name so two runs at once don't share it
    os.makedirs(os.path.join(TOOLS, "test-results"), exist_ok=True)
    out = os.path.join(TOOLS, "test-results", "water_splash_test_%d.zip" % os.getpid())
    lv.dirty.add(lv.objects[0]); lv.save(out)
    l2 = S.Level(out)
    ok = len(l2.objects) == len(lv.objects) and len(sheets) >= 20
    opened = sum(1 for i in sheets if bg(l2.objects[i]) == 0)
    other = sum(1 for i, o in enumerate(l2.objects) if i not in set(sheets) and bg(o) != before[i])
    print("sheets %d, changed %d, Background 0 after reload %d, other objects changed %d" % (len(sheets), n, opened, other))
    ok = ok and opened == len(sheets) and other == 0 and (stock or n == len(sheets))
    c1 = S.Level(os.path.join(headless.GAME, "C2_RotterdamHarbor", "C2_1.zip"))
    ok = ok and W.open_floor(c1, "C2_1") == 0
    os.remove(out)
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
