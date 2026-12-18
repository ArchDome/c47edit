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
5. **Pressure**: 47 within `SenseCm` (8 m) or `RunSenseCm` (20 m) while he runs -> the search moves to him (a few m
   off, so it is "they heard something there", not an aimbot) and the timer restarts, up to `MaxS` (90 s).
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
`RunSenseCm=2000`, `LoseCm=5000`, `RadiusCm=600`.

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
