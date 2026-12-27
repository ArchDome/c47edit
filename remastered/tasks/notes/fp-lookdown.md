# fp-lookdown: first person, look down then left / right "distorts and zooms in" (owner 12-22)

Newest first.

## Proof (2026-12-23 01:19)
- `python tests/mutate.py fp_lookdown_yaw`: baseline PASS (125 s); `ini c47menu [Menu] FirstPersonDownPin=0` red (verdict):
  "eye stays put looking down + turning (4 cm) FAIL" -> "proven - passes normally, red under every sabotage".
- Direct runs (C1_2, Silverballer, FirstPersonFov 125 / Anchor 0 / Back 15; sweep turned -81.9 .. +71.7 deg at -60.0):
  fixed: eye 12.3 .. 12.6 cm from 47 (level 12.4), skew 0.0000, fov +-0.000, PASS;
  FirstPersonDownPin=0: eye 12.4 .. 61.7 cm, skew 0.0000, fov +-0.000 -> "eye stays put" FAIL (rc 1).
- Probe with the fix (owner's inis, armed): eye 12.3 cm from 47 through look-down, sweeps and rest (old: 12.4 -> 57.5 cm);
  matrix orthonormal, Camera01 84.25 deg. Screens fplook_own_new_a_*.png.
- C1_2 plays its opening cutscene at 0:26 game time (letterbox, Camera01 60 deg): the test finishes before it.

## Cause (measured, 2026-12-23)
- Probe: `tools/scratch/fp_lookdown_probe.py --armed --owner` (C1_2, Silverballer drawn, F1 first person, copies of the
  owner's playtest-041 c47menu / c47turn / c47gfx inis; mouse 1800 counts down, sweep L 1200 / R 2400 / L 1200, up).
  Per 2 frames: c47menu_fpview rows + eye, orthonormality, Camera01 view angle (+0x16e), eye vs 47.
- **Not the matrix, not the FOV**: every sample orthonormal (dots 0.000, |rows| 1.000, det -1.000), Camera01 84.25 deg
  throughout (67.4 x 1.25), in both the default and the owner's ini. (My first guess - fp_level pairing a frozen FP_LAST
  heading with a live right row when the stock forward goes near vertical - never triggered: dropped, no change made.)
- **The eye moves.** Owner's ini (FirstPersonAnchor=0, FirstPersonBack=15): eye 12.4 cm ahead of 47 level; unchanged to
  -38 deg; then the stock follow camera's POINT (with a gun drawn it takes the vertical mouse as its own tilt - fp_level
  only removes that tilt from the view) slides the eye forward with every further count down, on past our -60 limit
  (the limit moves only our pitch baseline), to 57.5 cm after 1800 counts. Turning then orbits the eye round 47 on a
  ~58 cm radius: the floor slides sideways, the car in front looms (screens fplook_own_old_a_{down,left,right}.png: only
  the muzzle left at the bottom edge). Back at level it stays 22 cm ahead (hysteresis).
- Default ini (anchor on in a bare ini) eye pinned 15 cm ahead (FirstPersonDownForward): no slide, but turning in place at
  full look-down brings 47's shirt / tie / sleeve into the near plane (fplook_old_a_left.png) - separate, see Open.

## Fix (branch fp-lookdown)
- `first_person.rs` fp_down_pin (ini `[Menu] FirstPersonDownPin=1`, 0 = old): with the anchor off, looking down > 30 deg
  (sin 0.5) the eye rides fp_anchor's point (47's smoothed ground point + forward / FirstPersonBack: 12.3 cm with the
  owner's keys = the stock eye's own spot) and keeps it, like the post-lean hold, until the unpinned eye (stock point -
  FirstPersonBack) is back within 5 cm. Eased in over 150 ms game time. Export `c47menu_fp_pin` [pinned, blend, frames].
- Test `tools/tests/test_fp_lookdown_yaw.py` (MUTATE ini FirstPersonDownPin=0).

## Open
- Eye this close (12-15 cm) at full look-down: while 47 turns in place his turn animation pushes his shirt / tie / sleeve
  into the near plane for the length of the turn (fplook_own_new_a_left.png, fplook_old_a_left.png with the anchor on);
  at rest it is gone (fplook_own_new_a_rest.png). Same with the anchor on and the default FirstPersonDownForward 15, so
  not from this fix. Options if the owner still sees it: a larger look-down eye distance while turning, or a nearer
  near plane. Owner to judge in 042.
