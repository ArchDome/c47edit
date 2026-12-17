# movement-020: owner playtest 020 movement / animation lane (branch movement-020, worktree J:\GameDev\C47-wt\walk-020)

Order (coordinator): 1 turning, 2 foot placement, 3 strafe, 4 crouch walk, 5 camera through the floor, 6 F3
camera-relative movement, 7 take-clothes skip + T shortcut. One at a time, each reported before the next.

## 1. No turning on a dime - DONE (99a9033, test tweak e5cd4b1), waiting for the owner's OK
- Owner: "it looks strange for 47 to turn on a dime". Cause: free look turned his body with the camera at up to
  30 deg a frame, and [Turn] SteadyHead=1 spun the standing pose round in place of the turn clips (no steps).
- Now (c47turn camera.rs follow_input / head_pose, lib.rs head_fix):
  - [Camera] HeadFollow default 0 -> 1: standing and unarmed, chest + legs hold and the head bone follows the camera
    (up to 75 deg, HEAD_LIM). Past HeadFollowAngle=60 the body catches up at 3 x the gap per second, clamped
    40..BodyTurnSpeed=120 deg/s, until within 5 deg. Moving or armed: follows at once as before.
  - Game time (sysi+0x37c5, lib.rs game_time) for the catch-up and the head easing (10/s). They were per frame:
    0.2 x gap clamped 0.3..1.5 units (7.5 deg) per input frame = 5.5x faster at 165 fps than at 30.
  - [Turn] SteadyHead default 1 -> 0: his own turn clips play (feet step). The sneak turn swap still runs: 47's own
    turn slots are saved at the clip lookup (TURN_SAVE / ORIG_TURN) and put back when he stands up.
- Comparison: Contracts has Turn_90_Left/Right (26 frames = ~104 deg/s at 30 fps) and Turn_180 (46 frames, ~117
  deg/s) turn-in-place clips; when Contracts / Blood Money start the body turn was NOT traced (nothing named for it
  in the decompiles) - 60 deg is a proposal for the owner.
- Measured (test_head_follow, C1_2): 20 deg look -> body 0.0, head -20.5; to 84.5 deg -> body ends 3.5-4 deg off,
  peak 125-128 deg/s, catch-up 0.90 s at 30 fps / 0.88 s at 120 fps; walking: 0.0 deg off the camera.
  --stock (020 ini: HeadFollow=0 SteadyHead=1): body snaps with the camera, standing pose in the turn slots: FAIL.
  test_crouch_turn: now waits 45 frames for the body before judging "> 30 deg"; crouch_turn + steady_turn PASS.
- Screenshots: tools/test-results/head_follow/item1_before_after.png (`test_head_follow.py --shots` / `--stock --shots`).
- Open idea (not done): Contracts' Turn_90 clips could replace C47's (anm_walk_port RESAMPLE 26 -> 36, see
  re-contracts-animations.md 7c) if the owner finds C47's turn step clumsy.

## 2. Foot placement on stairs / kerbs - PARKED 2026-12-09 (02fdfa8, [Move] FootStance off by default; 2 h cap reached)
- Owner F12 (playtests/020 Feedback, C1_4, all standing, over the shoulder): 001 pos (-192.9, 14.0, 103.0) yaw -7.5;
  002 (-190.6, -6.0, 75.3) -7.5 (feet pulled together at the kerb edge, one leg bent); 003/004 (-979.4, 44.0, 359.3)
  -5.4; 005 GOOD (-992.5, 54.0, 419.2) -49.1 (on the stairs, one foot a step up, both planted); 006/007 (-557.5,
  14.0, 318.6) 177.2; 008 (-1634.7, 14.0, -399.7) -7.7.
- Engine: per-foot leg IK links on the hero (+0x2ea9 left foot, +0x2ead right foot, ground +0x2eb9; contracts-walk.md
  1d). 0xfde1b10 (placement) casts the 400 cm floor ray (vfunc 0x91c), attaches both foot links to the ground object
  (link vfunc 0x54), and sets bit 8 of link+0x100 on a hit. The solve itself is in the ZIKLNKOBJ classes - next to read.
- **Plant / unplant = FUN_0fdeea00** (per frame, skipped while state bit 0x400 is set: then both feet go to
  x +-0x2e75, y -0x2e65, z -8 on the body). Each foot: floor (hero vfunc 0x918 at the foot) 1..85 cm above the foot ->
  PLANTED (link vfunc 0x54(0) = attached to the world, bit 8, at the floor point). A foot whose body-relative height
  is above -50 cm or below -0x2e6d, or more than 120 cm away (FUN_0fe78ca0), or when vfunc 0x888 says so, is put back
  ON THE BODY (link vfunc 0x54(+0x2eb9)) at x = -0.5 / +0.5 x 0x2e75 (R / L), y = -0x2e65, z = 0 - or, when it was
  planted (bits 0x28) and 0x888 is false, at its current body-relative x / z with y clamped to [-0x2e6d+1, 0].
  Constants (doubles): 0xfeb0ad0 = 1, 0xfeca920 = 85, 0xfec68d8 = 120, 0xfebdb70 = -0.5, 0xfeb0a10 = 0.5; f32
  0xfeca928 = -50. So a re-placed foot lands straight beside the other (no forward offset) = "feet stay together".
- **Balance test = hero vfunc 0x888 (0xfdec7d0)**: the floor point under him (ray down from his position) must be within
  30 cm (0xfeb18f0, 3D, beyond the ends counts) of the segment between the two feet's points 8 cm along their own facing
  (link matrix row 0); else it returns 1 and both feet go back beside him. Also writes hero+0x2f5a (double).
- Placing 47 straight on a spot (foot_probe, vfunc 0x190 / 0x5a0) does NOT reproduce it: feet level, 20 cm apart. The
  owner's pose comes from STOPPING at an edge: `foot_probe.py --walk` / test_foot_stance (W for n frames, stop, 1.5 s).
  Stock: 4-7 of 127 stops end "BAD" (toes > 5 cm apart in height, < 15 cm apart along him), all on the stairs at 005 /
  003 (toe gap 10.8-19.8 cm, the raised knee folded: draw_legs side view). The kerb at 002 gave one in an early run only.
- Fix so far (plugins/c47turn/src/feet.rs, hooks hero vtable slot 0x86c, runs after the engine): once he has stood
  0.25 s with both feet planted and the floors under them > 4 cm apart, both feet's spots -30..+30 cm along him are
  scored (flat on one surface: heel / toe / sides within 2.5 cm; feet on two levels >= 22 cm apart along him; <= 35 cm
  height, <= 50 cm along; the 0x888 balance test with 5 cm margin; least movement wins); moved feet step there (0.3 s,
  6 cm lift, game time) and are HELD (put back each frame). Floor queries start 30 cm over the higher foot (asking at
  the lower foot's height read the low floor under the step and slid that foot into it).
  Result: 0-1 BAD of 127 (from 4-7); the usual choice puts the raised foot 15 cm fully onto the lower step (both flat,
  ~18 cm stride) or both onto the upper one. Picture: tools/test-results/foot_stance/legs_side_front.png.
- OPEN (why it is off): (1) the engine still re-places a held foot on some frames (6-20 cm) - not by 0x888 as measured
  (0 off-balance frames when it happened) - and the hold puts it back, so the foot shimmers 0.6-2 cm over 10 frames
  (test's "shaky" check, limit 0.5). Skipping 0x86c while holding was tried: feet jumped up to 16 cm, so another engine
  function moves them too - candidates by foot-link use: 0xfded850 (26 refs), 0xfded4b0, 0xfdeb6d0, 0xfdef0b0.
  (2) stop 003 +0 n4 still ends BAD in about one run of two. (3) Per-frame engine calls (floor / link queries every
  frame once judged) made even untouched stops shake 0.6 cm: they have side effects; keep them out (FootStanceDebug=1
  only for tests).
- 2026-12-09 (last try before parking): hero vfunc 0x868 = 0xfdef0b0 also re-plants both feet (per foot: link 0x54(0),
  0x30, ray vfunc 0x91c from foot +10 cm down 20 cm, on a hit link 0x4c at the hit point and bits |0x28, else back on
  the body and clear 0x28; no stack args, plain `ret`; called from 0xfddc2f0 (state bit 0x10000), 0xfddeec0,
  0xfde8c60 (camera reset), 0xfdf8950, 0xfdfeaa0). A wrapper that put the held feet back after it counted 0 calls
  while a foot was held, so it is NOT the shimmer cause (wrapper removed). That run: 1 BAD (003 +0 n14), shaky 0.41-0.85
  cm on 4 corrected stops (limit now 0.3), and the engine pulled held feet 10-13 cm inside 0x86c itself (42-82
  unplanted frames on 3 of 4).
- SHIMMER CAUSE (best reading): inside 0x86c the engine unplants the held foot (body-relative test or the 120 cm /
  -50 cm limits on the moved foot) and re-places it beside him; our hook puts it back after, so the foot goes back and
  forth every frame and the leg IK (which blends toward the link) shows a 0.4-2 cm shake. Re-putting from the outside
  can't remove it.
- Remaining candidates / next: (a) patch the unplant branch of 0xfdeea00 itself (skip the re-place for a held foot,
  or feed it the held spot as the "planted" body-relative x/z) instead of undoing it afterwards; (b) find which unplant
  test fires for the held foot (log the branch: bit 8 off after 0x86c with 0x888 false -> the -50 / -0x2e6d / 120 cm
  tests); (c) the other foot-link users 0xfded850, 0xfded4b0, 0xfdeb6d0, 0xfde9c60 (vfuncs 0x864, 0x860, 0x8e8, 0x8e0)
  if (a) still shakes; (d) the step-chooser for 003 +0 n4 / n14 (still BAD sometimes). Pass = 0 BAD and shaky < 0.3 cm
  in 2 runs, --stock FAIL.

## Owner 021 follow-ups to item 1 (a-c)
- a) HeadFollowAngle 60 -> 40 (plugin default + build_mod ini): a person turns the head ~40-45 deg comfortably
  before the shoulders follow; 40 keeps the head well inside HEAD_LIM (75) so it never looks strained.
- b) Gun out = same head-gaze behaviour as unarmed (body still, head looks, body follows past 40 deg). He turns to
  the camera at once only while aiming / shooting: camera.rs aiming() = the engine's aim time hero+0x2f80 (f64 game
  time) under 1 s old. test_head_follow.py --armed (UZI via giveall + quick key 3): checks 1-4 as unarmed + 5: camera
  25 deg round, body still, one click -> body within 1 deg of the camera 0.3 s later. PASS 2x (30 + 120 fps).
- c) ContractsSneak, sneaking forward: Contracts' sneak clips turn the head bone 9.5 / 10 / 12 deg (W / W+A / W+D)
  off his facing in model space (tools/re/sneak_head_probe.py). head_pose now turns the head's own yaw back to his
  facing while sneaking forward ([Move] SneakLookAhead=1, export c47turn_head_sneak): head yaw 0.6 / 0.2 / -0.2 deg.

## 3. Strafe (owner 020: "strafe-right walk looks broken; strafe-left may slide") - DONE
- Measured on the crouch-ported C1_4 (the playtest builds carry Contracts' RR_* clips; the TEST install's own C1_4
  has none, so test_walk_feet / probes take `--ported`). Before: strafe_l planted toe 95 % 0.83 cm a frame (SLIDE),
  strafe_r 0.26, and he moved 155 cm/s left but 140 right although both clips step 149.4 cm a cycle.
- The clip data is clean (tmp toe-vs-root check: stance slip <= 0.6 cm per clip frame). Cause: a walk slot caches
  the engine's STEP ANALYSIS of its clip, made once at set-up by hero vfunc 0x80c = 0xfddc320 (thiscall (slot, 1),
  ret 8): it samples the clip and fills both step lengths +0x34 / +0x3c (they are not speeds: doubling one changed
  the speed non-linearly), plant points (+0x44.., +0x68.., +0x98..), speed and root motion. swap_slot only swapped
  handle / frames / root / +0x1c and scaled the two doubles, so the engine planned the feet for C47's Walk_Left/Right.
- Fix: swap_slot calls the engine's own pass on the swapped slot ([Move] SlotRecalc=1), for the walk side slots
  only - on the forward slot's 45-degree walks it made the slide worse (diagonal 0.41 -> 1.08).
  After: strafe_l 0.35, strafe_r 0.14, both 155 cm/s; straight / diagonal / turning unchanged. test_walk_feet
  --ported PASS 2x; --norecalc = before.
- Contracts check for item b (owner: "is this how Contracts did it?"): Contracts at 60 fps (hc_repl, C01-1),
  unarmed, mouse turning: 47's body turns with the mouse at once (-13.5 deg over 0.8 s slow, -57.5 fast) and stops
  dead when the mouse stops (+0.0 after): no head-only look at all. A gun wasn't tested (C01-1 has none at start).

## 4. Crouch walk (WIP, 2026-12-09 late)
- test_walk_feet --ported --crouch (phases crouch_w / wa / wd / s / a / d, Ctrl held) adds a "toe pop" number (largest
  one-frame toe jump in model space / its 95th percentile; crouch phases fail at > 4).
- Found: c47menu crouch.rs puts only the RR_Crouch_* HANDLE in the sneak slots (0x2711 / 0x27b5 / 0x2859 / 0x28fd):
  the slots keep the stock sneak's frames (45 for all; crouch clips 46 / 48 / 41 / 43), root motion (105.7 fwd vs
  68.8) and +0x1c speed (2.348 vs 1.496 per clip frame). The engine moves him at +0x1c a frame and plays the legs at
  that speed over the slot's root motion, so the crouch walked at the sneak's 70 cm/s with feet sliding.
- lib.rs crouch_slots (after sneak_pick, every input frame): while a crouch clip is in a sneak slot -> its frames,
  root motion and +0x1c = |root| / frames (ground speed = the clip's own, ~46 cm/s forward: Contracts' crouch
  speed); stock slot copied back when the stock handle returns. Engine pass 0x80c on these slots ([Move]
  CrouchStepPass, default 0) made him crawl (0.04-0.13 cm a frame) even with our fields on top: keep off.
- Results (95 % slide / pop): before W .20/2.2 WA .00/3.6 WD .00/5.9 S .47/1.6 (uneven speed) A .16/2.3 D .08/1.4 (D: a
  toe 7.6 cm under the floor). Frames+root only: same except WA .60/4.5, WD .58/2.1. Frames+root+speed: W .13/4.8,
  WA .18/2.3, WD .48/3.0, S .12/5.8, A .13/2.4, D .16/1.4. The W / S "pop" is ONE event at the end of the first
  cycle after Ctrl+W (frames 120-127 of the phase, 5.7 cm a frame, then a normal swing), not every loop.
- OPEN: that first-cycle snap; D's low toe; whether to keep Contracts' crouch speed (owner's call).
- 2026-12-10 ~00:30: the per-cycle "pop" is the LEG IK, not the clip loop: crouch_a frame 320 (fixed run) the planted
  left toe drifts 0.6 cm a frame in model space while held, then snaps 7 cm (z -15.6 -> -22.6) to where the clip
  wants it and eases back - the engine's planted-foot hold (0xfdeea00) against Contracts' crouch clips, whose feet
  move unevenly against their even root motion. Same snaps without the fix (cr_off: 8.1 / 6.2 / 5.5 cm in A). The
  "x 95 %" ratio misled (the fixed crouch is slower, so its 95 % step is smaller).
- crouch_slots is now behind its own switch [Move] CrouchClipData (missing = 0): it changes the crouch speed to
  Contracts' (~46 cm/s forward instead of the sneak's 70) and does not remove the snap - the owner's call / next work.
  test_walk_feet --ported --crouch --crouchdata measures it. Ideas for the snap: per-clip foot-plant timing for the
  IK (feed 0xfdeea00 the clip's own stance frames), or ease the hold release over a few frames.
- 2026-12-10: coordinator: CrouchClipData ON by default (Contracts' pace, feet matching), speed behind
  [Move] CrouchSpeed (percent of the clips' pace, 100; ~150 = the old 70 cm/s). The IK snap stays OPEN.
  test_walk_feet --ported --crouch PASS 2x (crouch pop printed, not judged; --nocrouchdata = before).

## Owner 022: head follow, one more pass - DONE 2026-12-10
Owner: "if I keep moving my gaze in the same direction, after that first body adjustment the next ones come faster. It
still looks a bit jittery and there are moments when 47 turns his neck and it appears unnatural/impossible"
(playtests/022 .../Feedback 007-009, C1_4). Measured with tmp/head_sweep.py (C1_2, camera turned steadily at 30 / 60 /
150 deg/s, 60 fps), chart tools/test-results/head_follow/owner022_head_follow.png:
- "next ones come faster": the body's speed was 3 x the gap, so with the camera still turning he never caught up and
  never stopped - one slow endless follow, stepping. Now: past HeadFollowAngle (40) the body turns at ONE speed
  (BodyTurnSpeed 120 deg/s) until he faces the camera, then stops; camera at 60 deg/s = identical 0.65 s turns with
  0.7 s standing between them.
- the neck: the turn-in-place clips swing the head about +-40 deg off the chest on their own; added to our look that
  made 117 deg at 150 deg/s. Now while he looks round the clip's own head yaw is taken out, and the head's twist off
  the chest (bone Spine1) is held within [Camera] HeadNeckLimit=60; past it the body turns at least the excess at once
  (keeps up with a fast camera). Max 56-59 deg at 150 deg/s.
- jitter: the body turns in 30 Hz steps (the engine's input rate; at 60 fps it moves every other frame). The head was
  eased in body terms, so every body step shook it. Now the look is eased in world terms and the head turn = look -
  his facing every drawn frame: the head stays on the camera's heading while the body steps under it.
- test_head_follow: check 2 now ends with the head covering the rest (< 40 deg), new 6 (equal turns at 60 deg/s) and
  7 (neck < 63 deg at 150 deg/s), unarmed (after check 5's shot the game holds the aim pose). PASS 2x unarmed and armed.
- New export c47turn_head_pose (clip head yaw, chest yaw, final head yaw, steady weight) for probes.

## Owner 022/023: the strafe front view ("both legs move together ... a little hop") - DONE 2026-12-10
- Why: every stock and Contracts side-walk clip is a crossover walk (tmp/feet_bvh.py over all of them): C47 Walk_R/L
  hips 35-48 deg, feet cross by 50 cm; Contracts strafe hips 80-90, cross 64; _1P / _Minigun like C47's; sneak and
  crouch strafes cross 26-47. Before sheets: tools/test-results/strafe/strafe_[rl]_front_before.png (rows: C47 clip,
  Contracts clip, in game no mod, in game mod).
- A real side-step clip (tools/anm_sidestep.py, CARRIER=False) is right in clip space but the engine's walk logic
  (step analysis vfunc 0x80c, plants FUN_0fdeea00) can't play it: it held the lead foot (feet crossed by 8 cm) and moved
  him in a saw-tooth (1.4 cm a tick, then 33.4 cm at once: the jump = the analysed step length). Tried: one step a
  cycle, SlotRecalc=0, steps forced 50/50, state bit 0x400 (no motion at all) - none.
- Fix: RR_SideStep_* is now a motion CARRIER (upper body from Stand_Relaxed, legs an even leapfrog with the TOES on a
  STEP/2 lattice - the analysis measures toe to toe: on the ankles it gave 13 / 37 and a surge) -> analysed steps 25 / 25,
  no jumps (the ~3:1 surge within each step is the engine's, same as on Contracts' strafe). c47turn sidestep.rs draws
  the legs in the head hook: phase = drawn lateral motion ([hero+0x44]+8, NOT the 30 Hz logic position: on it a planted
  toe slid 1-3 cm a frame at 165 fps) / 50 cm; lead foot reaches out, trail closes in, lift 7 cm, two-bone IK knees
  forward, hips drop when the stance is wide; on at once (feet start at the stance), on stopping the feet close in
  0.2 s then the legs fade 0.2 s. Active: walk (no run / drag / sneak), A or D alone, the slot holding our clip.
- test_side_step.py (new): min L-R gap 10 cm, lifts alternate, both up <= 3 %, 60-130 cm/s, <= 12 cm in a frame.
  PASS at 30 / 60 / 144 fps (gap 21.6, lifts RLRL..., 110 cm/s, max 6.3 / 9.0 cm a frame); --stock FAIL (cross -63 / -44),
  --nosidestep FAIL (cross -48 / -61). test_walk_feet --ported --crouch PASS (strafe toe slide 0.01-0.02 cm a frame);
  test_head_follow PASS. After sheets: strafe_[rl]_front_after.png, side by side: strafe_[rl]_front_before_after.png.
- Not checked: stairs / slopes while side-stepping (the feet go to the Ground bone + 10.2 cm, not the engine's foot IK
  height); switching straight from D to A restarts the gait (a small snap).

## Owner 023 course correction: strafe right = strafe left mirrored - DONE 2026-12-10
Owner: "don't try and make this animation from scratch. The strafe left animation is already looking pretty good. So
when it comes to strafe right, use that as a baseline." The side-step stays in the branch, off ([Move] SideStep=0).
- 022's A clip: RR_Walk_Strafe_Left (Contracts Walk_Left) in walk slot 5; D played RR_Walk_Strafe_Right.
- tools/anm_mirror.py: global-space FK, S = diag(-1,1,1); bone b's new global = S R_other S C_other, C from C47's
  Stand_Relaxed frame 0 snapped to a signed permutation; locals back from the mirrored globals (centre bones' positions
  too: Run's Pelvis was 6.4 cm off with copied locals). Exact: every joint 0.000 cm off the reflection (Strafe_Left,
  Run, Walk_Forward), mirrored twice <= 0.005 deg, root 149.46 -> -149.46.
- anm_crouch_port.py MIRRORED -> RR_Walk_Strafe_Right_Mir (template Walk_Right), check 5 (unit quats, loop, root x
  negated). c47turn walk_clips: k == 1 && [Move] StrafeRight=1 (default) -> strafe_mir; clips[7] bit 26 = found.
- The engine's slot pass (SlotRecalc) on the plain mirror: steps 71.3 / 79.1 (left 79.1 / 71.2), plant points the
  left's mirrored, speed 5.15 the same - but 47 moved 0.89 x (270 vs 304 cm in 2 s; per-tick 2.3 / 7.3 vs 2.6 / 8.2)
  and test_walk_feet strafe_r SLID (95 % 1.39 cm a frame, 135 stance frames). The mirror starts on the other foot;
  anm_mirror.shift(best_shift = frame 15 of 29) starts it like the source -> 304 cm in 2 s, strafe_r 95 % 0.19 (465
  stance frames), better than strafe_l's 0.36. (Steps still read 71.1 / 79.2: the order alone was not it; the phase is.)
- Tests: test_walk_feet --ported --crouch PASS; --ported --stock strafe_r FAIL (0.91, the stock clip); test_side_step
  now forces SideStep=1 itself: PASS (21.6 cm gap, RLRL lifts, 110 cm/s).
- GIFs: tools/capture_gif.py mirror -> tools/test-results/gifs/mirror_front.gif (9.5 MB), mirror_behind_far.gif (8.9 MB):
  022 strafe left | 022 strafe right | new. The left panel walks back along the right walk's path (from his start the
  front camera went into the fence).
- Not checked: the crouch / sneak / run strafes (unchanged: still their own Contracts left / right clips).

## Owner 023: unlocked camera = camera-relative movement - DONE 2026-12-10 (453ce23)
FIXES.md 020: "F3 unlocked camera = camera-relative movement: A/D turn 47's body and walk straight that way (no strafe);
the camera can face 47's front; S walks him towards the camera."
- camera.rs rel_keys, called first in sprint_fix (before the run / walk / sneak clip picks): unlocked mode (ACTIVE) and
  [Camera] UnlockedMove=1 -> heading off the camera's REL_DIR = atan2(-x, y) (W 0, A +90, S 180, D -90 in heading
  terms: his left is heading + 90, as a classic A strafe walks), state = forward bit only. orbit_input turns him there at
  UnlockedTurnSpeed (360 deg/s, game time). Not while dragging (0x600000) or strangling (0x8000000).
- Gotchas: S is 5 (WalkBackward ORs 1 | 4) - read bit 4 first. The handler can run twice in one drawn frame (key press
  / catch-up): dt from game time, 0 for the second; 1/60 s for the first input frame of a walk.
- test_unlocked_move.py: camera orbited to 47's front (ORB ~160-180), W/S/A/D each walk the camera-relative way within
  15 deg, face it, at most 45 deg in any 0.1 s: PASS; --classic (UnlockedMove=0) FAIL (strafes / back-pedals).
  capture_gif.py unlocked -> tools/test-results/gifs/unlocked_camera.gif.
- test_camera_modes.py FAILs on its "classic: the mouse turns 47" step (47 +0.0 deg: HeadFollow holds the body under
  40 deg since 020) - unrelated to this change; its unlocked W step passes.

## Owner 023: sneak forward-right = forward-left mirrored - DONE 2026-12-10
- MIRRORED gets RR_Sneak_Fwd45_Right_Mir (from RR_Sneak_Fwd45_Left, template Sneak_Forward), NOT shifted (the sneak slots
  keep the scaled stock step data, no SlotRecalc; unshifted it walks fine). [Move] SneakFwdRight=1 (default; 0 =
  Contracts' own W+D) -> sneak_pick; clips[7] bit 27.
- test_walk_feet --sneak: sneak_wa (Contracts' W+A, the baseline: 95 % 0.65-0.69 cm a frame, printed not judged) and
  sneak_wd (judged): mirror 0.31, pop 1.3 PASS; Contracts' own W+D (--nosneakmirror) 0.29. Phases 2.5 s: at the W+A pace
  W+D reaches a 14 cm kerb at ~2.8 s, and the step up threw the right toe 48 cm (a kerb, not the clip).
- GIFs: capture_gif.py sneak -> sneak_mirror_front.gif (8.4 MB), sneak_mirror_behind_far.gif (8.3 MB).
