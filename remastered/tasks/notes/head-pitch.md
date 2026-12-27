# head-pitch: the head follows the camera up / down (owner 12-23), branch head-pitch

## What
- c47turn camera.rs head_pose: after the HeadFollow yaw, the head bone (6) tilts towards the camera's pitch.
  The pitch comes from c47menu's c47menu_fpview (view forward row; classic view: 0 deg at rest, mouse up = +,
  ~0.05 deg a mouse count). Clamped to +30 up (HeadPitchUp) and -40 down (HeadPitchDown), eased 10 / s in game
  time like the look, and back to the clip's own pitch when off.
- Off (eases back to 0) when: HeadPitch=0, not following (HeadFollow off / not free look), first person (view 2),
  pickup head follow, aiming (aim time), dragging (0x200000), strangling (0x0800_0000), or a head / chest bone
  that isn't near level (lying, etc.).
- The tilt axis is the horizontal axis square to the face AFTER the yaw, so yaw + pitch is one head turn (no roll).
- ini: [Camera] HeadPitch=1, HeadPitchUp=30, HeadPitchDown=40 (build_mod template documents them).

## Gotchas found
- The head bone's FACE is input column 0, not column 1. The sneak / neck code calls column 1 "forward", but it is the
  side axis (+x at rest); its yaw measure works because any horizontal axis gives the yaw. Probe at rest (C1_2):
  col0 (0.06, -0.09, -0.99), col1 (1.00, -0.07, 0.06), col2 (0.08, 0.99, -0.08); foot -> toe vectors (bones 23 -> 24,
  27 -> 28) at -57 / -118 deg model yaw = model -z. The first build tilted about the face axis = a ROLL, and the first
  test measured column 1 too, so it passed: caught by the toe probe.
- c47turn's MENU_TRIES stops counting once c47menu_cam is found, so a second export lookup can't reuse it (first build
  never found c47menu_fpview: the test went red with head 0 - that run is the "feature absent" proof).

## Test
- tools/tests/test_head_pitch.py (RUN_ALONE, C1_2, 30 + 120 fps): camera up 15 / past clamp / down 20 / past clamp /
  yaw 25 + up 20 / level; face pitch change follows min/max(clamp), chest < 2 deg, heading < 2 deg, roll < 4 deg.
  MUTATE: ini HeadPitch=0, const TOL=-1.

## Proof (2026-12-23 02:59-03:51, tip 0b9c84d5)
- test_head_pitch 30 + 120 fps PASS. 30 fps: up 15 -> head +13.9 (camera +13.8); past clamp +29.9 (camera +41.3);
  down -17.8 (-17.8); past clamp -39.8 (camera -49.2); yaw 25 + up 20 -> head pitch +20.3, head yaw -30.5; roll
  <= 1.3 deg, chest <= 0.1 deg, heading 0. 120 fps the same within 0.4 deg.
- Before the feature worked (lookup bug, head 0): the same test FAILED on 1-5 - the feature-absent proof.
- mutate.py head_pitch: proven (baseline PASS 369 s; HeadPitch=0 red by verdict 2098 s; TOL=-1 red by verdict).
- run_all head_follow free_look pickup_head_follow: 3 of 3 PASS. lint_plugins clean, lint_tests 0 findings.
- Unproven: eyes-on in the real game (the screenshots are from behind - the front camera hook swings the body
  round with free look); while walking / running the head also tilts (follow is on there too) - not measured.

## Review 12-23: a rest pitch for each view? + a stale camera
- Asked: does any view rest looking down at him (the head would hang)? Measured (views probe + test phase 7): no.
  c47menu's views (F2 classic / cinematic / shoulder x V close / medium / far) set distance / side / height only;
  switching keeps the player's own pitch (0.86 stayed 0.86 through all 9). F3 unlocked: no follow, head level.
- Found instead: C1_2 has a stretch (about 19 - 33 s into the level, with NO input at all; counter 786 at 30 fps)
  where c47menu's camera hook isn't called and c47menu_fpview's frame counter stops (cause not looked into - a
  scripted camera?). The first build read the stopped export as live: the head kept the last tilt. Fix:
  cam_pitch(now) reads None when the counter hasn't moved for VIEW_STALE (0.25 s game time) -> the head eases level.
- Test: phase 8 waits for that stretch, writes a camera 20 up into the export: counter moving -> head follows;
  counter stopped -> head level within 1 s. Phase 7 checks each view only while the export is live.
- Follow-up for c47menu (not this branch): find what stops the camera hook in C1_2 at ~19 s; throw_any and
  cursor_aim read the same export.
- Proof (e0eedb75 + notes, 12-23 08:47-09:09): test_head_pitch 30 + 120 fps PASS (9 views live, rest level; phase 8:
  head +20.0 counted, +0.0 1 s after the counter stops). The same test on the build before the guard: phase 8 BAD
  (head +20.0 stays) - red by verdict. run_all head_follow free_look pickup_head_follow 3 of 3 PASS (533 s).
