# Strafe right foot slide (movement pace step 3, 2026-12-21)

Owner: walking right (D, no sneak) the feet slide. Stock C47's Walk_Right slides the same with no plugins.

## Cause
- C47's Walk_Right is Walk_Left mirrored frame for frame (anm_mirror.best_shift(mirror(Walk_Left), Walk_Right) = 0;
  the feet heights match to the cm). The clip itself is clean (loop seam 0.08 cm).
- In game (test_walk_feet --ported --csv, per-frame toes): the left foot's stance is held by the engine (world step 0.00),
  but the leading RIGHT foot lands and is NOT held for ~15 frames (165 fps): it plays the clip's own motion, 1.6-1.75 cm a
  frame back against 0.78 for the body = the slide (95 % 0.93 cm a frame). Then the hold starts. Pace can't fix that
  (it scales ground speed and leg rate together: 100 / 106 / 113 all slide 0.91-0.96).
- Where the loop starts decides how the engine's step analysis (hero vfunc 0x80c, SlotRecalc) plans the holds - the
  same thing movement-020.md found for the Contracts mirror.

## Fix
- tools/anm_crouch_port.py OWN_SHIFTED: RR_Walk_Right_Shift = C47's own Walk_Right, its loop started 23 of 29 frames
  on (anm_mirror.shift; same frames, same root motion -114.8 cm, template record Walk_Right). Added with the own
  mirrored reload clips, so it goes into every mission level even without Contracts.
- c47turn [Move] StrafeRightClip=3 = that clip (falls back to the stock Walk_Right when the level lacks it);
  shipped StrafeRightClip=3, StrafeRightPace=105 (was 0 / 113).
- Shift scan (pace 107; strafe_r slide 95 % / strafe_pose mean error / worst ankle step; limits 0.6 / 5 / 16):
  k 4 0.14/4.1/17.1, 8 0.19/9.1/11.8, 11 0.18/9.4/16.6, 15 (Walk_Left's foot order, best_shift) 0.14/8.6/19.2 (each foot
  held ~6 frames (30 fps) too long, then it snaps 18 cm), 19 0.12/10.6/19.5, 21 0.20/6.1/18.1, 22 0.33/3.8/16.5,
  23 0.38/3.1/15.3, 24 1.40/8.3/13.4, 25 2.03/9.8/14.9, 26 1.96/8.9/14.0. Only 23 passes both; neighbours fail, so if
  the engine side changes (SlotRecalc, pace far off 105) re-check it.
- Pace with k 23: 103 0.34/3.1/14.2 (127 cm/s), 105 0.37/3.1/15.0 (129), 107 0.39/3.0/13.1 (132). Shipped 105.
- test_strafe_pose now expects strafe_r to play RR_Walk_Right_Shift (limits unchanged).

## Results (shipped ini, crouch-ported C1_4)
- test_walk_feet --ported --sneak (165 fps), 95 % planted-toe slide cm a frame, before -> after: straight 0.04 -> 0.04,
  diagonal 0.45 -> 0.41, turning (not run before) -> 0.30, strafe_l 0.31 -> 0.26, strafe_r 0.93 SLIDE -> 0.36 ok,
  sneak_wa 0.59 / sneak_wd 0.29 (untouched). PASS.
- Lower frame rates (strafe_l / strafe_r, the 0.6 limit is set for 165 fps): 60 fps before 0.87 / 2.57 -> after
  0.87 / 1.06; 30 fps before 1.83 / 5.16 -> after 1.86 / 2.58. Right is now close to left everywhere.
- test_strafe_pose --sneak: strafe_l Walk_Left 4.1 / 13.8 ok, strafe_r RR_Walk_Right_Shift 3.1 / 14.6 ok (stock
  Walk_Right was 4.5 / 14.4); sneak_dr 6.1 FAIL = the known one (movement-pace.md).
- Speeds, test_walk_directions --walkdirs (30 fps), cm/s before (probe 2026-12-20) -> after: W 155 -> 155, A 118 -> 118,
  D 128 -> 129, W+A 155 -> 155, W+D 155 -> 155, S 177 -> 177, S+A 178, S+D 177 (unchanged). test_walk_feet body step:
  strafe_r 0.78 cm a frame at 165 fps = 129 cm/s (Contracts 129).
- test_contracts_walk PASS, test_dual_reload PASS (the own-mirrored loop was changed).
- Stills checked: tools/test-results/rs/wd_final/D_*.png (sheet D_final_sheet.png): a normal crossover side walk,
  feet on the pavement, no odd poses.
