"""C1_4: brown-suit civilians walking the streets outside (owner request via the coordinator, 2026-12-06).

The edit is a level editor journal, mod/levels/c1_4_street_civilians.json (open it in the editor to look at it or move
the walk routes: `python tools/c47ed_server.py c1_4_street_civilians`). build_mod applies it to the built C1_4 with
apply_zip (feature `street_civilians`); `python tools/rr_street_civilians.py --write` regenerates the journal from the
routes below.

What it does, all from C1_1 (the generic Pedestrian.sdl civilians; C1_3's use their own script variant):
- the three civilian LOD meshes <clip>/Characters/LODGroups/RegAsianMale01..03 (same RegularAsianMale brown suit,
  three heads) into C1_4's <clip>/Characters/LODGroup;
- four copies of C1_1's walk path (a ZPATHGROUP of PathPoint markers) into <clip>/EnemyPoses as RRStreetWalk1..4,
  their points moved onto C1_4's roads / pavements (spots read from the street floor meshes C1-4_RoadOutside05..09:
  main street z -5100..-4000 from x -4300 to 4900, side roads x ~-3850 and ~2750 going north, the east road going
  south) and spare points deleted;
- four civilians Characters/RegularAsianMale_01..03 (+ a second 01) as Characters/RRStreetCivilian1..4: their
  LODClipGroup -> the imported mesh, script Path -> their route's ZPATHGROUP (Looping 1), PathList2 / HelpPoints /
  SafePoints -> C1_4's own Lists/Safepoints (what its restaurant civilians use), LevelControl -> C1_4's hero;
- Scripts/AllLevels/Std/Pedestrian.sdl into the zip (C1_4 has Neutral.sdl, which it extends; a script missing from
  the precompiled PSCR is compiled from the zip at load).
Pedestrian.sdl with Path set: TrackLinkObj.CreatePredefinedPathPositions(Path, Looping) + FollowPredefinedPath - the
man walks his route's points in order and loops (the routes are closed loops).
Found on the way (2026-12-06, tests/test_street_civilians.py + scratch runs): C1_1's men use the OTHER mode (Path 0,
PathList2 = a ZConditionList whose GeomList holds the points: GetSeqLocation + WalkToRefLocationWait). In C1_4 a
copy of one of its own condition lists, filled with our points, does nothing (the men stand at their start; the
constructor's teleport to the first point never happens), while C1_4's original lists work. Not understood yet
(some runtime registration of ZConditionList?); the path mode needs no list at all.
2026-12-20 (the 5-8 m pops, test_street_civilians): a 0.1 s track showed the engine's predefined-path walker WALKS
from an odd point to the next even one and TELEPORTS from an even point to the next odd one (path points taken in
pairs; civilian 1: every second 4 m leg was an instant jump). So every dense point is written twice (the teleport legs
are 0 cm). The walk legs use the pathfinder: a leg between pathfinder rooms 58 (main street west, x < 2335) and 60
(main street east, x > 1890) went round the block (rooms 52 -> 49 -> 57, 14-18 m off the route, ~50 s): C1_4's data
has no usable door between them on the main street (58's door at (2150, -4450), 60's at (2150, -4348)). Routes 1 and 4
now stay on their own side of x ~1700-2600 on the main street.
"""
import json, os, sys, tempfile, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(HERE)
sys.path.insert(0, HERE)

JOURNAL = os.path.join(C47, "mod", "levels", "c1_4_street_civilians.json")
if not os.path.exists(JOURNAL):                        # inside the installer: the bundled copy (package_nexus.DATA_FILES)
    JOURNAL = os.path.join(HERE, "c1_4_street_civilians.json")
DONOR = "C1_HongKong/C1_1.zip"
# (civilian from C1_1, LOD mesh, walk path from C1_1, route as (x, z) world points at street level, y = 0)
ROUTES = [
    ("RegularAsianMale_01", "RegAsianMale01", "Pedestrian01",
     # past 47's own car (rr_own_car.py, x -232, z -4762) in the middle of the street: 2 m from its side
     [(-3850, -4650), (-1500, -4500), (-200, -4450), (900, -4450), (1650, -4400), (900, -4250), (-1500, -4300)]),
    ("RegularAsianMale_02", "RegAsianMale02", "Pedestrian01",
     [(4650, -4600), (4650, -6000), (5800, -6750), (4300, -6950), (4500, -5500)]),
    ("RegularAsianMale_03", "RegAsianMale03", "Pedestrian01",
     [(-3850, -1200), (-3700, -3200), (-3850, -4600), (-2400, -4800), (-3950, -2200)]),
    ("RegularAsianMale_01", "RegAsianMale01", "Pedestrian01",
     [(2750, -1200), (2750, -2800), (2700, -3800), (2650, -4400), (3300, -4350), (2850, -3300), (2800, -1800)]),
]


STEP = 400          # cm between dense route points
SNAP = 250          # snap a dense point onto the nearest walkable pathfinder cell within this distance


def dense_route(pts, cells):
    """The closed loop through pts as points every ~STEP cm, each moved onto the nearest walkable pathfinder cell
    (x, y, z) when one is within SNAP cm. Why: in path mode the engine walks STRAIGHT lines between points (no
    pathfinder); a leg blocked by a kerb or corner ended in a snap to the next point (10-47 m pops, seen with the
    coarse routes), so the legs are short and every point stands on a cell the pathfinder calls walkable."""
    import math
    out = []
    for (ax, az), (bx, bz) in zip(pts, pts[1:] + pts[:1]):
        n = max(1, int(math.ceil(math.hypot(bx - ax, bz - az) / STEP)))
        for k in range(n):
            x, z = ax + (bx - ax) * k / n, az + (bz - az) * k / n
            d, c = min((math.hypot(c[0] - x, c[2] - z), c) for c in cells)
            p = (round(c[0]), round(c[1]), round(c[2])) if d <= SNAP else (round(x), 0, round(z))
            if not out or p != out[-1]: out.append(p)
    if len(out) > 1 and out[-1] == out[0]: out.pop()
    return out


def street_cells():
    """Walkable pathfinder cell centres (x, y, z) of the clean C1_4 (tools/c47pf.py)."""
    import c47pf as P
    rooms, _ = P.level_pf(os.path.join(C47, "Hitman Codename 47 GOG FRESH", "C1_HongKong", "C1_4.zip"))
    cells = []
    for rm in rooms:
        (x0, y0, z0), res = rm["min"], rm["res"]
        for cx, cz, cy in rm["leaves"]:
            cells.append((x0 + cx * res[0], y0 + cy * res[1], z0 + cz * res[2]))
    return [c for c in cells if c[2] < -500]           # the streets south of the restaurant


def journal():
    from c47lvl import open_level, find_path, subtree
    src = open_level(os.path.join(C47, "Hitman Codename 47 GOG FRESH", DONOR))
    cells = street_cells()
    ops = [{"op": "addfile", "from": DONOR, "file": "Scripts/AllLevels/Std/Pedestrian.sdl"}]
    for lod in sorted({r[1] for r in ROUTES}):
        ops.append({"op": "import", "from": DONOR, "obj": "<clip>/Characters/LODGroups/" + lod,
                    "parent": "<clip>/Characters/LODGroup", "missing": "null"})
    for i, (civ, lod, path, pts) in enumerate(ROUTES, 1):
        route = "<clip>/EnemyPoses/RRStreetWalk%d" % i
        ops.append({"op": "import", "from": DONOR, "obj": "<clip>/EnemyPositions/" + path, "parent": "<clip>/EnemyPoses",
                    "name": "RRStreetWalk%d" % i, "pos": [0.0, 0.0, 0.0], "missing": "null"})
        donor_pts = [o.name for o in subtree(src, find_path(src, "<clip>/EnemyPositions/" + path))[1:]]
        dpts = [p for q in dense_route(pts, cells) for p in (q, q)]   # each point twice: even -> odd legs teleport (above)
        names = list(donor_pts[:len(dpts)])
        for k in range(len(dpts) - len(names)):        # more points than the donor path has: copies of its first point
            nm = "RRPoint%03d" % (k + 1)                # (appended as the group's last children: path order = child order)
            ops.append({"op": "duplicate", "obj": "%s/%s" % (route, donor_pts[0]), "name": nm}); names.append(nm)
        for name, (x, y, z) in zip(names, dpts):
            ops.append({"op": "move", "obj": "%s/%s" % (route, name), "pos": [float(x), float(y), float(z)]})
        for name in donor_pts[len(dpts):]:
            ops.append({"op": "delete", "obj": "%s/%s" % (route, name)})
        man = "Characters/RRStreetCivilian%d" % i
        ops.append({"op": "import", "from": DONOR, "obj": "Characters/" + civ, "parent": "Characters",
                    "name": "RRStreetCivilian%d" % i, "pos": [float(dpts[0][0]), float(dpts[0][1]), float(dpts[0][2])], "missing": "null"})
        ops.append({"op": "setref", "obj": man + "/Ground", "member": "LODClipGroup", "target": "<clip>/Characters/LODGroup/" + lod})
        for var, target in (("HelpPoints", "Lists/Safepoints"), ("SafePoints", "Lists/Safepoints"),
                            ("PathList2", "Lists/Safepoints"), ("Path", route)):
            ops.append({"op": "setscript", "obj": man + "/Ground", "member": var, "target": target})
        ops.append({"op": "setscript", "obj": man + "/Ground", "member": "Looping", "value": 1})
    return {"name": "c1_4_street_civilians", "base": "C1_HongKong/C1_4.zip", "out": "C1_HongKong/C1_4.zip", "ops": ops}


def apply_zip(level_zip, donor_dir, repeat_dir=None):
    """build_mod: apply the journal to the built C1_4 (in place, through the save gate). donor_dir = the clean
    install (C1_1.zip is read from it); repeat_dir = the folder with Repeat.PAL/.DXT (default donor_dir). Returns a
    note."""
    import c47lvl as L, c47ed as E
    repeat_dir = repeat_dir or donor_dir
    j = E.load(JOURNAL)
    lv = L.open_level(level_zip, repeat_dir=repeat_dir)
    E.apply_journal(lv, j, game_dir=donor_dir, repeat_dir=repeat_dir)
    tmp = level_zip + ".civ.zip"
    L.save(lv, tmp, base=level_zip, game_dir=repeat_dir)
    os.replace(tmp, level_zip)
    return "street civilians x%d" % len(ROUTES)


if __name__ == "__main__":
    if sys.argv[1:] == ["--write"]:
        import c47ed as E
        E.store(JOURNAL, journal()); print("wrote", JOURNAL, len(journal()["ops"]), "ops")
    else:
        print(__doc__)
