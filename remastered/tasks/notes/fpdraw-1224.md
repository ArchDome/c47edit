# First person: weapon draw and recoil (branch fpdraw-1224, 2026-12-24)

Tests: tests/test_fp_draw.py (`--old` = without the raise, must fail; `--asi FILE` = with another build), tests/test_recoil.py (both views).

## The draw (FIXES: "first person: drawing a weapon is instant; play the full draw then aim, seen up close")
- **What happened before** (silenced Beretta, 60 fps): the hands stay empty for 14 frames after the pick (the engine moves the
  arm with nothing in it, action 0x20000, 0xfd9dbf0). Then the gun is at the hip, out of view, and ONE frame later at the aim
  place: 76 cm in one frame (MP5 40 cm). Putting it away took 25 frames: the arm swung through the eye and the Beretta
  flashed back into view just before it was gone.
- **Now:** the gun comes up from under the picture in 0.35 s and sinks out of it in about 0.2 s when Q is pressed. It is never
  bigger on screen than in the aim pose with the view level (1.22 times at 57 degrees up).
- **How:** the engine's pose function (vfunc 0x67c = 0xfda27c0) makes the clip's pose and the aim pose and blends them as its
  last step through vfunc 0x554(saved pose, f64 1 - aim weight), call at 0xfda3468. fp_hands.rs wraps slot 0x554: after the
  blend both arms are turned down, rigid, from the collarbones (bones 7 and 14), by up to 45 degrees about a point 25 cm
  under the middle of the shoulders. With the view level the gun then only moves away from the eye. Only the drawn pose changes.
- **When 47 can shoot is the same**, to the frame. Pressing fire finishes the raise in 0.05 s.
- **Q does two things:** 0x8000 puts a pistol or SMG away, 0x100000 moves a rifle to his left hand. Both sink now.
- **Dead ends:** (1) Stretching the engine's own aim timer (hero+0x414 length, +0x41c start) moves the first shot, because the
  shot waits for that timer (callback +0x424): Beretta 0.03 s later, MP5 0.10 s earlier. (2) Blending from the hip pose
  (67ad3c1f) takes the gun past the eye: 2.6 times its size. (3) Turning about the shoulders themselves: 1.33 times at
  39 degrees up.
- **Not built:** the "full draw" clip itself up close. The gun is not in the hand during the engine's pull clip (first 14
  frames), and 47's arm is outside the view then. What is there now is a raise, not the whole reach to the holster.
- Seen, not changed: in the aim pose the Uzi and the AK47 cover the middle of the picture with 47's left sleeve, the
  crosshair too (the same with the switch off).
- Seen, not changed: fire pressed while the hands are still empty and then HELD never shoots (with and without the raise): the
  latch byte hero+0x2f7f is set by a press with empty hands and only a release clears it.
- Switch: features.ini `first_person_draw`, ini `[Menu] FirstPersonDraw=350` (ms, 0 = nothing wrapped).

## Recoil, first person (feature `recoil`, still off)
- The kick is by the kind of gun now (recoil.rs table, the same as third person) and goes a little left or right as well.
  Up goes into the view's pitch base, sideways into the mouse-x count (sysinterface+0xa95), so 47 turns with it and the
  player pulls it back with the mouse. c47menu_recoil: [0] kicks, [1] up, [2] side, [3] group, [4] sum of side, [5] turned.

## Trap for tests
- test_fp_draw plays about 5 minutes of game for its three guns; on the laptop it was cut at 270 s (a timeout, no failed check).
- The hidden game window is 640x480 on some runs and 800x600 on others. A click that is not at its middle turns the view, so a
  test must read the window's size first (test_fp_draw crashed on that once, 11:14).
- C1_2's car scene starts at 27 s and locks the item menu (an empty bar, `min()` error in test_quick_items.to_row).
  A test that picks items for longer than that belongs in C1_4.
