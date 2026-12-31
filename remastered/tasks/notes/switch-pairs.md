# Switch pairs: what one switch also switches (test_switch_pairs_static, branch switch-pairs)

Each finding is written as a player sees it with ONE switch changed. Worst first. Paths are relative to the repo
(J:/GameDev/C47-wt/a3-q1, branch switch-pairs off ca1de960d). RED means the test fails on it; ALLOWED means it is on
tools/tests/switch_pairs_allow.txt with a reason.

## RED

1. **Turn elevator_body_ride off (the default) and loaded bodies stand up.** (cross, the 12-31 fault; cure: A2's
   a2-keep-split, build 10)
   - build_mod writes c47turn.ini [Physics] `KeepMoved=` from elevator_body_ride: tools/build_mod.py:2090. The switch
     is `no` in mod/features.ini:540, so every player has KeepMoved=0.
   - KeepMoved's reader: plugins/c47turn/src/lib.rs:1870 (RD_KEEP). Its doc, lib.rs:1462-1466, says it serves "c47menu
     elevator.rs: the lift's carry ...; **a load's saved pose**". rd_put_back, lib.rs:1520-1541, keeps a set particle
     and re-bases its previous position only with RD_KEEP.
   - The saved pose belongs to [Saves] SavesRagdollPose (always 1: tools/build_mod.py:2758; plugins/c47menu/src/saves.rs:363,
     plugins/c47menu/src/ragdoll_pose.rs:1). No switch of its own, so nobody sees that the lift switch turns it off.
   - The allow file must never hold this pair: the test fails if it does.

2. **Turn steady_turn off and the F3 free camera no longer comes behind 47 when he shoots (aim_lock_camera), and the
   controller follow camera (pad_follow_cam) does nothing.** (sister b1)
   - c47turn.ini is written only inside `if on("steady_turn"):` (tools/build_mod.py:1949), so every key in it needs
     steady_turn: AimLockCamera (build_mod.py:2086), PadFollow (build_mod.py:2087). steady_turn removes the whole
     c47turn plugin: the unlocked camera's orbit (plugins/c47turn/src/camera.rs reads c47menu_cam), ragdoll timing,
     body stacking, KeepMoved all go with it.
   - aim_lock_camera's note (mod/features.ini:1304) and its installer sentence (tools/installer/c47rr_labels.py:31) do not
     name steady_turn; neither do pad_follow_cam's (features.ini:1285, c47rr_labels.py:37). body_stack and body_nudge
     DO say "Needs steady_turn" (features.ini:1068, 1070): the same note is missing on these two.
   - steady_turn's own installer sentence (c47rr_labels.py:22) talks only of turning and the run key.

3. **As shipped, paper_fade (yes) does nothing: newspaper is no.** (sister b2)
   - mod/features.ini:378 paper_fade = yes; features.ini:361 newspaper = no; hideout_between = no (features.ini:834). The
     note says "Needs newspaper"; every page needs NP_ON (plugins/c47menu/src/paper.rs:476, 759, 796; read at
     plugins/c47menu/src/lib.rs:987).
   - The installer sentence (tools/installer/c47rr_labels.py:164) does not say it needs the newspaper.

4. **Turn graphics_menu off and Softer light on people, Shadows under people and Smooth all textures do nothing.**
   (sister b1; all three are `no` by default, experimental)
   - c47gfx.ini is written only inside `if on("graphics_menu"):` (tools/build_mod.py:2096): CharLight / CharAmbient
     (build_mod.py:2208), ShadowVolume and BetterDepth, TextureFilterAll (build_mod.py:2201).
   - Notes mod/features.ini:943, 1333, 1335 and installer sentences c47rr_labels.py:322, 323, 320 do not name
     graphics_menu ("Options > Graphics tells the truth"). graphics_menu also carries the post FX, focus fix and HD textures.

## ALLOWED (read at the code, a reason on each line of tools/tests/switch_pairs_allow.txt)

5. **died_page (yes) does nothing without epilogue (no).** Known: features.ini:879 says "Needs epilogue", the installer
   (c47rr_labels.py:177) does not. A2 cures it in a2-seams.
6. **Turn item_wheel on and the controller's LB opens the item wheel even with weapon_wheel off.** item_wheel.rs:137 sets
   WW_ON; pad_game.rs:120 reads IW_ON. Its features.ini note (features.ini:617) says so.
7. **Turn first_person_draw off and the view-model slot is still hooked when first_person_reload_view is on.**
   fp_hands.rs:232 fh_draw_init installs for either switch; each keeps its own behaviour.
8. Lift moving refuses saves (elevator.rs:107 el_moving, asked by saves.rs): the lift feature's own rule, in its note.
9. save_safe's ss_on() is asked by profiles.rs (safe_save.rs:67): save_safe's own way of writing Hitman.sav.
10. mouse_keys / fast_forward rows: comments in camera.rs:8-13 and ffwd.rs:18-23 name other features' files; the keys
    they write are only key bindings, read by nobody else.
11. laptop_space -> laptop_space_hint: the note's "only with laptop_space_hint" is about the hint line, not the feature.

## What the test covers and does not

- Covered: every `.write` into scripts\c47*.ini in tools/build_mod.py (912 keys in 5 files, 157 switches), with their
  switches through `%` formats, `if`s, `.replace` tokens and the ini_text helpers; 909 keys with plugin readers.
- Ownership is read from comments, file names and features.ini notes. A reader whose comments name nothing (no
  switch, file, key or phrase from the PHRASES table) is not judged: a shared key with an uncommented second use is
  missed. The KeepMoved row hangs on the doc's words "a load's saved pose" (PHRASES).
- Script parts (level and script patches, ~200 `if`s with switches) are listed (`--list`) but not judged: no game script
  has an ini read call (the rr_*.py parts hand values to the plugins through scene ints, e.g. rr_training_tips'
  RR_TipsLevel). Readers are only the plugins' b"Key\0" reads; script parts were not judged for cross effects.
- Inertness is judged from build_mod (every key needs B, the file's gate, missed()) and from the notes' "needs". A
  switch that is inert only because of how its code runs (died_page) is seen only when a note says "needs".
