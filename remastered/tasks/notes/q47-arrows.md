# Q47: detection arrows aim at the watcher on screen, and go once he has spotted 47

Owner, playtest 041: "The detection arrows aren't quite pointing exactly at the person when I look at the screen, the aim
is close but usually a little off. Make sure its pointing to the character relative to the screen position ... Once
detection happens, these arrows should go away too, unless its a new person that hasn't spotted 47 yet."

## Cause
meter.rs (playtest 038 arrows) set each arrow's angle with `sus_bearing(hero, x.pos)`: the watcher's bearing from
47's FACING. The arrows sit round the screen centre, so they are right only when the camera is straight behind 47. Any
free-look turn, or the follow camera lagging behind his turn, put them off by that much. Full watchers kept a solid red
arrow.

## Fix (plugins/c47menu)
- playtest.rs `pt_screen_dir(p, vw, vh)`: the point in camera space from `c47menu_fpview` (right row . d, up row . d),
  with the x part scaled by `pt_px_ratio` (the frame's glFrustum: (vw / r) / (vh / t), or 1 with no frustum). This is
  `project()` without the divide by depth, so a watcher behind the camera still gives his side (left / right / below)
  and isn't mirrored.
- meter.rs: angle = atan2(dx, dy), clockwise from screen-up, at the watcher's chest (pos + 120 cm). It falls back to
  `sus_bearing` only with no camera yet. A watcher with `full` set gets no arrow; his `full` clears after
  `full_hold` s without sight, so a watcher who has lost 47 and starts again gets one.
- Test export `c47menu_arrows[32]`: [0] count; per arrow i: [1+3i] the watcher's tlo, [2+3i] the angle x10, [3+3i] fill
  x1000; [31] the pixel ratio x10000.
- `[Menu] DetectionArrows=2`: the old 038 arrows (47's facing, full watchers kept). It exists for mutate.py only and is
  not in build_mod.

## Test
tools/tests/test_detection_arrows.py runs in C4_1 with c47menu + c47turn. The camera turns round 47 while his input is
off. Each frame, the test checks A's arrow against the projected direction it computes itself from fpview. It also
checks that A has no arrow once he is full, and that a new watcher B has one.

## Results
- test_detection_arrows (headless, C4_1): PASS. Before the turn the arrow read 51.5 deg against 51.8 expected. The
  camera then turned -142 deg round 47 (47 +0.0 deg). A's arrow was checked in 89 frames: worst error 0.4 deg, and 88 of
  those frames were 20 deg or more from the start (the arrow reached about -88 deg, left, as A went behind the camera).
  Once A was full he had no arrow in 31 of 31 frames. B (another ColumbianSoldier_01, a different object, > 25 m away)
  had his arrow in 15 of 15 frames, and A had none.
- mutate.py detection_arrows: proven. The baseline passes. Under DetectionArrows=2 (the old arrows) all three checks
  are red: worst error 90.4 deg, A's arrow 31/31 frames while full, and A's arrow in 15/15 frames next to B's.
- lint_plugins clean; lint_tests: 0 unexplained findings, including the fixed test_jungle_spot_range docstring.
- Not checked: the angle against a real screenshot. The test uses the same projection math as the plugin; the camera's
  right row is screen-right as cursor_aim.rs and the markers already rely on.

# Q47b: a watcher behind the camera never points up

Review (Antigravity, checked by the coordinator): `pt_screen_dir` returned (right . d, up . d) with no depth. So a
watcher behind the camera but above its level (up . d > 0) got an arrow pointing UP, as if he were ahead. Cases: a
standing guard behind a crouched 47, one uphill or on a balcony behind him, or the camera pitched up.

## Fix
- `pt_screen_dir`: when forward . d <= 0, dy = -(|up . d| + |forward . d|). Directly behind points straight down, and
  behind-left or behind-right points down-left or down-right.
- `[Menu] DetectionArrows=3` gives the first Q47 version, without the fold. It is for mutate.py only.

## Test (test_detection_arrows, item 4)
After item 3, still during B's fill: first person (F1), the mouse turns 47 until B is behind, then looks up. The test's
StillPercent=40 slows the fill so the turns have time.

## Results
- test_detection_arrows PASS. Items 1-3 as before (worst 0.4 deg). Item 4: B was behind and above the camera in 66
  frames (forward . d about -1000..-1300, up . d about +115), with 0 arrows in the top half (-146 .. 179 deg). Worst error
  0.2 deg over 66 frames.
- test_suspicion needle: PASS, after a spec update to that test. It failed on main after Q47: at facing 270 the watcher's
  meter is full (1000), and the owner's rule removes his arrow, but the test wanted one. It now wants no arrow for the
  full TOP watcher (his object not in c47menu_arrows) and keeps "at least one arrow" plus the screen-side check below
  full. Its MUTATE DetectionArrows=0 still turns facings 0/90/180 red. The full test_suspicion mutate was not re-run.
