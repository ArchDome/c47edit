# re-contracts: porting 47's animations from Hitman: Contracts (2026-12-04)

Branch `re-contracts`. Builds on `re-animation.md` (C47's animation system, the crouch port) and `fp-walk.md` (branch
fp-walk: walk feet / first-person jitter). Contracts data read from the copy `J:\GameDev\HC-test` (never the Steam
install); `HitmanContracts.exe` decompiled with ReVa (project `J:\Tools\reva\work\C47`, program `/HitmanContracts.exe`,
image base 0x400000, not relocated). C47 addresses at HitmanDlc's base 0x0fcc0000.
**V** = read in code / data, **G** = seen in a game run, **I** = inferred.

## Short answer

- **Yes, Contracts' 47 clips convert and play on C47's 47, and the prototype works in game (G).** Same container,
  same keyframe codec, same 25 fps, the same 3ds Max biped body (C47 29 bones; Contracts the same minus Bip01, plus 2
  fingers a hand). The retarget is a fixed per-bone map with 3 constant corrections, no IK, no resampling.
- **Prototype (default OFF):** `tools/anm_walk_port.py` replaces 47's `Walk_Forward` with Contracts' by name, so the
  engine itself loads and measures it; `features.ini contracts_walk = no` (installer `walk_step`, runs last);
  `tools/tests/test_contracts_walk.py` PASS (stock FAIL as expected).
- **Honest verdict on the "janky walk":** Contracts' Walk_Forward is a *re-touch of the same cycle* (same 30 frames,
  same root motion -149.4 cm, same timing). It mostly fixes the right leg (calf up to 26 deg, foot 23 deg different)
  and keeps the planted foot down longer (42 vs 34 stance frames in 2 s, median slide 0.01 vs 0.04 cm a frame).
  That is visible but modest. The bigger "jank" the owner saw is not in the clip: fp-walk measured that 47's logic
  position surges with each step's root motion once a logic tick (33 ms) - see fp-walk.md section 1/3. A clip port
  alone will not remove that; it needs the fp-walk smoothing work, or both.

## 1. How Contracts stores 47's animations (V)

- **Files:** one pack per level, `Scenes/<level>/<level>_MAIN.ZIP` member `SCENES/<level>/<level>_MAIN.ANM`
  (C02-1: 2.9 MB). No shared Repeat.ANM. Root chunk 'ANM', numeric sub-chunks - the same reader as C47
  (`tools/anm_decode.py`, `tasks/OTHER_TITLES.md` "Keyframe codec").
- **Sets by character type, not skeleton number:** set 0 = `Worlds\Characters\_Anims\Hero\Hero.anm` (47, 258 clips
  in C02-1), `Reg_Male`, `Female_Reg`, ... (C47: set 0 = `Skeleton 01\Skeleton_01.anm`, 132 clips in C1_2).
- **Record:** Contracts 40 bytes (u16 index, frame range, u8 fps = 25, flags, bone table offset, float3 root motion,
  name offset); C47 132 bytes with the name inline (+0x00, 0x50 bytes), frames +0x60/+0x64, links +0x68, fps +0x6c,
  root motion +0x70, flags +0x7c, bone table +0x80.
- **Keys:** identical codec: 6-byte rotation keys (3 x 15/16-bit components, 4th rebuilt + sign bit), 8-byte position
  keys (20-bit mantissas), per-track frame<->key bit arrays. Contracts' bone header is variable length (flags say
  which of rotation / position exist); C47's is 32 bytes with both.
- **Skeleton:** Contracts' 47: GROUND, PELVIS, SPINE, SPINE_1, NECK, HEAD, clavicles / arms / hands, 5 fingers, legs
  (THIGH, CALF, FOOT, TOE). C47's 47 (Pack.ANM order, also the pose array order in memory): 0 Ground, 1 Bip01,
  2 Pelvis, 3 Spine, 4 Spine1, 5 Neck, 6 Head, 7-13 left arm (clavicle, upper, lower, hand, fingers 0-2), 14-20 right
  arm, 21 LThigh, 22 LCalf, 23 LFoot, 24 LToe, 25 RThigh, 26 RCalf, 27 RFoot, 28 RToe.
- **Clip names (Contracts Hero set, C02-1, frames at 25 fps, root motion cm):** Walk_Forward 30 (0,0,-149.4) - the
  same as C47's; Walk_Left / Walk_Right 30 (+-149.5; C47 114.9); Walk_Backward 26 (147.8; C47 has none);
  Walk_Forward_45Deg_Left/Right 30; Walk_Backward_45Deg_* 26; Run 17 (-342.4; C47 19 frames -341.8); Run_Backward 17
  (214.8; C47 146.2); Run_Forward_45Deg_* 19; Run_Backward_45Deg_* 17; Run_Strafe_Left/Right 18 (261.4 sideways, no
  forward part; C47's go diagonally 241.7/241.7); Run_Stop 20; Sneak_Forward 26 (-131.8; C47 46 frames -105.7);
  Sneak_Backward 46; Sneak_Left/Right 31; Sneak_Forward/Backward_45Deg_*; Sneak_Ambient 151; Turn_90_Left/Right 26
  (C47 36); Turn_180_Left/Right 46; Sneak_Turn90_* 31; Crouch_* set (ported already); stairs: Walk_Stairs_Up 29 /
  Down 30, Run_Stairs_Up 18 / Down 19; 1st-person: Walk_Left_1P / Walk_Right_1P; carried-item layers
  UB_Hold_Case_Walk / _Run, UB_Hold_Rifle_Run, UB_Hold_Shovel_*, UB_Hold_Suitcase_Sneak*.
- **How Contracts' engine picks clips (V):** like C47 - by name into per-role handle slots on the hero. Hero vtable
  `0x723d80` (ctor around 0x521331); slot 0x270 = `0x536a60` looks the names up with hero vfunc 0x274 (e.g.
  `Change_Clothes` -> hero+0xf8e, `Kill_Syringe` -> +0x10f6, `UB_Tighten_Syringe` next). Same design as C47's
  0x0fdddc60 / vfunc 0x690, so clips are swappable by name in both games.

## 2. C47 side (V, from re-animation.md, re-checked here)

- 47's set-up 0x0fdddc60 looks up `"Walk_Forward*"` (string 0x0fef0508) with hero vfunc 0x690 into the walk slot
  **hero+0x1cd1**, and registers that slot with the walk blender (hero+0x9c1 vfunc 8, forward = 1). Neighbours:
  `Walk_Left*` / `Walk_Right*`, `Walk_Stair_Up`, `Walk_Stair_Down`, `Run_*` (+0x1855 run), `Run_Backward`, `Run_Str_*`.
- Hero vfunc 0x80c measures each slot's clip (root motion, foot events) once. A clip that is *found under the stock
  name* gets measured by the engine itself: no plugin and no slot patch (the crouch's runtime handle swap needed
  `CrouchSlotData` because the engine never measured those clips).
- A slot handle is a pointer to the 132-byte record (its name is inline at +0), so a test can read which clip a slot
  holds: `cstr(u32(hero+0x1cd1))`, frame range at +0x60/+0x64 (stock Walk_Forward 28-57, the converted one 0-29).

## 3. Can they be converted? Yes - the pipeline (V, G)

| step | what | where |
|---|---|---|
| 1 | read the Contracts clip (codec shared) | `anm_decode.Anm`, `anm_crouch_port.clip` |
| 2 | retarget bone by bone: Bip01 = PELVIS x inverse(C47 Pelvis rest), Pelvis = rest; Spine/arms/legs/toes copied (axes agree to 0.1-2 deg); Neck / Head one constant correction each (measured on Walk_Forward: spread 0.00 / 0.21 deg); C47 fingers 0-2 from Contracts 0-2; Ground = GROUND (root motion) | `anm_crouch_port.port` |
| 3 | bone lengths (positions of non-root bones) from C47; one key a frame, 2 for constant tracks; shortest-arc hemisphere fix | same |
| 4 | append to set 0 of the level's Pack.ANM (PackRepeat expanded with the game's Repeat.ANM), every original byte kept | same |
| 5 | **new:** rename records in place: stock `Walk_Forward` -> `C47_Walk_Forward`, converted -> `Walk_Forward`, so the engine's own `Walk_Forward*` lookup and slot measuring take it | `anm_walk_port.rename_records` |
| 6 | verify: frames, root motion vs the Contracts record, loop closure, fidelity vs Contracts (max angle), lowest toe on the floor | `anm_crouch_port.verify` |
| 7 | install time only, from the player's own Contracts (`find_contracts`); runs after crouch / takedowns (they measure their retarget on the stock Walk_Forward) | `c47rr_install.walk_step` |

No retarget beyond step 2 is needed (no IK, no proportions: same body). No frame-rate change (both 25 fps; the engine
samples fractional times). Compression is the same codec.

Converter output for C1_2 (`python tools/anm_walk_port.py <C1_2.zip> tools/_tmp_crouch/C1_2_walk.zip`):
`RR_Walk_Forward 30 frames, root (0.01 0.19 -149.41) = Contracts record, loop 0.9/0.9 deg, fidelity 0.72 deg,
lowest toe -0.7 cm; ALL CHECKS: PASS; renamed Walk_Forward -> C47_Walk_Forward, RR_Walk_Forward -> Walk_Forward`.
Chains after anm_crouch_port's output too (checked).

Stock vs Contracts Walk_Forward, largest per-bone differences over the cycle (deg, max / mean): LHand 26.8 / 10.2,
RCalf 25.9 / 7.8, RFoot 23.5 / 10.0, RToe 21.7 / 2.9, LCalf 14.5 / 5.3, RThigh 12.1 / 3.8, LFoot 8.0 / 3.1,
LThigh 7.1 / 2.4 (fingers 9-23: Contracts' hand is more relaxed).

## 4. In game: the prototype playing in C47 (G, 2026-12-04)

`python tools/tests/test_contracts_walk.py` (C1_2, lockstep 30 fps, no plugin):
- port: `walk slot +0x1cd1: 'Walk_Forward' frames 0-29; C47_Walk_Forward lookup ok; walked 313 cm in 2 s;
  planted toe slide median 0.01, p95 8.21, n 42; knee bend max L 64 / R 62 deg` -> **PASS**
- `--stock`: `'Walk_Forward' frames 28-57; C47_Walk_Forward lookup 0x0; walked 313 cm in 2 s; slide median 0.04,
  p95 8.68, n 34; knee L 63 / R 66` -> FAIL (expected)
- Same distance to the centimetre: speed and step length unchanged, as designed.
- Pictures (local, git-ignored, `tasks/notes/re-contracts-shots/`): `walk_port_legs.png` / `walk_stock_legs.png` =
  side-view stick figures of both legs from 47's pose array every 5th frame (the default camera only shows his
  shoulders); `walk_port_00..19.png` / `walk_stock_00..19.png` = the frame sequence (every 3rd frame).

## 5. Plan for "Contracts animations for everything" (update of re-animation.md section 3)

| stage | what | how | risk |
|---|---|---|---|
| A (done, off) | Walk_Forward by name | anm_walk_port | low |
| B | rest of walk / run by name: Walk_Left/Right, Run, Run_Strafe_*, stairs, turns | add to `anm_walk_port.CLIPS`. Root motion differs (Walk_Left/Right 149.5 vs 114.9, Run_Strafe sideways only, Run_Backward 214.8 vs 146.2) so speeds change: the engine measures it, but test each (sprint_omni / crouch_turn / walk tests) | medium (feel) |
| C | new clips C47 lacks (Walk_Backward, 45-degree diagonals) | need new slots or a blender change (C47's walk blender has 4 directions) | medium-high |
| D | sneak by name (Sneak_* 26/31/46 frames vs C47's 46 everywhere) | the 4-direction blender mixes them: lengths/phases differ (re-animation 2c) - resample to one length first | medium |
| E | upper body / actions / NPCs | as re-animation.md stages 3-4 | high |

Recommendation: keep `contracts_walk = no` until the owner compares (it is a visible but small change); do stage B
for Run first (same root motion, 17 vs 19 frames) if he likes it. For the jank itself, finish fp-walk's measurement
(test_walk_feet) - this test's capture code is the same pose read, so both can share it.

## Files
- `tools/anm_walk_port.py` (new): converter + rename; `CLIPS` = which clips.
- `tools/tests/test_contracts_walk.py` (new): game test, frame sequence, leg sheet, foot slide.
- `tools/installer/c47rr_install.py`: `walk_enabled()` / `walk_step()` (after takedown_step); `tools/package_nexus.py`
  ships anm_walk_port; `mod/features.ini` `contracts_walk = no`.
- `tools/re/hc_repl.py`, `tools/re/hclib.py` (new): Contracts hidden-desktop driver (see re-contracts-syringe.md).

## 6. Round 3 (2026-12-05): the walk in C47 side by side, which clips to port next, Run ported (G + V)

### 6a. Stock vs Contracts walk in game, with transitions (G)
`python tools/tests/test_contracts_walk_compare.py`:
- Set-up: two games on the hidden desktop (C1_2, lockstep 30 fps), c47menu loaded only for its far camera (V twice,
  `Camera distance: far`).
- The same scripted sequence in both: idle -> W (start) -> walk -> Shift alone (walk -> run) -> W (run -> walk) -> stop.
  In stock C47, Shift + W walks; Shift alone runs (test_sprint_modifier).
- Every frame: 47's pose array and world position.
- Output, local and git-ignored, in `tasks/notes/re-contracts-shots/`, stock row on top, Contracts row below:
  - screenshots `cmp_<phase>.png`
  - leg stick figures `cmp_legs_<phase>.png`

| phase | speed stock / Contracts (cm/s) | planted-toe slide, median / p95 (cm a frame) stock -> Contracts | transition jerk "pop" (cm) stock -> Contracts |
|---|---|---|---|
| start (idle -> walk) | 149 / 148 | 0.17 / 10.2 -> **0.00** / 9.5 | 23.3 -> 21.7 |
| walk | 153 / 153 | 0.09 / 8.5 -> 0.07 / 16.4 (more planted frames: n 21 -> 31) | 18.9 -> 18.4 |
| walk -> run (Run stock in both) | 550 / 549 | 1.62 / 10.5 -> 1.44 / 2.3 | 40.9 -> 40.8 |
| run -> walk | 136 / 138 | 0.04 / 15.9 -> 0.05 / 14.6 | 31.3 -> 36.0 |
| stop | 0 / 0 | 0 | ~0.1 |

**Reading:**
- **Speed matches to 1-2 cm/s** in every phase: the same root motion per cycle.
- **Feet stay down better:** the median slide goes to 0, and more frames count as planted.
- **Transitions are as smooth as stock:** jerk within +-2 cm, except run -> walk, +5 cm, a single-frame spike; no snap is
  visible in the leg sheet.
- **Visible difference** (`cmp_legs_walk.png`): Contracts' right leg bends at the knee through mid-swing (f12, f18) where
  stock's stays stiffer.
- From behind at the far camera (`cmp_walk.png`) the two look almost the same. It's a refinement, not a new walk.
  The step surge fp-walk measured is still there with either clip (section "Short answer").
- p95 slide is noisy (lift-off frames): one run gave 20.0 -> 16.0, the next 8.5 -> 16.4.

### 6b. Which other Contracts clips are worth porting (V)
`python tools/anm_compare_hero.py` compares every clip name both 47 sets have (66): frame counts, root motion, and the
mean per-bone angle between the two at the same phase. Spine, arms and legs only: their axes agree.

| clip (C47 lookup in 47's set-up, HitmanDlc strings) | frames C47 / Contracts | root motion C47 / Contracts (cm) | pose difference (mean deg; worst bone) | worth it? what anm_walk_port needs |
|---|---|---|---|---|
| **Run** (exact `Run`) | 19 / 17 | -341.8 / -342.4 | 4.5; LClavicle 14 | **Ported (6c).** Needs a resample to 19 frames (unstretched, 47 runs 12.5 % faster) |
| Walk_Forward (`Walk_Forward*`) | 30 / 30 | same | 2.8; LHand 10 | done (stage A) |
| Stand_Relaxed (idle, `Stand_Rel*`) | 241 / 241 | 0 | 12.4 | **Next, very visible.** But `Stand_Rel*` is a wildcard and C47 also has Stand_Relaxed_Hero / _Jungle / _Stamp. The appended record comes last, so the lookup would take a stock one. Needs: rename all four stock records out of the pattern (or insert the new record first), then a test that reads 47's idle slot |
| Stand_Do_Nothing / _L / _R (exact / `_L*` / `_R*`) | 101 / 101 | 0 | 18-27 | cheap after the idle (same rename rule); fidget idles, visible |
| Turn_90_Left / Right (exact) | 36 / 26 | 0 | 9-10 | resample 26 -> 36 (keeps c47turn's timing); c47turn's SteadyHead uses these slots: run test_crouch_turn / sprint tests |
| Sneak_* (`Sneak_Forward*` ...) | 46 / 26-46 | Forward -105.7 / -131.8, sides 81 / 105 | 3.5 (Backward) to 25 | stage D: the 4-way blender mixes them, so all four must share one length (resample) and the root motion changes the sneak speed (+25 %) unless scaled |
| Walk_Left / Right (`Walk_Left*`) | 30 / 30 | 114.8 / 149.5 | 16-18 | strafe gets 30 % faster: scale the Ground track by 0.77 (a new option) or accept |
| Run_Strafe_* / Run_Backward | 19 / 18, 26 / 17 | C47 diagonal / Contracts sideways; 146 / 215 | 28-35 | no: C47's diagonal strafe and slow back-pedal are part of c47turn's sprint rules (test_sprint_modifier) |
| Drag_* (`Drag_Forward*` ...) | same | same (Backward 73.6 / 87.8) | 8-14 | low value (dragging is slow and short) |
| Carrot (fibre-wire strangle, exact) | 146 / 146 | (81.7, 0, 35.0) / (81.5, **10.0**, 35.5) | 6.4; RHand 17 | no: synchronised with the victim's clip, and Contracts lifts the root 10 cm (47 would rise); needs the victim's clip ported too and a fixed root height |
| Cut_Throat, Change_Clothes, Climb_Ladder, Listening01 | different lengths | - | 21-27 | no: synchronised actions, different lengths and root (ladder 50 vs 200 cm a cycle) |
| Pick_Up_*, Jump_Land_Soft, Sneak_Backward | same | same | 3.5-5 | no: nearly identical |
| UB_* (upper body, 27 shared) | - | no Ground track | not measured | not by this tool: upper-body layer records (no root); `anm_crouch_port` assumes a GROUND track. Stage E |

### 6c. Run ported (V + G)
- `tools/anm_walk_port.py --clips Walk_Forward,Run`. New `RESAMPLE = {"Run": 19}`: before the retarget, every track of
  the Contracts clip is resampled to C47's 19 frames (first and last frame kept, slerp / lerp). The root motion per
  cycle (-342.4 cm) is unchanged, so the cycle time and the speed stay stock.
- Converter: `RR_Run 19 frames, root -342.38 = Contracts record, loop 5.2 deg (Contracts' own 5.3), fidelity 0.72 deg,
  lowest toe -0.4 cm; ALL CHECKS: PASS`. Walk_Forward alone is unchanged (default `--clips`).
- In game (`test_contracts_walk_compare.py --run`; 47's run slot +0x1855 holds the new `Run`, and the stock clip is
  `C47_Run`):
  - unresampled first try: **619 vs 550 cm/s**, i.e. 19/17 faster, as predicted. That's also the proof the engine plays
    the new record. 47 then ran into a wall later in the sequence.
  - resampled: **548 vs 552 cm/s**
  - run slide p95 **2.2 vs 10.2** cm a frame (the planted foot holds)
  - walk -> run jerk 37.7 vs 42.7 (smoother); run -> walk 41.7 vs 28.2 (one-frame spike, as 6a)
  - `cmp_legs_to_run.png`: higher knee lift, a more athletic stride
- **Not wired into the installer yet:** `walk_step` still ports Walk_Forward only (`contracts_walk`). To ship Run, add a
  `contracts_run` key (or pass `--clips Walk_Forward,Run` when `contracts_walk = yes`). That edits
  tools/installer/c47rr_install.py and mod/features.ini, so it needs a LOCKS row; left for the coordinator / owner.
- Open: the run -> walk spike. Next step: print the frame of the maximum jerk and look at the C47 run -> walk blend
  weights for that frame.

**Recommendation:** ship Walk_Forward + Run together behind `contracts_walk` (same feel family, both speed-neutral),
then the idle set (Stand_Relaxed + Stand_Do_Nothing*: the biggest visible change for the least risk), then turns.
Sneak and strafes change speeds and need the owner's say.

## 7. Round 4 (2026-12-05): walk + run + idles shipped behind contracts_walk; idle port; turns skipped (G + V)

### 7a. Shipped set (installer, still default off)
- `anm_walk_port.CLIPS` is now what the installer ships when `features.ini contracts_walk = yes`:
  - Walk_Forward
  - Run (stretched to 19 frames, 6c)
  - Stand_Relaxed (47's idle)
  - Stand_Do_Nothing / _Left / _Right (fidgets; 101 frames in both games)
  All are speed-neutral and looked up by name in 47's set-up.
- `c47rr_install.walk_step` passes `W.CLIPS` (docstring + message updated). `features.ini` text updated; the value
  stays `no`. LOCKS row taken for both files and released after commit 28839d1. Line endings kept: installer CRLF,
  features.ini LF.
- **Installed-build check (G):**
  - the installer's own `walk_step` (switch forced on, the Contracts copy at HC-test2) converted a scratch copy of
    C1_2 ("Contracts walk: 47's walk, run and idles ... in 1 mission levels")
  - `python tools/tests/test_contracts_walk_compare.py --level <that zip>` -> **PASS**:
    - every `Stand_*` slot holds a converted record
    - speeds 148 / 153 / 549 cm/s = stock
    - run slide p95 2.1 vs 11.3
    - idle 20 s: `cmp_idle_end.png`
- Not run on the full TEST install: the installer patches every mission level in place, and the TEST install is the
  stock baseline other tests use. The scratch copy runs the same code.

### 7b. The idle: two lookups, so the clip data is swapped in place (V + G)
- 47's set-up looks `Stand_Rel*` up twice (HitmanDlc has the string twice). Found by scanning his struct for record
  pointers (`stand_slots` in the compare test):
  - 1st match -> **+0xe15** (stock Stand_Relaxed, record 0 in every mission level)
  - 2nd match -> **+0xeb9** (Stand_Relaxed_Stamp, record 23)
  - Stand_Do_Nothing -> +0xc29 and +0x2e45; _Left -> +0xccd; _Right -> +0xd71
- The rename approach (stock -> C47_, new appended last) would put Stamp first. Renaming Stamp / Jungle / Hero out of
  the wildcard too fixed +0xe15 but left **+0xeb9 null** (measured). No crash in 60 s, but the idle variant was gone.
- **Fix:** `anm_walk_port.SWAP_IN_PLACE = {"Stand_Relaxed"}`. Records 0 and the appended one exchange bytes 0x60..0x84
  (frame range, bone count, fps, root motion, flags, bone table: the whole clip reference); names and positions stay.
  - Record 0 "Stand_Relaxed" plays Contracts' idle (0.0 deg from the source).
  - The appended "C47_Stand_Relaxed" keeps the stock data.
  - Stamp / Jungle / Hero are untouched, so +0xe15 = new idle and +0xeb9 = Stamp, exactly as stock (G).
- `anm_crouch_port.verify` fix: Contracts' idles have no finger bones at all (a KeyError before).
- In game, 60 s standing (joint movement per 10 s window, cm): stock 0.7 0.7 4.1 5.9 4.3 0.7 (still, then one fidget);
  port 19 24 15 8.5 3.3 8.5. Contracts' idle shifts weight and sways, and the fidgets are larger. The picker slot +0x945
  shows only Std_Pose while standing, so the idles play on another layer.
- Looks: stock stands stiff with the arms held out from the body; Contracts stands straighter, arms relaxed at the
  sides, weight shifting, a slight lean (`cmp_idle_end.png`, f120). No broken poses in 20 s. The mean poses differ by
  up to 19.5 cm (left hand).

### 7c. Turns: skipped, they'd never show (V)
- Turn_90_Left / Right are exact-name lookups into the turn slots +0x20a9 / +0x214d.
- c47turn's SteadyHead (`c47turn.ini [Turn] SteadyHead`, default 1, shipped) copies the standing-pose slot (Std_Pose,
  +0xae1) over both turn slots while standing (plugins/c47turn/src/lib.rs head_fix). It does that to stop the turn's
  head rock. So with the mod installed, 47 never plays Turn_90 standing.
- Porting them only matters with SteadyHead=0. If wanted: `RESAMPLE["Turn_90_Left"] = RESAMPLE["Turn_90_Right"] = 36`
  plus both names in CLIPS. Contracts itself turns "steady" too (c47turn camera.rs HeadFollow notes).
- A better target, if any: **Std_Pose** (what 47 turns and reloads in). It has no Ground track, so anm_compare_hero
  can't measure it yet, and the converter needs a root-less record path (as for UB_* clips, stage E).

Left for the owner (coordinator asks): Sneak_*, Walk_Left / Right, Run_Strafe_*, Run_Backward (speed changes).
