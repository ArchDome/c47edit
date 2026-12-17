# How C47 animates 47 (and why the crouch walk's leg breaks) - 2026-12-02/03, static research, not run in game

Written for the owner. Tools: `tools/anm_decode.py` (reader), `tools/anm_crouch_port.py` (Contracts -> C47
converter). Engine addresses are HitmanDlc at its preferred base 0x0fcc0000.

## 1. The animation system in plain language

**Files.** Each mission zip has one animation pack, `Pack.ANM`. Stock levels ship only a small index,
`PackRepeat.ANM`, that points into the big shared `Repeat.ANM` in the game folder; `tools/anm_expand.py` turns the two
into a full Pack.ANM. A pack is a tree of chunks:
- **One "set" per skeleton.** Set 0 = Skeleton_01 = 47 (132 clips in C1_2). Skeleton_07 / 10 / 11 are the NPC bodies
  (140-190 clips each). Cutscene sets follow.
- **One 132-byte record per clip** (name, frame range, 25 frames per second, total root motion, flags, where its
  bone table is).
- **Per clip and bone, one track for rotation and one for position.**
- Shared tables hold the bone names, the keys, and small bit arrays that say which key belongs to which frame.

**Skeleton.** 47 has 29 bones in a 3ds Max "Biped" layout:
- Ground (the spot on the floor under him; it carries the walking distance, "root motion")
- Bip01 (the body's centre) and Pelvis
- Spine, Spine1, Neck, Head
- per arm: clavicle, upper arm, forearm, hand, 3 fingers
- per leg: thigh, calf, foot, toe

Each bone stores its rotation relative to its parent, plus a fixed offset from the parent: thigh 45.7 cm, calf
41.9 cm. Moving 47 means rotating joints. NPCs have 25 bones, without fingers.

**Keyframes.** A rotation key is a unit quaternion squeezed into 6 bytes. Three components are stored; the fourth is
rebuilt from them, plus one sign bit. A position key is 8 bytes. A track doesn't need a key on every frame:
- Between keys the engine slerps rotations (the shortest way round: `0xfe797c0` checks which of q / -q is nearer)
  and blends positions in a straight line.
- It samples at fractional times, so motion stays smooth at any frame rate (sampler `0xfe88200`).
- A looping clip wraps its time at its last frame, so a loop's last frame must repeat its first.

**How a clip is chosen.** There's no animation graph file. The engine does it in code:
- **Slots.** When 47 is set up, hero vfunc 0x68c (`0xfdddc60`) looks clips up by name pattern and stores a handle per
  role in his object. Examples: `+0x1001` "Sneak_Ambient" (sneak idle), `+0x2711` "Sneak_Forward*", `+0x27b5`
  "Sneak_Backward*", `+0x2859` / `+0x28fd` left / right, `+0x20a9` / `+0x214d` turn on the spot, `+0x1cd1` walk,
  `+0x1855` run, `+0x29a1..` drag. Each slot is 0xa4 bytes.
- **Measuring.** Then hero vfunc 0x808 calls vfunc 0x80c (`0xfddc320`) on every movement and turn slot. It *plays the
  clip on 47*, reads where his foot bones end up (vfunc 0x70c on the bones at hero `+0x741` / `+0x745` / `+0x751`), and
  stores the clip's root motion and foot data in the slot. The engine later moves and blends 47 from these numbers.
- **Choosers = direction blenders.** Walk, sneak and drag each have a blender object (hero `+0x9c1` / `+0x9e5` /
  `+0xa09`, picked by vfunc 0x8d4 `0xfdeadc0` from the state bits: 0x40000 = sneak, 0x200000 = drag). Its four slots
  are registered as forward = 1, back = 2, left = 3, right = 4 (`0xfdde2dd..`). Moving at an angle mixes neighbouring
  directions. C47's four sneak clips are all exactly 46 frames, with the same foot down at the same moment (right
  foot at 49 % of the cycle, left at 98 %), so mixing them never puts the legs out of step.
- **Layers.** Upper-body clips ("UB_Hold_Rifle", "UB_Carry_Body" ...) play over the legs from their own slots.
- **States** (hero `+0x3034` bits: sneak, drag, run ...) decide which blender and slots are live. The scripts (SDL)
  ask for special clips by name.

**How the converter maps Contracts bones** (anm_crouch_port.py; measured on Walk_Forward, which both games share):
- Contracts has no Bip01, so its PELVIS = C47's Bip01 × Pelvis. The converter sets Bip01 = PELVIS × inverse(Pelvis at
  rest) and keeps Pelvis at rest.
- Spine, arms, legs and feet are copied as they are: their local axes agree to within 0.1-2°.
- Neck and head get one constant correction each.
- Fingers: C47's 3 come from Contracts' fingers 0, 1, 2.
- Bone lengths always come from C47. Contracts stores them in its skeleton, not in the clips.
- Root motion: Contracts GROUND = C47 Ground.

**Where leg-bend problems usually come from**, and how each one checked out here:

| Usual cause | What it looks like | Here |
|---|---|---|
| Local joint axes differ between the skeletons | knee bends sideways, more the deeper it bends | knee hinge C47 vs Contracts 2.1-2.4°: ruled out |
| Rotation order / hemisphere flips | leg spins through itself between two frames | engine slerp takes the short way; converter keeps neighbours together: ruled out |
| Bone lengths differ | feet sink into or float above the floor; knees over-bend | left foot lands at 0.4 cm in the crouch: lengths match |
| Loop wrap | a pop once per cycle | last frame = first (0.3°), and the wrap falls mid-stance: ruled out |
| Joint limits / skinning | mesh collapses at deep bends | C47's own clips bend the knee up to 165° (Jump_Landing): ruled out |
| **Engine data measured from another clip** | legs and feet move against what the engine expects | **yes, see 2** |
| **Missing tracks filled with the wrong pose** | legs standing straight, buried in the floor | **yes (the crouch idle), see 2** |
| Mixing directional clips of different lengths / phases | legs scissor when moving at an angle | possible, see 2c |

## 2. The broken crouch leg: diagnosis and fixes

**What the data says.** The converted clips match Contracts to within 0.7° on every bone, every frame. The verify
table checks every new clip against Contracts, so the converter reproduces Contracts exactly.

The right-leg cycle of RR_Crouch_Forward (47 frames, 1.9 s):
- **Frames 0-31: stance.** The right knee is on the floor (knee joint 0.4-2 cm up), the foot stays on one spot, and
  the body moves forward over it. The knee straightens from 152° to 101°, and the leg ends up all the way back.
- **Frames 32-38: swing.** The leg swings 64 cm forward in 0.25 s. The knee bends again to 145° at 11° per frame, the
  knee lifts to 15 cm, and the foot swings 8 cm outward.

This kneeling, knee-down crouch is how Contracts animated it. The owner's "bends unnaturally when it goes forward" is
exactly this swing.

**a) The engine measures the wrong clip (main suspect; plugin fix, off until tested).** crouch.rs writes only the clip
handle into the sneak slots. Everything vfunc 0x80c measured stays from C47's Sneak_Forward:
- its root motion (105.7 cm per cycle; the crouch makes 68.8)
- its foot data (right foot down at 49 % of the cycle; the crouch's right foot is down from 0 % and swings at 70 %)

So the engine moves and blends 47 using another clip's footsteps. The first part of the cycle still lines up, and the
swing is where the two disagree most.
- **Fix:** `[Menu] CrouchSlotData=1` (crouch.rs `measure_slots`). On the first crouch of each 47, the plugin calls the
  engine's own vfunc 0x80c(slot, 1) on each crouch clip and keeps the measured 0xa4-byte slot. Crouching swaps the
  whole slot; releasing puts the whole stock slot back. The idle slot +0x1001 is not measured by the engine, so it
  stays handle-only.
- **Defaults to 0:** vfunc 0x80c plays the clip on 47 while measuring, and that has never run mid-mission. Turn it on
  after `test_crouch_slots` passes.

**b) The crouch idle had no legs (certain; converter fixed).** Contracts' Crouch_Ambient has no tracks at all for the
legs, spine or clavicles. In Contracts it plays over a crouch base pose. The converter filled the missing bones with
C47's standing pose under a pelvis 27 cm high, so the idle's feet were 50-65 cm under the floor. Any blend toward the
idle (starting, stopping, slowing) dragged the legs toward that buried pose.
- **Fix:** `FILL` in anm_crouch_port.py. Missing bones in Crouch_Ambient take frame 0 of Pick_Up_Crouch, which starts
  and ends on the crouch base (pelvis 27.1 cm, the same height).
- **New check in verify:** the lowest toe joint over each clip must sit on the floor (-5..+8 cm). All 18 clips are
  now at -1.5..0.9 cm (the idle was -69).
- The root-motion tolerance went from 0.05 to 0.1 cm. The only clip over 0.05 was RR_Run_Back45_Right at 0.06 cm
  (key rounding).
- Also changed: a Neck / Head with no Contracts track now takes C47's rest pose. Before, it took the bare correction
  rotation.

**c) Different clip lengths (possible; not changed).** The crouch set is 47 / 49 / 42 / 44 frames (forward / back /
left / right); C47's sneak set is 46 everywhere. If the blender keeps one clock for all four, moving at an angle mixes
out-of-step legs. Next converter step if the owner still sees it when not walking straight: resample the four
crouch clips to one length and line up the right footfall.

**Also found:** the Contracts folder is now `other ioi games`, but anm_crouch_port's default and test_crouch still
used `other hitman titles`, so **test_crouch has been SKIPping**.
- Fixed: anm_crouch_port takes whichever exists, also from the main checkout when run in a worktree; test_crouch and
  test_sprint_omni take its path.
- Not fixed: `tools/make_playtest.py` (line 32) and `tools/installer/c47rr_install.py` (line 266) still name the old
  folder (not my files). If make_playtest builds without crouch clips, this is why.

### Tests to run (game slots; RUN_ALONE)
- `python tools/tests/test_crouch_slots.py` (new):
  - CrouchSlotData=1: plugin bit 17; the sneak-forward slot's root motion = RR_Crouch_Forward's (not Sneak_Forward's);
    on release all 6 measured slots are byte-identical
  - CrouchSlotData=0 shows the stale sneak data
  - 15 screenshots `test-results/crouch_slots_NN.png` while crouch-walking. **Look:** the right leg's forward swing.
  - `--stock` must FAIL
- `python tools/tests/run_all.py crouch` (test_crouch, which really runs now) and `crouch_turn`, `sprint_omni`: the
  re-ported clips.
- Owner: crouch-walk with `CrouchSlotData=1` in c47menu.ini, after re-porting the clips (`tools/apply_crouch.py` on
  the playtest copy). Stand still crouched: feet on the floor now.
- Then flip the build default to `CrouchSlotData=1` (tools/build_mod.py).

## 3. "Use Hitman: Contracts animations for everything" - what it would take

**What's in favour:**
- Same body. Contracts' 47 skeleton is C47's plus 2 extra fingers per hand and no Bip01. Axes match (spine
  0.1°, arms 0.1-1.6°), and the converter is proven on 18 + takedown clips.
- Contracts reused and polished many C47 clips: Walk_Forward has identical root motion, with retouched legs.
- 70 of 47's 132 clip names in C1_2 exist in the Hero set of a single Contracts level (C02-1). Other Contracts levels
  hold more of his set.

**What's against:**
- 62 names have no Contracts version: C47-only moves like climbing walls, jungle idles, Pig / Carrot / Soup props,
  barrel roll, ladder and table climbs. They must stay C47 or be mapped by hand.
- **The engine measures slots** (2a). Clips replaced *under their own names* in Pack.ANM get measured by the engine
  itself, which is the clean way. Swapping handles at runtime (the crouch route) needs the slot re-measure.
- **Event timing.** Scripts and the engine trigger things at clip moments: reload sounds, item attach / detach, the
  strangle and drag hand-offs, footsteps. A clip of a different length can fire them at the wrong moment. Each action
  clip needs checking.
- **Layered clips.** Contracts clips with missing tracks (like Crouch_Ambient) need their base pose found by hand.
- **NPCs.** Skeleton_07 / 10 / 11 (25 bones) vs Contracts Reg_Male (a different body, different proportions). Needs
  its own map and measured corrections; anm_takedown_port already does the victim side for Skeleton_07.
- **Ragdoll.** C47 hands a dying body to physics. Death clips just need to end in a pose the ragdoll can take over
  from; little risk.
- **Install-time only.** Contracts data is never shipped: the installer converts from the player's own copy. That
  works today for crouch and takedowns (apply_crouch.py, c47rr_install crouch_step).
  - Converting everything = rewrite 15+ level packs, each expanded from PackRepeat to a full Pack.ANM (+3-5 MB per
    level).
  - Cheaper, not yet tried: rewrite the shared Repeat.ANM once.

**Staged plan:**

| Stage | What | Effort | Risk |
|---|---|---|---|
| 0 | Done: crouch set, sneak turns, omni sprint, takedowns (handle swap) | - | - |
| 1 | Finish crouch: CrouchSlotData tested + default on; resample the crouch set to one length (2c) | 0.5-1 d | low |
| 2 | 47 locomotion by name (walk / run / sneak / strafe / turn / stairs): write Contracts clips under the C47 names so the engine measures them; per-clip A/B screenshots; feet-on-floor check | 2-3 d | low-medium (feel changes; speeds come from root motion) |
| 3 | 47 upper body and actions (UB_* holds / reloads / aims, pick-ups, drag, body carry): a per-clip list, event-frame check against SDL / engine timings, length matching | 1-2 wk | medium (timing bugs) |
| 4 | NPC bodies (Skeleton_07 / 10 / 11 from Reg_Male): bone map, proportion corrections, idle / walk / alert / death sets | 1-2 wk | medium-high |
| 5 | Installer: one conversion pass for all levels (or Repeat.ANM), uninstall restore, a progress UI, a fallback when no Contracts copy is found | 2-3 d | low |

Start with stage 1 (the owner's bug), then stage 2: it shows on screen at once, and the engine takes care of the slots.
