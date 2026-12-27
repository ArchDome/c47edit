# walk-compare: Contracts vs the mod, walk / sneak / crouch-walk / strafe (playtest 031 ask)

Owner (031, issue 7): "document very closely the sneaking and crouching walk cycles of contracts, make some comparison
gifs ... a gif for the skeleton data ... a side by side with what we have in the mod ... also for the walk cycle.
Strafing is still broken." Lane `agent-ab2121e286e712a33` (2026-12-16). **V** = read from clip data, **G** = measured in game.
Earlier work (not repeated): contracts-walk.md (direction clips, hips table), re-contracts-animations.md, movement.md.

## 1. The GIFs (local, git-ignored: they come from Contracts / C47 data)
`tools/test-results/walk-gifs/` (in the main checkout `J:\GameDev\C47\tools\test-results\walk-gifs\`):
- `skeleton_rig.gif` - 47's skeleton (29 bones, bone names, the tree) from a turning 3/4 view, playing the walk.
- Stick-figure comparisons, one cycle, side / front / top view, phase-locked, left Contracts clip | middle what the mod
  draws in game | right C47's stock clip (where one exists). Blue = 47's left, red = right; floor ticks / dots are fixed in
  the world, so a planted foot stays on its tick: `walk`, `walk_back`, `strafe_l`, `strafe_r`, `diag_l`, `diag_r`,
  `sneak`, `sneak_back`, `sneak_l`, `sneak_r`, `sneak_dl`, `sneak_dr`, `crouch`, `crouch_back`, `crouch_l`, `crouch_r`,
  `crouch_dl`, `crouch_dr` (.gif; the sneak is Space, the crouch is Ctrl held; 15 fps, ~100 KB each).
- In-game screenshots of the mod (headless, shipped inis, camera pulled back; left panel from in front of 47, right panel
  from his side; 12 fps): `walk_<action>.gif` with the same action names (`walk_walk`, `walk_back`, `walk_strafe_l`, ... `walk_crouch_dr`; no
  `walk_sneak_back`; 17 files, 0.8-1.4 MB). The camera collides with the street furniture at times (a tree / fence in the way).
- How: `tools/anm_walk_port.py` + `tools/anm_bvh.py` (the ported RR_* clips and C47's stock clips -> BVH), `tools/capture_bvh.py`
  (what the game finally draws, per frame, from 47's pose array -> BVH; new scenarios for every sneak / crouch direction,
  `--set Section.Key=value`, the back phases start turned round because the start has a wall behind him), `tools/walk_gifs.py`
  (renders + prints the numbers), `tools/capture_gif.py walk` (the in-game GIFs). The "Contracts clip" is the RR_* port
  (retarget error 0.7-0.8 deg, anm_crouch_port) - Contracts' raw files have a different skeleton.
  `capture_bvh` had the world step with x and z swapped (travel heading came out as 90 deg minus the true one); fixed here
  (hips-relative poses were always right).

## 2. Numbers (one cycle; yaws in degrees, - = 47's left; hips / chest = where they point, 0 = along the travel direction of a forward walk)
Cycle and speed of the "Contracts clip" rows are at the file's 25 fps; both games play these clips at about 31 clip frames a second
(the mod measured 30.8-31.3 on walk / strafe / diagonal; Contracts' own walk is 156 cm/s), so the in-game rows are the ones to compare.
Stride = how far an ankle swings along the hips' heading, arm swing = the same for a hand.

| action | source | cycle s | cm/s | hips | chest | stride cm | arm swing cm | mod vs its own clip: mean joint error / worst foot step (cm per frame) |
|---|---|---|---|---|---|---|---|---|
| walk | Contracts clip | 1.20 | 129 | 2 | 1 | 73 | 23 |  |
| walk | mod in game | 0.97 | 155 | 2 | 1 | 66 | 23 | 2.6 / 13.0 |
| walk | C47 stock clip | 1.20 | 129 | 2 | 1 | 73 | 23 |  |
| walk_back | Contracts clip | 1.04 | 148 | 22 | 33 | 70 | 36 |  |
| walk_back | mod in game | 0.83 | 178 | 22 | 33 | 62 | 36 | 3.9 / 14.7 |
| walk_back | C47 stock clip | 1.04 | 146 | 15 | 13 | 74 | 39 |  |
| strafe_l | Contracts clip | 1.20 | 129 | -88 | -37 | 72 | 13 |  |
| strafe_l | mod in game | 0.97 | 155 | -88 | -37 | 61 | 12 | 2.9 / 11.2 |
| strafe_l | C47 stock clip | 1.20 | 99 | -41 | -21 | 39 | 32 |  |
| strafe_r | Contracts clip | 1.20 | 129 | 82 | 50 | 73 | 20 |  |
| strafe_r | mod in game | 0.97 | 155 | 88 | 37 | 67 | 12 | 11.6 / 27.1 |
| strafe_r | C47 stock clip | 1.20 | 99 | 41 | 21 | 39 | 33 |  |
| diag_l | Contracts clip | 1.20 | 129 | -43 | -21 | 76 | 23 |  |
| diag_l | mod in game | 0.97 | 155 | -43 | -21 | 70 | 23 | 3.0 / 12.2 |
| diag_l | C47 stock clip | 1.20 | 129 | 2 | 1 | 73 | 23 |  |
| diag_r | Contracts clip | 1.20 | 129 | 47 | 18 | 72 | 23 |  |
| diag_r | mod in game | 0.97 | 155 | 47 | 18 | 66 | 23 | 2.4 / 11.1 |
| diag_r | C47 stock clip | 1.20 | 129 | 2 | 1 | 73 | 23 |  |
| sneak | Contracts clip | 1.04 | 132 | 36 | 38 | 51 | 6 |  |
| sneak | mod in game | 0.79 | 167 | 36 | 38 | 40 | 5 | 7.4 / 12.2 |
| sneak | C47 stock clip | 1.84 | 59 | 29 | 1 | 68 | 21 |  |
| sneak_back | Contracts clip | 1.84 | 68 | 33 | 1 | 71 | 37 |  |
| sneak_back | mod in game | 1.47 | 81 | 32 | 1 | 68 | 35 | 1.9 / 15.8 |
| sneak_back | C47 stock clip | 1.84 | 70 | 33 | 2 | 70 | 36 |  |
| sneak_l | Contracts clip | 1.24 | 87 | 30 | 35 | 32 | 12 |  |
| sneak_l | mod in game | 1.06 | 100 | 30 | 35 | 38 | 11 | 3.9 / 32.1 |
| sneak_l | C47 stock clip | 1.84 | 45 | 20 | -9 | 29 | 23 |  |
| sneak_r | Contracts clip | 1.24 | 87 | 35 | 40 | 34 | 12 |  |
| sneak_r | mod in game | 1.06 | 107 | 35 | 39 | 31 | 9 | 4.3 / 11.3 |
| sneak_r | C47 stock clip | 1.84 | 45 | 30 | 1 | 38 | 22 |  |
| sneak_dl | Contracts clip | 1.04 | 132 | -9 | 13 | 51 | 6 |  |
| sneak_dl | mod in game | 0.74 | 170 | -9 | 13 | 35 | 4 | 6.3 / 14.5 |
| sneak_dl | C47 stock clip | 1.84 | 59 | 29 | 1 | 68 | 21 |  |
| sneak_dr | Contracts clip | 1.24 | 110 | 81 | 97 | 51 | 7 |  |
| sneak_dr | mod in game | 0.86 | 167 | 9 | -13 | 48 | 4 | 9.7 / 41.6 |
| sneak_dr | C47 stock clip | 1.84 | 59 | 29 | 1 | 68 | 21 |  |
| crouch | Contracts clip | 1.88 | 37 | 38 | 20 | 37 | 8 |  |
| crouch | mod in game | 2.36 | 44 | 38 | 20 | 61 | 8 | 15.2 / 31.1 |
| crouch_back | Contracts clip | 1.96 | 33 | 38 | 26 | 38 | 8 |  |
| crouch_back | mod in game | 2.80 | 35 | 38 | 26 | 86 | 8 | 17.5 / 27.9 |
| crouch_l | Contracts clip | 1.68 | 37 | 2 | -1 | 12 | 14 |  |
| crouch_l | mod in game | 1.86 | 45 | 2 | -2 | 32 | 13 | 12.4 / 11.2 |
| crouch_r | Contracts clip | 1.76 | 35 | 38 | 21 | 26 | 24 |  |
| crouch_r | mod in game | 1.74 | 42 | 36 | 20 | 51 | 21 | 15.5 / 19.5 |
| crouch_dl | Contracts clip | 1.96 | 36 | -7 | -25 | 38 | 8 |  |
| crouch_dl | mod in game | 2.11 | 47 | -7 | -25 | 67 | 8 | 18.2 / 14.5 |
| crouch_dr | Contracts clip | 1.84 | 38 | 83 | 65 | 39 | 10 |  |
| crouch_dr | mod in game | 2.39 | 55 | 83 | 65 | 70 | 9 | 15.1 / 28.8 |


## 3. What differs, action by action
**Walk (W).** The mod plays C47's own Walk_Forward (`contracts_walk = no`; the Contracts one is a prototype switch). The two
clips are the same cycle at this level of detail (hips 2, chest 1, stride 73 / 73, arm swing 23 / 23, bob 5 / 5 cm; the pose
differences are in the details, re-contracts-animations.md 6a). In game: 155 cm/s, 0.97 s a cycle, planted toes do not slide
(test_walk_feet: median 0.00 / 95 % 0.04 cm a frame at 165 fps). The mod's ankles swing 66 cm against the clip's 73 (-10 %):
the foot placement pulls the legs in a little. Nothing to change.

**Walk back (S).** Contracts' real walk back is turned (hips +22, chest +33): the mod plays it as is (RR_Walk_Backward, 178
cm/s). C47's back-pedal is straighter (hips 15, chest 13) at 146 cm/s. Matches Contracts; keep.

**Strafe left / right (A / D).** Contracts' side steps turn the hips fully into the step (+-88) and the chest +-37, arm swing
only 12 cm; C47's stock side steps turn hips +-41 / chest +-21, swing the arms 32 and reach only 39 cm (stock speed 99-126
cm/s, left and right differ). The mod now has Contracts' set at 155 cm/s both ways. Left follows its clip in game (mean joint
error 2.9 cm); **right does not** (section 4).

**Diagonals (W+A / W+D).** Contracts' 45-degree clips: hips -43 / +47, chest -21 / +18, travel exactly +-45. C47 has no
diagonal clip: it plays Walk_Forward (hips 2, chest 1) while moving 45 degrees, the legs step forward and the body slides.
The mod has the Contracts ones and they track their clips in game (error 2.4-3.0 cm). Nothing to change.

**Sneak (Space).** Contracts' stalking sneak is a walk with the arms held (arm swing 6 cm vs 21), the hips turned +36 and the
chest +38 even going straight ahead, 132 cm a cycle: in game 167 cm/s at a 0.79 s cycle. C47's own sneak is 59 cm/s, 1.84 s a
cycle, straight (hips 29, chest 1), arms swinging, stride 68. The mod plays Contracts' (`ContractsSneak=1`, owner 2026-12-09).
Differences in game: the hips are 12 cm higher than the clip (101 vs 89 cm over the lowest toe) and the ankle stride is 40 vs
51 cm (-22 %); forward sneak 7.4 cm mean joint error, W+D (the mirror) 9.7 cm with a 42 cm one-frame foot jump.
Sneak back / left / right track their clips (1.9 - 4.3 cm).

**Crouch-walk (Ctrl).** Only Contracts' clips exist (C47 has none; the stock sneak was the stand-in). Contracts: 33-38 cm/s,
cycle 1.7-2.0 s, hips +38 / chest +20 (forward), hips deep: 42-45 cm over the toes. In game the mod does NOT reproduce it:
the hips sit **11-17 cm higher** (53 cm forward, 62 sideways), the mean joint error against the clip is **12-18 cm** (walk:
2-4 cm), the ground speed is 35-55 cm/s (up to 45 % over the clip's) and the legs' cycle runs 1.9-2.8 s, so the feet are
planted for longer than the clip's stance and then snap (one-frame foot steps up to 31 cm forward / 28 cm W+D, clip: 11 cm).
That is the owner's earlier "harsh loop reset / one foot points down" (FIXES, movement lane) in numbers.

## 4. Strafing: what is still broken (and what I could and could not fix)
Measured (`tools/capture_bvh.py strafe_l strafe_r`, then pose-matching every game frame against the clip it plays):
| in game | plays | mean joint error | worst one-frame foot step |
|---|---|---|---|
| A | RR_Walk_Strafe_Left (Contracts) | 2.9 cm | 11 cm (the clip's own: 11) |
| **D** | **RR_Walk_Strafe_Right_Mir (the left mirrored)** | **11.6 cm** | **27 cm** (3 frames, once per foot per cycle) |
| D, `StrafeRight=0` | RR_Walk_Strafe_Right (Contracts' own) | 10.4 cm | 25 cm |
| D, `SlotRecalc=0` | the mirror | 17.5 cm | 20 cm |
| A / D with no plugins | C47's Walk_Left / Walk_Right | 4.1 / 6.1 cm | 14 / 12 cm |
- Strafe LEFT is fine. Strafe RIGHT swings each foot forward in about 3 frames (23-27 cm a frame, 2.4x the clip's rate) after
  holding it, and the pose does not follow the clip (the matched clip phase even runs backwards for frames): the legs
  "pop". Planted toes still do not slide (test_walk_feet strafe_r: 0.04 / 0.22 cm a frame), so it is the legs' motion, not the feet drifting.
- It is **not the mirror**: Contracts' own right clip does the same (10.4 / 25 cm) and the same clip kind in the LEFT slot is
  clean; the stock right slot with C47's clip is clean. So something in the right slot's data after the swap (`swap_slot`,
  `plugins/c47turn/src/lib.rs` k = 6: stock slot copy + frames + root motion + `SlotRecalc` = the engine's step analysis
  0x80c) leaves the engine's plant / lift timing out of phase with the clip: it keeps a foot pinned, then releases it
  (the same signature as the crouch above and the mirrored sneak W+D).
- Not fixed: the cause is in the engine's step table, not an obvious value. A fix that is clear and contained was not found
  in the time; changing the clip phase blindly would be guessing.
- Next steps (cheap, each one capture): (1) dump slot +0x1ebd vs +0x1e19 after the swap (`scratch/mv_slot_dump.py`
  style) and diff the plant points (+0x44.., +0x68.., +0x98..): is the right one the left's analysis mirrored, or stale?
  (2) call 0x80c twice / after one frame in the game (the first pass may run before the clip's first-frame state is set),
  (3) rebuild the mirror with the other three phase shifts (`anm_mirror.shift`, quarter cycles) and watch the pose error
  drop: the engine's foot-sync may want the stance foot of the right slot to be the other one.
  `capture_bvh.py strafe_r --set Move.<key>=<v>` + the pose-error snippet in this note's history (`walk_gifs.py` + `_poseerr`) rate each try in 1 minute.

## 4b. Follow-up (2026-12-17): the three strafe-right steps
1. **Slot dump** (right slot +0x1ebd vs left +0x1e19 after swap_slot, A / D held): same layout, same speed double (+0x1c = 5.1537),
   root motion x +-149.46; the two step lengths come out the other way round (+0x34 / +0x3c: left 79.12 / 71.18, right 71.11 /
   79.24) and the plant points (+0x68.., +0x98..) are the mirror image with the plant times swapped (left 8.38 / 0.41, right
   0.45 / 8.71). Nothing stale or missing: a consistent mirror, so no data fix.
2. **0x80c a frame later**: not tried. The slot data above is already the engine's own analysis of the clip, so a second pass should
   not change it, and no game slot was free for ~40 min at the end (another lane's regression run).
3. **Mirror phase sweep** (`C47_MIR_SHIFT=k` env override in anm_crouch_port -> built level -> capture_bvh strafe_r -> pose error /
   worst one-frame ankle step against the clip): k = 15 (shipped, best_shift) 11.5 cm / 27.6; k = 11 11.6 / 18.5; k = 7 7.1 / 16.6;
   k = 22 7.3 / 23.6; **k = 0 (unshifted) 6.8 cm / 13.0**: no pop, but then 47 moves at 0.84 cm a frame against 0.95 (left): planted toe
   slide 95 % 1.39 cm a frame (test_walk_feet strafe_r FAIL, as the 023 commit said). Swapping or equalising the slot's step lengths
   +0x34 / +0x3c after the recalc (plugin experiment with the k = 0 clip, 0.85 cm a frame) did not change the pace: not the lever.
   None reached strafe-left quality (2.9 cm / 11 cm; stock right 6.1 / 12). Shipped state unchanged (k = 15).
   Open: what sets the 0.89 pace of an unshifted mirror (not +0x1c, not the step lengths): diff the whole hero struct between A and D,
   or trace hero vfunc 0x80c / the picker for what reads the plant times.
- New assertion: `tools/tests/test_strafe_pose.py [--sneak]` (A, D, optional mirrored sneak W+D: mean joint error <= 5 cm and worst
  one-frame ankle step <= 16 cm against the clip each plays; `tools/walk_gifs.pose_error`). Expected to FAIL on strafe_r today. The
  scoring function is checked offline on the recorded captures (strafe_l 2.9 / 11.2, strafe_r 11.6 / 27.1); the game run of the
  test script itself did not get a slot, so it is untested end to end.

## 5. What to change (in order)
1. Right strafe pop (section 4). Same fix probably cures the mirrored sneak W+D (42 cm foot jump).
2. Crouch / sneak hip height: the engine lifts the hips 11-17 cm over Contracts' crouch (c47menu crouch.rs / the sneak slots keep
   the stock sneak pelvis height?). Look at where 47's body height is set for the sneak state and let the clip's pelvis win; then recheck the foot pop.
3. Crouch rate: the legs cycle ~1.2-1.4x slower than Contracts' while the body is 1.2x faster (`CrouchSpeed`, `crouch_slots`): set the
   cycle length to the clip's own (1.9 s) and the ground speed to 37 cm/s, or play the legs at the same 31 frames a second as the walk.
4. Strides 10-20 % shorter than the clips everywhere (walk 66 vs 73, sneak 40 vs 51): foot placement IK; leave unless it looks short.

## Files
`tools/walk_gifs.py` (new), `tools/capture_bvh.py` (sneak / crouch scenarios, `--set`, turned-round back phases, x/z fix),
`tools/capture_gif.py` (`walk` mode), this note. GIFs: tools/test-results/walk-gifs/ (local only).

## 6. Test card 1 (2026-12-20): Contracts filmed in game, every state

`python tools/movement_card.py contracts | mod | skeleton | page` -> `tools/test-results/cards/movement/index.html` (main checkout,
local only). Contracts: C01-1's white dream room (open, plain background), hidden desktop, scripted input, 30 fps cap, 1024x768
(1280x960 ended the game at start), its follow camera tilted up with the mouse so the feet show; speed from 47's world matrix.
Mod: the crouch-ported C1_4 street, 47 turned 90 deg so he walks along the street, three views (behind / side / front),
1280x960, lossless stills at foot plant / mid stride / worst pop.

**Contracts in game (G, cm/s while the key is held):** walk 155, back 169, strafe L / R 129 / 129, W+A / W+D 155 / 155, run 535,
sneak (Space is a TOGGLE in Contracts) W 132, S 68, A / D 87 / 87, W+A 132, W+D 110, crouch (Ctrl held) W 37, S 33, A 37, D 35,
W+A 36, W+D 37.
- **Contracts plays sneak / strafe / crouch at the clip's own 25 frames a second** (these speeds are the clip numbers in section 2
  exactly); only walk / back / diagonals run at ~31. The mod plays all at ~31, so its strafes are +20 %, sneaks +15..52 %, crouches
  +5..44 % faster than Contracts. Section 2's note "both games play these clips at about 31" holds for the walk only.
- **Crouch kneel (4c question 3): yes.** In every Contracts crouch-walk GIF one shin lies on the floor all cycle; the other leg
  steps. The mod kneels too, but the kneeling leg is lifted by the foot IK and snaps back once a cycle (stills crouch_pop0 / _pop).
  So 4c option 1 (let the clip's contacts win on the crouch slots) is what matches Contracts.
- Crouch hips: forward / back / left / forward-right now within 2 cm of Contracts (41.9 vs 41.9 forward); right (+13) and
  forward-left (+13) still high.
- Strafe right unchanged (11.7 cm / 26.5 cm pop); strafe left 3.0 / 10.8 (today's test_strafe_pose log had 19.7 for left: the
  16 cm limit sits near the run-to-run noise).

Tooling found on the way (not fixed, not mine): `plugins/c47load/.cargo/config.toml` links `J:/GameDev/C47-wt/levels/...c47load.def`
(a worktree that no longer has it) so build_plugins fails in new worktrees; `tools/c47_pics.py` finds c47_to_glb via
`../../mind palace/tools`, which only resolves from the main checkout (worktrees under .claude/worktrees need PYTHONPATH).

## 4c. Crouch right foot (2026-12-17, offline)

The float is in the Contracts source, not the port. Raw `Crouch_Forward` (C02-1_MAIN.ANM) forward kinematics with C47 Skeleton_01 bone lengths match the ported `RR_Crouch_Forward` to 0.1 cm. The authored pose is a half-kneel: the right knee stays 1-3 cm off the floor (11 cm near frame 40), so the right toe sits at 9-10 cm all cycle. The left leg does the stepping (toe 0.5 cm planted, 8.6 cm in swing). Every crouch clip shows the same pattern (right toe min: Forward 8.9, strafes 8.2 / 9.3, 45s 9.2 / 8.9, Backwards 4.8, Ambient 3.6, turns 1.6 / 2.5); walk / sneak / run are fine. C47's foot IK pins both feet, which drags the kneeling right shin down and out: hence the 12-18 cm joint error.
Options: (1) relax the foot IK on the crouch slots in c47turn so the clip's own contacts win; (2) judge test_crouch_pose by the left foot and hips only; (3) check in Contracts whether 47 really kneels when crouch-walking. Owner to choose.
