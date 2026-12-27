# q60b-take-timing: Q60 follow-ups (coordinator 12-23 13:1x), branch q60b-take-timing from main baff3435

## (1) take_menu_lock t / held / menu re-timed from the change's start (game time)
- Samples at 1 s and min(4.0, hold - 0.5) s of GAME time after c47turn_disguise [0] (changes started) ticks; 47's
  position taken there. hold = clip length ([5], ms) x 0.5 (DisguiseHold 50) = 4.76 s. The test now also fails if
  no change started.
- Was: t waited 1.2 s wall-clock before the trace / forward -> its "4 s" sample ~5.2 s into the change (past the
  hold): 110 - 183 cm. held measured from before forward: 83 - 87 cm walked before the pick. menu's 4 s sample
  sat ~4.6 s in (0.16 s margin).
- Results 12-23 13:4x-14:02 (desktop 125 %): menu PASS, t PASS, held PASS - each 0 cm at 1 s and 4.0 s, outfit
  Hero -> RedDragonMember. holde: not run - it was still waiting for a game slot when the reboot notice came; stopped (no game started).

## (2) the other setup() users: no catch latch
- test_take_clothes (setup()), test_fov / test_hud_toggle / test_rating_stats (only wall()) load c47menu only - no
  c47turn, so no HeadFollow / catch; the mouse turns the body directly. No change needed.

## Proof after the reboot (12-23 19:45-20:13, main 40e2d8a0 merged in: 1158f5c6)
- take_menu_lock holde: PASS - 0 cm at 1 s and 4.0 s into the change, outfit Hero -> RedDragonMember.
  (menu / t / held: PASS before the reboot, 13:4x-14:02, same numbers.)
- run_all take_menu_lock take_clothes fov hud_toggle rating_stats: 6 of 6 PASS in 986 s ("fov" also ran
  test_fp_back_fov): take_menu_lock, take_clothes, fov, fp_back_fov, hud_toggle, rating_stats.
- mutate.py take_menu_lock: proven (baseline PASS 88 s; DisguiseNoSkip=0 red by verdict 115 s).
