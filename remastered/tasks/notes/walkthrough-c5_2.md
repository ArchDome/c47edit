# C5_2 (Meet Your Brother): flow, engine state per step, walk data (2026-12-03)

Sources: the web summaries in `tasks/notes/walkthroughs.md`, the C5_2 level scripts (read from the clean level zip
in a gitignored scratch folder, described here in prose), `tasks/notes/re-objectives.md`, `re/levelnav.py`.
Walk data: `tools/re/walks/C5_2.ini`. **Nothing here was run in the game yet.**

**Level zip:** the playable level is `C5_Sanitarium/C5_2.zip`. `C5-2_The_End.zip` holds only the end movie (3
files: a skeleton, the cut-scene .mor, a font), with no scripts and no rooms. So the ini uses C5_2.zip.

## 1. The real flow, checked against the scripts
- Characters (object names):
  - `Sanatarium_Personnel_01`: the armed orderly at the clone-lab Desk;
  - `Sanatarium_Personnel_02`: the guard at OfficeDesk_01 in the guard quarters, by WeaponLocker_01;
  - `Clone#0`..`Clone#9`, in the clone corridors 109 / 110;
  - `Scientist` (Ort-Meyer).
- There are **no objectives**. Ort-Meyer's Dead state plays the triumph cut sequence, and its last frame sends
  MSG_MISSIONSUCCESS.
- Both personnel run the same script. Each sits until he sees 47, or hears him within 3 m, then gets up, draws and
  attacks.
- The clones register with the professor (MSG_CLONEREADY, then MSG_CLONEID 0..9).
  - With all 10 registered, he waits for the first CheckInsideEnter, then releases one clone per cycle.
  - Each cycle: a cut sequence (the first with camera, then the "release clone" info), the clone door opens and
    closes, and the clone runs to ScanStart1 or ScanStart2, on the side away from 47.
  - The next comes **50 s** later, or 2 s after a released clone dies.
  - The release waits while 47 stands in the scan area.
- The scanner (CloneScanBox): with a clone body dragged in (the hero carrying "Clone*"), the drag is destroyed and
  the clone scan cut sequence plays. 15 s later the clone door opens for good. Without a body, 47 is scanned (the
  guides: gas), the scan doors reopen and the releases go on.
- CloneShowDown box: the remaining clones count down. After all are dead, or 12 s, the final-battle door opens.
- TheFinalBattle box: Ort-Meyer speaks, then walks (later runs) at 47. Within 1.5 m he fires the stun gun:
  game-over cut sequence, back to the intro. Killing him first ends the mission.
- The professor's monologues (ScientistMonologues) only show text while 47 is south of z 6600.

## 2. Each step: what changes (= what a save / load must restore)
| step | engine / script state |
|---|---|
| start | The professor in WaitForClonesReady, then ReleaseClones (waiting for the first box). The clones registered (his iRefCloneArray, iMaxClone 10). The personnel seated |
| orderly | `Sanatarium_Personnel_01` dead (scene bool bSanatarium_Personnel_01, body count) |
| guard | `Sanatarium_Personnel_02` dead |
| minigun | The MiniGun item from Lab-103 in 47's inventory (RifleMinigun) |
| clones | The release loop running: iCurClone, iCloneWait, which scan door is open (bScanDoor1Open / bScanDoor2Open), the clone door. Released clones dead or in their start / corner-attack states |
| scan | A fourth clone killed and dragged into CloneScanBox. The professor's ControlScanner: the hero's drag destroyed (MSG_DESTROYDRAG), the clone scan cut sequence, both scan doors closed, the clone door (his iRefDoor) opened 15 s later. He stays in ControlScanner |
| showdown | 47 in the CloneShowDown box (corridor 109). The professor in CloneShowDown: iRemainNrClones = 10 minus the released clones, down one per death. After all are dead or 12 s, the final-battle door opens |
| ortmeyer | The TheFinalBattle box: his FinalBattle line, then WalkCalmlyTowardsHitman. `Scientist` dead: his Dead state plays the triumph cut sequence; its last frame sends MSG_MISSIONSUCCESS (the level ends) |

Not checkable by the driver yet:
- the professor's script ints and bools (iCurClone, iCloneWait, the scan door bools, iRemainNrClones; his state
  name is checked);
- door open / closed states;
- which clones were released (the walk binds them with `nearest`, which a load forgets, so the clones step checks no
  single clone's death).

## 3. Navigation
- `--plan`:
  - Lab-103 (minigun) > Lab-102 (CloneActivateBox) > Lab-104 > Corridor-106 > Lab-101#1 (the `Attack` marker,
    south of the scanner);
  - the showdown box: Lab-101#1 > Corridor-111 > Corridor-107 (the scanner) > Corridor-109;
  - the final battle: Corridor-109 > Corridor-110 > SecretLab.
  - No NO PATH legs. The start (the hitman cell) to the orderly isn't listed: the first targets are characters
    (shoot walks up).
- `--plan` does not list drag targets. The drag to CloneScanBox walks backwards in a straight line. The plan's room
  path from Lab-101#1 to the scanner goes through Corridor-111, so a straight line from where the clone falls may
  hit a wall (see 5.2).

## 4. Driver
`python re/walk.py C5_2 ...`. Steps: start, orderly, guard, minigun, clones, scan, showdown, ortmeyer. The last
step ends the mission, so a test's F9 after it means nothing.

## 5. Open (guesses to check on the first run)
1. **The loadout.** C5_2 has no laptop; 47 carries over from C5_1 or gets a default. `needs = GunHardBaller` is a
   guess. Run `walk.py C5_2 --probe` and fix `needs` and the two shoot weapons.
2. **The drag to the scanner.** The clone must fall where a straight backwards walk reaches CloneScanBox (the room
   path goes Lab-101#1 > Corridor-111 > Corridor-107). If not, kill him inside the scanner corridor, or add a waypoint
   op for drags. The scan only counts if 47 enters the box while still dragging (isObjectCarrying "Clone*"); the drag
   op lets go only at the target.
3. The item name of the minigun in the inventory (RifleMinigun is a guess from the level's weapon templates; the
   world object is `MiniGun`).
4. The clone kills: `nearest` + `shoot` with 8 to 15 s waits. `nearest` may pick an unreleased clone behind the door.
   Which box starts the release (CloneActivateBox is a guess). The clones' weapons and how hard they hit. The
   showdown step shoots two and then waits 12 s; more clones may be left.
5. Ort-Meyer: shoot him before he is within 1.5 m (stun gun, game over). He walks during his line, then runs.
6. The orderly gets up when he sees 47: the shoot op walks straight at him from the cell.
