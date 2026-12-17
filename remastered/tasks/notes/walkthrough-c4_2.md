# C4_2 (The Jungle God): mission flow, the engine state per step, walk data (2026-12-03)

Sources:
- The web walkthrough summary in `tasks/notes/walkthroughs.md` (C4_2 section).
- The C4_2 level scripts, extracted into `tools/re/headless_runs/scripts/C4_2/` (gitignored), described in prose.
- The level data through `tools/re/levelnav.py --find` and a scratch reader of script attachments.
- `tasks/notes/re-objectives.md` (C4_2 row).

**Nothing here was run in the game yet.** The walk data is `tools/re/walks/C4_2.ini`.

## 1. The real flow, corrected against the scripts
1. **One objective, done by the exit.** "Escape Through Hidden Passage" is completed by the level's C++ handler when
   the tunnel cut sequence reaches its last frame. The hero script (C4_2_Hitman) starts that cut sequence when 47
   enters its box (EnterTunnel, in front of C4-2_TunnelEntrance). Then status 3 and TerminateLevel.
2. **The jaguar** (object "Jaguar God") wanders between JaguarRef1..3 in front of the tunnel.
   - 47 entering the sacrifice ground (Box_HMEnterSacrificeGround) **without food**: the jaguar hunts and bites
     (ten bites = death).
   - Entering **with food** (carrying an item named Pig in hand, or dragging a body): the jaguar goes to its watch
     point and lies down.
   - Leaving the box **without the food** after having had it marks the food sacrificed. If 47 is then more than
     7 m from the jaguar, it walks to JumpPoint, climbs the altar, sneaks to the food and eats (state Eating). From
     then on it ignores the sacrifice box. If 47 is closer than 7 m when leaving, it attacks.
   - Shooting the jaguar sets the natives' shared value KillHitman = 1 and sends Alarm: every native then attacks on
     sight (the web "four tribesmen with blowguns").
3. **Food sources:** a body (needs dragging) or a pig. Pig1..3 graze near the pig pen; a pig walks away from 47 inside
   5 m and flees inside 3 m. When killed it hides itself and moves its dead instance (Group_PigN_DeadInstance) to
   where it fell. The dead pig is a carryable item (level item group DeadPig).
4. **Guards and suits:** the pig guard (PigWatchingGuard) attacks any suit containing "jungle" on sight, and so do
   the other soldiers. The natives accept any suit that is NOT a soldier suit. So 47 stays in his own suit near the
   tunnel natives.
5. The walkthrough's route (kill the two talking guards, drag a body to the altar) needs body dragging. The pig route
   needs a pistol shot and a drop. The walk uses the pig route.

## 2. Each step: what changes in the engine (= what a save / load must restore)
| step | who | engine / script state that changes |
|---|---|---|
| start | level | Natives register to the shared base "Natives" with KillHitman 0. The jaguar starts its wander (Begin) |
| pig_guard | PigWatchingGuard | Dead (b<name>, body count). Body by the pen |
| pig | Pig1 | Dead: the pig object hidden, Group_Pig1_DeadInstance moved to its spot (CopyPosDirToGeom). Shot noise may alert PatrolGuardA |
| carry | dead pig | The dead pig item owned by 47, in his left hand |
| altar | jaguar | bHitmanOnSacrificeGround, bHitmanHadFood, then bFoodSacrificed; iRefFood = the pig; states MoveToThreatPos, WatchHitman, SneakToFood, **Eating**. The pig lies on the altar |
| (exit) | hero script | EnterTunnel box: cut sequence, objective done, status 3, TerminateLevel |

Not checkable by the driver yet:
- The jaguar's members (bFoodSacrificed, bHitmanHadFood, iRefFood). Its state is checked (`state Jaguar_God Eating`).
- The natives' shared value KillHitman (shared base, not a scene int).
- The dead pig instance's position and hidden flag, the live pig's hidden flag.

## 3. Navigation notes
- **No rooms** in this level. `--plan` prints "NO PATH (None -> None)" for every leg (straight walks; expected).
- The start is assumed at the north end of the village rope bridge (C4_1's village; TribeMemberAtBridge1/2 stand
  there). The web route also starts with "cross the bridge".
- Waypoints (named objects):
  - bridge to pig pen: bridge_walking (on the rope bridge), Ground14x8_04, Leaves7b_03, C4-1_TempleEdge_03b#6
    (north of the pen; it keeps 35+ m from SquareGuard1..3 on the pyramid square);
  - pen to altar: MayaWall_05c_03, C4-1_TempleEdge_03#0 (west and south of the talking guards' temple),
    C4-1_TempleEdge_05b#9 (north of the sacrifice ground), Box_HMEnterSacrificeGround.
- A low ruin wall runs along z -9970 between x 50957 and 53748; the sacrifice box is north of it, the tunnel south.

## 4. The driver
- `python tools/re/walk.py C4_2` reads `tools/re/walks/C4_2.ini`.
- Steps: start, pig_guard, pig, carry, altar (wait WatchHitman, drop, walk out, wait Eating).
- `holster` after the strangle. The exit (tunnel box) ends the level, so the walk stops before it.
- `needs = PianoWire GunBeretta92` (wire for the pig guard, a pistol for the pig).

## 5. Open (calibration list, every guess)
1. **The drop.** `drop DeadPig` (G) inside the box, after the jaguar reaches WatchHitman. Whether the dropped pig
   counts as food on the altar, and whether the box is big enough to drop inside it, is unknown. The body route
   (`drag` a talking guard) is the fallback.
2. **The pig's item name.** The jaguar tests for "Pig"; the level item group is DeadPig. The walk checks `has DeadPig`.
3. **The start loadout:** whether a pistol (GunBeretta92) is in it depends on the carried-over or chosen equipment.
4. **The pig guard** attacks 47's suit on sight. Strangling him from behind is not something the walker can choose;
   PatrolGuardA's patrol passes the pen.
5. The start position (north end of the rope bridge) and all waypoints are guesses; jungle props may block the
   straight legs.
6. The sacrifice box size and whether walking back to C4-1_TempleEdge_05b#9 leaves it more than 7 m from the jaguar.
7. `dress Jungle` assumes 47's own suit reads "Jungle".
