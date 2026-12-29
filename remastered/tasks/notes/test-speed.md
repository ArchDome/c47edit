# Faster game tests (owner's question 12-29: "what if the tests were written in Rust?")
Measured on one running game (messy seed 303, PC otherwise free), 12-29 ~04:00: hitman.exe 23 % of ONE core, the test's python 8 %, graphics card 4 %, whole PC 34 %.
Game's main thread: in Sleep in 35 of 40 samples. So neither the game nor python is the brake: they wait for each other.
Why (headless.py lockstep): between two steps the game loops "Sleep(1), look at the budget"; python loops "sleep 0.5 ms, look at waits". Windows makes Sleep(1) as long as ~15 ms when the fine clock is off (hidden windows on Windows 11 may
get it refused): a frame that computes in a few ms can then cost ~15. Tests that step 1-2 frames at a time pay it every time; tests that advance seconds at once hardly do.
Rust instead of python saves at most python's 8 %; 1157 test files to rewrite. No.
## To try, one at a time, own branch, never in the middle of a night
1. Hand over with a Windows event (game: WaitForSingleObject on "go"; python: wait on "done") instead of the two sleeps. Same frames, same random numbers.
2. Longer steps where a test steps 1 frame in a loop only to wait.
3. Later: hot checks that read much memory every frame go into the plugin (Rust, one call returns the lot).
Danger: some plugin timers run on real time (GetTickCount); a faster game gives them less game time per... = tests may flip. So: 10 tests old / new, same frames, same verdicts, times side by side.
Measure first: ms per step(1) and per step(30), old and new.
## Measured 12-29 04:12 (branch fast-step, bench_step.py, 2 runs each, C1_4)
| | old | new (C47_FAST_STEP=1) |
|---|---|---|
| step(1) | 15.4 ms | 2.3 ms |
| step(2) | 15.5 ms | 3.7 ms |
| step(30) | 58 ms | 48 ms |
Same game time, place and facing in all four. Next: 10 real tests old / new (tools/test-results/ab.txt in that worktree).
## The catch, found 12-29 04:16: test_camera_keys gives other numbers
The camera's glide runs in the mod's worker thread (one move per Sleep(10) of REAL time), and 81 of its files read one real-time clock (lib.rs TICKS). A faster game gives them less real time per frame. So the switch must not go on for all
tests at once.
Way: (1) fast only for tests that gave the same result both ways, by a list; the rest stays as it is. (2) The full comparison for free: tonight's list again with C47_FAST_STEP=1 on the same build, verdict by verdict.
(3) Later, better: a test clock. All clock reads go through ONE pointer (TICKS; c47menu_tw_coarse already swaps it): count game time instead, and let the worker do its round once per game frame. Then every test is
repeatable and nearer to what a player sees (today the mod's clocks run 2 to 15 times too slow against the game in tests). Own job, needs care with waits during loads.
