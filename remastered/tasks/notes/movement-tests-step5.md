# Movement plan step 5: the 4 weak movement tests get real checks (2026-12-21 evening)

All runs on main's shipped inis (this worktree = main 84f0482), lockstep: every number below was the SAME in all runs
(3+ each; spread 0, at most 0.1 deg), so the limits are the plan's bars, not noise-based.

- test_walk_directions: now a gate (no flags; the old probe modes still work with their flags). Ported C1_4 + shipped
  inis, 20 phases: walk W A D WA WD S SA SD, crouch W WA WD S A D, sneak W WA WD S A D. Speed (net distance / game time)
  within +-10 % of Contracts' card speed; sneak A / D against C47's stock sneak strafes (53 / 55 cm/s, measured with no
  plugins - the mod plays the same); SA / SD printed (no Contracts number). Travel within 20 deg of the keys; chest and
  hips never past side-on (90 deg); walk / sneak W+A, W+D hips >= 8 deg into the step.
  Main: PASS x3. Closest: A 118 vs 129 (-9 %), sWA hips 10.3 deg, cWD/sWD hips 80 deg (Contracts' own right diagonals).
  mutate: proven (STOCK, WalkDirections=0, ContractsSneak=0, CrouchSpeed=100 all red).
- test_contracts_walk: + speed 155 cm/s +-10 % (game time, so screenshot hitches don't count). Main 155.0 x3. PASS.
  mutate: proven (STOCK, WALK_CMS=120).
- test_crouch_turn reload: the reload must really run (action bit hero+0x75e & 0x400000 >= 10 frames with a *Reload*
  clip at hero+0x710; quick key 4 is the shotgun) + the lower-body slot plays the crouch idle all 60 frames + head height
  (pose) rise <= 25 % of stand-crouch (main 13 %: 154.9 standing, 72.7 crouched, 83.2 highest). Crouch settles 40 frames
  first (at 10 frames the head was still at 124). Finding: with StayDown=0 the pose array still shows the crouch (only
  +0x945 = Std_Pose shows the bug), so the head check is a second guard only. PASS x4. mutate: proven.
- test_walk_feet: default is now the shipped game (ported C1_4, crouch + sneak, 13 phases), every phase judged (no more
  "printed, not judged" for strafes on C47 clips and sneak_wa); `--unported` = the old 5-phase run. Main: PASS x3 - the
  old known slides (strafe_r, crouch w/wa/wd/s) are gone with StrafeRightClip=3 / CrouchLegs=1. Close to the 0.6 limit:
  sneak_wa 0.59, crouch_d 0.56; straight rel sd 0.136 (max 0.15). mutate: proven (MIN_STANCE, MAX_SLIDE_STEP,
  CrouchLegs=0, StrafeRightClip=0).
