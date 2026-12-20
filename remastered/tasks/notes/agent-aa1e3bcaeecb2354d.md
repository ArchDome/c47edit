# Playtest 041 QC page (2026-12-19)

- `tools/showcase_041.py <cards>` + `tools/showcase_041_index.py` -> `tools/test-results/showcase_041/index.html` (git-ignored).
  Cards: arrows dual pole bino portier keys crouch(test) overlay cheat suit; spam skipped (no cheap before/after).
  `record_test()` films any tools/tests module unchanged (every Nth lockstep frame, captioned with its last printed line).
  GIF frames must all be the same size: a run that changes window size (menus) gave garbled GIFs until letterboxed.
- test_suspicion needle: new screen-side check (DetectionArrows=0 control run, pixel diff at the expected vs mirrored ring spot).
- test_npc_collision: Zun found by name; with c47menu loaded the old nearest-to-HQ pick at 0.3 s took
  RedDragonMemberTriadHQLobby3 (game time is ~5 s by then, Zun already gone) -> every phase measured a standing guard.
- Open (facts only): test_native_keys pad sub-check FAILs 3/3 (wall clock); test_suspicion normal/easy first-rise
  timing flaky (1.3-1.5 s vs 1.2 s limit); stats panel drawn in play in the pole/cheat captures with LiveStats=0;
  headless C5_1 draws no subtitle text (portier card relies on the log timing: 4G up 5.0 s for a 5.03 s line).

Coordinator 2026-12-19 22:15: the "stats panel despite LiveStats=0" is NOT a bug. The panel in the pole/cheat captures is
the Silent Assassin breakdown (rating.rs rt_mini), drawn at rating.rs:318 whenever the engine debug var (ip_debug) is on;
those test games run with engine debug on (its frame-timer text is in the same frames). LiveStats only drives the
top-centre box (badass.rs ba_live_draw).
