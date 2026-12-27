# Crouch kneel (movement plan step 2, 2026-12-21)

Brief: the Ctrl crouch-walk should look like Contracts' (test_crouch_pose: pose <= 8 cm; test_walk_feet --ported --crouch:
planted toe slide <= 0.6 cm a frame), without loosening limits or breaking walk / sneak / strafe.

## Cause (measured)
- Per-joint breakdown of test_crouch_pose's captures (game - clip, hips-relative, closest clip phase): hips, thighs, spine,
  arms within 1-2 cm; **right calf +30 cm UP, right foot 25-33 cm forward**, left leg 9-20 cm. The engine squats the kneeling
  leg: knee up, foot under the hips. Not the hips, not the clip, not the slot speed.
- The legs are the engine's leg IK, not the clip: FUN_0fdf14d0 (hero vfunc 0x844) gives each leg a target from the walk
  logic's foot links every frame: hero vfunc 0x734 / 0x738 = leg IK on (0, pos, f64 blend 0.1, 0; ret 0x14), 0x73c / 0x740 =
  IK off (f64 blend, 0; ret 0xc). The links come from the slot's step analysis (FUN_0fded4b0 = vfunc 0x860, 0xfded850 =
  0x864, 0x870) - a model of alternating plants that has no "shin drags behind" pose.
- Tried: skipping the plant step 0x86c while crouching changed nothing (same numbers to 0.1 cm); attaching both links to the
  body froze the legs (pose 46 cm); [Move] CrouchStepPass=1 (engine step analysis on the crouch clip) stops him (4-12 cm/s).
- With the IK off, the clip phase hero+0x93d (set by hero vfunc 0x848 = 0xfde1fa0, 0..1) is visible as it is: it jumps
  (0.95 -> 0.21 -> 0.51) and holds (20 frames) now and then, and the engine moves the logic position 1.8 / 0.6 cm a frame by
  turns: feet slid (crouch D 0.63-0.67, W+A 0.17-0.72 cm a frame).

## Fix (plugins/c47turn/src/crouch_legs.rs, [Move] CrouchLegs=1, CrouchLegPhase=1)
- While crouching (RR_Crouch_Ambient in the sneak idle slot) with a move key held: the IK-on calls become IK-off (0.2 s
  blend, as the engine's own release). Standing crouched and every other move keep the engine's IK.
- Phase: after 0x848, while a crouch clip is in the playing sneak slot, hero+0x93d = ground covered (drawn position
  [hero+0x44]+8, x / z) / the slot's root motion per cycle (+0x28). Legs at exactly the body's pace (sync 0.97-1.10), no jumps.
- Tried and dropped: letting the IK back on while the floor height changes (kerbs): the on / off blends slid more
  (crouch A 0.77, D 1.05).
- test_walk_feet `--nocrouchlegs` = before. test_signatures has the five engine calls.

## Numbers (shipped ini, CrouchSpeed=85, CrouchSteps=1)
test_crouch_pose, mean joint error cm (max 8) / legs x speed (0.8-1.25; A / D printed, not judged). Before = the
nightly capture (main, 2026-12-21 03:42) and today's rerun:
| dir | before | after |
|---|---|---|
| W | 16.2 / ok | 0.4 / 1.00 |
| S | 17.8 / ok | 0.4 / 0.97 |
| W+A | 17.7 / 0.73 FAIL | 0.7 / 1.10 |
| W+D | 19.2 / ok | 0.4 / 0.97 |
| A | 10.7 / - | 0.5 / 0.86 |
| D | 19.4-19.7 / - | 1.6 / 0.98 |
Hips 40-47 cm vs clip 40-46 (all ok before and after). test_crouch_pose PASS (was FAIL).

test_walk_feet --ported --crouch, planted toe slide 95 % (cm a frame, max 0.6), before (--nocrouchlegs, same day) -> after:
W 0.78 -> 0.11, W+A 1.23 -> 0.11, W+D 1.34 -> 0.13, S 1.17 -> 0.17, A 0.12 -> 0.12, D 0.04 -> 0.10 (full run) / 0.41 (x3, with
A and W+A first) / 0.55 (`--only crouch_d` alone, from the kerb). Medians 0.03-0.07.
Open: `--only crouch_d` alone starts on the kerb and drops 19 cm; for ~0.4 s after the landing the hips sit 9 cm lower
and the left leg bends (cause not found - a 165 fps probe of 0x93d / 0x945 / 0x79c
did not reach that kerb drop) - the slide test then
picks only those frames. Every run of the test as the suite runs it passed.

## Not changed
- test_walk_feet strafe_r 0.93-0.96 (C47's stock Walk_Right, known, step 3) and test_strafe_pose sneak_dr 6.1 cm (known):
  same as before this change.
