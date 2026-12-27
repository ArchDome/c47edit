# Q43: free look while running / run start after a held turn (branch q43-freelook-run, 2026-12-22)

## Update 22:05 - REPRODUCED in q42's own trace, fix on the branch
- q42 answered: its numbers are LOGIC position (+0x8e8) and heading +0x8c4, lockstep 30 fps, C1_3, bot steering.
  Its scene1.json (J:/GameDev/C47-wt/q42-sneak-nan/tools/re/headless_runs/q42) carries c47turn_cam per frame: at the
  run start (t 34.233) the CAMERA stays at 176.36 deg (bot not moving the mouse) while ORB goes 38.0 -> 34.9 -> 4.9 ->
  -22.5 -> -24.6 -> -1.9 -> +20.4 -> +20.0 -> -0.4 -> -18.3 -> -16.0: the follow turn oscillates around the camera
  with a ~6-frame period, exactly the z^2 - z + 1 loop below. The camera's copy of his heading (c47turn_cam[6]) is his
  live heading of the frame before. So the zig-zag is real at <= 30 fps (every frame an input tick); at 165 fps the
  camera frames between input ticks catch up, so it never shows. My turn_then_run missed it because HeadFollow had
  closed the gap before the run; q42's runs started with the camera 38 deg round (inside HeadFollowAngle 40).
- Test: new phase look_then_run (30 fps, camera looked 35 deg round standing, then run + W; judged: heading never turns
  back > 2 deg in a frame).
- Fix: camera.rs follow_input takes the gap from his live heading (live - CH) instead of the camera's copy
  (live + HH_OFFS - CH). At rest the two are equal (C1_3: -145.67 both). [Camera] FollowLive=0 = old (test switch,
  not in the shipped ini).
- Proof (2026-12-22 23:00-23:45): look_then_run, C1_4, camera 35.6 deg round. FollowLive=0: heading -30 -30 -2.3 +24.6
  +23.9 -0.7 -21.8 -18.7 +2.7 +19.0 deg a frame, 13 reversals: ZIGZAG (q42's trace again). Fixed: -30 -5.6 0 0 ...: ok,
  whole test PASS. mutate.py freelook_run: proven (baseline PASS 485 s; MAX_STEP=0.5, MAX_REV_DEG=-1, FollowLive=0 all
  red by verdict). Regression: run_all free_look head_follow garrote_camera unlocked_move camera_modes crouch_turn
  sneak_stop pickup_head_follow: 7 of 8 PASS; crouch_turn timed out twice queued at the slot gate (never ran) - re-run.
- Unproven: first person (the gap is now from his live heading there too; same matrix, not measured at 30 fps);
  the real game at 30 fps vs lockstep headless.

## Outcome before the update
- NOT reproduced as a player-visible defect. tools/tests/test_freelook_run.py (new, C1_4, shipped inis, FreeLook default)
  measures his heading and his DRAWN position ([hero+0x44]+8) every frame:
  - 165 fps: run_straight / run_steer (4 px a frame) / run_flick (300 px once): drawn speed 570 cm/s, largest frame
    1.0 x; heading turns one way only (largest 0.7 deg a frame steering, 9.6 deg in the flick frame).
  - 30 fps, + run_steer_hard (32 px a frame): the same, largest step 1.5 x, no reversal.
  - turn_then_run (6 s standing mouse turn, then run + W): drawn speed 0 -> 345 -> 570 cm/s (165 fps), 116 -> 557
    (30 fps): no jump of the body.
- What does jump: the LOGIC position hero+0x8e8. Running, it leads the drawn body by 100-130 cm and moves in 9-31 cm
  steps per logic tick straight, 9-111 cm when he turns; at the run start it moved 133 cm in one frame while the drawn
  body moved 2 cm. A trace of hero+0x8e8 (g.hero_pos()) shows "jumps" and a zig-zag the player never sees - most
  likely the 124 cm in q42's note. Also: walklib Walk.face() flips its mouse sign when it thinks it turned the wrong
  way, so the bot's own steering can alternate the follow turn bits 0x20 / 0x40.
- One visible thing, by design: at the run start after a standing turn the body snaps to the camera in ONE frame
  (27.5 deg at 165 fps): HeadFollow lets the camera lead the body by up to HeadFollowAngle (40) while standing, and
  camera.rs follow_input turns him the whole gap at once when he moves (FOLLOW_MAX 30 deg an input frame). Printed by
  the test, not judged. Smoothing it (a turn rate at the run start) changes how W responds: owner decision.

## camera.rs reading (for a later fix, if the zig-zag shows up in a real run)
- follow_input, moving: u = gap / 5 deg, clamped to FOLLOW_MAX (6 units = 30 deg) - full gain, no damping. gap uses
  HH_OFFS from the last CAMERA frame (camera copy of his heading - his live heading). If the camera copy lags his
  heading by one input frame, a turn already made is counted again: h(k+1) = h(k) - (h(k-1) - CH) oscillates with a
  ~6-frame period (z^2 - z + 1). Not seen in the measured runs (HH_OFFS stays ~0 there); a half-gain or a
  lag-free gap would remove it if it ever appears.
