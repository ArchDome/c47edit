# fp-snap: the first-person eye jumps when looking down (playtest 042 "jitter"), 2026-12-24

**Not confirmed:** that these jumps are what the owner saw as "jitter". They are real, measured defects in the shipped
settings and one of them is big (62 cm), but the owner has not said when the jitter happens (looking down? walking? all the time?).

## What was wrong (all in first_person.rs, FirstPersonAnchor=0 as shipped)
Measured with tools/tests/test_fp_look_snap.py: C1_4 street, lockstep at 165 fps, eye every frame, no screenshots.
Results are in "Proof" below.
1. **Release in one frame.** fp_down_pin eased onto the point on 47 and let go of it at once: 0.9-2.4 cm with empty hands
   (the stock eye sways ~2 cm while 47 breathes, so the two points are never quite equal), 4.5 cm with the gun.
2. **No hysteresis:** each crossing of 30 deg down gave one such jump.
3. **Walking:** the pin's point is 60 cm ahead of the stock camera's then. Looking down past 30 deg while walking threw the eye
   60 cm forward in 150 ms, and it never let go (the two points can't come within 5 cm).
4. **Starting to walk while pinned: 62 cm in one frame.** 47's logic position (hero+0x8e8) leaps ~62 cm ahead of his drawn body
   in one frame when the walk clip starts; his geometry node ([hero+0x44]+8) does not. (No jump was seen when he stops.)
   fp_follow_cam took an offset jump > 60 cm for a teleport and snapped. Seen at the one walk start per run, looking down 45 deg.
   Because of 3 the pin can stay on after looking up again, so later walk starts may have done it too (from the code, not measured).
   The same code runs with FirstPersonAnchor=1 (an option, not shipped).
5. **After a lean** the anchor let go 2 s later, 9 cm off, in one frame. (47's own position stays 9 cm off his body after a lean,
   so the 5 cm test never passed and the 2 s limit ended it. The old pin hid it when it was stuck on.)

## Fix
- `fp_eye_blend` replaces fp_down_pin and the lean branch: one blend between the stock eye and the anchor, two low-pass stages of
  110 ms game time, both ways. On at 30 deg, off below 25. Never while 47 walks (node > 40 cm/s, stops < 20). Off when the stock
  point is back within 5 cm of the anchor, or of where it was when the pin took hold (gun in hand: 8 cm apart anyway).
  A lean is still at once on, and eases off after at most 2 s. The wall ray's start moves over with the blend.
- `fp_follow_cam`: only a jump of the geometry node is a teleport. A leap of the logic position alone goes through the filter,
  and with FirstPersonAnchor=0 it is left out for 700 ms.
- Test exports: c47menu_fp_pin has two more numbers (the gap), new c47menu_fp_back(cm). No defaults changed.

## Proof (worst movement of the eye in one frame, cm; walking itself is 0.94)
| phase | old plugin, Back 0 / 15 | fixed, Back 0 / 15 |
|---|---|---|
| standing, empty hands | 2.2 / 2.3 (a jump at every crossing of 30 deg) | 0.24 / 0.36 |
| walking, empty hands | 2.7 / 2.7, never lets go | 0.33 / 0.31 |
| standing, gun | 5.0 / 5.0 | 0.32 / 0.33 |
| walking, gun | 1.7 / 1.7, never lets go | 0.41 / 0.40 |
| start + stop walking looking down, gun (eye's own movement) | 62.2 / 62.2 | 1.85 / 1.67 |
| 2 s after a lean | 9.0 (Back 0, measured with FirstPersonDownPin=0) | 0.21 / 0.22 |
- `python tools/tests/run_all.py test_fp_look_snap`: PASS on the PC. `--asi <old c47menu.asi>`: FAIL at 0 and at 15.
- Limits: 1.0 cm a frame (2.0 for start + stop), 0.8 cm change from one frame to the next. The second was 0.5 at first; raised
  because the game's own camera reaches 0.6 (below), well under the smallest defect.
- Existing tests: 11 of 11 fp_* / first_person_* passed before and after; test_lean, test_lean_wall_shot and test_signatures pass after.
- FirstPersonDownPin=0 (the MUTATE entry): FAIL ("held": the look-down fix must still take hold while he stands).
- FirstPersonAnchor=1 (option): test_fp_jitter as before, walking 0.092 / running 0.043 speed rel sd.
- The first, longer version of the new test ran into the laptop lane's 270 s limit. It is ~40 % shorter now but has only run on the PC.

## Checked in the same runs
FirstPersonBack 0 and 15 behave the same: it is not a cause of the jumps, only of a different eye distance (15 cm).
What is left: walking with the gun and running into the down limit, the game's own camera stops its slide in one frame (0.6 cm;
the same with FirstPersonDownPin=0).
Running, stairs, ladder, sneak and wire: next section. Turning while looking down: test_fp_lookdown_yaw, standing only.

## Second round: running, stairs, sneak, ladder, wire (tools/tests/test_fp_move_snap.py)
Per frame at 165 fps: the eye, and the game's own camera point before our offsets (new export c47menu_fp_stock). "Added" = the
difference, what the mod does. First number: largest movement in a frame; second: its largest change from a frame to the next (cm).
| phase (starts and stops included) | added | game's own camera |
|---|---|---|
| run | 0.00 / 0.00 | 3.64 / 3.11 |
| run, looking 45 down from the start | 0.44 / 0.26 | 3.63 / 3.15 |
| run, look down and up on the way | 0.00 / 0.00 | 3.99 / 3.12 |
| stairs down / up, walking | 0.00 / 0.00, 0.35 / 0.06 | 1.56 / 0.86, 1.03 / 0.78 |
| stairs down / up, looking 45 down | 0.48 / 0.44, 0.46 / 0.44 | 0.95 / 0.79, 0.94 / 0.77 |
| stairs down, running | 0.28 / 0.04 | 4.51 / 3.11 |
| sneak, level + 45 down | 0.44 / 0.48 | 0.61 / 0.72 |
| ladder bit | **1.31 / 1.19** | 0.04 / 0.03 |
| fibre wire held ready, standing | **1.67 / 1.67** | 0.03 / 0.00 |
| fibre wire, walking, 45 down | **1.71 / 1.67** | 0.94 / 0.71 |
- Smooth everywhere except the ladder and the wire: both eased with one 120 ms stage, which sets off at full speed (a kick in the
  first frame, not a leap to a new place). Now two stages of 60 ms (`ease2`), in first_person.rs and fp_hands.rs fh_eye.
- After: ladder 0.95 / 0.21, wire 1.33 / 0.29, wire walking 1.43 / 0.29; the other phases as above.
- FirstPersonAnchor=1 (option), start and stop: walk 1.04 / 0.16, run 1.41 / 0.25, walk looking 45 down 1.04 / 0.44: eased, no
  jump. Only measured on the fixed plugin; the 62 cm of the old one was seen with Anchor 0.
- `python tools/tests/run_all.py test_fp_move_snap test_fp_look_snap test_fp_wire_view test_fp_third`: 4 of 4 PASS;
  test_fp_move_snap took 167 s on the laptop. Before ease2 its ladder and both wire phases FAIL (1.19 / 1.67 / 1.67 against 0.8).
  (Run with --stale-ok: the plugin was rebuilt, the test install's inis and levels were not and did not change.)
- The biggest change of speed left is the game's own: its camera stops within one frame when 47 stops running (3.1 cm).
  Not touched: that is the stock camera 006 shipped with. If the owner says the jitter comes when he stops running, look there.
- The ladder is the state bit set by the test, not a real climb.

## Proposal (not done): carry the owner's own ini edits into a new playtest
make_playtest.py saves a changed plugin ini as scripts\*.ini.yours and starts the new playtest on defaults, so 042 ran with
FirstPersonBack 0 instead of 15. Applying the old file whole is wrong: 042's differences are mostly changed defaults
(RegenNormal, Kill=30, JumpKey=164 against the old FastForwardKey=164). Suggestion:
- an owner edit = a key whose value in the old playtest's ini differs from the ini that build installed (build/playtest_inis has
  those copies, PREV_BUILD);
- carry only those keys, only when the key still exists in the new ini and its default is unchanged;
- list them in PLAYTEST NOTES.txt ("kept from you: FirstPersonBack=15"), keep .ini.yours as it is;
- for a key that several playtests carried, the comparison must be with the default, not with the last carried value.
