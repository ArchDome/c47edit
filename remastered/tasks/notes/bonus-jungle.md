# Bonus jungle mission: feasibility (back burner, 2026-12-03)

Idea (owner inbox 2026-12-03): a foggy jungle bonus mission. Short answer: feasible as a **re-dressed copy of a C4
level**, not a new map. Fog and draw distance are per-level data we already know how to edit. Shortening guard
sight range is the unknown part.

## Jungle assets available
- **C47 itself:** `C4_ColombianRainForest/C4_1`, `C4_2`, `C4_3` (each also has `_Pre` and `_Laptop` zips). C4_1 has
  81 characters (TribeMember1..N, the Ground objects) plus the CS_ShowIdol cut sequence. C4_2 and C4_3 add the drug
  lord's camp and mansion. A bonus mission should copy one of these zips under a new name, re-place characters
  and objectives, and reuse its jungle geometry and textures. Building new terrain is out of scope (no level editor
  that can make new geometry; c47edit / our tools only move, transplant and re-mesh objects).
- **Other Glacier games on disk** (`J:\GameDev\C47\other ioi games`: Hitman 2 SA, Contracts, Blood Money,
  Freedom Fighters, Kane & Lynch, Mini Ninjas): the map formats differ, so their maps can't be ported. At most,
  single props or textures could be re-meshed through the glb pipeline (`tools/c47_glb.py`), the way the guns were.
  Copying whole maps from those games isn't practical.

## Fog and draw distance (per level)
- **Distance fog** is fixed-function GL fog (`tasks/notes/graphics-research.md`: colour / start / end from the engine's
  state cache). The renderer derives it from the gameplay camera's Far plane: `MouseConCam` ZCAMERA, a double at +0x186
  (6000 cm in C1_2 and C1_4). `tasks/notes/movement.md` has the details: with Far 1500 the street fogs to grey within
  ~15 m. **Heavy fog = a low Far on that level's camera.** Do it in the level data (build step), or in c47menu
  `DrawDistance`, which already writes Far per level. For this mission it would be a per-level override < 100 %.
- **ZENVIRONMENT** zones (17 in C4_1, e.g. `Ambient_Spot`: `FogEnable=1`, `NearRange`, `FarRange` 80..1875 cm,
  `Color`, `AmbientColor`) are room or zone ambient + fog volumes. Their colour and ranges can be edited per zone
  (`o.set(...)`), e.g. green-grey fog in the clearings.
- Optional polish: the post-process layer's depth haze (graphics-research item "fog-matched haze") could read the
  engine's fog colour for a softer gradient.

## Guard vision range
- Characters have no vision-range property in the level data. ZTRACKLNKOBJ properties are Routs, BlockSight,
  EnterViewCmd / LeaveViewCmd, BodyAnim, SoundSet, Weapon, ... So whether a guard sees 47 is decided by the engine.
  Scripts receive enter/leave-view events and keep `bHitmanVisible` (Guard.sdl).
- **Script route (cheap, no DLL):** in the mission's guard scripts, ignore a sighting while 47 is farther than X m
  (a distance check before acting on `bHitmanVisible` / the view event, like the 4 m checks in disguise_enforcers).
  X can come from a per-level scene int, so fog and vision scale together. The risk: guards that already reacted
  through the stock paths (shots, bodies) still behave as normal, which is fine.
- **Engine route (proper):** find the view-test distance in HitmanDlc, where EnterViewCmd fires, and scale it per
  level from c47menu. This is unknown RE work (1-2 sessions), and needed only if the script route feels wrong.
- `BlockSight` on props (bushes) is per-object data, so dense foliage could block sight too. This is untested.

## Rough plan if picked up
1. Copy C4_1 to `C4_Bonus` (new zip name, menu entry; the level list and briefing as for the restored cut levels).
2. Far plane 1500-2500 cm and green-grey ZENVIRONMENT fog colours. Check frame time and pop-in (the far geometry
   drops out, as fog would hide it).
3. Guard scripts: sightings count only within ~70 % of the fog distance.
4. New objective: one target, a few patrols. Reuse the C4 voice and music.
Open questions for the owner: which C4 level as the base, day or night, and a target / story hook.
