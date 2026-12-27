# Walk tests after the System.dll gate (2026-12-21)

## Which merge
All three (test_strafe_pose strafe_l 11.1 cm, test_walk_feet IndexError, test_crouch_pose crouch / crouch_back
"legs x speed" 0.55-0.64) come from 6796222 (headless System.dll gate), not from 7bc0f41 (strafe right): on main with
the pre-gate tools/re/headless.py (47340e5) all three PASS (strafe_l 4.1 cm, crouch_back 0.96), with the gated one all
three fail. The strafe-right change itself is fine (strafe_r RR_Walk_Right_Shift 3.1 / 14-15 cm in every run).

## Root cause: a c47turn spawn bug the gate exposed (not a test timing problem)
- With the gate, c47turn's hooks are in before the level's first frame, as under the real ASI loader. Before, the
  harness let a few real-clock frames run first, so c47turn never saw the spawn frames.
- Per frame (C1_4, c47turn only, c47turn_cam export): frames 1-2 47's own matrix (+0x8c4) still holds the 90 deg default
  while the camera's copy already has the start heading -60 -> HH_OFFS = -150 deg. Frame 3 the engine places him (-60);
  follow_input's gap = live + HH_OFFS - CH = -150 -> HeadFollow (past NeckLimit: turns the excess at once) turned him,
  CH followed the jump, and he ended at +10 deg instead of -60 for the whole run. Stock and c47menu-only: -60.
- Walking from +10 in C1_4, strafe left hits a wall after ~2 s (Std_Pose in the capture -> 11 cm pose error), the
  feet stop moving back (no stance frames -> walk_feet's IndexError), and the crouch's ground speed drops (sync 0.55).

## Fix
- plugins/c47turn/src/camera.rs follow_input: no follow turn while |HH_OFFS| > JUMP (45 deg: the camera hasn't seen his
  heading yet; the next camera frame has). After: frames 1-90 yaw -60, no turns requested.
- tools/tests/test_walk_feet.py: a phase with < MIN_STANCE (40) stance frames prints a clear FAIL ("47 did not walk
  here") instead of crashing; MUTATE added (MIN_STANCE 100000 -> red, MAX_SLIDE_STEP 0 -> red).
- No limit changed. Likely a real-game bug too (the ASI loader loads c47turn before the level): 47 may have started
  levels turned off the level's start heading wherever the default 90 and the start heading differ past NeckLimit.

## Note
- tools/test-results/baseline_20261221.txt has test_crouch_pose as FAIL already (mean joint error 16-19 cm, the main
  checkout's run), not PASS.

## Proof (worktree, gated headless, fixed c47turn)
- 3 runs each, all PASS with identical numbers: strafe_pose strafe_l 4.1 / 14.0, strafe_r 3.1 / 15.0; walk_feet PASS
  (strafe_l 456 stance frames, 95 % 0.29); crouch_pose crouch 1.00, crouch_back 0.99 clip cycles, errors 0.4 cm.
- mutate.py walk_feet: baseline PASS; MIN_STANCE=100000 red (verdict, the new FAIL lines); MAX_SLIDE_STEP=0 red.
- run_all lockstep walk_directions head_follow pickup_head_follow free_look garrote_camera: 6/6 PASS.
