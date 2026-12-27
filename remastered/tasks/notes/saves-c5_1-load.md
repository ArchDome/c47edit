# "C5_1 loads 47 dead at y -999883" (nightly 2026-12-21) - not a saves bug

## Finding (2026-12-21)
- **The nightly's "C5_1" job played C1_1.** The level list's click on "The Setup" missed (the menu-mouse trouble of
  that night; a45ab3a fixed the cursor scale) and Enter started the default C1_1. Evidence: the in-mission snapshot
  (47 at (1220, -6, -4936), BlueLotusMember01..06, RegularAsianMale_01/02) is identical to a run started on C1_1 by
  keys; the "c1_1 scenes" pushed by the load are just C1_1 restarting itself. test_syringe_sleep_saves (C5_1) failed
  the same night with C1_1's inventory (no PoisonInjection) for the same reason.
- **What kills 47 in C1_1: the level's limo.** C1_1's start spot is in the street. Standing there ~67 s of game time
  gets 47 run over - with NO save or load at all (scratch c11_track.py --noload, 3 of 3 runs; screenshots show the
  black limo hitting him at 66-67 s). Log: `ZT1Obj.cpp:556 Hitman died`, `C1_1.cpp:61 NPC Hero dead`,
  `LevelControl.cpp:250 Starting cs`, `LevelControl.cpp:343 Setting HM pos` - the level's death sequence parks 47 at
  (4, -1e6, ~30) at ~88 s; drown.rs then ends that fall (health 0). Hence y = -999883 and health 0.
- **Why the soak stood still for 67 s:** test_playthrough_messy.wait_load recognised the briefing only when the LAST
  scene line was the laptop. C1_1 pushes its arrival cutscene (C1_1_HitmanArrive.zip) right after the laptop, so the
  briefing was never seen and the test only began looking for the load's end after its 90 s fallback. The F5 was on
  the start spot, so every load / respawn put 47 back in the limo's path and waited 90 s: dead every time (loads
  "done in 94 s" in the timeline).
- **The real C5_1 is fine.** tools/tests/test_saves_c5_1_load.py: F5 after a short walk, 47 moved 6 m, F9 -> 4 cm from
  the save, health as saved, still there 20 s later; death -> respawn -> the same. Loads 8-9 s.
- The older C5_1 respawn deaths in soak notes d4b082c (12-15) were the test-teleport wedging already explained in
  saves-handoff.md ("Loads 47 dead": parked, test-only state), not this.

## Changes
- test_playthrough_messy: wait_load sees the briefing when the laptop line is followed by a cutscene line (no Pop
  since); enter_level checks the level that really started (fails as a "test" check and skips the level on a
  missed click instead of judging another level).
- New tools/tests/test_saves_c5_1_load.py (RUN_ALONE, ~2.5 min), with MUTATE sabotages (LEVEL "C1_1" = the missed
  click; SV_SKIP 256 = no placement of 47 on load).
- No saves*.rs change: nothing there was wrong. No save refusal either: a save on C1_1's street is restorable; the
  limo comes at the same game time as on a fresh start, and a player walks away.
