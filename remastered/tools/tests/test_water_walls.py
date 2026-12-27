"""Automated headless test: the invisible walls by water are gone and deep water drowns 47 (switch water_walls:
tools/rr_water_walls.py moves the walls 5 km down; c47menu Drown=1, plugins/c47menu/src/drown.rs, ends a fall out
of the world).

1. Data (no game): in a patched copy of each built level (C1_4, C2_1, C2_2, C4_1-C4_3) every wall rr_water_walls
   names is 5 km down and nothing else moved (C1_4 20, C2_1 59, C2_2 78, C4 43 each - instances of 8 river tiles,
   which share their position entries), and in C1_4 the 5 garden stream bed pieces alone lost Background 1, after a
   save and reload.
2. Walking (one game per level, lockstep - the drown check times the fall in game time; `--stock` = walls kept, no
   c47menu): 47 is put on the bank facing the water and walks at it for 6 s, then 2 s more.
     garden (C1_4, Lee Hong's garden stream - 2.5-3.3 m deep, banks he can't walk back up: its bed has no floor now),
     sea    (C1_4, below the HQ) / river (C4_1): he walks down into the water, falls through it (no floor) and
            drowns: c47menu's drown count goes up and his health is 0.
   `--stock` (expected FAIL): the walls stop him on the bank, alive (measured: never > 30 cm below it).
     (One game per level: the mission ends with the drowning, so C1_4 runs twice, garden and sea.)
   (The Rotterdam quays and the C1_4 catwalk aren't walked: 47 stops at those edges, walls or not
   - tools/scratch/walkoff_probe.py - so only bodies go over there.)
usage: python test_water_walls.py [--stock] [data] [garden sea river]
"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, rr_water_walls
import c47spk as S
import numpy as np

ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
STOCK = "--stock" in sys.argv
# STOCK: walls kept, no c47menu (the data part is skipped); [Menu] Drown=0: the walls gone but deep water not fatal
MUTATE = [("const", "STOCK", True), ("ini", "c47menu", "Menu", "Drown", "0")]   # tests/mutate.py (batch 13 notes: tasks/notes/audit-batch13.md)
FRESH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "Hitman Codename 47 GOG FRESH")
CHAPTER = {"C1_4": "C1_HongKong", "C2_1": "C2_RotterdamHarbor", "C2_2": "C2_RotterdamHarbor",
           "C4_1": "C4_ColombianRainForest", "C4_2": "C4_ColombianRainForest", "C4_3": "C4_ColombianRainForest"}
WALKS = {   # walk: (level, wait s, start, facing deg in x/z: 0 = +x, 90 = +z)
    "garden": ("C1_4", 3.0, (-3100.0, -600.0, 5600.0), 180.0),
    "sea": ("C1_4", 3.0, (-1500.0, 50.0, 8900.0), 90.0),        # left of the entrance (two walls on the far right are back, 2026-12-25)
    "river": ("C4_1", 20.0, (8300.0, 300.0, -11200.0), 0.0),
}
ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
DO_DATA = not ARGS or "data" in ARGS
RUNS = [a for a in ARGS if a in WALKS] or ([] if ARGS else list(WALKS))

def data():
    ok = True
    for tag, ch in CHAPTER.items():
        # the clean GOG levels: the test install already has the walls moved (the build ran rr_water_walls on it)
        lv = S.Level(os.path.join(FRESH, ch, tag + ".zip"))
        pos = lambda o: struct.unpack_from("<3f", lv.root.find("SOPP").maindata, lv.header(o.hoff)[4])
        objs = [o for o in lv.objects if o.classname == "ZSTDOBJ"]
        before = [pos(o) for o in objs]
        want = {i for i, o in enumerate(objs) if rr_water_walls.targets(tag, o) and o.get("NoWalk") == 1
                and o.get("Invisible") == 1 and before[i][1] > -500000}
        bg = [o.get("Background") for o in objs]
        n = rr_water_walls.apply(lv, tag)
        # under test-results, not the C: temp folder (lesson 20)
        os.makedirs(os.path.join(TOOLS, "test-results"), exist_ok=True)
        t = os.path.join(TOOLS, "test-results", "c47_test_water_walls_%s_%d.zip" % (tag, os.getpid())); lv.save(t)
        lv = S.Level(t); objs = [o for o in lv.objects if o.classname == "ZSTDOBJ"]; os.remove(t)
        moved = {i for i, o in enumerate(objs) if abs(pos(o)[1] - before[i][1]) > 1}
        down = all(abs(before[i][1] - pos(objs[i])[1] - rr_water_walls.DOWN) < 1 for i in want)
        bed = {i for i, o in enumerate(objs) if o.get("Background") != bg[i]}
        bed_want = 5 if tag == "C1_4" else 0
        good = n > 0 and len(want) > 0 and moved == want and down and len(bed) == bed_want and all(
            rr_water_walls.deep_bed(tag, objs[i]) and objs[i].get("Background") == 0 for i in bed)
        sea = [o for o in objs if rr_water_walls.sea_plane(tag, o)]
        good &= len(sea) == (1 if tag == "C1_4" else 0) and all(o.get("NoWalk") == 0 for o in sea)   # the sea sheet lost NoWalk
        print("  data %s: %d walls %.0f km down (%d position entries moved), other objects moved: %d, floors opened %d%s" % (
            tag, len(moved & want), rr_water_walls.DOWN / 100000, n, len(moved - want), len(bed), "" if good else "   <- FAIL"))
        ok &= good
    return ok

def place(g, pos, deg):
    # a placed matrix's yaw t walks 47 towards world angle 180 + t (x/z plane), same in every level
    yaw = math.radians(deg - 180.0); h = g.hero(); c, s = math.cos(yaw), math.sin(yaw)
    m = struct.pack("<9f", c, 0, s, 0, 1, 0, s, 0, -c)
    g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (g.remote.alloc(m + bytes(16)), g.remote.alloc(struct.pack("<3f", *pos) + bytes(4))), this=h)

def walk(g, secs, stop=None):
    g.key_down("forward"); tr = []
    for i in range(int(secs / 0.25)):
        g.advance(0.25); tr.append(np.array(g.hero_pos()))
        if i % 3 == 2: g.key_down("forward")
        if stop and stop(): break
    g.key_up("forward"); return tr

def run(walk_name):
    tag, wait, start, deg = WALKS[walk_name]; ch = CHAPTER[tag]
    src = os.path.join(headless.GAME, ch, tag + ".zip")
    def build(p):
        lv = S.Level(src)
        if not STOCK: rr_water_walls.apply(lv, tag)
        lv.dirty.add(lv.objects[0]); lv.save(p)
    path, rel = headless.cached_level(ch, build, key=("test_water_walls", tag, STOCK),
                                      depends=[src, os.path.join(TOOLS, "rr_water_walls.py")])
    try:
        g = headless.Game(rel.replace("\\", "/"), cmds=["invisible 1"], lock=True, plugins=[] if STOCK else [ASI], timeout=180)
        try:
            g.advance(wait)
            hp = lambda: struct.unpack("<i", g.p.read(g.hero() + 0x3024, 4))[0]
            drowned = lambda: 0 if STOCK else g.plugin_call(ASI, "c47menu_drown") & 0xff
            place(g, start, deg); g.advance(1.0); bank = np.array(g.hero_pos()); d0 = drowned()
            tr = walk(g, 30.0, stop=lambda: hp() <= 0); g.advance(2.0); end = np.array(g.hero_pos())
            low = min(float(p[1]) for p in tr + [end]); dead = hp() <= 0; d1 = drowned()
            # (the sea is fatal from y -800 on, drown.rs; the others only as a fall out of the world)
            good = dead and d1 > d0 and low < (-790 if walk_name == "sea" else bank[1] - 1000)
            print("  %s %s: bank %s, lowest %.0f, end %s, alive %s, drowned x%d%s" % (
                tag, walk_name, [round(float(v)) for v in bank], low, [round(float(v)) for v in end], not dead, d1 - d0,
                "" if good else "   <- FAIL"))
            return good
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)

if __name__ == "__main__":
    res = ([data()] if DO_DATA and not STOCK else []) + [run(w) for w in RUNS]
    print("PASS" if all(res) else "FAIL")
    sys.exit(0 if all(res) else 1)
