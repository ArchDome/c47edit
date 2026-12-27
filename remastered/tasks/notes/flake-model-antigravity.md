# J5 — Flakes that are real bugs (from `comms/data/history.jsonl`)

## 1. What I read & built
- `comms/data/history.jsonl` (1,493 rows across 440 distinct tests, 2026-12-20 .. 2026-12-22)
- `comms/data/baseline_20261221_rows.txt`, `comms/data/nightly_20261222_rows.txt`
- Built `tools/flake_report.py` (game-free; `python tools/flake_report.py --selftest` passes)
- Source of the top 15 failing/flaky tests in `tools/tests/`

## 2. Overall breakdown (`history.jsonl`)

| Host / path | PASS | FLAKY | FAIL | NORUN | Notes |
|---|---:|---:|---:|---:|---|
| `laptop` (first run) | 463 | — | 4 | 15 | All 4 unretried `laptop` FAILs were cut off by `over_budget()` (J4) |
| `laptop>pc` (retried on PC) | — | **31** | 8 | — | **79.5%** of retried laptop failures pass solo on PC |
| `pc` (first run) | 891 | — | 1 | 7 | The 1 unretried `pc` FAIL was `test_first_launch` (Q28) |
| `pc>pc` (retried solo on PC) | — | **19** | 54 | — | **26.0%** of retried PC failures are parallel-load flakes |

## 3. Classification of the Top 15 tests

| # | Test | FAIL / FLAK / PASS (rate) | Pattern | Verdict: Test/Harness vs Real Bug | Reason (from source) |
|---:|---|---|---|---|---|
| 1 | `test_walk_feet` | 5F / 0f / 4P (56%) | hard-fail (pc) | **Real plugin bug (Q16)** | `crouch_d` planted-toe slide regressed after `637db13` (crouch kneel). |
| 2 | `test_soft_shadows` | 1F / 2f / 1P (75%) | laptop-only | **Real test/config bug (Q15)** | Laptop-only failures + `5b8fba3` moved temp plugin folder & added `SOFT`/`CONTACT` switches; check ini next to copy + laptop GPU AO. |
| 3 | `test_saves_f9_early` | 1F / 2f / 5P (38%) | mixed (pc) | **Test timing (wall-clock vs lockstep)** | `laptop_off` (`test_saves_f9_early.py:23-30`) loops `g.advance(0.5)` without sleeping for `lap_tick`'s 60 ms wall-clock click, same class as Q21 (J3). |
| 4 | `test_saves_poison_dinner` | 2F / 1f / 1P (75%) | mixed (pc) | **Likely real plugin/save bug** | `RUN_ALONE = True`, 240 s timeout, full C1_4 F5->F9->poison cut. Fails even alone on PC (2F/1f); likely post-load AI/patrol/cut state drift (related to Q26/Q18). |
| 5 | `test_crouch_pose` | 3F / 0f / 7P (30%) | hard-fail (pc) | **Real plugin regression (fixed/tracked)** | Movement-card pose gates failing during crouch-fix iterations, not a flake. |
| 6 | `test_post_grade_match` | 0F / 2f / 2P (50%) | full-run-only | **Test/GPU contention (parallel)** | `RUN_ALONE = False`, captures 4 OpenGL `shot()`s per chapter across 5 chapters under parallel load; passes 100% solo. Mark `RUN_ALONE = "gpu"` or retry. |
| 7 | `test_post_bloom` | 0F / 2f / 3P (40%) | full-run-only | **Test/GPU contention (parallel)** | `RUN_ALONE = False`, `PrintWindow` GL readback + strict golden/brightness diff under parallel load; passes 100% solo. |
| 8 | `test_jungle_chase` | 0F / 2f / 3P (40%) | laptop-only | **Test timing / laptop CPU** | 8 sequential C4_1 games with 180 s timeout (`RUN_ALONE = False`); laptop CPU starvation triggers timeout/path lag; 0 PC failures. |
| 9 | `test_wheel_items` | 1F / 1f / 1P (67%) | full-run-only | **Test timing (wall-clock plugin)** | Already marked `RUN_ALONE = "timing"`; mixes lockstep `g.step(1)` with `time.sleep(0.01)` against `c47menu`'s wall-clock wheel timer (`items.rs`). |
| 10 | `test_guard_patch_stack C4_1` | 1F / 1f / 1P (67%) | laptop-only | **Laptop timeout (`rc=124`)** | Pure Python zip/script patcher (`C4_1` takes ~7 min on PC, >900 s on slower laptop CPU); `rc=124` timeout on laptop. Keep C4_* splits on PC (`remote.local_only`). |
| 11 | `test_subtitle_hold` | 1F / 1f / 2P (50%) | laptop-only | **Test timing (wall-clock vs lockstep)** | `RUN_ALONE = False`; measures `c47menu_sub_read_ms` (wall clock) while lockstepping on slower laptop; 0 PC failures. |
| 12 | `test_rebased_hooks` | 1F / 1f / 3P (40%) | mixed (pc) | **Real plugin startup race (Q28!)** | Loads all 4 plugins (`c47turn`+`c47menu`+`c47gfx`+`c47hud`) with `C47_REBASE_DLC=1` (forcing relocation + concurrent patching of `HitmanDlc.dlc`). Directly exercises the Q28 `vprot` / loader race! |
| 13 | `test_pixfmt` | 1F / 1f / 3P (40%) | laptop-only | **Laptop GPU/timing (`start_early`)** | `start_early` races `RenderOpenGL` window/pixel-format setup on laptop (`c47gfx` worker vs `ChoosePixelFormat`); also unretried in 041 ship. |
| 14 | `test_first_launch` | 1F / 1f / 3P (40%) | full-run-only | **Real plugin bug (Q28, confirmed)** | Process died early on first launch (error 299) due to Q28 startup `VirtualProtect` race. |
| 15 | `test_exit_vs_crash` | 1F / 1f / 3P (40%) | mixed (pc) | **Potential real plugin/exit bug** | `RUN_ALONE = True`; checks `WM_CLOSE` clean exit (`DLL_PROCESS_DETACH` writes `{"e":"exit"}` + no crash in last 2 s). Failing even alone on PC warrants checking `failed/test_exit_vs_crash.txt` for a real shutdown exception or detach race. |

## 4. High-value takeaways for Claude
- **Hidden real bugs masquerading as flakes (investigate / watch after Q28):**
  1. `test_rebased_hooks` — directly exercises the Q28 rebased-`HitmanDlc` concurrent patching race; re-run 5x after `q28-startup-race` lands.
  2. `test_exit_vs_crash` — `RUN_ALONE = True` yet still 1F/1f on PC; check whether `WM_CLOSE` occasionally triggers a teardown fault or misses `DLL_PROCESS_DETACH`.
  3. `test_saves_poison_dinner` — `RUN_ALONE = True` yet 2F/1f on PC; likely a real post-load AI/cutscene state bug.
- **Quick wins to cut laptop flakes in half:**
  - Keep `test_guard_patch_stack` `C4_*` splits on PC (`remote.local_only` or longer timeout on laptop).
  - Keep `test_jungle_chase`, `test_pixfmt`, `test_subtitle_hold`, and `test_post_grade_match`/`test_post_bloom` on PC or retry on PC (J4).
  - Fix wall-clock `lap_tick` wait in `test_saves_f9_early` (same fix as Q21/J3).
