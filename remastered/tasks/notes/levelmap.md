# Top-down level map (tools/levelmap.py, 2026-12-18)

Owner request: "a top down view of the entire map, with all guard patrol routes and current locations and sightlines.
That way we can plan out a stealthy route for 47." Also the zone map the jungle radio needs (jungle-radio-plan.md).

## Run it
```
python tools/levelmap.py C4_1                      # static map: tools/test-results/levelmap/C4_1.png (~4 s)
python tools/levelmap.py C4_1 C1_2 C2_2            # several levels
python tools/levelmap.py C4_1 --zone 8             # zoomed on zone 8 of the zone file (0.1 m per pixel)
python tools/levelmap.py C4_1 --live 120 --every 3 --gif   # + headless game: C4_1_live.png / .json / .gif
```
Options: `--crop x0,z0,x1,z1` (cm), `--mpp M` (metres per pixel; default: long side ~2600 px), `--cut Y` / `--floor Y`
(only geometry with mean height between floor and cut, cm: roofs / other decks), `--zip PATH` (another level zip),
`--hero x,z` (put 47 there for `--live`), `--no-pf`, `--no-zones`, `--out DIR`. With no crop / cut / floor, every
`views` entry of the zone file is rendered too (`C2_2_ship_deck.png`, `C2_2_ship_below.png`).
The level comes from the TEST install (env C47_GAME, this checkout's, else the main checkout's), else the clean
install. The static layers are cached in `test-results/levelmap/<tag>_cache.npz` (keyed on the zip and the view).
Live runs follow the usual game-run rules (no ship.lock, free slot); 47 is `god 1` + `invisible 1`, so the guards
keep their routines and nobody reacts to him.

## What each layer is
Map convention: +X right (east), +Z up ("north" - the game has no compass), Y = height. Grid ticks every 50 / 100 m.
- **Ground** (tan, hill-shaded, darker = higher): the LOWEST solid textured surface at each pixel (between floor and
  cut), so the jungle canopy and roofs-over-floors do not hide the walking surface. Buildings without a floor under
  the roof show their roof.
- **Walls** (near-black): solid faces steeper than ~55 deg that cross 0.5-1.8 m above the local ground - walls,
  trunks, cliffs, building sides, fences. This is also what stops the view cones.
- **Bushes** (green): leaves / foliage cards (alpha faces, or textures named Leaf / Bush / Fern / Plant / Grass /
  Palm / Branch ...) reaching into 0.2-2.0 m above the ground: places to hide. Flat leaf-litter decals and the canopy
  are left out. They do NOT stop view cones (not checked against the engine's line-of-sight test).
- **Water** (blue): faces with a texture named *water* (not barrels).
- **Nothing** (dark slate): no ground (outside the level, or cut away by a floor / cut view).
- **White dots**: pathfinder cells (ZPathFinder2 leaf centres). Each room instance is named after its ground object
  ("<zip>\\<object>"); the leaf centre (centerX, centerZ, centerY in grid units of the room's resolution, c47edit
  PathfinderInfo) from the room's min corner is in that object's space. Checked: median height error vs the ground
  20 cm over 53891 C4_1 cells. Cells are BSP leaves of varying size: the dots show where routing exists, not exact
  walkable outlines.
- **Patrol routes** (coloured lines with arrows, label "name (N guards)"): every character script variable that
  refers to a ZConditionList / ZLIST of point objects (C4_1 `WayPoints`, C2_2 `GuardPointList`, C1_2 Red Dragon
  `WayPoints`, pedestrians' `PathList2` in grey). The walker count follows the leader's `Follower` chain (C4_1
  patrols: officer + 3 soldiers). Lists named Area / Help / Safe / Escape / Gate / PiggyBack are skipped (not routes).
  Order = list order, drawn as a loop. The engine's pathfinder walks between the points along trails, so a straight
  leg on the map can be a winding walk in game (C4_1 Patrol_03).
- **Yellow squares**: single posts (GuardPoint-style refs).
- **Characters**: red = guards / soldiers, blue = civilians / friendly (scripts with sight 0 in the table). Static map:
  start positions; characters parked at the origin in the level (C2_2) are drawn at their GuardPoint, or left out
  when they have none (spawned later). The white "47 start" = the level's ZT1OBJ.
- **View cones** (red, union of all cones + a thin outline per guard): relaxed sight range and horizontal FOV from the
  script table in levelmap.py (`SIGHT`, from detection-tuning.md section 3: Guard.sdl 30 m / 140 deg, snipers 45 m,
  dogs 270 deg ...), cut by the walls (rays stop at the first wall pixel or where there is no ground; specks under
  0.25 m2 - posts, poles - do not stop them). The 2 m always-seen radius and the vertical FOV are not drawn.
- **Zones** (yellow outlines "Zone N / name") and the **grid** (thin lines, A1..): from the zone file.
- **Live** (`--live`): every scripted character's position and facing at the last sample, trails of the whole run
  (pink; white = 47; a jump > 15 m starts a new line), dead = black X. Facing comes from the character's own matrix
  (vfunc 0x190, as c47menu saves.rs reads it; row 0 points backwards). Check printed by the run: facing vs walking
  direction median 3 deg over 305 moving samples (C4_1), 0 deg over 436 (C2_2, 60 s). Positions at the origin are dropped (C4_1: 47 sits at 0,0,0
  for the intro, ~16 s; the U'wa idol actors go there for their cutscene). The JSON has every sample.

## Zone file (tools/levelmap_zones/<LEVEL>.json) - for the jungle radio
```json
{"level": "C4_1", "units": "cm (x, z); +Z = north",
 "grid": {"origin": [-42000, 44000], "cell_m": 100, "cols": 10, "rows": 8},
 "zones": [{"id": 1, "name": "Bridge", "desc": "...", "poly": [[x, z], ...]}, ...],
 "views": [{"name": "ship_deck", "crop": [x0, z0, x1, z1], "floor": 700, "cut": 1300, "mpp": 0.05}],
 "cut_y": null, "floor_y": null, "bounds": null}
```
- `zones`: polygons in cm; `id` is the number a guard says ("zone 4"), `name` / `desc` for subtitles. The FIRST zone
  containing a point wins, so small zones come before the big ones around them.
- `grid`: origin = the north-west corner (x, z); columns A.. west to east, rows 1.. north to south.
- Optional: `views` (extra renders), `cut_y` / `floor_y` / `bounds` (defaults for the main render).
- Code: `levelmap.load_zones("C4_1")`, `levelmap.zone_at(zones, x, z)` -> the zone dict or None,
  `levelmap.grid_cell(zones, x, z)` -> "F6". The plugin side (hunt.rs / a radio.rs) will need the same polygons as
  data (e.g. build_mod writing them into c47menu.ini or a small table): not done yet.
- C4_1 zones (12): 1 Bridge (HeroStartPos01 is here; 47 himself, the ZT1OBJ, appears in zone 9 at x -144 z 153 after the intro), 2 Crash site,
  3 Village bridge, 4 U'wa village, 5 South bank, 6 Central trail, 7 Southwest jungle, 8 Patrol crossing, 9 West
  cliffs, 10 North trail, 11 Northeast cliffs, 12 East river bend. Every soldier's start lies in a zone
  (test_levelmap). C2_2 has views only; C1_2 has no zone file yet.

## Runs done (2026-12-18)
- C4_1 `--live 120 --every 3 --gif`: 41 samples, 87 characters, ~3 min including the GIF (the cones are the slow part).
  The patrols walk their routes, the delegation walks to the crash site, 47 appears in zone 9 at ~16 s.
- C2_2 `--live 60 --every 3`: 74 characters, harbour patrols and ship crew move on their lists.

## Test
`python tools/tests/run_all.py levelmap` (static, no game, ~15 s): C4_1 renders, 5 guard routes (Patrol_01/02/03 with
4 walkers, Delegation 6, the river helicopter), pathfinder cells on the ground, zone file loads, zone_at() names
known spots, every soldier's start is in a zone; C1_2 and C2_2 render with their routes and views.

## Limits / not done
- Sightlines are a 2D approximation: one eye-height band per pixel, no height differences between guard and target
  (a guard on a tower sees over walls in game; here his cone is cut like anyone's), bushes never block, the engine's
  real ray test (collision meshes?) was not compared. Use them to plan, then check in game.
- Sight ranges come from a per-script table, not from each script's actual SetVisRange calls; alert range (35-50 m)
  is not drawn. Detection tuning ([Detection] VisRangePercent, FovH) is not applied.
- Untextured faces are treated as invisible helpers (C4_1 PathFinder_Pos, PlantBox, trunk collision; C2_2 NoWalkBox,
  Patrol* markers) and not drawn. Collision boxes ("Coli_Box"), skies, clouds and backdrops are skipped.
- Multi-storey levels need a `views` entry per floor (C2_2 ship done); the default view is the lowest surface.
- Routes are the data in the level; scripts that pick points at random (C2_2 HarbourPatrol) or walk somewhere else
  on events are not modelled. 2-point lists are drawn as there-and-back lines.
- The worktree's own TEST install did not build (build_mod: `c47_to_glb` missing from tools/), so live runs here
  used the main checkout's TEST install via the fallback.
