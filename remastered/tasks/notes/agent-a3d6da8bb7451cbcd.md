# flaky-2: test_garrote_camera + test_hunt_ai (2026-12-21)

## Cause (both tests): lockstep games were not repeatable
- headless.py patched System.dll's clock and RNG seed only when its startup poll next saw system.dll mapped. By then
  the engine had run a few frames on the REAL clock with a millisecond-seeded RNG: at frame 1 game time was
  0.01-0.1 s and the smoothed dt (+0x3bd3, 0.3 new + 0.7 old) still ~0.006 s, so "ready" was 2.146-2.177 s, different
  every run, and the NPCs' first random choices differed too.
- Measured: two C4_1 runs with identical inputs had soldiers 2-30 cm apart at 2.8 s (with and without c47menu).
- test_garrote_camera: the strangle's animation phase differed, so after the strangle 47's catch-up turn (HeadFollow,
  4 deg a frame, stops within 3 deg of the camera) started from a different heading: run A ended at -0.7..+2.3 deg,
  run B at -79.4..-75.4 -> "off by" 0.8-3.2 deg against the limit 3. The limit was not loosened.
- test_hunt_ai: the soldier attacked 47 after 0.8 s, 2.6 s or 9.6 s (different soldier) depending on the run, and the
  hunt that followed differed. 15 runs before the fix: 6 FAIL (3x "nobody reaches the spot", the 0.8 s attack case;
  3x flank 10-12 deg in the Patrol_02 case where another run of the same case gave 175 deg).

## Fix: System.dll gate (tools/re/headless.py GATE_SITE)
- deterministic / lockstep games: hitman.exe's `call [LoadLibraryA]("System.dll")` at 0x4010c2 is patched while the
  process is suspended -> stub: LoadLibraryA, then spin until _startup has patched system.dll (clock, seed, memory
  patches, window imports) and set the gate dword. Game time is 0 at frame 1, exactly 65/30 = 2.1667 s at ready.
- The game window already exists while the thread waits there: _startup's SetWindowPos is now ASYNC (it blocked).
- Proof: two C4_1 runs: every character at the same position for 20 s (with and without c47menu). garrote 5/5 PASS
  with identical numbers (off by 1.7 deg), hunt 5/5 PASS identical (Patrol_02 attack 9.6 s, flank 173 deg).
  run_all sample (lockstep, rebased_hooks, no_focus, garrote_action, free_look, head_follow): 6/6, PC + laptop.
- Mutation (tests/mutate.py): garrote red under no_plugin c47turn and [Camera] FreeLook=0 ([Garrote] FreeCamera=0
  is a no-op while FreeLook is on: garrote_cam skips GC_YAW when camera::following()); hunt red under
  [Hunt] Enabled=0 and FlankCm=0.

## Open (not a harness problem)
- test_hunt_ai is now deterministic, but its flank check (>= 60 deg) on C4_1 passed in only ~half of the perturbed
  starts above. Any change to C4_1 guard behaviour may flip it for real; the hunt AI's flanking on jungle trails is
  fragile (the test's own comment: flank points 12 m off the trail are mostly unreachable). Worth a card.
