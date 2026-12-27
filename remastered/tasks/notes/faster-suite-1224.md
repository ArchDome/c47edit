# A faster full test run (2026-12-24, branch faster-suite-1224)

Measured on the full run of 12-24, 05:41-09:47 (530 jobs, 14732 s): its log, `history.jsonl`, and the times of the files in
`test-results/failed/` (each written when that test's re-run began).

## 1. Where the 245 minutes went
| Part | Time | What set its length |
|---|---|---|
| main pass | 5641 s (94 min) | this PC's RUN_ALONE chain: 22 jobs, 5630 s one after another; the parallel jobs here had to wait for its end |
| re-runs | 9066 s (151 min) | 34 failures one at a time, everything else idle |

**Most of the chain was waiting, not testing.** A RUN_ALONE test needs all four game slots of this PC, and other sessions
were running games all morning (the helpers' own ledgers show it). The same tests on a free PC (fastest earlier pass):

| test | in this run | on a free PC |
|---|---|---|
| death_reload | 659 s | 15 s |
| alttab_focus | 412 s | 16 s |
| saves_load_hush | 317 s | 57 s |
| death_cam | 278 s | 22 s |
| crouch_slots | 264 s | 15 s |
| side_step | 212 s | 15 s |
| crouch_toggle | 160 s | 17 s |
| hud_bars | 149 s | 46 s |
| unlocked_move | 73 s | 22 s |
| re-run wheel_items | 779 s | 18 s |
| re-run laptop_previews | 871 s | 49 s |
| re-run perf_overlay | 310 s | 27 s |
| re-run strafe_pose | 345 s | 22 s |

The nine first runs in this table took 2524 s for 225 s of testing. Tests that are not RUN_ALONE show no such gap. The split
into waiting and slower running (the lanes use this PC's CPU too) was not recorded then; the ledger records it from now on
(`queued`, and `runs` = where, when and how long each run was), and the summary has a `time:` line.

Lanes: 337 jobs, 20361 s, so about 5090 s for each of the four: nearly as long as the main pass. More lanes alone would not
help (see the model below): what is left over at the end is tests only Windows can run.

Laptop: 110 jobs, 26 failures. 8 of them were gaps in its setup, 4 the 270 s limit; the four longest re-runs after those
limits took 32 min.

## 2. What changed
- **Laptop setup failures** (`remote.SETUP_FAIL`: a module its Python lacks, Contracts data, golden pictures) are no result.
  The test goes back into the queue at once, and its run here or in a lane is its only one. If it fails there it is a FAIL
  as always. The summary lists it and `history.jsonl` keeps it (`setup`), so it stays off the laptop for 14 days. Two laptop
  failures in a row that passed here do the same.
- **Known in advance** (`remote.local_only`): modules a test loads as it starts, also through our own modules
  (`start_modules`; matplotlib, tkinter, scipy, comtypes), golden pictures however they are imported (game_over and key_presets
  slipped through), and three tests that run anm_crouch_port.py on Contracts data.
- **Laptop time limit**: 2.5x the test's time on this PC when that is more than 300 s (never over 900 s).
- **Re-runs**: a laptop failure of a test that is not RUN_ALONE runs again here during the main pass. What still fails is
  re-run with lanes and laptop idle: first the tests that are not RUN_ALONE, up to 3 at once (`C47_RERUN_PAR`), then the
  RUN_ALONE ones and any that timed out in the first group, one by one with nothing else of the run going. Quarantined tests get no re-run.
- **Not done on purpose:** a Linux lane never clears a test that failed on Windows. A Windows-only bug would pass there.
- **Order**: without a budget the longest tests start first. This PC's RUN_ALONE chain and the laptop's take what no lane can
  run; when only lane tests are left, this PC does parallel jobs instead.
- **`run_all.py --hold`**: holds the ship lock for the run, so other sessions' games wait (ship.py already does). Off by
  default because it stops every helper; the coordinator decides.

Checked with stub tests: `tests/test_run_all_reruns.py` runs the real `run_all.main()` on 14 stubs with a fake laptop and fake
lanes. The real suite was not run with these changes.
- **`run_all.py --share`** (or `C47_SHARE=1`, e.g. for ship.py): the RUN_ALONE tests in `tests/SHARE_OK.txt` take one game slot
  in their first run on this PC. A pass counts. A failure is judged by its re-run, truly alone. Off by default. It works inside `--hold` / ship.py too, where
  `C47_ALONE=0` is ignored. run_all removes a caller's `C47_ALONE=0` from its tests, so the re-runs are always really alone.

## 3. RUN_ALONE tests
253 tests are marked. What happens to each now:

| Where the first run goes | Tests | Why |
|---|---|---|
| Linux lane | 216 | alone in its lane with its own install copy; 18 of them added today, after a pass there |
| this PC, shared (`--share`) | 11 | listed in SHARE_OK.txt: lockstep, own files, judged from their own game only |
| this PC, alone | 26 | below |

The 26 that still need it, from their code:
- **Change or read back the shared install** (Hitman.cfg, inis, dsound.dll, Hitman.sav): eax_variants, footstep_audibility, graphics_menu,
  graphics_resolution, graphics_restart, key_presets, own_profile.
- **Saves** (one C47Saves folder for every game of the install): data_trap_session, game_over, playthrough_messy, saves_hotel_doors,
  saves_load_hush, saves_load_theme, saves_patrol_dir, saves_special_bodies.
- **Frame time or wall clock**: draw_distance, loadscreen, perf_overlay, slowmo_meter, wheel_items.
- **Focus, alt-tab**: alttab_focus, alttab_menu, focus, focus_hold.
- **Sound on**: death_music, msaa_text.

Six more needed no mark at all and lost it: crouch_toggle, crouch_slots, side_step, crouch_pose, strafe_pose, walk_directions. They
were started together on Windows, unmarked, and all passed (12:46 to 12:54).

Shared first runs on Windows: death_cam, menu_overlap and unlocked_move, started together, passed. The other eight in
SHARE_OK.txt are judged from their code only.

**Tried in the lanes, failed there, so still Windows**: alttab_focus, alttab_menu, c5_swat_lockup --stale, c5_swat_search, camera_keys, death_cam,
draw_distance, elevator_sill, exit_record, focus, focus_grab, focus_hold, fp_lookdown_yaw, gate_lines (900 s limit), head_follow, hud_bars,
hunt_walls, loadscreen, menu_overlap, mute_audio (no sound device), no_focus, own_profile, perf_overlay, playthrough_messy C1_2 and C5_1,
saves_load_hush, saves_load_theme, saves_patrol_dir, saves_special_bodies, slowmo_meter, wheel_items. Why each fails there was not looked into.
Too slow for a lane: hunt_move and jungle_chase (900 s limit); pain_voice passed in 725 s, over the 600 s it would get.

## 4. The slowest tests
Time on this PC when nothing else plays, from the ledger (playthrough_messy is its step budget plus loading):

| test | seconds | what it spends them on |
|---|---|---|
| playthrough_messy, 3 levels | up to 580 each | 480 s of play per level, on purpose |
| throw_repeat | 429 | many throws; in a lane now |
| saves_waiters | 307 | real-time waits; in a lane now |
| hunt_move | 287 | not RUN_ALONE |
| saves_c1_4_staff | 278 | two 120 s real-time watches; in a lane now |
| saves_main_menu_load_guard, patdown, jungle_chase, sprint_modifier | 198 to 211 | |
| guard_patch_stack C4_1 | 189 | no game, CPU only |
| minigun_walk, gate_lines, pain_voice, saves_browser | 175 to 187 | |

snapshot_ctx (253 s) also ranks high, but only because it was queueing in busy runs. The save tests wait in real time because
the plugin works on the wall clock. I found no cut that checks the same, so no test was shortened. The only one that sets the length of the
Windows chain is playthrough_messy: 1740 s of about 2750 s. Finding out why it fails in the lanes would gain more than any other single test.

## 5. Estimate for the next full run
A model replays the 530 jobs of 12-24 with today's rules. It assumes no other session's games (`--hold`) and was not checked against a real run.

| | that run | model |
|---|---|---|
| main pass | 94 min | 60 min; 58 with `--share` |
| re-runs, if the same 17 tests fail again | 151 min | 28 min |
| total | 245 min | about 90 min |

- `--share` gains only about 2 min in a held run, because the lanes already take most RUN_ALONE tests. It should help more without `--hold`,
  where a RUN_ALONE test has to wait until all four slots are free; that gain was not measured.
- Fewer real failures shorten the re-runs directly. More lanes (6 or 8) hardly help.
- A laptop that is away, or lanes that are not free, make it longer.

Start it with: `python tests/run_all.py --compile --smoke --hold --share`. Through ship.py: set `C47_SHARE=1` (ship.py holds the lock itself).

## 6. Open
- test_remote_agent failed twice in 6 runs today ("busy headline": 1 test running instead of 2). It looks 2 s after starting two
  fake tests, which can be too early on a busy PC. Not changed.
- takedown_install and takedown_port do not run in worktrees: they look for the Contracts data beside the worktree.
- guard_patch_stack needs no game, so it could run beside the RUN_ALONE chain. Not done.
