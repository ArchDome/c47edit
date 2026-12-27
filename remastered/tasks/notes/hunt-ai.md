# Hunting AI (feature `hunt_ai`, playtest 034 request)

Owner (playtest 034): "in the jungle an enemy would spot me and rush towards me. But if I broke line of sight they
would just give up the search. They should close in on my last known position and keep up the pressure unless I
really find a way to slip away. I want to feel scared by the AI. They should team up and flank me."

## What stock does (why they give up)
All 13 levels share one `AllLevels/Std/Guard.sdl` (identical text). The chain when a fighting guard loses 47:
- `AttackTarget` handles `ObjectNotVisible` for its target: stores 47's position **at that moment** as
  `tLastSuspectPos`, aims there, `switchAbsDerivedState(Alert.HuntTarget)`.
- `Alert.HuntTarget`: unlock aim, `RunToAbsLocationWait(tLastSuspectPos)` **once**, `Ctrl.QueryAttackTarget`,
  `Stand_Alert`, then straight to `Alert.StandDown`.
- `Alert.StandDown`: ~5 s `Stand_Alert`, holster, relaxed sight range, `Ctrl.StandDown`, walk back to the post
  (`OnEndStandDown` -> `GoToGuardPoint`), state `Guard`.
- A path error (common in the jungle: the spot is off the path network / in foliage) makes the run return at once,
  so he stands down **where he is** - that is the "gives up as soon as I break line of sight" the owner saw.
- Nobody else is told where 47 went. `Ctrl.BroadCastTarget` (at the start of a fight) only tells the group who the
  threat is (their `ReportNewTarget` handler: attack only if they can see him). The engine's one positional call,
  `TrackLinkObj.BroadcastHelpRequest` (HitmanDlc 0x0fe00ea0), reaches characters within **5 m** (squared distance
  250000 cm^2 at 0x0fecb320), 2 m of height and with a clear line of sight - useless for backup.
- Classes that override `HuntTarget` do even less: C4_1 tower / bridge guards and C4_3 `TowerGuard` go straight to
  `StandDown` (they must stay on their towers); C2_2 Boris / Ivan / sniper, C4_2 ledge native have their own.
- Path moves often come back "cancelled" (iPathResult 2) right away from an older order. `RunToAbsLocationWait`
  then returns at once too: the same result as a path error.
- C4_1 only: the patrol / pair scripts switch state on their partner's orders (`FinishedWalkingToLeader`,
  `WalkToLeader`, `WalkToWayPoint`, `StopListening`, `StartTalking`) whatever `iStatus` is. A soldier finishing
  `WalkToLeader` makes his officer drop the fight for `Patrol`, which is another jungle "give up".

## Design (smallest convincing version)
Two halves, behind `hunt_ai` (mod/features.ini, default **yes** for the playtest) and `[Hunt]` in c47menu.ini.

**Scripts: `tools/rr_hunt_ai.py`** (Guard.sdl, all levels; wired in `tools/build_mod.py` after jungle_suit_hostile,
needs `script_size_limit`). `HuntTarget` is replaced:
1. Weapon out, alert sight range.
2. The first guard to lose 47 is the **caller**: scene float `RR_HuntCallT` = now, `RR_HuntJoined` = 0,
   `RR_HuntReq` = his ref (for c47menu). Guards who lose him within 6 s of a call come along as the **pack** and take
   flank slots instead of running the same line.
3. A guard with a slot 1-3 first runs to his flank point (left / right / behind the spot, seen from the caller), then
   everyone runs to the spot. Every move is time-limited (`RRHuntGo`), so a path error no longer ends the hunt.
4. **Search** around the spot for `SearchS` s (default 30): walk with the gun out to random spots in a radius that
   grows from `RadiusCm` (6 m) to 2.5x, look left / right between them.
5. **Pressure = hearing** (since 2026-12-24; before, 47's position was read by distance alone, so a man still behind cover
   was "sensed" 6 m off): hunt.rs `noise()` writes, every 0.25 s in which 47 moved 60-1500 cm/s and is not sneaking /
   crouched (state bit 0x40000), the spot and time of the step (scene ints `RR_HuntNoiseX/Y/Z`, `RR_HuntNoiseT`,
   `RR_HuntNoise` 1 = walk, 2 = run, over 215 cm/s). A searching guard takes each noise once, up to 8 s old, when it was within
   `SenseCm` (8 m, walk) / `RunSenseCm` (20 m, run) of himself: the search moves to that spot (a few m off) and the timer
   restarts, up to `MaxS` (90 s). Still or sneaking = nothing. Test: `test_hunt_ai.py --hearing` (a-d).
6. **Slip away**: 47 farther than `LoseCm` (50 m) -> the search ends within 6 s; 47 in another outfit
   (`IsTarget` false) -> ends at once. Then the stock `StandDown`.
7. Seeing 47 at any point is the stock `ObjectVisible` -> `ValidateAttack` -> `AttackTarget` (iStatus 2 is not
   "engaged"), so they open fire again.
New `case 31` in the main `Msg_Sound` switch: a **call** is taken by a guard who is not fighting, not already hunting
(`fRRHuntUntil`), can't see 47, already knows him as the threat (`IsTarget`: set by the stock broadcast at the start
of the fight, and false in another outfit) and while fewer than `Allies` (3) have joined. The first joiner shouts
the stock `*Attack*` line. C4_1 only: the soldiers' `BackOff` (47 crossed the river) sets scene int `RR_HuntOff`.
Also C4_1 only: those partner-order handlers only switch state when `iStatus == 0` (not fighting / hunting).
`RRHuntGo` flushes the old path and re-issues the move after a cancel. It stops when within 2.5 m of the point, or
when stuck (moved less than 1 m in 2.5 s).

**Plugin: `plugins/c47menu/src/hunt.rs`** (game thread, `hu_frame` from overlay.rs `ov_swap`). On `RR_HuntReq`:
spot = 47's position that frame (the script's `tLastSuspectPos` is the same frame's `GetObjectPos`); flank points
`FlankCm` (12 m) left / right / behind the spot on the caller->spot line as scene ints `RR_HuntF1X/Z..F3X/Z`; posts the
engine's own `Msg_Sound` event (sound type 31, coin.rs's call through the message manager +0x64) to the nearest `Ask`
(10) living characters within `JoinCm` (40 m) of the spot or the caller. Writes the scripts' settings as scene ints
every second. Export `c47menu_hunt` = [calls, told last, told all, last caller ref, frames].

**Why this is safe for disguises / scripted guards:** nobody hunts unless a stock fight broke out (AttackTarget lost
its target); joiners need `IsTarget(47)`, which is false while 47's outfit is not the one the group is hunting.
Classes that override `HuntTarget` keep theirs (towers stay manned). A joiner in a class that overrides it gets the
call but just runs its own `HuntTarget` (e.g. tower guards: stand down).

## ini keys (`[Hunt]`, c47menu.ini; written by build_mod)
`Enabled`, `Allies=3`, `Ask=10`, `JoinCm=4000`, `FlankCm=1200`, `SearchS=30`, `MaxS=90`, `SenseCm=800`,
`RunSenseCm=2000`, `LoseCm=5000`, `RadiusCm=600`, `ChaseDirect=1` (straight legs in the C4_x levels only since 2026-12-24: they go through walls, walls-water-1224.md; 2 = every level, 0 = none; see Jungle chase).

**Flank points data file:** the per-level walkable points (`[Hunt_<level>]`, `Cells=N`, `C1..Cn` = "x,z,y;" metres, ~127 KB) live in `scripts/c47hunt.ini`, next to c47menu.ini (build_mod writes it from `rr_hunt_ai.ini_text`; hunt.rs `load_cells` reads it via the c47menu.ini folder). The owner-edited c47menu.ini keeps only `[Hunt]`. test_hunt_ai writes its own c47hunt.ini beside its private c47menu.ini (`[Hunt] Level=` names the level headless).

## Results (tools/tests/test_hunt_ai.py, C4_1 built zip, headless; 2026-12-17)
Setup: 47 attacks a patrol, runs 45 m back toward the level start (out of sight), waits up to 60 m away for 30 s,
then leaves for the U'wa village. Stock = the same built level with the hunt patch taken out (`--stock`).

| | stock | hunt_ai |
|---|---|---|
| hunters (Patrol_03 run) | officer alone | officer + 3 joined by call |
| closest to the spot | officer 15 cm; soldiers 43-51 m | all 4 within 0.1-1.3 m |
| guards within 6 m of the spot | 1 | 4 |
| last guard within 10 m of the spot | 33 s | 49-57 s |
| give up after 47 leaves | (stock stand-down, no search) | all, by 52-58 s after the loss |
| Patrol_02 run (earlier) | nobody closer than 24 m, search 0 s | reach 48 cm, 3 converge, search until 62.6 s |

- `--stock` FAILs as expected (no convergence, no join). Default run PASS, `--static` PASS (13 levels).
- compile_check all levels OK; test_jungle_suit_hostile PASS (U'wa still friendly, soldiers attack the suit);
  test_signatures PASS; lint_plugins clean.
- **Flanking does not happen in C4_1.** The flank runs all time out (path 0): jungle movement follows trails, and a
  point 12 m off the trail is unreachable. Arrival directions differ by only 0-17 degrees, so the test reports the
  angle (info) and does not judge it. An urban flank test was not done (it needs an armed 47).

## What the owner should try (playtest)
- C4_1: get spotted by a patrol, break line of sight and hide nearby. All 4 of the patrol should come to where you
  vanished, spread out and search for about 30 s. Run nearby (within 20 m) or stay within 8 m and they close in again.
  Getting 50 m+ away or changing clothes should end it.
- Any urban level (guards fighting you): same, plus check that disguised 47 is never hunted and that tower guards stay
  on their towers.
- To compare: set `hunt_ai = no` in mod/features.ini and rebuild. To tune: c47menu.ini `[Hunt]`, e.g. `SearchS=45`,
  `LoseCm=7000`.

## Next experiments to make combat more engaging (ranked; engine-possible)
1. **Real flanks on the path network**: pick flank points from waypoints / path nodes near the spot instead of
   free points (C4_1 trails), or test free points first in urban levels where the navmesh is open.
2. **Spread the search by slot**: each hunter searches a different sector (or the exits away from the caller), so the
   pack sweeps the area instead of bunching on the spot.
3. **Pressure fire**: when 47 is sensed but not seen, the hunter shoots a short burst toward the sensed spot (keeps
   the player moving and gives an audible threat).
4. **Cover / kneel**: at the spot, some hunters use `Shoot_Pose_Kneeling` or hold a corner while others search.
5. **Barks**: more call / search lines from the stock sound banks (only `*Attack*` is used now), so the player hears
   the pack coordinating.
6. **Alert memory**: a level-wide alert that raises SearchS / sight range for a while after a hunt, and lowers it as
   time passes.
7. Not possible: grenades (the engine has no AI throw).

## Hunter movement (playtest 038 feedback, 2026-12-18)
Owner, 038: guards "run and then stop, run and then stop", two "running backwards", a squad "not looking the same way they
move", "step right through trees", 3-4 guards "walking into each other". Measured with `tools/tests/test_hunt_move.py`
(C4_1, the test_jungle_chase set-up: paired guards triggered, 47 runs 30 m off the trail and stands 25 s, 8 directions;
every 0.25 s each guard's position and facing - the character's vfunc 0x190 matrix - is read; trunks = the 8836 level objects
named tree / rock / log ..., not `nocoli*`). `--oldai=<dir with an older rr_hunt_ai.py>` gives the "before" numbers,
`--trace --times` prints speed / state per sample. Numbers vary a lot between runs (guards re-see 47 and flip between
attack and hunt), so read them as rough.

What the traces showed:
- **The stop is the pathfinder.** Every path-mode move (`RunToAbsolute` with the pathfinder on) stands still 1.2-1.7 s until
  the engine answers (a path, or OBS_PathError for a spot in the bushes), and every OBS_PathCanceled re-issue pays it again.
  The old RRHuntGo / RRHuntLeg did RemovePath + pathfinder on after every 6 m leg, so each leg = run 1.2 s, stand 1.5 s.
- **Trees do block characters, also with the pathfinder off** (speed drops to 1-3 m/s and then 0 in direct runs; closest
  approaches of 13-25 cm to a trunk centre in the old and new runs, i.e. they slide past or squeeze by the thin ones). Forcing
  every move direct (no pathfinder at all) was worse: 67 stops in HuntTarget (46 before), 13 samples < 60 cm.
- **Backwards was not reproduced**: 0-1 % of moving samples have the facing > 120 degrees off the move direction, in old and
  new code (the one-off values are guards turning at the start of a run). The likely sources are stock states (AttackTarget /
  Dist15 with LockFacing(47) while a path leads sideways), which this change does not touch. RRHuntGo now also calls
  UnLockFacing / UnLockAim at the start of every move.

What changed (rr_hunt_ai.py + hunt.rs):
- `RRHuntGo` is now one loop with a **direct mode**. A path error switches to it for the rest of the move: pathfinder off,
  ONE run straight at the goal (no 6 m legs, no RemovePath between), so he keeps running. `iRRHuntWasDir` / `fRRDirT`: the
  next move within 20 s starts direct at once instead of asking the pathfinder (and standing 1.5 s) again.
  `iRRHuntKeep = 1` before a call leaves him running on arrival (flank -> spot chain).
- Stuck in direct mode (a run that moved < 2 m in 0.6 s; walking 40 cm) = a tree: a side point 3 m off and a little ahead,
  alternating sides, up to 8 per move, then on to the goal. Not real avoidance (no trunk knowledge in GSC): it reacts after
  the bump.
- Goals are shifted by a per-guard offset (`fRRSpX/Z`, direct mode only; meant as random +-2.5 m, really 0 until 12-24, see "What the pause was") so the squad does not converge on
  one point. Pairs closer than 1 m: 12 of 822 samples before (80 of 845 in an earlier run, one direction with the pair stuck
  on each other for 76 of 120 samples), 2 of 839 after.
- hunt.rs writes `RR_HuntSnapX/Z` = the walkable point (c47hunt.ini cells) nearest the spot within 35 m. HuntTarget walks the
  pathfinder to it first, then runs the last stretch direct (`RRHUNT snap path N`). A guard coming off a flank goes straight
  to the spot, direct.
- `AttackTargetNoPath` (47 in sight, no path, > 6 m): after the burst, legs of up to 12 m at 47 one after the other
  (until 8 m, 14 s) instead of one 8 m leg and back through AttackTarget (= the pathfinder asked again, a stop).

Numbers (8 directions, 2 guards, test_hunt_move.py; before = the commit before this one):

| | before | after |
|---|---|---|
| stops (< 0.4 m/s for > 0.3 s, hunting, 47 > 8 m away) | 71 (86 in another run) | 66 |
| ... of them in HuntTarget (includes the deliberate search pauses) | 46 | 36 |
| moving share of hunting samples | 40 % | 41 % |
| facing > 120 deg off the move direction | 0 % | 0.6 % |
| closest approach to a trunk centre / samples < 60 cm | 19 cm / 8 | 15 cm / 10 |
| guard pairs < 1 m apart (samples) | 12 of 822 (80 of 845) | 2 of 839 |

Honest summary: clumping is fixed, the chain / direct mode removes the pathfinder stand-still on the hunt legs, but the stops in
the test only fell a little because the test scenario keeps flipping guards between attack, shoot-pause and hunt (each state
change re-asks the pathfinder), and trees still stop direct runs. **Next:** the real fix for trees is a trunk list from the
plugin (positions come from the level objects, like the walkable cells in c47hunt.ini) with a steering push in hunt.rs, or
snapping every goal to cells and following the pathfinder. Backwards running
needs a trace from the owner's playtest state (which state he is in).

### What the pause was (2026-12-24, job 7)
Measured with every guard's speed and animation each 0.1 s next to stamped script lines (`tools/scratch/hunt_lat/lat_run.py`; the
"before" script: `git show 23094458:tools/rr_hunt_ai.py` into a folder, `lat_run.py 0,90 <folder>` or `test_hunt_move.py --oldai=<folder>`):
- **The engine runs only a few script lines per frame.** From the start of RRHuntGo to its first move order 0.67-0.73 s passed at
  30 fps and 0.35-0.38 s at 60 fps, the same in direct mode where nothing sleeps or asks the pathfinder: it was the ~60 lines of
  set-up before the order. After "lost" another ~0.3 s went by before RRHuntGo began. One round of its loop took 0.4-0.5 s, so
  a path error was answered with the direct run only ~0.6 s after it came. So the pathfinder is only a part of the "1.2-1.7 s".
- After the order: 0.1-0.2 s until Run_Start, about 0.3 s more to 1 m. If he had stopped first: Run_Stop (~1 s) + Turn_135
  (~0.7 s) + Run_Start play out before he moves. That is the engine's animation, a script can only avoid it by ordering
  the next move before he stops.
- Fix: `RRHuntStart` gives the order first and does the rest while he already runs (`RRHuntGo`, `RRHuntLeg`; `RRHuntHead` = the
  caller, straight after losing 47); a path error starts the direct run at the top of the loop; a chained direct move ends 4 m before its
  point, so the next order reaches him running.
- `test_hunt_move.py` (e), 8 directions, 60 fps, one run each: order to 1 m moved median **1.05 s of 35 orders before (FAIL), 0.25 s of 48
  after** (rule < 0.7). Many of the new orders reach a man who is already running (0.25 s); those above 0.3 s have a median of
  0.65 s. Other numbers before -> after: still 106 -> 101 s, stops 70 -> 39 (in HuntTarget 43 -> 11), pairs < 1 m 48 of 751 -> 62 of 562 samples.
- Guards < 1 m apart: 48 of 751 -> 62 of 562 samples in that one run was chance. Three runs each (start 0 / 0.37 / 0.74 s later, the
  same 8 directions, only the move code swapped, `tools/scratch/hunt_lat/pair_run.py`): old order 123 of 2330 (5.3 %: 48 / 50 / 25), order first
  67 of 1882 (3.6 %: 62 / 2 / 3). Most of it is the two men standing on the same spot in the stock Dist15Meters / shooting states;
  running inside each other: 33 and 25 samples.
- Found on the way: the per-guard offset of the goal (`fRRSpX/Z`, below "+-2.5 m") was **never set in any committed version**: always 0, so
  two guards who start together ran one line to 47. `RRHuntLeg` now sets it: 0.3 x the leg to his own side of the line, guards take sides in turn
  (scene int `RR_HuntSide`). Same 3 runs: 48 of 1927 (2.5 %), running inside each other 7; order to 1 m moved 0.35 s of 134 orders
  as before, stops 106 (105), samples < 60 cm from a trunk 7 (5). The gain comes from one of the three starts.
- Tried and failed earlier (don't repeat): running with the pathfinder off for 0.4 s and then on (the new request cancels the run),
  every C4_1 move direct (latency still 0.6-2.6 s, more stops).
- GSC traps met here: `return` takes a constant or a local variable, not `System.GetTime()` or a Position member (compile error, and then
  EVERY script based on Guard.sdl drops out: "scripts in memory 4 of 16"); `tools/scratch/hunt_lat/comp_err.py` prints the errors.

## Jungle chase (playtest 035 follow-up, branch `jungle-chase`)
Owner, 035: "Lets work on pathfinding in the jungle. Its unsatisfying that guards dont chase you." The 035 session log
(C4_1) showed ColumbianSoldier_01/02 going `Guard > AttackTargetNoPath`, `Dist15Meters > AttackTargetNoPath` and
`RRHUNT at lkp path -1` again and again: the pathfinder found no path to 47, so they stood still.

**Why paths fail.** C4_1's pathfinder (`ZPathFinder2`, read with `tools/c47pf.py`): 238 rooms placed 867 times on the
ground pieces (`C4-1_GroundHill*`, village houses), each a grid of 80-320 cm cells. Moving between pieces likely needs
their doors (not checked in detail), and in game the routes follow the trails. Either way, many spots in the bushes have
no path. The engine then sends
`OBS_PathError` (iPathResult -1).
- Stock `AttackTarget` (OBS_PathError) -> `AttackTargetNoPath`: stand and shoot 3 s, back to `AttackTarget` -> `Dist15Meters`
  -> the same path -> error again. He never comes closer than his post. When 47 is out of sight, `HuntTarget`'s run
  fails at once and he stands down where he is.
- The engine lets a script switch the pathfinder off: `TrackLinkObj.EnablePathFinder(0)` and then a plain move walks a straight
  line (the stock C4_3 TowerGuard does this between its tower spots). It is a straight line with no pathfinding.

**Fix (rr_hunt_ai.py, same `hunt_ai` switch):**
- `RRHuntLeg(x, y, z, run, leg m, max s)`: pathfinder off, a straight run of at most `leg` m toward the point (the vector
  is halved until it fits: GSC has no square root), stop when within 1.5 m, when stuck (moved < 70 cm in 1.2 s) or on
  timeout, pathfinder back on. It refuses a point more than 3 m above or below him (no running off ledges / into the river
  bank), and does nothing with `[Hunt] ChaseDirect=0` (scene int `RR_HuntDirect` = 2).
- `RRHuntGo` (every hunt / flank / search move): on a path error it no longer returns -1. It runs a 6 m leg toward the point
  and asks the pathfinder again from there. If stuck (a tree), it tries a side leg of up to 4 m, at most 3 times per move.
- `AttackTargetNoPath` (47 in sight, no path, farther than 6 m): a 0.4-1.0 s burst, then an 8 m leg at 47's current
  position, then back to `AttackTarget` (which re-paths, so a guard that got back onto the network uses it).
  Within 6 m: stock behaviour. Log `RRHUNT nopath leg N`.
- If a guard changes state in the middle of a leg (he sees 47), the pathfinder would stay off. So `EnablePathFinder(1)` is also
  called at the start of `AttackTarget` (after `OnAttackTarget();`, so the rr_stats / disarm anchors stay intact), at the start of
  `StandDown`, and at the start of every `RRHuntGo`.

**Test `tools/tests/test_jungle_chase.py`** (8 directions, one fresh game each): trigger the paired guards at 10 m, 47
runs (6 m/s) 30 m off the trail and stands there 25 s; counted only where a guard was alerted.

| C4_1, 8 directions | stock (`--stock`) | jungle chase |
|---|---|---|
| a guard within 10 m (firing range, Dist15 stops at 10 m) | 4 of 8 | 7 of 8 |
| a guard within 6 m | 1 of 8 | 3 of 8 |
| typical distance track (m every 5 s), a no-path direction | 26, 26, 26, 30, 31, 31 (stands down, walks back) | 27, 21, 15, 7, 7, 7 |

An earlier 8-direction run gave stock 1 of 8 / new 5 of 8 within 6 m; the paired guards' chat partner logic makes single
runs vary. compile_check all 13 levels OK; test_hunt_ai PASS; test_jungle_suit_hostile PASS.

**Flanks (ranked idea 1) are still not solved.** In test_hunt_ai the flank runs still end by timeout (10 s, `flank N
path 0`) and the arrival angles still differ by only about 6 degrees. The legs get the flankers moving off the trail, but
not to the flank point in time. Flank points taken from path nodes would need the pathfinder cells in world space at run
time (the room instance -> ground piece transform; c47pf has the cells, not the placement): not done.

**Owner check:** C4_1, get spotted by the first two soldiers (the talking pair), run 20-40 m into the bushes and crouch.
They should keep coming in short straight dashes, firing, instead of standing at the trail. Watch for guards
stuck on trees or running into the river. `ChaseDirect=0` in c47menu.ini `[Hunt]` turns the dashes off for a
comparison.

**Next:** (1) flank points on the walkable grid (place c47pf rooms in world space at build time, write a per-level point
list the plugin can pick from); (2) longer flank timeouts now that legs work; (3) keep a guard firing while on a leg
(`AutoFireWeapon` as DashForTarget does); (4) check C4_2 / C4_3 (same Guard.sdl, so the legs are in; not tested there).

## 2026-12-18 morning: patrol mates first + search sectors (NOT merged)
Branch `worktree-agent-aa80a823825736894` (532ced5): allies = the caller's own patrol (name prefix) first, then nearest;
search alternates between per-slot sector points 11 / 16 m out. Result: mates joined in 6 of 9 runs (the rest were told
but did not join - probably not IsTarget yet when the call came); the search spread did not measurably improve (hunters
stay 4-8 m from the spot); and the flank spread FELL to 0-14 deg, because the patrol's own men all come down the same
trail and take the slots the nearer off-trail soldiers used to flank with. Main (01d370f) stays: 111 deg in 2 of 2
runs. If mates are wanted, give them the search slots only and keep the flank slots for the nearest others.
