# golden (worktree C47-wt/golden, branch golden) - golden-picture checks

## 2026-12-21
Built `tools/re/golden.py` (visual regression check; docs: `tools/re/HEADLESS.md` "Golden pictures") and
`tools/tests/test_golden.py` (static self-test of it). Converted: post_bloom, post_fxaa, post_ssao, fog_grade,
hud_bars. `remote.local_only`: tests that `import golden` stay on the PC (goldens are per machine).

Measured (PC, 640x480 C1_1 / C1_2, 3-6 runs each; numbers in HEADLESS.md):
- Only the FIRST shot of a lockstep run is (usually) byte-identical run to run. 1 of 6 post_ssao runs had 10 tiles
  different even there (4 games at once). Later shots drift in a few tiles (frame-counted animation between dt-0
  shots: worst single tile 0.235). So the judge is the fraction of changed tiles (limit 4 %), not the worst tile.
- Unchanged build: 0-2.1 % tiles changed. One lockstep frame later: 0.5-2.4 %. Effects: bloom strong 31 %, SSAO 45 %,
  FXAA 64 %, AO buffer 100 %. Default bloom vs off: 2.8 % - a golden doesn't see subtle effects (test numbers do).
- float32 cumsums broke SSIM on flat bright pictures (1 - SSIM = 11 on the AO buffer): box means use float64.
- hud_bars reaches the mission through the menu (wall-clock waits): the camera sits a few px differently each run,
  so a golden of a screen corner is useless there (40-50 % changed); the bars' own pixels differ by <= 6 of 255.

Fixed on the way: test_fog_grade read c47gfx's chapter before c47menu's worker (real-time tick) had fed it: 3 of 7
runs (alone and under load) "c47menu fed chapter 4 to the grade" FAIL and the 0 % frame un-graded (golden "scene"
61.7 % changed - the golden caught it). It now waits <= 3 s of wall clock WITHOUT stepping frames (a first try that
stepped while waiting moved the scene: golden 20-39 % changed). After: 5 of 5 PASS, scene 0 tiles changed.

Open: goldens are per checkout - after merging, the main checkout must bless once (`python tests/test_<name>.py
--bless` for the 5 tests, then look at tools/test-results/goldens/<PC>/*) or the nightly shows them as FAIL "NO GOLDEN".
