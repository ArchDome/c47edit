# How 47's animations work (for the owner)

Plain-language notes on where 47's movement comes from, what we changed, and how you can look at it yourself.
Written 2026-12-10 after playtest 022 ("movement animation complaints from 020/021 still stand, very important").

## 1. The pieces in one picture

```
 Hitman: Contracts (your own copy)            C47 level file (e.g. C1_HongKong/C1_4.zip)
   C02-1_MAIN.ZIP  --(installer converts)-->    Pack.ANM  = all the animation clips of the level
                                                  set 0 "Skeleton_01" = 47 (165 stock clips + our RR_* clips)
                                                         |
                                     the game engine (HitmanDlc.dlc) picks clips for 47 every frame:
                                     "slots" (walk forward, walk left, sneak, run, turn ...), blends them,
                                     moves him by the clip's root motion, plants his feet (leg IK)
                                                         |
                                     our plugin c47turn.asi changes WHICH clip sits in a slot, fixes speed and
                                     step data, and turns his head after the animation (head follow)
                                                         |
                                                   the drawn 47
```

## 2. The skeleton

47 is a "3ds Max Biped" skeleton called **Skeleton_01**: 29 bones. Each bone has a parent; turning a parent carries
its children with it (turn the upper arm and the forearm, hand and fingers come along).

```
Ground                      a point on the floor under 47: the clip's "root motion" (how far a step cycle moves him)
 └ Bip01                    the hips' centre of mass - the up/down bob and lean of the whole body
    └ Pelvis
       ├ Spine
       │  └ Spine1          the chest
       │     └ Neck
       │        ├ Head
       │        ├ LClavicle ─ LUpperArm ─ LLowerArm ─ LHand ─ LFinger0 / LFinger1 / LFinger2
       │        └ RClavicle ─ RUpperArm ─ RLowerArm ─ RHand ─ RFinger0 / RFinger1 / RFinger2
       ├ LThigh ─ LCalf ─ LFoot ─ LToe
       └ RThigh ─ RCalf ─ RFoot ─ RToe
```

(The numbers the code uses: Ground 0, Bip01 1, Pelvis 2, Spine 3, Spine1 4, Neck 5, Head 6, left arm 7-13, right arm
14-20, left leg 21-24, right leg 25-28.) Guards and other people use smaller 25-bone versions of the same biped.
Contracts' 47 has nearly the same skeleton, with different bone names and no Bip01: that is why its clips can be moved
across bone for bone.

## 3. What a clip is

A clip (an "animation") is a list of frames at **25 frames a second**. For every bone and every frame it stores:
- the bone's **rotation** relative to its parent (this is almost all of an animation), and
- the bone's **position** relative to its parent: for most bones that is just the bone's length and never changes;
  only Ground (the root motion) and Bip01 (the hips) really move.

To save space a bone only stores "key" frames; the frames between are filled in smoothly. Each clip also carries
a total root motion (Walk_Forward: 149 cm forward per 30-frame cycle = 1.2 s) and a few flags (idle / walk / run).
All of a level's clips sit in one file, Pack.ANM, inside the level's zip. Our decoder is tools/anm_decode.py.

**Looping**: a walk, run or sneak cycle's last frame is the same pose as its first, so the engine just starts again.
Idles loop the same way. One-off clips (turns, pick-ups, take-downs) play once and hand back.

## 4. How the engine plays them

- **Slots.** The engine gives 47 a fixed set of "slots": walk forward, walk back, walk left, walk right, the same four
  for sneaking, run, run back, run left / right, turn left, turn right, stand, and so on. At the start of a level it
  fills each slot with a clip found by name (Walk_Forward*, Sneak_Right*, ...), and it **measures** the clip: how fast
  the root moves, how long a step is, on which frames each foot is planted.
- **Picking and blending.** Every frame it looks at the keys you hold and picks the slots: W plays the forward slot,
  W+A mixes forward and left. Changing direction cross-fades from the old slots to the new ones over about 0.3 s.
- **Moving.** 47 is moved by the clip's root motion, and the legs play at the speed that matches how fast he moves,
  so the feet don't skate - when the slot's measurements match the clip.
- **Feet (leg IK).** On uneven ground (stairs, kerbs) the engine bends the legs so a planted foot stays put on the
  ground for its whole step, then lets it go. When that "let go" is abrupt you see a foot snap (the open crouch pop).
- **Turning on the spot** plays Turn_90_Left / Right in the turn slots.

## 5. What is stock and what is ours

| Stock (the original game, untouched) | Ours |
|---|---|
| The engine and how it picks / blends / measures clips | Plugin **c47turn** (mod/assets/plugins/c47turn.asi): see below |
| 47's skeleton | - |
| The 165 C47 clips of 47 (Walk_Forward, Sneak_*, Run, Turn_90_*, Stand_Relaxed, ...) | **RR_*** clips converted from YOUR Contracts at install time (never shipped): crouch walk in 8 directions, crouch turns, 8-direction walk (diagonals, backward, strafes), Contracts' sneak in 8 directions, sneak turns, sprint backwards / sideways |
| | Optional (off in 022): Contracts' Walk_Forward, Run and idles replacing C47's by name (features.ini contracts_walk); Contracts' take-downs (takedown_anims) |

**The installer step** (tools/installer/c47rr_install.py): it finds your Hitman: Contracts, reads 47's clips out of
its C02-1 level, converts each one onto C47's skeleton (tools/anm_crouch_port.py: rotations copied bone for bone,
Contracts' hips split into C47's Bip01 + Pelvis, a fixed correction for neck and head, C47's bone lengths), and
**appends** them to every mission level's Pack.ANM under new names starting RR_. Nothing original is overwritten;
uninstall restores the backup.

**What c47turn does with them while you play:**
- swaps an RR_ clip into a slot when it applies (W+A puts RR_Walk_Fwd45_Left in, Ctrl puts the crouch clips in the
  sneak slots), and fixes the slot's speed / step data to the new clip (SlotRecalc, CrouchClipData);
- the turn: standing, the body holds while the head looks round (HeadFollow), then turns in one go at 120 deg/s;
- the head: after the animation and before the body is drawn it turns bone 6 (Head) toward the camera, takes out the
  turn clip's own head swing, and keeps the twist off the chest within 60 deg; while sneaking it turns the head back
  to where he walks (Contracts' sneak clips turn the head 65 deg off on W+D).

## 6. Something the viewer showed: the strafe was a crossover walk (023: strafe right = strafe left mirrored)

Every side-walk clip in both games (C47's Walk_Right / Left, Contracts' strafe, its first-person and minigun ones,
the sneak and crouch strafes) is a CROSSOVER walk: the hips turn 35-90 deg into the move and the legs walk forward
along that line, so from the front the trailing foot passes 45-64 cm across the leading one - the "little hop with
both legs" you saw. There is no real side-step anywhere to copy, and the engine can't play one either: its walk
logic expects leapfrogging feet (with a real side-step clip it held the leading foot down and moved 47 in 33 cm jumps).

**023 (your call: "don't try and make this animation from scratch ... use [strafe left] as a baseline"):** strafe
left stays Contracts' strafe left, as in 022, and strafe RIGHT is now that same clip mirrored ([Move] StrafeRight=1,
the default; 0 = Contracts' own strafe right). tools/anm_mirror.py builds it at install time from your Contracts copy
like the other RR_ clips (RR_Walk_Strafe_Right_Mir): left and right bones swapped, every pose reflected across his
centre plane, the root motion and the hips' sideways sway reflected too (checked: every joint within 0.001 cm of the
exact reflection). It also starts half a cycle later, on the same foot as the original - started on the other foot the
engine moved 47 about 10 % slower than the legs walked and the feet slid. The generated side-step below is still in,
off: [Move] SideStep=1 turns it on (both directions). GIFs: tools/test-results/gifs/mirror_front.gif and
mirror_behind_far.gif (022 left | 022 right | new right).

The 022 side-step (now [Move] SideStep=1, off by default): with A or D alone the walk plays a new clip built at install time from 47's
own standing pose (tools/anm_sidestep.py: upper body square to the front, legs only there to make the engine move him
evenly), and c47turn draws the legs itself every frame: the lead foot lifts and reaches out 50 cm, then the other
lifts and closes in, never crossing, one foot always down; the steps follow how far he has really moved, so a planted
foot stays put. Speed: [Move] SideStepSpeed=110 (about 110 cm/s; Contracts' strafe was about 155). SideStep=0 gives
back Contracts' strafe. Sheets: tools/test-results/strafe/strafe_r_front_before_after.png (and strafe_l).

## 7. Seeing it yourself

| Option | What you get | Size | Status |
|---|---|---|---|
| A. **Clip export to Blender** (tools/anm_bvh.py) | Any of 47's clips as a .bvh file: open in Blender, scrub frame by frame, see every bone, put clips side by side | small (half a day) | **built** |
| B. **In-game recording to Blender** (tools/capture_bvh.py) | What the engine finally draws (blends, foot IK, head turn) for a set of moves (walk, strafes, diagonals, crouch, turning) as .bvh, to put next to the clip it came from: shows whether a problem is in the clip or in what the engine does with it | small (half a day) | **built** |
| C. **Picture sheet** (tools/bvh_sheet.py) | Any .bvh as a PNG of stick figures (side view + front view, one column a frame), no Blender needed | tiny | **built** |
| D. Slow-motion / frame-step key in the game | One key to run the game at 1/10 speed, one to step a frame, to watch 47 up close | medium (about a day: the game clock is ours already, keys + menu + tests) | proposed |
| E. Bones drawn over 47 in the game | A stick skeleton drawn on top of the model while you play | large (2-3 days: needs line drawing in the renderer, c47gfx) | proposed, only if A-C aren't enough |

### How to use A-C

All three write to tools/_tmp_bvh/ (local only: the files are game data - keep them off the internet).

1. List 47's clips in a level (the playtest copy's level has the RR_ clips):
   `python tools/anm_bvh.py "<playtest folder>\C1_HongKong\C1_4.zip" --list`
2. Export some: `python tools/anm_bvh.py "<...>\C1_4.zip" Walk_Right RR_Walk_Strafe_Right "RR_Crouch*"`
3. Record 47 in the game (one test game, about a minute): `python tools/capture_bvh.py strafe_r crouch turn --sheet`
4. Pictures without Blender: `python tools/bvh_sheet.py tools/_tmp_bvh/Walk_Right.bvh tools/_tmp_bvh/RR_Walk_Strafe_Right.bvh`
5. In Blender (free, blender.org): File > Import > Motion Capture (.bvh), set **Scale 0.01**, leave Forward -Z / Up Y;
   press Space to play, or drag the timeline frame by frame. Import two files and move one aside (G, X) to compare.

When something looks wrong, the most useful note for us is: the file name, the frame number, and the bone ("left
foot slides from frame 12 to 15", "head turns past the shoulder at frame 40").

## 8. Editing 47's animations yourself (Blender 5.2, beginner guide)

The round trip: take a clip out as a .bvh, change it in Blender, put it back into a copy of a level, play it. Nothing
you do here can break the game: only a copy (`C1_4_try.zip`) in the TEST install is changed, and one command deletes it.
Everything stays on your PC (tools/_tmp_bvh/ is never uploaded: it is game data).

### The three commands

| Step | Command |
|---|---|
| Take a clip out | `python tools\anim_try.py --export Walk_Forward` -> `tools\_tmp_bvh\Walk_Forward.bvh` |
| Put your edit in and play | `python tools\anim_try.py Walk_Forward C:\path\to\my_edit.bvh` then `tools\play.cmd C1_4_try` |
| Undo (delete the copy) | `python tools\anim_try.py --restore` |

`--list` shows what is in the copy. A second edit is added to the same copy (change several clips, then play);
`--fresh` starts the copy anew. `--level C2_1` works on another level (default C1_4, the Hong Kong street). The copy
has the RR_ clips from your Contracts, as your playtest builds do. `--as OWN_MyWalk` adds your edit as a new clip
instead of replacing one (nothing plays it until we hook it up - good for keeping versions).

### Opening a clip in Blender

1. Start Blender. On the splash screen click **General**. Press **A** (select all) and **X** > Delete: the cube,
   camera and light go (you only need the skeleton).
2. **File > Import > Motion Capture (.bvh)**, pick the .bvh. On the right of the file window, under the options:
   - **Scale: 0.01** (the game uses centimetres, Blender metres)
   - **Forward: -Z Forward, Up: Y Up** (the defaults)
   - **Rotation: Euler (Native)** (the default)
   - tick **Update Scene FPS** (the game plays 25 frames a second) and **Update Scene Duration**
   - leave **Loop** off and **Start Frame** at 1, then **Import BVH**.
3. Press **Space** to play, Space again to stop. The timeline at the bottom shows the frame; drag in it to scrub.
   Check the **End** field there (bottom right) equals the clip's frame count (the --export line printed it, e.g.
   30 for Walk_Forward); if it says 250, type the right number.
   Mouse: middle button drag = orbit the view, wheel = zoom, numpad **1** = front view, **3** = side.

### Changing a pose

- Click the skeleton, then **Ctrl+Tab** (or the mode menu at the top left: **Pose Mode**). Click a bone: it turns blue.
  The bone names (LUpperArm, RCalf, ...) show in the sidebar (**N**, tab **Bone**); section 2 lists them.
- **Rotate only**: **R**, then **X**, **Y** or **Z** for one axis, type the degrees, **Enter**. Try an axis on one frame
  first to see which way it goes (**Ctrl+Z** undoes).
- **Move only Bip01** (the hips) with **G**: moving any other bone is ignored (the bone lengths are fixed in the game).
- Every frame of the clip is already a keyframe. After you change a pose, press **I** (Insert Keyframe) with the mouse
  over the 3D view, or the change is lost when you go to another frame. (Or switch on Auto Keying: the round record
  button in the timeline.)

### Changing a bone over the WHOLE clip (the usual way)

Changing every frame by hand is slow. Instead move the bone's whole curve:
1. Turn the timeline into a **Graph Editor**: hover it, **Shift+F6**, or its editor-type menu (top left) > Graph Editor.
   Drag its top edge up to make it bigger.
2. In the list on the left, open the armature > the bone (e.g. Bip01) and click ONE curve (e.g. **X Location**);
   hover the graph and press **Home** to see it all.
3. Hover the graph, **A** (all its keys), **G**, **Y**, type the amount (e.g. **-0.04**), **Enter**: the whole curve
   moves - the change is the same on every frame and the loop stays seamless.

### Keep it working in the game

- **25 frames a second.** A clip that is 30 frames long lasts 1.16 s. You may make it longer or shorter (the distance
  it moves 47 is spread over the new length).
- **Loops: the first frame and the last frame must be the same pose** (walks, runs, idles - the game jumps from the
  last frame back to the first). Changing a whole curve (above) keeps that. If you change one frame near the start,
  copy the pose to the end: on frame 1 select the bones, **Ctrl+C**; on the last frame **Ctrl+V**, **I**.
  anim_try warns when a loop no longer closes.
- Don't rename or delete bones, don't add any.

### Saving it back

**File > Export > Motion Capture (.bvh)**:
- **Scale: 100** (back to centimetres)
- **Rotation: Euler (Native)**
- **Start Frame 1, End Frame** = the clip's last frame (e.g. 30) - if you leave Blender's 250, the extra frames are
  dropped for you when they only hold the last pose
- leave **Root Translation Only** and **Sort Children By Name** off. Save anywhere, any name, then the anim_try
  command above with the clip's name.

Checked with Blender 5.2.1 itself (tools/tests/test_bvh_roundtrip.py, headless): six clips through Blender's import
and export with exactly these settings come back unchanged (0.000 deg, 0.000 cm).

### First exercise: lower the side-step (hip drop)

The side-step (owner 023) is RR_SideStep_Right / RR_SideStep_Left. Its LEGS are drawn by the mod while he side-steps
(Blender can't change them: the game's own leg logic can't play a side-step, so c47turn solves the legs every frame),
but the hips come from the clip - and the legs follow them: lower hips = bent knees, by themselves.
1. `python tools\anim_try.py --export RR_SideStep_Right` and import it (above).
2. Pose Mode, Graph Editor, Bip01 > **X Location** (for Bip01, X is up/down), **A**, **G**, **Y**, **-0.04**, **Enter**:
   4 cm lower on every frame.
3. Export (Scale 100, End Frame 16), then `python tools\anim_try.py RR_SideStep_Right <your file>` and
   `tools\play.cmd C1_4_try`. Hold **D**: he side-steps lower, knees bent. Do the same for RR_SideStep_Left (A).
4. Not right? `python tools\anim_try.py --restore` and try again.

Next ones to try: raise the left arm in Walk_Forward (LUpperArm: rotate about Z on frame 1 to find the direction,
Ctrl+Z, then move its whole **Z Euler Rotation** curve; watch the arm while you drag instead of typing a number, the
graph's rotation scale may count in radians), or a small up-down bob in the side-step (Bip01 X Location: move only
some keys). Our own check of the arm edit, in the game: tools/test-results/anim_try/walk_forward_armup_before_after.png.
