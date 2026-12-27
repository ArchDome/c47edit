# Saves: patrols face / walk backwards after a load (patrol-face, 2026-12-21)

Owner (playtest): "guard patrol orientation isn't properly restored. The best example is C2_2 where a guard that
walks around a building is suddenly facing backwards and spots 47 on a load."

## Measured (before the fix)
`tools/scratch/patrol_face_probe.py` (C2_2, Easy, god 1, 2 loads): all 29 patrol walkers are `Enemy.sPatrol`
(HarbourPatrol / ShipCrew*, script Enemy.sdl). Travel direction (x/z) over 2 s before F5 vs the first 2-3 s after
the load: **19 of 29 and 20 of 29 turned 154-180 degrees**; most others 0-15, a few 30-99 (corners). Placement was
right (saved spot + facing); it was the walk after it.

## Cause
Enemy.sdl:
```
state sPatrol() { nCurPointIx++; if (nCurPointIx >= nNumPoints) nCurPointIx = 0;
                  WalkToRefLocationWait(GuardPointList.GetRefNr(nCurPointIx)); ... }   // and the state runs again
```
The save holds nCurPointIx = the point he is walking TO. The load writes it back (IntMembers) and re-enters the state
(exact_state: placement stops the engine walk, so walkers are always re-entered). The entry's `++` steps it once more:
he sets off for the point after his target. On a two-point route (most of C2_2's) that is the point behind him.

Bytecode (`tools/scratch/patrol_code_probe.py`): VM name records (+0x5d) give (id, ?, name); the id is the state's
code offset (code begin = vm+0xd3). sPatrol = `01 08 06 00 00 | 23 08 06 00 00 | 23 0c 06 00 00 | 45 | 3e <jmp> |
5b 08 06 00 00 00 00 00 00 ...`: opcode 0x01 = increment member (operand = block offset, here 0x608 = nCurPointIx;
the probe saw that word step on every arrival), 0x23 push member, 0x45 >=, 0x3e jump-if-false, 0x5b store const.
The re-entry is not run inside switchState: the word changed one frame later.

## Fix (saves.rs, `entry_counter` / SV_RESUME, ini [Saves] PatrolResume=1)
Before a load re-enters a state: if the state's FIRST instruction is opcode 0x01 on a member inside the block
(4-aligned) holding 0..0x100, and the members came back from the file, that member is set one lower; the entry's own
++ brings it back to the saved value (0 -> -1 -> 0; the wrap is the script's). Undone if the switch didn't happen.
Not for C1_2's sLeaveCar (not re-entered). Counter for tests: `c47menu_sv_rewinds`.

## Test
`tools/tests/test_saves_patrol_dir.py` (C2_2, 2 loads, RUN_ALONE): every sPatrol walker's direction 2 s before F5 vs
2 s after the load; judged if >= 60 cm in both windows; turned = > 135 deg. Pass: >= 10 judged, <= 15 % turned,
>= 10 counters stepped back per load. MUTATE: `ini c47menu Saves PatrolResume 0`.
- with the fix: 19 / 19 judged (100 cm limit, first run), 0 turned, 29 stepped back per load; directions within 4 deg
  except one corner (-52).
- MUTATE (PatrolResume=0, `tests/mutate.py saves_patrol_dir`): baseline PASS, sabotage red (verdict). Its numbers
  (direct run with C47_MUTATE): load 1 16 of 26 judged turned 140-180 deg, load 2 18 of 29; 0 counters stepped back.

## Coordinator's lead (FIXES "members not done")
FIXES.md is stale there: v6 does save the member block and `mem_restore` writes nCurPointIx back (small int,
IntMembers) BEFORE `exact_state` re-enters the state - that ordering is exactly what caused the bug (restored, then
stepped again by the entry). Ref members that name non-characters (e.g. PatrolGuard.sdl's `tPatrolCr.rBest`, a
waypoint) are still NOT written back.

## Other levels
- C3_1 (PatrolGuard.sdl `Patrol`: `tPatrolCr = WayPoints.GetSeqLocation(tPatrolCr.rBest)` first, a native call, not
  opcode 0x01 - untouched by the fix): 4 walkers, 2 loads, 0 turned (directions within 34 deg)
  (`tools/scratch/patrol_dir_levels.py`, LV=C3_1). rBest is not restored, so the fresh level's value is used; it did
  not reverse anyone in these 2 loads, but it is not guaranteed to pick the saved target.
- Not measured: C1_3 (the run waited on the game slot gate and stopped), C1_4's PatrolBodyGuard (`Patrol`: bGoOn =
  false, then WalkToRefLocation(NextWayPoint()) which does iIndex++ inside a function - not covered by the
  first-instruction rule; ping-pong route so a re-entry may also skip a point), C4_3 / C0_1 / C2_1 / C4_2 PatrolGuard.
- bughunt-saves.md finding 2 (a save within ~10 s of a load overwrites SV_CAP_TLO / SV_HEAD.nl used by pw_restore /
  pw_sweep): this branch does not touch pw_restore / pw_sweep; left for the separate fixer.

## Regressions (2026-12-22 00:00-00:22, commit 7318659 + notes)
- test_saves_c1_4: run 1 FAIL before any save (F5 wrote nothing, "Madame <Constructing>": the mission had not started
  under the machine's load - slot waits of 5 min); run 2 PASS (walkers walk on after the load).
- test_saves_all_levels --levels C1_2,C4_1: C1_2 PASS (21 states restored, sLeaveCar case); C4_1 FAIL once on
  "no stuck dialog" (ColumbianSoldier_02 - a name 23 soldiers share, a paired guard in Talk; no Talk state starts with
  ++), rerun alone PASS.
- test_playthrough_messy: not run (no time before the 00:30 game stop).
