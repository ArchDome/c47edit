# test-throughput (game tests faster across sessions) - 2026-12-22/23

Branch `test-throughput`. Bottleneck (coordinator, 12-22 23:55): 1 game playing, 13 waiting, 9 of them RUN_ALONE (all 4
PC slots). 232 of 420 tests are RUN_ALONE (216 `True`, 16 `"timing"`); every one of them queued on this PC, one at a
time, while the laptop's 4 slots took only the other half (and none of the tests sessions run by hand).

## Part 1: the laptop as its own RUN_ALONE lane (08570577)
- `remote.Slots.take_all()` / `try_take_all()`: all 4 laptop slots (PC-side mutexes `Local\C47LaptopSlot0..3`) for one
  exclusive test, behind a gate `Local\C47LaptopGate` so single-slot takers can't starve it (as headless.py's slot gate).
  The laptop agent starts such a test only when all 4 of ITS headless slots are free (`need=4`, else BUSY) and shows it
  in slots 0..3 of its window. On the laptop the test's own headless.py takes all 4 places there too.
- `remote.local_only(test, alone_ok=True)`: RUN_ALONE is no reason; LOCAL_ONLY, Contracts, golden pictures and
  screenshots-without-the-signed-in-runner still are. 277 of the 292 RUN_ALONE-marked files pass it while the
  laptop's job runner is up (126 of those take screenshots and need it).
- `run_all.py`: one RUN_ALONE queue in run order, two lanes: the PC chain (any test) and the laptop lane (laptop-able
  ones, holding all 4 laptop slots). A test the laptop hands back (paused / busy / failed there in the last 6 h) goes
  back to the PC chain, or after it finished, runs here alone after the parallel batch. The laptop takes parallel jobs
  once no RUN_ALONE test it can run is left. Summary: 3rd column says where; last line adds
  `RUN_ALONE: N on the laptop, M here`. `C47_ALONE_LAPTOP=0` = the old behaviour.
- `headless._auto_laptop()` (direct runs, `python tests/test_x.py`): a RUN_ALONE test started while this PC's slots are
  taken waits for whichever comes free first, this PC (goes on as before) or all 4 laptop slots (the whole test runs
  there, its output and test-results come back, exit 0). A laptop FAIL is printed (last 12 lines, `laptop| `) and the
  test re-runs here, so a laptop-only flake costs time, never a false FAIL. Never with `C47_AUTO_LAPTOP=0` (run_all and
  mutate set it for their children; laptop runs carry it), `C47_REMOTE=0`, ship.lock, `C47_GAME` / `C47_MUTATE` /
  `C47_NO_SLOTS` / `C47_SHIP_RUN`, or a local_only reason.
- ship.lock: no laptop start of any kind (parallel jobs too) while a ship holds it and this run is not the ship's.
- Checked without games: test_remote_agent (fake laptop) +13 checks (need=4 refuse / run / slots 0..3, take_all gate,
  stop()); scratch dry_lanes.py (fake runners, real run_all main): normal / laptop Skip / laptop Pause all ran each
  RUN_ALONE test once, never two alone tests at once per machine, never an alone test beside a parallel one on the same
  machine; scratch dry_auto.py: 8 cases of _auto_laptop (pass -> exit 0, fail -> runs here, PC free / normal test /
  env off / C47_GAME / LOCAL_ONLY / ship lock -> stays).

### Part 1 proof with games (12-23, after merging main 40e2d8a0)
Same 16 tests (10 RUN_ALONE + 6 parallel), `tools/re/tp_before_after.py`, ABBA, `C47_SLOTS=1` (the coordinator's
one-game-at-a-time memory rule), C47_LOW_PRIO=1, other sessions' games running. B = `C47_ALONE_LAPTOP=0` (old), A = new:

| round | wall | where RUN_ALONE ran | result |
|---|---|---|---|
| B 19:54 | 2180 s | 10 PC | 16/16 (suspicion_gates FLAKY: laptop timeout, parallel test) |
| A 20:30 | 936 s | 6 laptop, 4 PC | 16/16 (saves_ragdoll, rating_load_rider FLAKY: failed on the laptop) |
| A 20:46 | 1136 s | 7 laptop, 3 PC | 16/16 (saves_ammo, saves_scene FLAKY: failed on the laptop) |
| B 21:05 | 1913 s | 10 PC | 16/16 |

Before 2046 s average, after 1036 s: **-49 %, about 2x** for this set. Log: tools/test-results/before_after.log (worktree).
The 4 laptop failures were all one thing: the game was gone right after a save / load ("read failed at 1d10d0
(VirtualQueryEx failed; read error 299)"), 4 of 4 save tests on the laptop's alone lane, 0 of 9 other RUN_ALONE tests.
Fix (remote.local_only): a RUN_ALONE test named test_saves_* or using saves_all_levels stays on this PC. Now 198 of 248
RUN_ALONE files may use the laptop. Why saves crash on the laptop alone lane is open (next account: run one there by
hand with `python tools/remote.py run tests/test_saves_ammo.py` and read its crash log; non-alone save tests like
saves_f9_dying pass there).
Direct run, 21:38: `python tests/test_first_shot.py` while this PC's slots were taken -> "running on the laptop (alone
there)", PASS, "this test ran on the laptop (exit 0, 66 s)".

## Part 2: timing gate (C47_GATES=1) - NOT RUN, handed over
Not run: the coordinator's memory rule (one game test at a time, 12-23) and "don't change how headless.py takes slots
tonight". Nothing changed: gates stay off by default (headless.py `_Slots.acquire`, run_all `alone_mode`). Next account,
when no other session runs games: `python tools/re/slot_bench.py --slots 4 --rounds 2 --gates` (6 / 8 only on a quiet
machine); turn gates on only if "timing gated" flakes no more than "slots=4".

## Part 3: which RUN_ALONE tests really need it
Static audit (scratch audit_alone.py: menu / mouse / screenshot / sound / shared-install / wall-clock / lockstep marks per
test, then reading each candidate). 232 RUN_ALONE tests:

| bucket | count | keeps RUN_ALONE because |
|---|---|---|
| menu route / clicks | 68 | cursor moves get lost under load (HEADLESS.md); menus are not lockstepped |
| screenshots | 42 | captures stale / mixed under load; many also judge pixels |
| wall-clock plugin logic | 40 | worker timers on GetTickCount; saves tests also write the shared C47Saves |
| mouse input | 28 | mouse moves lost under load |
| shared test-install state | 28 | rewrite Hitman.cfg / .ini / scripts\*.ini / C47Saves / a level zip of the SHARED install |
| sound | 8 | Sound.dll: 3+ games with sound crash |
| lockstep-only / no marks | 18 | candidates, read one by one below |

Most of the 18 were born RUN_ALONE (copied from a neighbour; first commit already had the line, no reason given).

**Candidates: RUN_ALONE = False** (lockstep, keys through the game's key table, private plugin folder + ini, private or
cached level, no menu / mouse / screenshot / sound / shared file):
camera_unlock_key, caps_run, crouch_toggle, side_step, stairs_walk, crouch_pose, strafe_pose.

**Candidates: RUN_ALONE = "timing"** (lockstep, but the plugin polls the fake pad on its wall-clock worker and the test
sleeps between steps): controller_map, pad_slowmo.

**Stay RUN_ALONE** (read, not flipped): death_cam, death_music (real menu route; death_music has sound on), slowmo_cheat
(menu route + a wall-clock loop), decals_long (mouse aiming), first_launch (copies the whole install, start-up timing),
gun_choice (runs test_glb_import's game part, timing); disguise_drag, door_guard, rebased_hooks are already "timing".

Proof: NOT RUN, handed over (nothing flipped). It needs the candidates running beside other games, which the one-game
rule ruled out. Next account: flip the 9 in a worktree (7 to `RUN_ALONE = False`, controller_map and pad_slowmo to
`"timing"`), then `python tools/re/tp_part3.py <worktree>/tools <log> 3` (C47_GATES=1, with 7 parallel fillers) and keep
a flip only if all 3 rounds are PASS (FLAKY = not clean).

