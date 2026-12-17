# Cross-fading 47's locomotion clips (research, 2026-12-11, branch re-anim-blend)

## Summary for the owner
- **The game already cross-fades.** Our slot swaps (W -> W+A puts a different Contracts clip in the same slot) trigger the
  engine's own fade, because the engine fades whenever the clip it is playing changes - it does not matter which slot
  the new clip sits in. I measured it in the real game (30 fps lockstep, every bone, W -> W+A, W -> A, W -> S, W+A -> W,
  W -> stop, stop -> W, Ctrl+W -> Ctrl+W+A, W -> Ctrl): on the frame of the key change the biggest single-bone turn is
  2-12 degrees, LESS than during a normal steady walk (a walking foot turns up to ~21 degrees between two frames).
  The hips travel eases up from 0 over about 12 frames (0.4 s) instead of jumping. There is no one-frame snap to
  remove. (This agrees with tasks/notes/contracts-walk.md 5c; the "playtest 020: snaps like the original" remark has no
  measurement behind it.)
- **So I would NOT build a new blend yet.** A 0.2 s pose lerp of our own was already tried in 5c and changed nothing
  measurable. If you still SEE a pop, it is something else (candidates below); the cheapest next step is a short
  F12 snapshot / video with the moment named (keys pressed, which clip) - then probe exactly that.
- If after that a blend is wanted: the cheapest "more blend" is turning the engine's own fade speed knob (no new
  pose code): about 0.5 agent-hours. A full own blender: 1.5-2.5 agent-hours (see section 3).

## 1. What the engine has (HitmanDlc.dlc, preferred base 0xfcc0000; read from the decompile, partly confirmed by probe)
- Picker 0xfdeae00 chooses ONE slot pointer per frame into hero+0x945 (no weights), from the input bits [hero+0x3034].
  c47turn swaps the slot's clip handle (dword at the slot) before it (walk_clips / run_clips / sneak_pick, lib.rs).
- Anim update FUN_0fde2cf0 (hero vtable +0x850) holds the fade machinery:
  - hero+0x2e45 = identity of the clip played last frame. The probe shows it changes exactly when the clip in the slot
    changes (Walk_Forward 0x..58c -> RR_Walk_Fwd45_Left 0x..264 at the key change), also for our same-slot handle swaps.
  - hero+0x2e8d = a saved copy of the final pose (29 bones x 0x30 bytes: 3 pos floats + 3x3 rotation... as 12 floats)
    taken at the end of the update (vfunc 0x550 = FUN_0fdb6990 copy). hero+0x2ec1 = per-bone timestamp array.
  - On a clip change it sets the timestamps, plays the new clip (vfunc 0x560 = FUN_0fdb6800, immediate), then per bone
    lerps (FUN_0fe78230 = 3x3 rotation lerp, FUN_0fe77840 = vector lerp) between new pose and saved pose with weight
    1 - (now - t_bone) * S. S = 1.0; x4 when hero flag 0x10000 (set by the picker for run starts / external moves);
    x0.25 when sneaking (flag 0x40000) and x0.5 when dragging (0x200000) (constants 0xfeb1878 = 0.25, 0xfeb0a10 = 0.5).
  - Not fully decoded: the time unit of the clock (g_pSysInterface+0x37c5), exactly which bones get timestamps (vfunc
    0x4dc = "bone is driven by another layer"), and the loop only seems to advance its buffer pointers when a bone is
    still fading. The measured fade is ~12 frames at walking speed.
- Root motion is NOT faded: the move vector comes from the new slot's +0x1c speed at once (visible as hips travel 0.00 at
  the switch frame, then ramping - the ramp is the pose fade, travel itself follows the new clip).

## 2. Probe (tools/probe_blend_snap.py, committed; throwaway)
Game rows per frame: all 29 bone local rotations from the final pose array, max over bones of the angle between frame i-1
and i. 30 fps lockstep, muted, mouse posted only. Frame 45 = key change. Steady W = baseline (mean 10 deg, max ~21).
| change | max bone step at/after the change | note |
|---|---|---|
| W -> W+A (swap RR_Walk_Fwd45_Left in) | 12.0 on switch frame, then 3-8, max 15.6 | hips 0.0 -> 0.1 -> ... eases |
| W -> S (RR_Walk_Backward) | 3.0 then <=13.6 | |
| W+A -> W | 7.8 then <=16.5 | |
| W -> A | <=13.5 | |
| W -> release | 3.4 then <=9.9 | Std_Pose |
| stand -> W | 2.4 then <=16.5 | |
| Ctrl+W -> Ctrl+W+A | <=24.2 (steady crouch max itself 58 deg) | |
| W -> Ctrl | <=25.5 | |
| W -> Run | up to 51 deg at frames 52-55 | NOT at the switch: the run's own leg swing (4x fade); not a snap |
Run it: `python tools/probe_blend_snap.py --only "W>WA,W>S"` (quote the > ! ; ~2 min per 4-5 phases; `--stock`
without the plugins; rows in tools/test-results/probe_blend_snap/rows.pkl; `--from` re-prints).
Measure of a snap for a future gate: frame of the key change max-bone-step > 1.5 x steady max, or hips travel jumping
in one frame. Today none do. Screenshots must not be taken near the switch (contracts-walk 5c: a shot makes one step
87 ms).

## 3. If the engine's fade is not enough: how to add one (not built)
Hook: the same place c47turn head_pose already runs (after the animation, before the body is drawn, rd_tail / deform hook,
lib.rs head_install 0xfdb4520): keep the last drawn 29-bone pose; when the clip identity (hero+0x2e45 or the slot handle)
changes, for T = 0.15-0.25 s of game time lerp each bone rotation (slerp, or the engine's 3x3 lerp + renormalize) from the
saved pose to the engine's pose; Bip01 position lerp too. 5c tried exactly this: ~1 frame difference.
Risks: (1) it stacks on the engine's own fade, so the blend gets slower/softer, delays the start of a turn;
(2) foot sliding - the legs are IK-planted and the root motion is already the new clip's, so lerped legs drift from
planted feet; skip the lerp on the foot/calf/thigh bones or end it when a foot plants; (3) head follow (head_fix) writes
bone 6 after the animation: blend before it, never into the head; (4) ragdoll / death / cutscene (scripted bodies,
other vtables) and first person: only for hero vtable 0xfec9eb4 and not while dead, in a cutscene or first-person camera
(c47menu first_person.rs hides the body); (5) rebased HitmanDlc: use rb() on every address; (6) sidestep.rs already draws
legs itself with its own weight W: keep out of it.
Sizes (agent hours): speed knob (change S scale per mode via a code patch at the 1.0 constant, 0xfeb0ad0 is shared: patch
the load, not the constant) + test: 0.5-1; own pose blend as above with the walk feet-slide test: 1.5-2.5; a proper per-slot
weighted blend (two clips played at once, blend weight): not possible without reworking the picker: 2+ days, not advised.

## 4. What the owner may still be seeing (to check, in order)
1. Fade length: ~0.4 s walking looks like a "slide" not a snap; sneak is x0.25 slower, run starts x4 faster (0.1 s).
   Easy to tune (section 3 knob).
2. Root motion/travel changes direction at once while legs fade: looks like skating for 0.4 s.
3. Body turning to the camera (free look, camera.rs) - a yaw step, not a pose blend.
4. Leg IK foot release (movement-020 "IK snap stays OPEN"): a foot snaps when its plant ends, not at a key change.
5. Crouch/sneak toggles: sneak_pick / crouch_slots write handle + data on the same frame; fade there is x0.25.
Next step: ask the owner for a clip (F12 + the key sequence) of the pop; probe that moment.
