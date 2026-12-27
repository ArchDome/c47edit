# q60-take-menu: test_take_menu_lock fails (menu entry '', 47 walks 216 cm), branch q60-take-menu

## Findings (12-23)
- Not head-pitch: HeadPitch=0 fails identically on e21467d9, and 8470e0ed (no head-pitch) fails with the same
  numbers. history.jsonl: it already failed 12-22 04:04 / 15:16 and 12-23 08:17.
- It depends on the desktop's DPI scale. Game windows read 800x600 in the failing runs (the owner's 125 % desktop:
  a 640x480 game seen from a DPI-aware thread) and 640x480 in the passing ones (~10:50 on: 100 %). Windows scales
  posted mouse lParams into the unaware game's coordinates, so every g.turn() is 0.8x at 125 %.
- setup() (test_hold_context) turns 47 onto the body with mouse moves. With c47turn's HeadFollow the body only
  follows the camera past 40 deg, in 16 deg heading steps (probe: -80 -72 -56 -40 -24). At 100 % it ends 3.3 deg
  off (just over its 3 deg goal; the last 57 loops only drift the camera), at 125 % it ended 24 - 32 deg off
  ("47 heading -0.4 -> 8.0" against -24): the camera ray, once align_camera put it on 47, missed the body.
- Not the clicks: the menu opened at (256, 192) (where 125 % lands the test's (320, 240)) works the same.
- The menu itself is fine: opened, "Cancel" / "Take clothes (T)", the wheel toggles them.

## Fix
- Antigravity's static read (via the coordinator): HeadFollow's CATCH latch (camera.rs: past 40 deg the body turns at
  BodyTurnSpeed until within 3 deg of the camera) is still on when setup() stops (its goal is the BODY within 3 deg
  of the corpse), so the body keeps turning toward the camera through align_camera ('47 heading -0.4 -> 8.0').
  DPI makes setup()'s swings bigger. A first fix set 47's matrix onto the corpse (vfunc 0x5a0) - dropped untested:
  a latched CATCH would turn him straight back toward the camera.
- test_take_menu_lock aim_camera() (replaces Q14's align_camera): wait until 47's heading holds still (latch off),
  turn the CAMERA onto the bearing 47 -> corpse (the menu picks along the camera ray) with a gain measured from each
  move (any DPI), settle, repeat if that set the body turning. setup() returns (body, off); its other users ignore it.

## Proof (12-23 12:03-12:51, desktop back at 125 %: game windows 800x600)
- Before (main's test): menu / t / held FAIL - 47 heading -0.4 -> 8.0, entry '', outfit stays Hero.
- Note: the DPI story is not clean - main's test with every turn scaled a further 0.8 PASSED once at 125 %
  (16.6 -> -0.4 deg, heading -24.4); setup()'s end state swings with the mouse scale (chaotic), not one way.
- After (aim_camera), at 1.0 and with every g.turn x 0.8 (scratchpad tml_scaled.py): the camera ends within 0.6 deg
  of the corpse in every run (33.0 -> -0.6 with 47 32.7 deg off it; 12.9 -> 0.1), the outfit changes in ALL four modes.
  menu PASS x2, holde PASS x2.
- t and held still FAIL, for test timing, not the aim (they never got this far since 12-22 at least; run_all runs
  only `menu`): t presses T, waits 1.2 s (wall) before the trace and forward, so its "4 s" sample is ~5.2 s into the
  change - past DisguiseHold 50 % (4.76 s), where moving is allowed: 0 cm after 1 s, 110 - 183 cm after 4 s.
  held: 47 walks 83 - 87 cm in the frames between forward and the pick, then is held (87 cm all along) - the test
  measures from before forward. menu passes the 4 s sample at ~4.6 s: 0.16 s of margin.
- mutate.py take_menu_lock: proven (baseline PASS 259 s; DisguiseNoSkip=0 red by verdict 638 s).
- lint_tests: no findings for these tests. run_all take_menu_lock: PASS 2 of 2 (121 s, 102 s; 13:00).
- Follow-ups: (1) t / held timing (measure the hold from the change's start in game time; held from the pick);
  (2) test_take_clothes / test_fov / test_hud_toggle / test_rating_stats share setup(); any with c47turn may hit
  the same catch latch.
