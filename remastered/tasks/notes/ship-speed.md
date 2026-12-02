# ship-speed (faster ship / test loop) - 2026-12-02

## Measured on the game, 13:00-14:00, machine quiet (newest first)
- **Full run** (`run_all --compile --smoke`, worktree, laptop on, 161 jobs): **39 min wall**, 159/161, 8 FLAKY.
  **Same flow again with nothing changed** (`--skip-unchanged`): **47 s** (158 skipped).
- **sanity** (`re/sanity.py`): current plugins OK in 12 s (0 AVs, 2.6 ms/frame); pre-fix c47menu (129b7cc~1) FAIL
  in 92 s (7500 AVs per 25 frames, 1385 ms/frame). The first game after a fresh build once timed out in LoadLibraryA,
  so sanity retries startup once.
- **ship resume**, with `step()` stubbed (scratch resume_check.py): when the test step fails, the next run resumes
  at test. Same tree after a success: nothing reruns (backups still run). `--full` or a changed tree: every step.
- **Real FAIL:** `test_controller_menus` 3 of 3 runs alone (worktree x2, main x1): "Options: B -> back to the main
  menu False". The plugin's controller code, not this branch. `test_leehong_voice` fails only in worktrees (their
  build has no Sounds/DeathJingle.wav).
- **Flaky** (passed when re-run alone): dinner and smith_escape (laptop), first_person_run, menu_keys, options_pages,
  quick_restart, ragdoll_slowmo. Each costs one alone re-run; none fails the ship.
- Fixed by the run: a per-run scratch file (re/headless_runs/.../h47.ini, found through a string literal) was
  taken as an input, so almost nothing skipped. Scratch folders are now excluded (9deaa62), and the run's records were
  re-stamped once (scratch restamp.py). test_testdeps is now LOCAL_ONLY (the laptop's copy has no .git).
- **Pass records are per checkout:** level zips are byte-identical across checkouts (the build is deterministic),
  but cargo embeds the checkout path in the .asi files. So main's first ship after the merge runs everything once
  and seeds main's tools/test-results/pass_cache.json.
- **Slot benchmark** (`re/slot_bench.py --slots 4 6 8 --rounds 2 --gates`) started at 14:00 in the worktree.
  Results: `tools/test-results/bench.log` + `slot_bench.json` there. Unread when this session stopped (usage limit).
  Raise C47_SLOTS / turn on C47_GATES only if the flake rate stays at the 4-slot level.

Branch `ship-speed`. All of it was static work: written and unit-checked while ship_007d ran, so **no game
was started**. Commits: 5fc1113 (skip-unchanged, resume, sanity, status), d040100 (timing gate), b912efc
(per-level compile/smoke, compile_check exit code, slot benchmark, --dry).

## Timings
| | wall clock | notes |
|---|---|---|
| Before: clean full ship | ~33 min | coordinator's figure |
| Before: ship of 2026-12-02 morning | ~3 h | rating.rs re-scanned the object table each frame: every crash-logged game crawled, 58 tests timed out, each re-run alone (last_run.txt 10:35: 78 of 136 passed in 11450 s) |
| After | **not measured yet** | needs free slots. Expected: a re-ship after a fix runs only the failed + changed tests; the 4 minutes of build are skipped when the tree is the same |

Fingerprinting all 134 tests costs ~1 s (hash cache); the ship tree hash ~0.3 s.

## What changed
1. **Skip unchanged tests** (`tools/tests/testdeps.py`, `run_all.py --skip-unchanged`, ship's default; `ship.py --full`
   runs everything). A test's fingerprint = its python import closure (tests/, re/, tools/, mind palace/tools, plus
   local files named in string literals, even through `os.path.join`) + the source tree (git ls-files) AND built .asi
   of every plugin it names (all plugins if it loads "*.asi", the loader or the plugins folder) + the build/release files
   of the levels it names (all levels for menu tests or none named) + the shared built files (everything not
   level-named, mod/setup, mod/test-setup, features.ini) + mod/handmade (if it imports build_mod) + C47_WIDE/C47_GAME.
   Passes are kept in `test-results/pass_cache.json` (FLAKY counts as passed; FAIL deletes the entry; older than
   `C47_SKIP_MAX_DAYS`=7 days runs again). Always-run: `test_remote_agent` and anything that calls exec / runpy /
   importlib / `__import__(variable)`. ship prints `skipped N unchanged since their last pass: ...`; last_run.txt
   gets `SKIP` rows. `python tests/testdeps.py [name]` shows a test's dependencies.
   - Release scripts/*.asi and BUILD_LOG.txt are left out of the build hash (the plugin hash stands for the .asi).
   - Safe direction: if the build turns out non-deterministic (a level zip differs byte-wise on each build), those
     tests just never skip. Check after the first two ships: `skipped` count in the ship output.
2. **Resume** (`ship.py`): `test-results/ship_state.json` = steps done for a tree hash (git write-tree through a copy
   of the index, so the real index is untouched; + mod/handmade sizes/mtimes). Same tree -> resumes at the failed step
   (plugins/build/sanity/test/package/install-check); any change -> every step runs, and the test step then runs only
   what failed or changed (point 1). Backups always run.
3. **Slots** - `RUN_ALONE = "timing"` on 14 tests with wall-clock plugin logic and no menu / mouse / screenshot / sound:
   hold_context screen_sway disguise_drag disguise_noskip garrote_action glass_gravity wheel_items controller_game
   run_background garrote_full ragdoll_slowmo door_guard take_clothes rebased_hooks. **Default unchanged** (they still
   take all 4 slots). With `C47_GATES=1` they take 1 slot + the `Local\C47HeadlessClass_timing` mutex and join the
   parallel batch (56 instead of 70 in the serial chain). Logic checked with private mutex names (scratch gate_check.py):
   gates off = 4 slots, on = 1 slot + gate, a second timing test blocks, a normal test runs beside it.
   `python re/slot_bench.py --slots 4 6 8 --rounds 3 --gates` measures wall time + flake rate (run_all, PC only, 19
   stable non-RUN_ALONE tests). **Run it only when no other session runs games** (others use 4 slots, so 8 here = 12).
4. **Sanity step** (`re/sanity.py`, ship step after build): C1_4 lockstep, all shipped plugins, crash catcher on;
   3 windows of 25 frames; FAIL at >100 first-chance access violations in a window or >250 ms/frame. Not run yet.
5. **Flaky tests**: the only full run on disk (10:35) is the rating.rs crawl - its 58 FAILs were all frame timeouts
   from that, not flakes. Fixed what the run showed structurally:
   - `--compile` and `--smoke` were ONE 13-level job each and hit the 900 s per-test timeout under load
     (compile_check FLAKY "TIMEOUT after 900 s", smoke FAIL 1015 s). Now one job per level (26 jobs, 1 slot each),
     which also skip per level.
   - `re/compile_check.py` never set an exit code, so MISSING scripts never failed the suite. Now exit 1.
     **First ship with this may newly fail** on a level that was silently missing scripts - that is a real finding.
   - Real flakes in that run: garrote_action (FAIL under load, PASS alone) and key_squares (45-frame timeout).
     garrote_action is now "timing" (still alone by default). Re-check against ship_007d's last_run.txt.
6. **status.json** (`tools/shipstatus.py`): `ship` {step, steps, steps_done, tree, result} and `tests` {done, total,
   skipped, running, slots_in_use, slots, pass, fail, flaky, last, result}. Atomic replace, never raises.

## Checked (static)
- `tests/test_testdeps.py` (static, 2 s, in the suite): 21 checks - plugin source / .asi / level / shared file /
  headless.py changes change exactly the right fingerprints, BUILD_LOG and release .asi don't, stale / failed /
  always-run passes never skip, resume state per tree. PASS.
- `run_all.py testdeps --skip-unchanged` twice: 1st runs, 2nd `skipped 1 unchanged` + SKIP row. status.json written.
- `run_all.py --compile --smoke --dry` (build junctioned read-only from main, removed after): 91 jobs + 70 alone;
  with C47_GATES=1 79 + 56.

## Open (needs free slots - coordinator)
1. Ship once from main after merging (expect: sanity ~15 s; compile_check may surface real MISSING levels).
2. Ship again with no change: should resume/skip nearly everything (check the `skipped` line) - proves build
   determinism. Then time a ship after a one-plugin change.
3. `python re/slot_bench.py --slots 4 6 8 --rounds 3 --gates` with the machine otherwise idle (~1-2 h); raise the
   C47_SLOTS default / turn C47_GATES on only if the flake rate stays at the 4-slot level.
4. Flakes from ship_007d's last_run.txt.
