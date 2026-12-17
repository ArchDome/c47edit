# contracts-walk: Contracts walk / crouch-walk cycles (strafe, diagonal) on C47, keeping C47's foot placement

Lane A2, branch `a2-cwalk` (worktree `J:\GameDev\C47-wt\a2-cwalk`, off main 3f22d48). Owner's ask (2026-12-08): port
Contracts' standing and crouch walk cycles; C47's sideways / diagonal walk looks wrong (legs step diagonally, hips and
chest keep facing forward); keep C47's accurate foot placement (one foot on the road, the other on the kerb).
Background: re-contracts-animations.md (Walk_Forward / Run / idles already ported behind `contracts_walk`),
re-animation.md (slots, crouch port), fp-walk.md. **V** = read in code / data, **G** = seen in a game run.

## 1. Stage 1: how both games walk sideways and diagonally (compare only, 2026-12-08)

### 1a. Answer in short
- **C47 has no diagonal clips and never mixes two directions.** Its picker (HitmanDlc `0xfdeae00`) puts exactly ONE
  slot into 47's main slot +0x945, and forward / back win over left / right. W+A plays plain **Walk_Forward** while
  the move vector (forward row + side row, both from input) carries him 45 deg sideways. Hips, chest and feet all point
  straight ahead; the body slides diagonally under a forward walk (G, table 1c). That is the owner's "legs step
  diagonally, hips and chest face forward".
- **Contracts has dedicated 45-degree clips with the hips turned all the way into the travel direction** and the chest
  half-way back toward the camera (G screenshots, V clip data). Its walk blender takes 8 directions.
- **C47's foot placement is a real per-foot leg IK, run after the clip is sampled** (G + V, 1d). So it does not depend
  on which clip plays: Contracts clips keep it as long as the IK objects stay on. (Contracts: the same engine class
  exists; whether its hero uses it for feet was not checked - it does not matter for the port.)

### 1b. Clip data: where the hips / chest / feet point (V)
`python tools/_tmp_cwalk/walk_yaw.py` (scratch, git-ignored; reads C1_2's Pack.ANM from the clean install and
Contracts' C02-1 pack): yaw of each body part relative to the same part in the same game's Walk_Forward (cycle mean),
travel = root motion direction; negative = 47's left.

| clip | travel | hips | chest | L foot | R foot | root motion (cm a cycle) |
|---|---|---|---|---|---|---|
| C47 Walk_Left | -90 | -42 | -22 | -51 | -31 | 114.8 |
| Contracts Walk_Left | -90 | **-90** | -40 | -90 | -92 | 149.5 |
| C47 (no 45-degree clips) | | | | | | |
| Contracts Walk_Forward_45Deg_Left / Right | -45 / 45 | **-45 / 45** | -22 / 18 | -45 / 46 | -47 / 44 | 149.4 |
| Contracts Walk_Backward | 180 | 20 | 31 | 6 | 21 | 147.8 (C47: none) |
| Contracts Walk_Backward_45Deg_L / R | -135 / 135 | 55 / -20 | 29 / 6 | | | 147.8 |
| C47 Run_Strafe_L (runs 45 deg forward) | -45 | -46 | -12 | -43 | -51 | 341.6 |
| Contracts Run_Forward_45Deg_L | -45 | -46 | -20 | -44 | -56 | 342.2 |
| Contracts Run_Strafe_L (straight sideways) | -90 | -32 | -21 | -42 | -38 | 261.4 |

(Sneak / crouch rows need their own reference - the crouched pelvis is pitched - so they are left for stage 3.)
Same frame counts and root motion as the forward clip: Contracts' 45-degree walks are 30 frames / 149.4 cm like
Walk_Forward, so they mix with it at the same speed and step timing.

### 1c. In game: which clip plays and where he points (G)
`python tools/tests/test_walk_directions.py` (new probe; C1_4 street, lockstep 30 fps, muted, the worktree's c47turn +
c47menu with the shipped inis; per phase 3 s after 0.8 s lead-in; pose array read every frame; shots every 0.5 s):

| keys | clip in +0x945 | travel (deg, - = left) | speed cm/s | hips | chest | L foot | R foot |
|---|---|---|---|---|---|---|---|
| W | Walk_Forward | 0 | 155 | 0 | 0 | 1 | -1 |
| A | Walk_Left | -91 | 118 | -42.5 | -21.6 | -51 | -30 |
| D | Walk_Right | 90 | 112 | 39 | 23 | 29 | 49 |
| **W+A** | **Walk_Forward** | **-45** | 155 | **-0.2** | 0.0 | 1 | -1 |
| **W+D** | **Walk_Forward** | **45** | 155 | **-0.3** | 0.2 | 2 | -1 |
| S | Run_Backward (back-pedal) | 150 | 83 | 13 | 15 | -4 | 9 |
| S+A | Run_Backward | -105 | 84 | 14 | 16 | -2 | 9 |

- The in-game angles equal the clip data (Walk_Left hips -42.5 vs -42.3): no runtime body turn is added.
- The pose array's 3x3 holds the rotation as COLUMNS (reading it as rows gave ~3 deg for Walk_Left; the probe's
  `--rows` shows that reading).
- Contracts (C01-1 intro room, hc_repl on the hidden desktop, now muted): W+A moves at exactly 45 deg at 156 cm/s with
  his facing unchanged - the turn is in the clip (screens below).
- Side by side, same keys, frame 3 of each phase: `tasks/notes/contracts-walk-shots/stage1_side_by_side.png`
  (local, git-ignored; sources tools/test-results/walk_dirs_mod/ and walk_dirs_contracts/). C47 W+A: square-on body,
  feet stepping forward while he drifts left; Contracts W+A: hips and legs turned into the diagonal, shoulders half
  back toward the camera.

### 1d. C47's foot placement = per-foot leg IK after the clip (G + V)
- **G (the kerb):** in the W phase 47 steps 16 cm up onto the pavement (geometry y 94 -> 110, frames 81-88). Before
  the body rises, his right toe goes to -94.6 cm in model space; the clip's swing never goes above -104. While the body
  rises (f84-88) the right toe's model height equals minus the body height: the foot holds its world height.
  Against the best-matching flat frame (hips + left leg), the right knee bends **+40..59 deg** more and the right thigh
  +15..31, while the right foot keeps its orientation (0-4 deg) and Bip01 is unchanged. That is two-bone IK on the
  leg with the foot kept level.
- **V (who does it):** 47 owns engine IK-link objects (`ZIKLNKOBJ`, EngineData / HitmanDlc class) at hero +0x2ea1,
  +0x2ea5, +0x2ea9 (left foot), +0x2ead (right foot), +0x2eb1 / +0x2eb5 (set at +-21.0) and +0x2eb9 (the ground they
  attach to). Bit 8 of each foot object's +0x100 = on (FUN_0fde1b10 sets it after a successful 400 cm floor ray,
  clears it when there is no floor). The per-frame "FootContact" step (hero vfunc 0x948 = 0xfde0bd0) casts a 100 cm
  ray down (vfunc 0x91c), stores the floor object (+0x935) and fires footstep sounds (vfunc 0x854) when the planted
  foot changes while moving.
- **Consequence for the port:** the IK works on whatever the clip did to the legs, so Contracts clips keep it. Stage 4
  verifies that on this same kerb.

### 1e. How the clips are chosen (V)
- **C47** (re-animation.md): 47's set-up `0xfdddc60` fills four direction slots per mode and registers them with a
  per-mode slot list (walk +0x9c1, sneak +0x9e5, drag +0xa09; vtable 0xfeca844). That object is NOT a blender: vfunc 8
  adds (slot, id, weight), vfunc 0x10 returns the slot for an id (forward 1, back 2, left 3, right 4).
  The picker 0xfdeae00 asks it for ONE id from the input bits ([hero+0x3034]: 1 forward, 4 back, 8 left, 0x10
  right, 2 run): left / right first, then forward / back overwrite it. External moves (+0x2ef2) pick by the dominant
  axis. The move vector = sum of forward and side rows, scaled to the slot's root motion per frame (slot +0x1c,
  0xfe76e80). S (WalkBackward = bits 1|4) plays the walk list's back id 2; the clip seen in +0x945 is named Run_Backward
  (C47's back-pedal; which slot holds it was not re-checked).
- **Contracts** (HitmanContracts.exe, raw disassembly with capstone): the hero set-up at 0x547f00 looks up
  Walk_Forward_45Deg_Left/Right and Walk_Backward_45Deg_Left/Right into hero +0x68c / +0x6a4 / +0x6d4 / +0x6bc and
  registers them with the walk blender at +0x20 (vfunc 0) as direction ids 4-7 (the base four are 0-3; 8-11 are used
  too). The same for run (Run_Forward/Backward_45Deg_*), sneak, crouch (Crouch_Forward_45Deg_Left, Crouch_*_45deg_*)
  and drag. So Contracts picks among 8 directions (how it weights neighbours is not traced; not needed).
- **Precedent in the mod:** c47turn `run_clips` already swaps Contracts clips into C47 run slots by input state
  (handle + frame count + root motion + the speed doubles, from a saved copy of the stock slot) - the "omnidirectional
  sprint" of playtest 003.

### 1f. Plan for stage 2 (proposal)
1. Convert (anm_walk_port, install time, new names `RR_Walk_Forward_45Deg_L/R`, `RR_Walk_Backward_45Deg_L/R`,
   `RR_Walk_Backward`, `RR_Walk_Left/Right`): same retarget as Walk_Forward; all 30 / 26 frames.
2. Play them like c47turn's run_clips: while walking (no run bit) with W+A / W+D, put the 45-degree clip into the walk
   slot +0x1cd1 (handle, frames, root motion; speed field +0x1c from the clip so the step rate matches); S+A / S+D
   and S alone into the back slot (the one id 2 returns) (Contracts' Walk_Backward is a real walk back, 148 cm a cycle vs C47's
   back-pedal 146); A / D alone keep Walk_Left/Right but from Contracts (hips fully turned; speed 149.5 vs 114.9 -
   the slot's speed field keeps the clip's own rate, so 47 strafes ~30 % faster unless scaled: owner's call).
   Restore the stock handles otherwise (as run_clips). Ini switch, default off until the owner compares.
3. Free look / unlocked camera (c47turn camera.rs) turn 47 to the camera heading while a movement key is held; the
   diagonal clip then shows the hips turning into the move, as in Contracts. Check the transition W -> W+A (one slot
   swap = the engine's normal cross-fade) for pops.
4. Tests: test_walk_directions (hips within 10 deg of the clip's 45 deg, travel 45 deg, speed = Walk_Forward's),
   test_walk_feet (toe slide), test_contracts_walk(_compare) and the kerb (stage 4).
No engine change needed: C47's picker never asks for a direction id above 4, and the diagonal state is already
known from the input bits.

## Files (stage 1)
- `tools/tests/test_walk_directions.py` (new): the probe above (`--stock`, `--from <out>/rows.pkl`, `--rows`).
- `tools/re/hc_repl.py`: Contracts runs are muted by default (volume keys written as 0; `HC_MUTE=0` keeps them).
- Scratch (git-ignored): tools/_tmp_cwalk/walk_yaw.py (clip yaw table), hcstr.py / hcdis.py (Contracts strings and
  disassembly), hc_dirs.py (the Contracts phases), c47_*.c (decompile extracts).

## 2. Stage 2: the standing walk set in 8 directions (2026-12-08)

### 2a. Result in short
- W+A / W+D now play Contracts' 45-degree walks: in game the hips turn -45.2 / +44.7 deg and the chest -22 / +18 into
  the step while 47 travels at exactly -45 / +45 deg (stock: hips and chest 0, the legs slide). A / D play
  Contracts' straight side steps (hips -90 / +80, chest -40 / +45; stock -42 / +39). S is Contracts' real walk back
  (stock: the back-pedal), S+A / S+D its back diagonals. Every number equals the clip's own (1b table method), so the
  clips play as made. Default OFF: `c47turn.ini [Move] WalkDirections=1` switches it on (the clips come with the
  crouch install).
- Speeds: W / W+A / W+D 155 cm/s (stock 155), S / S+A / S+D 177 (stock 176), A 152 / D 142 (stock 118 / 112: the
  owner kept Contracts' strafe speed, answer 2026-12-08 18:04).
- Feet on flat ground: both toes reach the same low point in every direction (-112..-117 cm, as stock).
- CORRECTED in section 5 (2026-12-09): the "switches at once / hips turn ~21-25 deg in one frame / stock 26 deg"
  reading was a test artifact (a screenshot hitch on the switch frame). Measured cleanly, C47 already turns
  smoothly from one walk clip into the next over ~0.3 s, stock and Contracts clips alike.
- Contracts' own walk back is turned: hips +20, chest +31 deg (S), so S+A / S+D are not mirror images
  (hips +53 / -20). Measured in the Contracts clip data and in game alike: that is how Contracts animates it.

### 2b. How (V = verified in game)
- Converter: `tools/anm_crouch_port.py` CLIPS gains 7 clips, appended to every level with the crouch install (same
  retarget, install time only, from the player's own Contracts): RR_Walk_Fwd45_Left/Right (template Walk_Forward),
  RR_Walk_Backward, RR_Walk_Back45_Left/Right (template Run_Backward: C47's walk-back slot holds its back-pedal),
  RR_Walk_Strafe_Left/Right. Check table on C1_4: root motion = the Contracts record, loop <= 0.7 deg, fidelity
  0.72-0.83 deg, lowest toe -0.7..1.6 cm, ALL CHECKS: PASS.
- 47's walk slots (set-up 0x0fdddc60, V by decompile + the probe's clip names): forward +0x1cd1 "Walk_Forward*",
  back +0x1d75 "Run_Backward*", left +0x1e19 "Walk_Left*", right +0x1ebd "Walk_Right*"; the walk slot list (+0x9c1)
  hands them to the picker as ids 1-4.
- `plugins/c47turn` `walk_clips` (game thread, the same input hook as the sprint): while walking (no run bit, not
  dragging) forward slot = RR_Walk_Fwd45_* when left / right is held with W, back slot = RR_Walk_Back45_* or
  RR_Walk_Backward, side slots = the strafes; stock handles otherwise. The slot swap is the sprint's (`swap_slot`, was
  run_clips' closure): stock slot copy + the clip's handle, frame count, root motion, the +0x1c speed and the two
  scaled doubles. The set-up identity key moved from +0x1d75 (now swapped) to the stairs slot +0x1f61.
  `c47turn_clips[7]` = walk clips found (bits; 0x7f = all 7).

### 2c. Tests (G)
- `python tools/tests/test_walk_directions.py --walkdirs` (crouch-ported private C1_4, WalkDirections=1): table in
  2a; `c47turn_clips: walk clips found bits 0x7f`. `--stock` for the original. New phases: S+D, W>WA and W>A (a key
  added / swapped at frame 45, prints the hips yaw around the switch). Back phases now start turned round (47's start
  has a wall behind him: stage 1's S row was him sliding along it at 83 cm/s).
- `python tools/tests/test_sprint_omni.py`: PASS (the run-slot swap after the refactor).
- `python tools/lint_plugins.py`: clean.
- Shots (local): `tasks/notes/contracts-walk-shots/stage2_side_by_side.png` = C47 original / C47 with the new walk /
  Contracts, for A, W+A, W+D, S, S+A (the original column has the near camera: no c47menu in --stock).

## Files (stage 2)
- `tools/anm_crouch_port.py` (7 walk clips), `plugins/c47turn/src/lib.rs` (walk_clips, swap_slot, WALK_DIRS),
  `tools/build_mod.py` (c47turn.ini WalkDirections=0 + its comment), `tools/tests/test_walk_directions.py`
  (--walkdirs, new phases, back phases turned round, --from without starting the game).

## 3. Stage 3: crouch and sneak in 8 directions (2026-12-08)

### 3a. Result in short
- What was missing: the hold-Ctrl crouch (c47menu crouch.rs) only swaps C47's 4 sneak slots, so Ctrl+W+A played the
  straight RR_Crouch_Forward sliding sideways - the same problem as the walk. The 4 Contracts crouch diagonals were
  already converted by the installer but never played.
- Now (with WalkDirections=1): Ctrl+W+A / W+D play RR_Crouch_Fwd45_*, Ctrl+S+A / S+D RR_Crouch_Back45_*. In game the
  hips turn -44.7 / +44.5 deg against the straight crouch (stock: +0.2 / -0.5), back-left +16. Crouch speeds unchanged
  (71-84 cm/s; the handle-only swap keeps the sneak slots' data, as crouch.rs does). Feet reach the floor as stock.
- Letting go of Ctrl puts the stock sneak clips back in every case, also when it happens during a diagonal (probe:
  "sneak fwd / back slots after" = Sneak_Forward / Sneak_Backward after every crouch phase). test_crouch PASS.
- Space sneak (C47's own, the owner's design 2026-11-30) stays as it is. Contracts' Sneak_* set (8 directions) is
  converted too and plays with `[Move] ContractsSneak=1` (default 0 then; 1 since 5b): the hips turn into the step (-45 / +45) but
  Contracts' sneak is a stalking walk at about walking speed - 164 cm/s against C47's sneak 71 - so it does not fit
  C47's slow sneak without the owner's say.
- Contracts side (run started just before the frame cap of 3c went in; it moved right anyway): Ctrl held = crouch; all six phases move at crouch speed (33-38 cm/s) in
  the key's direction with the body turned - shots in the grid.

### 3b. How
- `anm_crouch_port` CLIPS: + RR_Sneak_Forward / Backward / Left / Right / Fwd45_* / Back45_* (templates the C47 sneak
  clips). C1_4: ALL CHECKS PASS (fidelity 0.72-0.82 deg, lowest toe -0.8..4.2 cm).
- c47turn `sneak_clips` (called from walk_clips): crouching = RR_Crouch_Ambient in the sneak idle slot +0x1001 (what
  crouch.rs writes). Then only the forward / back sneak slots (+0x2711 / +0x27b5), only while they hold one of
  crouch's own handles, get the diagonal handle or the straight crouch handle back. Otherwise the 4 sneak slots get
  the Contracts sneak (ContractsSneak, full slot swap) or the stock slots. `c47turn_clips[7]` bits 8-14 crouch, 16-23
  sneak (0xff7f7f = all found).

### 3c. Contracts frame cap (owner, 2026-12-08: "you need to cap the fps for the game to work properly")
- On the hidden desktop Contracts ran ~170 fps and 47's movement was wrong (some phases moved 0 cm). `tools/re/hclib.py`
  now caps it in its SwapBuffers hook: timeGetTime (timeBeginPeriod 1) + Sleep(1) until 1000/HC_FPS ms have passed
  (HC_FPS default 60, 0 = off). Check: walk 459 cm in 3 s, W+A 454, screenshots fine. The stage 1 Contracts walk
  shots were taken uncapped; the walk directions in them were right, but redo them capped if they are used again.

### 3d. Tests (G)
- `test_walk_directions.py --walkdirs --crouch [--hcsneak]`: crouch (c*) and sneak (s*) phases; `--crouch` alone =
  stock picking with the ported level. Numbers in 3a.
- `test_crouch.py` PASS, lint clean.
- Shots (local): `tasks/notes/contracts-walk-shots/stage3_side_by_side.png` (C47 original crouch / new / Contracts, for
  Ctrl+W, W+A, W+D, S+A).

## Files (stage 3)
- `tools/anm_crouch_port.py` (8 sneak clips), `plugins/c47turn/src/lib.rs` (sneak_clips, SNEAK_HC), `tools/build_mod.py`
  (c47turn.ini ContractsSneak=0 + comments), `tools/tests/test_walk_directions.py` (--crouch, --hcsneak),
  `tools/re/hclib.py` (frame cap).

## 4. Stage 4: foot placement on the kerb with the new clips (2026-12-08)

### 4a. Result in short
- C47's per-foot leg IK (1d) keeps working on the Contracts clips. On the C1_4 kerb (16-22 cm up onto the pavement),
  walking and crouching straight and diagonally into it, the new clips give the same picture as stock: no toe ever
  below the street (0.0 cm), one foot planted on the street while the other stands on the kerb for some frames
  (new / stock: W+A 7 / 5, W+D 2 / 2, Ctrl+W+A 6 / 8, Ctrl+W+D 5 / 5), and the stepping knee bends further than on
  flat ground (e.g. W+D 87 vs 69 deg; stock 81 vs 66). Backwards up the 20 cm step (stage 2 run): S 89 / 74,
  S+A 90 / 67 with RR_Walk_Backward / Back45 (stock back-pedal 85 / 72, 84 / 64), 3 frames on two levels each.
- Runs: running at the kerb (forward, forward diagonals) plays C47's own run clips with or without this switch (the
  Contracts Run replaces it only with features.ini contracts_walk; the sprint's Contracts back / strafe runs don't
  run forward), so nothing changed there: same numbers as stock (at run speed no frame has both feet planted). Not
  measured: Contracts' back / strafe runs on a kerb (the kerb is ahead of 47's start; cheap to add if wanted).

### 4b. Test
- `python tools/tests/test_walk_directions.py [--walkdirs] --kerb`: W, then k* phases starting before the kerb (walks
  from the W phase's frame 40, crouch from frame 55, runs from 47's start), prints the kerb table above
  (`print_kerb`). Shots (local): `tasks/notes/contracts-walk-shots/stage4_kerb.png` (stock / new: W+A, W+D, Ctrl+W+A,
  Ctrl+W+D stepping up).

## Status after stage 4 / for the owner
- Switches (c47turn.ini [Move]): WalkDirections=1 = 8-direction walk + crouch diagonals (stages 2-3); ContractsSneak=1
  = Contracts' sneak on Space (faster than C47's). Both default ON since 2026-12-09 (owner: "lets use contracts faster
  sneak"; section 5). Clips: the installer's crouch step (crouch_walk = yes, the player's own Contracts); without
  them both switches leave the stock clips in place.

## 5. After the owner's answers (2026-12-09)

Owner: "yeah check the sprint ones too, lets use contracts faster sneak and lets blend those animations".

### 5a. Contracts' sprint clips on the kerb (G)
- `test_walk_directions.py --walkdirs --kerb` now also sprints backwards, back-diagonally and sideways at the C1_4 kerb
  (47 turned so the run heads for it: kRS / kRSA / kRSD 180 deg, kRA / kRD +-90 deg; the one of each pair that runs
  away prints "no step up").
- Reached the kerb: kRS (RR_Run_Backward, 27 cm rise), kRSA (RR_Run_Back45_Left, 22 cm), kRD+ (RR_Run_Strafe_Right,
  26 cm). No toe below the street in any (0.0 cm, as every walk / crouch / forward-run phase). Like C47's own forward
  run (kRW), a sprint has both feet off the ground between strides, so there are no frames with one foot on each
  level, and the knee bend at the step equals the flat-ground one (70/70, 81/81 deg; kRW 111/112): the leg IK keeps
  the feet out of the kerb the same way it does for the stock run.
- Not reached: kRSD and the left strafe (kRA both ways round: 47 started where the sideways run misses the kerb).
  The left clips are the mirror of the right ones, so nothing different is expected; not re-run.

### 5b. Contracts' faster sneak: on by default
- lib.rs: WALK_DIRS / SNEAK_HC default true and the ini reads default to 1; build_mod.py writes WalkDirections=1,
  ContractsSneak=1 (comments updated). WalkDirections had been off only "until the owner has looked"; the owner
  chose the Contracts set, so it goes on with the sneak.
- test_sprint_omni PASS (its plain back walk now plays RR_Walk_Backward, as intended), test_crouch PASS, lint clean.

### 5c. Blending direction changes: already smooth; no blend added
- The stage 2 finding "changing direction switches the clip at once (W then A: hips 26 deg in one frame)" was wrong.
  The probe takes a screenshot every 15 frames, and frame 45 was both a screenshot frame and the switch frame: the
  screenshot costs real time, the game clock catches up, and that one test step covered 87 ms of game time (14-16
  game frames drawn) instead of 33 ms. The "one-frame jump" was ~0.09 s of normal turning.
- Fixed in the probe: no screenshots within 12 frames of the switch in `>` phases; it prints game time per step and
  the hips' fastest turn in deg/s. New `--switch` mode: W, then W>WA, W>A, WA>W, A>W, W>S, W>RW, W>cW, cW>cWA.
- Measured cleanly (30 fps lockstep, hips yaw every 33 ms after the key change): W>A 1, -2, -8, -14, -23, -32, -43, -54
  deg (fastest 323 deg/s, about 11 deg a frame); W>WA 1, 0, -3, -7, -12, -18, -24, -29; WA>W -46, -44, -41, -37, -32 ...
  The engine already cross-fades between direction slots, over ~0.3 s, with Contracts' clips as with its own.
- Tried anyway (not kept): a time-based pose blend in the deform hook (camera::head_pose), each bone eased from the
  last drawn pose to the clip for 0.2 s after a key change. Measured cleanly it changed the turn by about one frame
  (W>A fastest 337 vs 323 deg/s; it delays the start slightly) - no visible gain for a hook on every frame, so it
  was removed. Source kept in tools/_tmp_cwalk/blend.rs.txt (git-ignored) in case play shows a pop the probe misses.

## Files (section 5)
- `tools/tests/test_walk_directions.py` (--switch, run kerb phases, game time per step, no shots at the switch),
  `plugins/c47turn/src/lib.rs` + `tools/build_mod.py` (WalkDirections / ContractsSneak default 1).
