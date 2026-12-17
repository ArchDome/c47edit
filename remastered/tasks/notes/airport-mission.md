# Airport mission: design doc (draft 1, 2026-12-06)

Working title: **"Final Boarding Call"**. A brand-new mission for C47 R&R with its own target, briefing and slot in
the mission list. Built with the level editor (`level-editor.md`). The layout is a placeholder until the owner draws
it. **K** = already understood (with where it's written down), **RE** = needs reverse engineering, **B** = build
work only.

## 1. Pitch
47 has to get airside at an international airport and eliminate **Kim Bo**, a Danish national and master of
disguise, before his flight boards. Kim Bo looks like someone different every time the mission starts. 47 has to
pick him out from clues. If cornered, Kim Bo throws knives.

## 2. Base level and layout (placeholder)
New walkable geometry needs pathfinder/room/portal data nobody has decoded (`level-editor.md` section 4). So the
airport is a **re-dressed copy of an existing level**, keeping its walkable spaces and pathfinder.
- **Proposed base: C3_1 (Budapest hotel).** It has a big lobby with guests, a reception desk (-> check-in), corridors,
  guards, and its own **Security scanners** (7 in the level, two at the front entrance, `C3_1_Facade.zip`,
  routine `ZGROUP_MetalDetector`). Its guests already loiter, sit and walk (HotelGuest.sdl). So the metal-detector
  reuse comes for free, and the editor's cross-level copy is only needed for extra lanes.
- Re-dress: move or duplicate the scanners into a security line, place benches/rows of seats (duplicate existing
  furniture), signs (new meshes via `c47_glb` from Blender as props only: boards, gate signs, check-in desks), and
  re-texture walls/floors (texture import). Block off unused hotel wings with existing doors/invisible walls.
- Owner's drawing replaces this. Zones to map onto the base:

| zone | purpose | base-level area (to confirm on the drawing) |
|---|---|---|
| A. Kerb / car park | 47 spawns outside, landside | C3_1 street/facade |
| B. Check-in hall | crowd, info desk, toilets (outfit change) | hotel lobby + reception |
| C. Security | metal detectors, guards, a pat-down lane | facade entrance scanners (+ copies) |
| D. Airside lobby | the "nice lobby": seats, shops, bar, gate desks | lobby/restaurant/bar |
| E. Gates 1-4 | passengers waiting; one gate is Kim Bo's | ballroom / corridors |
| F. Staff areas | baggage room, staff corridor, security office (CCTV) | back rooms, kitchen |
| G. Exit | taxi rank (landside) or a staff door to the apron | existing exit box |

## 3. Mission flow
1. **Briefing** (laptop): target photo = silhouette ("no reliable photo exists"), dossier text, the first clue
   (his nationality and his habit, see 5), shop (no guns past security unless hidden, see 4).
2. **Landside:** 47 starts at the kerb. Options: walk through security clean (no guns: the scanners only react to
   weapons), get a staff/security-guard outfit and use the staff door, or smuggle a weapon (e.g. in a bag/baggage
   room route, or pick up one airside planted by the Agency: a "drop" item).
3. **Airside:** collect clues, narrow down the candidates, eliminate Kim Bo. Killing a wrong candidate = civilian
   kill (pay penalty; maybe fail if the alarm is raised).
4. **Escape:** back through landside to the taxi rank, or the apron staff door. Timer pressure (optional): the
   boarding call. If Kim Bo's gate closes (e.g. 15 min), he boards and the mission fails.

## 4. Security (metal detectors)
- K: `ZGROUP_MetalDetector` routine + AlertBox child makes the guards attack a 47 carrying guns
  (`walkthrough-c3_1.md`). The engine decides what counts as metal (RE: whether the fibre wire / knives pass; the
  C3_1 walkthrough says the wire passes).
- B: guards at the scanners use the existing patdown work (`tasks/notes/patdowns.md`) if it's merged by then.
- RE (small): the scanner's detection volume = AlertBox mesh bounds? Needed to line up copies.

## 5. Kim Bo: randomized disguise and clues
**Plan (no engine changes):** place **N candidate characters (6-8)**, each in a different outfit. Outfits C3_1
already has (guest/businessman, bellboy, waiter, bath attendant, hotel guard, terrorist) cost nothing. Others
(pilot-like uniform, janitor, priest, tourist) come from other levels and need a cross-level character copy (mesh +
skeleton `.mor` anims + script). That's a level-editor stretch goal; check per outfit. Each candidate runs one shared
script, `AirportPassenger.sdl` (B), with a `bIsKimBo` flag.
- **The roll:** a mission-control script object (like C4_3's `C4_3MissionControl.sdl`, K) runs once at start:
  `int iKimBo = System.random() * N;` (K: `System.random()` works in .sdl, `rr_dialog_variants.py`), writes it to a
  scene int (`Com.SetSceneInt`), and the candidates read it in their Init and set `bIsKimBo`. Also rolls the clue set
  (`iClueA`, `iClueB`, ...) and his gate.
- Each outfit has **two or three "tells"** that only the real Kim Bo shows: a fixed habit in his script (paces and
  checks his watch every ~40 s, never sits, avoids guards, keeps to one gate), and properties from the roll
  (which gate, what he carries, e.g. a red suitcase item next to him).
- **Clue delivery** (all text through the HUD info box `DisplayInfo`, K: `training-tips.md` shows scripts driving it):
  1. Briefing: "Danish national, about 1.80 m, never travels without his knives; flight to Copenhagen, gate unknown".
  2. Departures board / PA (scripted at intervals): "Passenger Bo, Kim, please proceed to gate N". Text in the info
     box; voice optional later.
  3. An informant NPC (e.g. a cleaner) at the bar: talk/approach -> one clue about his current outfit's category
     ("he's in a uniform", "he isn't staff").
  4. Pick-up items: a boarding pass in a bin (gate + seat), a CCTV monitor in the security office (shows the gate
     camera: a cut-camera view if feasible, RE), a discarded wig/costume in a toilet stall (rules out an outfit).
  5. Behaviour: the real one reacts when 47 gets close (looks away, walks off), using the existing "examining 47"
     distance logic.
  Each run picks 3 of these at random so replays differ; the briefing always gives #1.
- **Objective completion:** the real Kim Bo's `OnDead()` sends `ObjectiveCompleted "EliminateKimBo"` (K: generic
  handler, `re-objectives.md` section 3). Wrong candidates: plain civilians.
- RE / risk: can a character's ZGEOM be shown/hidden or its outfit swapped at runtime? Not needed for this plan
  (all candidates exist all the time), but it would allow "he changes disguise mid-mission when spotted" later.

## 6. Kim Bo in a fight: throwing knives (interface agreed with the knives session, 2026-12-06)
- Knives session (branch `knives`, `tasks/notes/throwing-knives.md` section 4.2): the level script decides WHEN, the
  c47menu plugin does the throwing. Not built yet (prototype coming).
- In `AirportPassenger.sdl`, `AttackHitman` state, only while `bIsKimBo`:
  - start: `Com.SetSceneInt("RR_KnifeThrower", iRefThis);` - stop: `Com.SetSceneInt("RR_KnifeThrower", 0);`
    (the plugin also stops when he dies)
  - optional, set before starting (0 = default): `RR_KnifeCount` (6; -1 endless), `RR_KnifeDamage` (35 hp per hit),
    `RR_KnifeCadenceMs` (1600)
  - the plugin throws only while 47 is 1.5-15 m away; under 1.5 m his script does melee (or a gun)
  - the plugin writes `RR_KnifeLeft`; at 0 his script switches to melee / a gun
  - later: `RR_KnifeThrowNow` = 1 cues his script to PlayAnim the throw (BM Throw_Knife port)
  - only ONE thrower at a time (one scene int; the last ref set wins and starts a fresh knife count). Fine here:
    only the real Kim Bo throws. Knives branch `knives` 4d44ee5 (docs), plugin 3f47579 (test pending).
- Until the plugin lands, the same state falls back to melee / flee, so the mission is playable without it.
- He carries a knife item (so a frisk/scanner would catch him, a possible clue).

## 7. NPC list (first pass)
| NPC | count | script | notes |
|---|---|---|---|
| Kim Bo candidates | 6-8 | AirportPassenger.sdl | one is the target (rolled) |
| Passengers (seated / walking / queuing) | 20-30 | HotelGuest.sdl variants (K) | idle at gates and lobby |
| Security guards at scanners | 4 | Guard / HotelGuard + MetalDetector (K) | frisk lane if patdowns merged |
| Patrol security | 4-6 | PatrolGuard.sdl (K) | landside + airside |
| Police at the kerb | 2 | Guard | react to guns in public |
| Check-in / gate staff | 4-6 | Neutral | gate desks |
| Bar staff, shop staff | 3 | Bartender.sdl (K) | |
| Cleaner (informant) | 1 | new small script | clue 3 |
| Baggage handlers | 2 | Neutral + outfit | staff-outfit source |

Character count must stay near the base level's (C3_1 runs many; check the engine's per-level character limit, RE
small: the pathfinder/AI may cap actors).

## 8. Objectives
1. **EliminateKimBo** (required) - from his OnDead.
2. **NoCivilianCasualties** (optional, starts Accomplished; a civilian death sets it Uncompleted: like C1_1's
   BlueLotus, `ObjectiveUncompleted`, K).
3. **Escape** (exit box, K).
Locale texts: `Setup/locale.zip resources.xml` folder "Objectives" (K) gets the new ids.

## 9. Engine / data features needed
| feature | status | how |
|---|---|---|
| Level copy under a new name + build from FRESH | B | editor journal (`mod/levels/airport.json`) replayed on C3_1 in build_mod |
| Re-dress (move/duplicate/delete/import objects) | B | level editor milestones 1-4 |
| New props/signs/textures | K | `c47_glb.py`, texture import |
| New scripts (.sdl) in the zip + routines | K | rr_*.py pattern; `re/compile_check.py` |
| Objectives created from scripts | K, check | `CreateObjective` message handler exists (+0x6c). **Which LevelControl class a level uses is data:** 47's `Characters/Hero/Ground` (ZT1OBJ) has the routine string `ZGEOM_Inventory 0,ZT1OBJ_LevelControl1_1` (seen in C1_1, 2026-12-06). So the airport copy of C3_1 can name another class (e.g. C5_2's or C0_1's, whose Init adds no objectives) or keep C3_1's (Init adds FrantzFuchs/Bomb, its ExitBox override checks the bomb). Check in game which one behaves cleanly with script-created objectives. |
| Mission end | K | `SetMissionStatus 1` + `ExitBoxActivated` from scripts (C1_4 pattern) |
| Briefing laptop | K/RE | copy `C3_1_Laptop.zip` -> `Airport_Laptop.zip`, edit its pages (ui-native session knows the native laptop objects); pictures via `c47_pics.py`; text via locale ids. RE: where the laptop text ids for a level come from |
| Pre-mission scene | K | `C3_1_Pre.zip` copy (or skip) |
| Slot in the mission list | RE | the list is HitmanDlc's level table (13 hard-coded entries, `re-asleep.md` section 3). Cheapest (same as the bonus jungle idea): a row in the mod's own mission select / free-play screen whose plugin swaps the load path to `Airport.zip` while C3_1's (or another) LevelControl class stays. RE: where the level path is read at load |
| Mission-failed timer (boarding) | K | `MissionTimeout` message (re-objectives section 3) |
| Clue text | K | `DisplayInfo` HUD info box |
| Knife throwing | other session | hook in section 6 |
| Saves | K | the discrete save system works per level; check a new level name in the save slot list |

## 9b. RE spike: how a mission is reached (2026-12-06, static; HitmanDlc at 0x0fcc0000, decompile + raw strings)
- **Level code -> pre-scene name**: `FUN_0fd25a80(code)` is a switch: 1 -> `C0_Training\C0_1_Pre`, 0x0b..0x0e -> C1_1..C1_4,
  0x15/0x16 -> C2_1/C2_2, 0x1f -> `C3_BudapestHotel\C3_1_Pre`, 0x29..0x2b -> C4, 0x33/0x34 -> C5 (code = chapter*10 + mission).
- **Briefing laptop -> pre-scene**: the laptop's exit writes that name into the global store `strPreScene`
  (`[[SysInterface]+0x59]` vfunc 0x2c store, set = vfunc 0x1c; around 0x0fd5xxxx, the `StateExit` push right after).
- **Pre-scene -> mission**: `StatePreScene` (FUN_0fd3b600, Z:\Hitman\Laptop\Source\StatePreScene.cpp) reads
  `strPreScene`, compares it with the 13 `*_Pre` names (FUN_0fe76180 = string compare) and loads the mission scene
  `C3_BudapestHotel\C3_1` etc. with `[[SysInterface]+0x59]` vfunc 0x88(name, 0, 0). Any other name: it logs
  "Invalid prescene defined (%s)" and loads nothing. So no data-only way to add a 14th mission.
- **Mission -> laptop**: each LevelControl class's Init hard-codes its laptop scene (`param_1[0xe]`, e.g. C3_1's
  class sets `C3_BudapestHotel\C3_1_Laptop`, 0x0fcffxxx); TerminateLevel loads it after failure / death. So an airport
  copy keeping C3_1's class would go back to C3_1's briefing and restart into C3_1.
- The attract-mode demo table (0x0fedfa5c.., `*.rec` + level zips) is separate and not involved.
- **Plan (needs a c47menu module, e.g. `airport.rs`, + one hook):** hook the scene loader (`[[SysInterface]+0x59]`
  vfunc 0x88) and, while "airport mode" is on, rewrite `C3_BudapestHotel\C3_1` -> `C3_BudapestHotel\Airport` and
  `...\C3_1_Laptop` -> `...\Airport_Laptop` (and `_Pre`). Airport mode = picked from a mission-list row (the list is a
  native ZListBox2 built in code by `ZWINGROUP_StateSelectLevel`, 0x0fd3c92b; the ui-native session knows these
  objects) and cleared when another mission is picked. Note restart.rs: calling vfunc 0x88 ourselves mid-frame ends
  the process, so we only rewrite the argument of the engine's own calls. The engine resolves a scene name to
  `<name>.zip` under the game folder (all 13 missions do), to be confirmed for a new name.
- **Built (2026-12-06): `plugins/c47menu/src/airport.rs`**, ini [Menu] AirportMission=0 (off by default),
  AirportMissionActive=0; interface `am_set(bool)` / export `c47menu_airport_set(on)`. The hook goes in from its own
  5 ms polling thread (the worker's tick loop starts after the menu is up: too late). In game
  (`tests/test_airport_scenes.py`, the real menu route): Budapest's row + briefing -> the engine pushed
  `C3_BudapestHotel\Airport_Pre` then `...\Airport` (2 rewrites), LevelControl C5_2, 47 in the world. Learned: the
  briefing laptop is NOT a scene load on this route (it comes from inside the _Pre scene), so the airport's briefing
  = its own Airport_Pre data; `..._Laptop` is loaded by name only after a death / failed end (rewritten too). A new
  name resolving to `<name>.zip` is confirmed. The list row: ui-native (asked, after its keys page).
- **LevelControl class swap works (verified in game, 2026-12-06):** a C3_1 copy whose `Characters/Hero/Ground` Routs
  says `ZT1OBJ_LevelControl5_2` instead of `..3_1` (one `c47ed` set op) runs with a live "LevelControl C5_2"
  (`re/objectives_probe.py`: 0 objectives, state 1 = playing); with `..1_4` it runs C1_4's class and gets C1_4's
  four objectives (DeliverJadeFigure, EliminateLeeHong, FindSafeCombination, FindSafeLocation) - each class makes
  its own in Init. Stock C3_1: FrantzFuchs + Bomb.
  - So the airport uses **LevelControl5_2** (no built-in objectives; ours come from scripts via CreateObjective /
    ObjectiveCompleted). Catch: C5_2's Init gives 47 the items + outfit kept in the profile (C5_2 follows C5_1 with
    no briefing; strings strCurrentProfile, strHitmanDress, MSG_ADDITEMTOINVENTORY around 0x0fd02xxx) and sets no
    laptop scene. To check in game with the airport's own briefing shop: does the shop's loadout arrive?
    If not, keep C3_1's class and neutralise its objectives instead (its ExitBox override checks the bomb).

## 10. Order of work
1. Level editor milestones 1-2 (copy objects, journal, save gate, boot check).
2. RE spike: level path swap for the mission list row; try the LevelControl class swap (Hero routine string, above).
3. Greybox: copy C3_1 -> Airport, strip the hotel mission (Fritz, the bomb), place the scanners, gates, seats.
   Owner walks it (playtest) before any scripting.
4. Kim Bo + candidates + the roll + clues; objectives; exit.
5. Briefing laptop + mission list row; locale texts.
6. Knife hook wired when that feature lands; polish (signs, textures, PA text, ambience).

## Open questions for the owner
- The drawing: zones above, roughly how big, one floor or two?
- Kim Bo's outfit list: which of the C47 outfits feel right (pilot, janitor, priest ...)?
- Wrong-candidate kill: penalty only, or mission failure?
- Boarding timer: yes / no?
