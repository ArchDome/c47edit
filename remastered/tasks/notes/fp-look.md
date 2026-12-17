# fp-look (first-person lane after owner playtests 015 + 016; branch fp-look, worktree J:\GameDev\C47-wt\fp-look)

Newest first.

## 2. No third person on pickups (owner 015) - DONE
- [Menu] FirstPersonThirdPerson default 1 -> 0 (c47menu lib.rs ini default, first_person.rs FP3_ON, build_mod.py template).
  The pickup head-follow (c47turn PickupHeadFollow via c47menu_cam[14]) still runs: it uses PQ_REQ, not FP3_ON.
- Test: test_fp_third_person - pickup in first person: the view stays 2 for 4 s, switch counter c47menu_pq[6] 0 -> 0,
  pickup queued (pq[4] > 0); ladder + third-person phases as before: PASS. `--pickup3p` (ini =1, the old path): leaves
  first person at once, back after 258 frames, PASS.

## 1. Look limits (owner 015 + 016) - DONE
- Owner: looking fully up shows 47's own face and chin; straight down then turning left/right skews the view badly (also near
  the top); on a ladder looking down pokes the head through the ladder and the wall.
- Measured (scratchpad pitch_probe*.py, C1_4 street, F1): the view matrix stays orthonormal at every pitch and while turning at
  the limits (worst |f.r|, |f.u|, |u.r| = 0.000), so the skew is not a broken matrix: the owner plays with [Menu]
  FieldOfView=120 (playtest 016 c47menu.ini), and a near-vertical view at that width spins about the world up axis with
  stretched edges. At +75 (the old PitchMax) skin-coloured ribbons of 47's head/neck cross the view while he runs forward,
  runs or walks back, or strafes (the stock eye trails him, i.e. sits in his head); walking at +60 / +50: none.
- Change (c47menu first_person.rs pitch_tick, lib.rs ini): PitchMax=75 replaced by PitchMaxUp=60, PitchMaxDown=60 and
  PitchMaxLadderDown=25 (on a ladder: FP_LADDER, fp3_tick's 0x400 bit). The ladder limit eases at 150 deg/s of game time
  (lean_ms) so grabbing a ladder while looking down tilts the view up instead of snapping. FirstPersonDownForward's slide
  now completes at the down limit (sin(PitchMaxDown)) instead of 75 deg. Export c47menu_pitch_lim = [up, down now].
  FirstPersonLadderBack=25 unchanged.
- Test: test_first_person_pitch (rewritten): reaches -60.0 .. +60.0, eye height within 2 cm, 15 cm ahead at the lowest
  pitch; ladder bit while looking -60 -> eases to -25.0 (3 samples on the way, step 10 deg per 2 frames), mouse further
  down stays -25.0, bit cleared -> limit 60. On main it fails (the view reaches +-75, no c47menu_pitch_lim).
- Gotcha: the hand-set 0x400 bit makes the engine stop taking the vertical mouse (sysinterface +0xa99 holds), and after
  clearing it the first-person view hook is not called again (c47menu_fpview frame counter stops) - a real ladder exit
  resets that; tests judge only the limit export after the clear.
