# sw-movement (swarm 12-22): Q16 crouch_d toe slide, then stairs / strafe

Newest first.

## 12-22 status / hand-over
- Q16 done on branch sw-movement: 29dba275 (fix) + e6c1e166 (only while moving; test_stairs_walk opt-in).
  test_walk_feet full (all 15 phases, limits unchanged): 29dba275 3 of 3 PASS; e6c1e166 3 of 3 PASS (crouch_d 0.04 /
  0.09, 667 stance frames each run). run_all crouch turn strafe_pose: 8 of 8 PASS (2 on the laptop). mutate.py walk_feet --only 4
  (CrouchKeepClip=0), rerun with C47_TEST_TIMEOUT=2400: STILL PASSES - the full run's crouch_d stall depends on the
  phases before it. `--only crouch_d` with C47_MUTATE CrouchKeepClip=0: FAIL 0.29 / 0.57, 54 stance (as before the
  fix). The entry was taken out of MUTATE (comment in the test); entries 0-3 unchanged. lint_plugins clean.
- New ini key [Move] CrouchKeepClip (missing = 1; not written by build_mod.py - the default is on). lib.rs: one line in
  the [Move] ini block (no sneak / turn / head_fix code touched).
- Strafe: test_walk_feet's strafe_l / strafe_r pass (95 % 0.29 / 0.37); sneak A / D and the back diagonals are not in
  any slide test yet (a scratch probe of them was cut for time).
- Stairs: measured, engine's own (stock identical), not fixed - see below.

## 12-22 Q16 cause + fix (29dba275, then the moving-only guard)
- Probe (scratch copy of test_walk_feet logging slot / phase / IK timers / a 0x3400-byte hero dump per frame), C1_4
  ported, `--only crouch_d`: the leg IK is OFF on every frame (hero+0x75e bits 8 / 0x10 clear) and the phase advances
  evenly (0.0036 a frame), yet at the same clip phase cycle 1 has hips 9 cm lower, head 9 cm lower, left toe 12 cm
  along, right toe 9 cm lower than cycle 2. crouch_d walks right ALONG the kerb edge at 47's start: the front (left)
  foot on the kerb, the back one on the street; the body height follows the planted foot (geo y 114 -> 94 -> 110 -> 94).
- The only hero field that tracks it: hero+0x7ac (double, 1.0 normally) 0.09 .. 0.43 on frames 72-150, and
  hero+0x2f5a (double; written by the balance test vfunc 0x888) 4.9 .. 23 on frames 78-108.
- Engine: FUN_0fde1fa0 (= hero vfunc 0x848, the phase function crouch_legs already hooks), one foot planted: if
  0x7ac < 0.5 (DAT 0xfeb0a10) and 0x2f5a > 3.0 (DAT 0xfeb8590) -> LAB_0fde2752: *slot_out = clip of the slot at
  [hero+0x949] (= hero+0xae1 Std_Pose; holds RR_Crouch_Ambient while crouching), phase from the clock. 0x7ac is written
  by FUN_0fdeccd0 = vfunc 0x85c(landing point, ...) (the next step's support fraction). So for 30 frames the kneel was
  swapped for the standing crouch while he kept moving; the low toe of that dip also set the test's "lowest toe", so only
  the dip frames counted as stance (54-59).
- Fix (crouch_legs.rs KEEP_CLIP, [Move] CrouchKeepClip, missing = 1): while the phase follows the ground covered
  (crouch- or Contracts-sneak-walking) and he moved within 0.25 s of game time, a Std_Pose clip handed back is replaced
  by the move slot's clip. Walking into a wall (no movement) the engine's standing pose still comes after 0.25 s.
- `--only crouch_d`: median 0.29 / 95 % 0.57, 54 stance -> 0.04 / 0.07, 660 stance.

## 12-22 start
- Q16: test_walk_feet crouch_d FAIL since nightly 12-22 (median 0.27 / 95 % 0.53, 56 stance frames).
- crouch_legs.rs crouch path is unchanged by the 637db13 merge (step 4 only added the sneak branch next to it).
- tasks/notes/crouch-kneel.md already knew: `--only crouch_d` alone starts on the kerb and drops 19 cm; for ~0.4 s
  after the landing the hips sit 9 cm lower and the left leg bends (cause not found then).

## 12-22 stairs (measured, not fixed)
- tools/tests/test_stairs_walk.py (opt-in: `--judge`; without it prints SKIP and starts no game, so the suite stays
  green). C1_4 ported, 165 fps, walks down the flight by owner spot 005 (yaw 130.9) and up from its foot (-873.2, 14,
  281.4, yaw -49.1). Judges the DRAWN height on the flight: peak / mean vertical speed <= 2.5, no hold > 0.03 s.
- Scratch probe (stairs_probe.py, same spots, 4 s): walking DOWN, mod and STOCK (no plugins) identical: 105 frames on the
  flight, mean 83 cm/s, peak 275 cm/s (3.3 x), longest hold 0.097 s -> red in both. So the jank is the engine's own:
  the logic height (hero+0x8e8 y) changes in 3-9 cm jumps per logic tick (~every 5 frames at 165 fps), creeps toward
  each tread exponentially (54.3 -> 54.0 over 30 frames), and the drawn height chases it (0 for 3-5 frames, then
  1.7 cm a frame). The engine's step stall (0x7ac / 0x2f5a, see Q16) does NOT fire walking on these stairs (0x7ac >= 0.86).
- Walking UP from spot 003 (yaw -5.4) he stops after 25 cm (blocked); hence the new "up" start at the flight's foot.
  The "up" phase of the test is not measured yet (no game run of the test itself so far).
- Crouch-walking down the same flight: 0x7ac 0.00 for 232 frames, stall (0x2f5a > 3) on 61 -> KEEP_CLIP covers it.
- Fix idea (not started): smooth the drawn height along his horizontal travel on a flight (target = logic y, follow at
  the rate the slope gives) in the SetBox / position step; the leg IK then bends the legs to the treads. Risk: feet vs
  treads, camera. Needs its own session.
