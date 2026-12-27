# Headless Codename 47 (2026-11-29)

Run the real game off-screen, without taking focus or the mouse, several copies at once, faster than real time,
driven entirely from Python. Everything is done in memory at launch: no game file is changed.

## Use

```python
import sys; sys.path.insert(0, r"J:\GameDev\C47\tools\re")
from headless import Game
g = Game("C1_4", cmds=["god 1"])     # ~5 s until the level's scripts are compiled and running
g.speed(8)                           # game time runs 8x faster than wall time
g.capture_log()                      # script System.print / ip.uprintf + engine log -> g.log / g.take_log()
g.capture_text()                     # every shown text key (HUD warnings/info, prompts) -> g.take_text()
                                     #   (or Game(..., text=True) to hook from the first frame)
g.cmd("giveall")                     # console command
g.hold("forward", 1.5); g.turn(200); g.press("action"); g.click()   # input, per instance
print(g.time())                      # game time as scripts see it (System.GetTime)
g.shot("x.png")                      # screenshot (PrintWindow works off-screen)
g.close()                            # WM_CLOSE, 0.1 s
```
**Lockstep (frame-exact, repeatable):** `Game(level, lock=True)` - every frame waits for Python, advances exactly 1/30 s
and draws its random numbers from game time. `g.step(frames)`, `g.advance(secs)`, and `hold()` / `press()` count
frames; input posted between steps is read by the next frame. Two runs with the same inputs end identical (47's
position and facing to the centimetre; `tests/test_lockstep.py`). Startup is frame-exact too: the level loads during
engine init (before frame 1), then exactly 65 frames run before the game counts as ready (game time 65/30 = 2.1667 s every
time) - readiness must not depend on when Python looks, because 47's 30 Hz turn logic keeps its own phase.
**System.dll gate (2026-12-21, flaky-2):** until then a few frames ran on the REAL clock before _startup's poll patched
the clock and the seed (game time 0.01-0.1 s at frame 1, a smoothed dt still converging), so game time at "ready" was
2.146-2.177 s, different every run, and the NPCs' first random choices too: C4_1 soldiers were 2-30 cm apart at 2.8 s
with identical inputs (test_hunt_ai attacked after 0.8 s in some runs, 2.6 s in others) and the strangle of
test_garrote_camera ended on a different heading. Now deterministic games patch hitman.exe's
`call [LoadLibraryA]("System.dll")` (0x4010c2) while suspended: a stub loads it and spins until _startup has patched
system.dll (`GATE_SITE`). Game time is 0 at frame 1 and exactly 65/30 = 2.1667 s at ready, and two runs of C4_1 give
the same positions of every character for 20 s (with and without c47menu). The window may already exist while the
game thread waits there: never call a blocking window function on it during startup (SetWindowPos is ASYNC).
The gate also wraps system.dll's window calls before its window exists, so the window was never activated at creation
(before the gate it was, the wrappers came a few frames late; the real game's is, before any level plays). Its FIRST
activation runs WM_ACTIVATEAPP 1, WM_ACTIVATE 1, WM_SETFOCUS, a WM_KILLFOCUS to a helper window and WM_SETFOCUS back:
test_crouch_turn posts WM_ACTIVATE mid-crouch, and c47menu let go of the held crouch on that WM_KILLFOCUS (the stock
Turn_90_* played). Gated games now get one WM_ACTIVATE(1) at frame 1 (lockstep) / when the window shows, like the real
game. A gated lockstep game waits for frame 1 only after the gate is open (the outer poll opens it).
**Several games from one Python process (2026-12-21):** `test_desktop()`, the slot handles and the kill-on-close job are
created under one lock. test_lockstep starts its two games from two threads at once: the second thread got None from
test_desktop() and started its game WITHOUT the hidden desktop - from an agent's shell it died at once with exit code
0xc0000142 ("game exited during startup", about 1 run in 2 on the PC that day, the laptop flake too); from the owner's
terminal it would have opened on the owner's screen. Now a desktop that can't be opened raises instead. The slot-handle
race left a thread waiting on a NULL gate handle for ever ("still waiting for the slot gate" with nothing running).
A game that dies during startup reports its exit code; "no first frame" prints every game thread's stack.
**A message box at startup = an engine error (2026-12-21):** nobody can press OK on the hidden desktop, so the game
waited there for ever (main thread in SoftModalMessageBox -> NtUserWaitMessage). `_startup` now looks once a second
(`message_boxes(pid, desk)`) and fails at once with the box's text. The laptop's "no first frame" with 4 tests at once
was "ERROR: Game Release only supports packed scenes": the test's private level copy (`rrtest_*.zip`) was GONE - a
`remote.py` sync of the same checkout (each `remote.py run` syncs first) deleted it as "not on the PC" before the game
opened it. Syncs now leave `remote.MADE_BY_TESTS` files alone. private_level's 12 h sweep also judged a fresh copy
by its mtime, which shutil.copy2 takes from the source (an old cache file or TEST install level): it now uses the
creation time, else two tests in one chapter could delete each other's fresh copy the same way.
Uncapped: the OpenGL renderer looks up wglSwapIntervalEXT but never calls it, so the driver's vsync held every
headless run to the monitor refresh (165 fps here at any resolution); lock mode calls wglSwapIntervalEXT(0) on the
game thread (`game_thread_call`, a slot in the lockstep stub) -> ~600 fps in C1_4 = 20x real time.
`re/smoke.py ... --lock`: all 13 levels x 30 s of game time in ~18 s. In lock mode never
wait with time.sleep for game events - the game is paused until you step it. `step()` returns only once the game is blocked again at the start of the next frame (the stub counts blocks) -
returning when the budget hit 0 let the last frame still be running while the next input was posted, and one run in
a few then turned 47 one 5-degree tick further. `shot()` works in lock mode (PrintWindow
needs the game thread, so frames run with dt = 0 meanwhile: nothing moves). Lockstep also made the behaviour tests
2-3x faster (real wire kill 35 -> 13 s): no wall-clock waiting at all.

Test level copies: `headless.cached_level(chapter, build, key, depends)` builds a private copy once and reuses it
(cache in `re/headless_runs/cache/`, keyed on the build arguments and the size/mtime of the source zip and builder
scripts, so a rebuild of the mod invalidates it): a single behaviour test now takes 4-9 s instead of 10-35 s.

Menu shortcuts (lockstep, `Game(None)`): `g.menu_level_list()` boots to the level list; `g.menu_start_level("C2_1",
laptop_pages=4)` clicks that level (`LEVEL_ROWS`, the list's order: C1, C4, C3, C2, C5), Enter, waits for its briefing
laptop and pages on (4 Enters = Equipment in C1_2). Verified rows: C1_2, C2_1, C5_2 (no laptop: the mission).
`python re/menu_smoke.py` (60 s): the REAL route into every mission - menu -> level -> briefing laptop -> power
button -> mission running with 47, and the scene pushed must be the clicked level. 12 levels OK; C5_1 "The Setup"
can't be selected in the list with the test profile. `Game(..., own_profile=True)` gives a game a private copy of
the profile: HitmanDlc's "Hitman.sav" name string is patched per run to `rrXXXX.sav` (copied from Hitman.sav,
deleted on close), so laptop exits never rewrite the shared profile - the menu tests and menu_smoke use it.
Serial by default: with 4 menu games at once 2-5 start a level ANOTHER game picked. Not the cursor (`menu_point`
can find the drawn cursor via `menu_cursor()` and correct, opt-in `MENU_VERIFY` - it cost the laptop test a click, so off by default), not files (none change), not shared
DLL sections: every game's window class is the same "ZSystemClass  0" (system.dll formats a number into its
"ZSystemClass000" buffer - 0 in every instance, also when started one after another), and system.dll passes
start-scene commands with FindWindowA + global atoms (GlobalAddAtomA / RegisterWindowMessageA) - so a pick can
reach another game's window. The number: system.dll 0xffb0a00 loops n = 0..999, sprintf("%3d") (format at VA
0xffdaa70, used only there) into the buffer and takes the first n with no class registered IN THIS PROCESS
(GetClassInfoExA) -> always 0. Fix: replace "%3d" with 3 per-run characters - but it must be patched before
system.dll runs its window setup; the startup polling loop is too late. DONE: `Game(..., unique_class=True)` writes
a per-run suffix at the debugger's LOAD_DLL event (`watch.catch_crash(on_load=...)`) -> classes like
"ZSystemClassd70", and parallel menu games no longer start each other's levels (menu_smoke uses it). Left with 4 at
once: 1-2 clicks still miss (the profile's default level starts) - menu_smoke stays serial by default.
Menu and laptop by mouse (lockstep): `g.menu_point(x, y)` / `g.menu_click(x, y)` put the cursor tip on a 640x480
screenshot pixel and click. The menu cursor moves by posted deltas from the window centre, linearly (0.4 layout
units per pixel of the game's own DPI-virtualised client = 0.4 * 96 / system DPI per posted px: 0.32 on the owner's
125 % desktop, 0.4 at 100 %; `MENU_SCALE` is that fallback, and the first `menu_point` of a game MEASURES it from the
ZWindows root cursor, +0xd6/+0xde - 2026-12-21: the owner's main monitor dropped out overnight, the remaining
portrait display runs at 100 %, and every menu click landed 1.25x off; `RR_MENU_SCALE` forces a value), so the helpers slam it into the top-left corner and walk it over, one move per
`MENU_FRAMES` (5) frames; button messages are posted at the centre (a (0,0) lParam would fling the cursor to the
corner) after a short hover. From the real main menu: `w3,esc,w3,esc,w4,esc,w4,esc,w4,enter,w4,enter,w4` (two
intros and the cinematic each need an Esc; Enter -> profile -> level list), rows at y = 190 + 18 * i
(`tests/test_menu_click.py`, 4 s: clicking row 3 + Enter pushes C1_2's laptop). The briefing laptop: Enter pages
through Briefing / Mission / Target / Location / Equipment; Equipment checkboxes at x 150, rows y 130, 145, 160 ...
(C1_2); Enter on Equipment starts the mission. `tests/test_shop_buy.py` ticks / unticks two items and checks the
mission loadout from the log ("Inv pic not initialized yet for AmmoX" per starting item); the profile file
`Hitman.sav` keeps the loadout between runs, so that test restores it. Parallel runs: a game window that started
at the same time can leave ours "inactive", and an inactive game ignores the menu/laptop mouse (no cursor drawn,
clicks lost - flaky with run_all's 18 jobs, never solo). `menu_point` therefore posts WM_ACTIVATEAPP + WM_ACTIVATE
(active) first (`MENU_ACTIVATE`); since then the click tests run in the parallel batch again. ddraw.dll's cursor
imports are stubbed too (`CURSOR_FILES`), so D3D runs never warp or clip the real cursor.

`Game(None)` boots normally to the main menu (no DefaultScene): Esc skips the intro, then Enter goes menu -> profile
-> level list -> loads the selected level (Kowloon by default) - the way to test real level transitions.
`Game("C1_HongKong/C1_1_Laptop.zip")` opens a laptop directly (its Enter at the last page exits: launcher limit).
Plugins: `Game(..., plugins=[path.asi])` loads our Rust .asi builds before the renderer, like the ASI loader.

Crash catching: `Game(..., crash=[])` attaches a debugger before the game runs (`watch.catch_crash`) and records every
exception: code, address, registers, the memory they point at, the stack and the module map (HitmanDlc may load at a
non-preferred base in such runs). First-chance exceptions are passed on to the game's own handlers.
`crash_hook=fn(pid, event)` runs while the game is stopped at an exception; `crash_bp=(address, fn(pid, ctx))` puts
an execution breakpoint on every thread from the very start (catches code that runs during level loading, before
lockstep or any tool could attach) and calls fn at each hit.

Memory patches: `Game(..., patches=[(module, rva, bytes)])` writes them the moment the module maps (read-only pages
too, `patch_memory`). Note: for HitmanDlc's laptop shop table that is already too late - test such data patches on
a temporary file copy instead.

Objects: `g.hero_pos()` (x, y, z in cm, Y up) and `g.hero_yaw()` (degrees) read 47 straight from memory -
`g.hero()` finds his object by scanning the ZSysMem object table ([sysmem+0xd], refs are (serial << 18) | index
with serials at [sysmem+0x9]) for the player class vtable (HitmanDlc 0xfec9eb4, only 47 has it); character objects
keep a 3x3 rotation at +0x8c4 and the position at +0x8e8. `g.obj(ref)` resolves any script ref.
Other characters: `g.characters()` lists every scripted character's track-link object (vtable RVA 0x20a998 - what a
script's TrackLinkObj.Ref() resolves to) and `g.char_pos(tlo)` reads its position at [[tlo + 0x44] + 0x8] (checked:
110 in C1_4, patrolling ones move 4-9 m in 8 s; a dragged body follows 47 at 20-40 cm, `tests/garrote_setup.py`).

Reverse-engineering helpers (`re/watch.py`): `watch(pid, addr, size, kind, secs)` = who reads/writes an address
(hardware data breakpoint; DR addresses are aligned down to the size, so a 4-byte watch at +0x21 also catches
reads of the dword at +0x1d); `trace_calls(pid, func, nargs, secs)` = every call of a function with its return
address and stack arguments (execution breakpoint + resume flag); `watch(..., stack=n)` also records n dwords from
the stack at each hit (return addresses when the access is inside a small helper such as a matrix copy).
`re/find_yaw.py` finds 47's orientation matrices (left-handed: det -1) and samples them per game frame;
`re/turn_capture.py` / `re/turn_model_steps.py` capture slow-motion frames of a turn.

Every game a `Game` starts sits in a Windows job object with kill-on-close: if the Python process dies without
`close()` (exception before close, a `timeout` kill, a debugger left attached by `crash=`/`crash_bp=`), Windows ends
the game too, so no stray hitman.exe keeps the test install's DLLs locked. `Game(..., keep=True)` opts out.

Tools built on it:
| Command | What |
|---|---|
| `python re/smoke.py all --secs 60 --speed 8 --cmd "god 1"` | every level, 7 at a time: OK / CRASH / HANG / ERROR-DIALOG + screenshots and `test-results/headless_sheet.png`. 13 levels x 60 s game time = 27 s. |
| `python re/soak.py [120] [C1_4 ...]` | every level, 4 at a time, with all shipped plugins (c47hud, c47menu, c47turn) under seeded random play (walk/run/sneak, turn + look, V views, quick keys, fire, item menu, laptop + Esc/Backspace, arrows) for N s of game time: OK / CRASH with the last actions. 13 levels x 120 s = ~4 min. |
| `python re/compile_check.py all --errors` | every level: all AI scripts compiled at load (13 levels in 16 s). |
| `python tests/test_tzun_warnings.py --speed 16` | automated behaviour test from the script log (2 s). |
| `python re/headless_selftest.py` | background simulation, no focus stealing, two instances. |
| `python tests/run_all.py [--compile] [--smoke]` | every `tests/test_*.py` in parallel (each on its own private level copy, `headless.private_level`) - 4 checks in 21 s. |

## QA guards (2026-12-20; tasks/notes/qa-research.md top 3, rules in tasks/REVIEW_PLAN.md "Tooling")
- **Blank captures raise.** `Game.shot(path=None, blank_ok=False, expect_change=False)` checks every picture
  (`re/shotcheck.py`, also in hclib / h2lib / bmlib `shot`): one flat colour or smaller than 8x8 -> saved, then
  `shotcheck.BlankShot("BLANK SHOT: ...")`. A test that WANTS a black frame (curtain, fade) passes `blank_ok=True`. A
  picture byte-identical to the game's previous one is marked `img.info["same_as_previous"]` and logs `SHOT SAME`
  (static menus repeat legitimately); `expect_change=True` makes that raise too.
- **Log agrees with verdict.** run_all turns a PASS whose output matches `run_all.LOG_DENY` (Traceback, "not up
  after", "timed out", "could not", "BLANK SHOT", "CRASHLOG: game died", ...) into `FAIL(log)` with the line shown. A
  test accepts a phrase with one line `LOG_OK = ["phrase"]` plus a comment why. A PASS that printed `SKIP: ...` (no
  Contracts install, opt-in) is shown as `NORUN`, not counted or cached as a pass.
- **Can the test fail?** `python tests/lint_tests.py [name]` (static, 2 s; run_all prints its findings first): no
  non-zero exit outside `--stock`, crash-only, FAIL printed but exit 0, docstring tolerances missing from the code.
  Accepted exceptions with a reason: `tests/lint_tests_allow.txt`. Measurement-only tests: `MEASUREMENT_ONLY = True`.
- **Mutation proof.** A test declares `MUTATE = [("feature_off", "recoil"), ("ini", "c47menu", "Menu", "RecoilDeg",
  "0"), ("no_plugin", "c47menu"), ("const", "MAX_COST_MS", 0.0), ("env", "NAME", "v")]`;
  `python tests/mutate.py recoil` runs it normally (must PASS) and once per sabotage (must FAIL, with the
  `MUTATE applied` line seen). headless applies ini / no_plugin from env `C47_MUTATE` (`headless.mutate_plugins`).
  Results: `test-results/mutation.json` (last proven red). Write or change a test -> run mutate on it once.
- **Flake ledger.** Every run_all result is appended to `test-results/history.jsonl` (test, st, machine, rc, secs,
  rerun, flaky, commit, date). `python tests/flakes.py [name] [--last 20] [--all]` = flake rate per test and machine
  over every checkout's ledger. `tests/QUARANTINE.txt`: those tests still run and are shown (QFAIL block) but don't
  fail the run; enter at > 10 % flaky, leave after 20 clean runs, at most 4.

## Golden pictures (2026-12-21; `re/golden.py`)
For picture tests that judge fixed pixel boxes ("the HUD ink is at (10,10)-(112,54)", `FOG_BOX`, "AO buffer rows
y >= 60"). When the camera, FOV, resolution or load timing changes, such boxes quietly look at something else
(2026-12-21: plugins loading before the renderer switched the real widescreen FOV on; `test_fog_grade`'s box ended
up on a near tree trunk). A golden check of the same frame fails loudly instead, with a diff picture.
```python
import golden
res["scene as blessed"] = bool(golden.check("my_test", "scene", img))           # img: g.shot(p), a PIL image or array
res["HUD panel as blessed"] = bool(golden.check("my_test", "hud", img, region=(0, 0.5, 0.5, 1),   # fractions 0..1
                                                masks=[(0.02, 0.6, 0.2, 0.7)]))                 # parts that change
```
- **Bless:** `python tests/test_my_test.py --bless` (or env `C47_BLESS=1`) writes the goldens. That run reports
  FAIL on purpose; run again without it. Never blessed under mutate.py. Look at the blessed picture before you trust
  it. **No golden = FAIL** ("NO GOLDEN at ... run once with --bless"), never a silent pass. A size change (other
  resolution, widescreen on/off) = FAIL "size changed".
- **Where:** `tools/test-results/goldens/<COMPUTERNAME>/<test>/<name>.png` + `.json` (size, date, git head, masks,
  region). Per machine (another GPU renders other pixels), so tests that `import golden` stay on this PC
  (`remote.local_only`). Git-ignored game imagery: never commit or upload it. Each checkout blesses its own; env
  `C47_GOLDENS=<dir>` points a worktree at another folder (e.g. the main checkout's) on purpose.
- **On FAIL:** `tools/test-results/golden_diff/<test>_<name>.png` = golden | now | difference x4, the changed tiles
  boxed in red. Intended change (new look, moved camera after you re-checked the boxes): re-bless.
- **Metric:** tiles of 16 px at 480 lines (scaled with the height; `tile=` to override). Per tile and RGB channel:
  structure = 1 - SSIM (7x7 box windows), colour = mean |diff| / 255. A tile CHANGED when max(structure, 4 x colour)
  > 0.02 (`TILE_LIMIT`). Score = fraction of judged tiles changed; FAIL above `LIMIT` = 4 %. Tiles more than half
  masked (or outside `region`) are not judged. numpy + PIL only (the laptop has no cv2 / scipy).
- **Why a fraction, not the worst tile (measured 2026-12-21, PC, C1_1 / C1_2 at 640x480, 3-6 runs each):** a
  lockstep run's FIRST shot is usually byte-identical run to run (0 tiles), but not always (1 of 6 post_ssao runs:
  10 tiles, under load with 4 games at once). Later shots in the same run drift: frames at dt 0 between shots still
  advance frame-counted things (walkers, signs, leaves), so one tile can change completely (worst tile 0.235) while
  few tiles change in all. Spread on an unchanged build: 0-25 of 1200 tiles (max 2.1 %). A known small legit
  change, the whole scene one lockstep frame later (warm 21 instead of 20): 0.5-2.4 %. Real effect changes:
  bloom strong 31 %, SSAO 45 %, FXAA 64 %, AO buffer view 100 %, C4_1 grade 200 % + fog follow vs stock 100 %.
  Default-strength bloom vs off is only 2.8 %: below the limit - a golden does not see subtle effects; judge those
  with the test's own numbers, and golden the exaggerated shot (post_bloom goldens "strong", not "on").
- **Small things (a HUD panel):** pass `region=`: both pictures are cropped to it (tiles start at its corner), so the
  fraction is of the panel, not the screen; use a smaller `tile=` (8) if the region is under ~10 tiles across. Mask
  anything that counts (fps, debug numbers, clocks). Keep the region on the element itself when the camera isn't
  pinned: tests that reach the mission through the menu (wall-clock waits) see the street behind a HUD corner shift a
  few px run to run - hud_bars' bottom-left quarter changed 40-50 % on an unchanged build, the bars' own pixels by
  at most 6 of 255. A region taken from the plugin's own rects (hud_bars) still catches a drawing change.
- **Converted so far:** post_bloom / post_fxaa / post_ssao ("scene" = the first, all-off shot that the fixed HUD
  boxes and AO rows were set on, + the effect shot), fog_grade ("scene" + "fog_box" = FOG_BOX itself + "grade200"),
  hud_bars ("bars": the two bars, cropped to their rects, the gap masked - checks 2-3 only read the rects the plugin
  reports, so this is the first check of what it draws). The post tests got a `MUTATE` const that leaves their effect
  bit off (BLOOM / FXAA / AO = 0); fog_grade (STOCK) and hud_bars (ini Meter / SuspicionMeter = 0) kept theirs. All go
  red under mutate.py with the golden lines among the failures (2026-12-21). `tests/test_golden.py` (static, 1 s)
  checks golden.py itself: missing = FAIL, bless, masks, region, size change, no blessing under mutate.

## Second machine (the laptop) - 4 more game slots (2026-12-01)
`tools/remote.py` adds the owner's laptop as a second pool of headless slots, and `tests/run_all.py` uses it by itself:
- **Reach:** ssh alias `c47laptop` (env `C47_REMOTE_HOST`): standard account `c47runner`, key login only, shell cmd.exe.
  The laptop holds the runner bundle (`make_runner_bundle.py`) at `C:\GameDev\C47` with its own Python
  (`python\python.exe`, numpy/pillow/capstone/pefile). run_all checks `ssh -o ConnectTimeout=3 -o BatchMode=yes` once
  (3 s when it is asleep); unreachable or `C47_REMOTE=0` = this PC only, with no message.
- **Sync:** every checkout has its own laptop folder `C:\GameDev\C47-slots\<checkout folder name>` (worktrees build
  their own plugins / levels / test install). `remote.sync()` compares size + whole-second mtime of the bundle parts
  (tools, mod/assets, mod/setup, mod/features.ini, AGENTS.md, the TEST install, the clean install; not test-results,
  headless_runs, caches) and sends only what differs in ONE tar stream; files gone here are deleted there. A new
  folder starts as a copy of the bundle made on the laptop (first sync of a worktree: ~14 s, 186 MB). Nothing to
  send: ~0.7 s. One sync at a time per checkout (mutex `Local\C47LaptopSync_<name>`). A file the laptop can't write
  (held by a running game) fails the sync and run_all uses this PC only, with one line saying so.
- **Run:** `remote.run_test(["tests/test_x.py"])` runs the test in that folder with the C47_* / RR_* / C47GFX_*
  environment of this side (+ C47_CRASHLOG=1), times it out 30 s before run_all's limit (the test process is killed;
  its games die with its job object), and returns exit code + output; every file the test wrote under
  `tools/test-results` comes back to this checkout's test-results. run_all saves failures in `test-results/failed`
  as before, then re-runs them HERE: failed on the laptop + passed here = `FLAKY laptop>pc`.
- **Slots:** laptop jobs from every session on this PC share named mutexes `Local\C47LaptopSlot0..3` (one per test,
  env `C47_REMOTE_SLOTS`). On the laptop, ssh sessions all run in session 0 and share the `Local\` namespace
  (checked: the 2nd ssh session's CreateMutex got ERROR_ALREADY_EXISTS), so headless.py's own slots there also cap
  its games at 4 (a two-game test like test_lockstep may wait there for its second). The laptop's desktop: see
  `_interactive_winsta` (no hidden desktop in the non-interactive ssh window station).
- **Placement** (`run_all.Dispatch`): a job goes to whichever machine has a free slot first - this PC's slots are
  peeked (`remote.local_free_slots`, a take-and-give-back of each `Local\C47HeadlessPlace%d`), and a job started here
  holds back one slot for 10 s until its game has taken a real one. RUN_ALONE tests, `--compile`, `--smoke` and
  `remote.LOCAL_ONLY` (tests that need this PC) stay here, and so does every test whose source takes screenshots
  (`remote.SHOT_MARKS`: `.shot(`, `menu_px(` ...): over ssh the laptop's captures come out empty (973-byte PNGs,
  test_anisotropy's shot missing in the 2026-12-01 ship). A laptop test gets at most `C47_REMOTE_TIMEOUT` (300 s; the
  agent cuts it to 3x the test's last PASSING time there, at least 120 s) and `C47_SLOT_WAIT=60`, so a hung one costs
  minutes before its re-run here. If the laptop's own headless slots are all held by something remote.py didn't send
  (a run_all started on the laptop: three 870 s timeouts in that ship), the agent answers BUSY at once and the test
  runs here (the laptop is retried 30 s later). A test that failed or hung ON THE LAPTOP is sent to this PC for the
  next 6 h (`C47_REMOTE_BAD_FOR`; status.json "bad", cleared by a laptop pass or `python remote.py forget [test ...]`).
  **Laptop games run WITHOUT the crash catcher** (`C47_CRASHLOG=0`; `C47_REMOTE_CRASHLOG=1` forces it): with
  watch.catch_crash's debugger attached, laptop games sometimes never opened their window, and a lockstep game then
  waited for frame 1 until the test timed out (every laptop stall from 2026-11-30 22:00 on). Isolated 2026-12-01 with
  `tools/scratch/laptop_diag_lock.py` (a normal game, then a lockstep game, in one process): CRASHLOG=1 -> the 2nd
  stalled (45 s "granting a frame", no window); CRASHLOG=0 -> both started in ~5 s. Not seen on this PC. A laptop
  failure is re-run here with the crash catcher, so no crash report is lost. The sync also carries `build/release` (test_dinner,
  re/place_near_post.py) and `remote.SHARED` files from beside the checkout into C47-slots at the same place
  (`mind palace/tools/c47_to_glb.py`, imported by re/testcopy.py). With the laptop up the RUN_ALONE chain starts AT ONCE
  here instead of after the parallel batch, while the laptop runs the rest. The summary's 3rd column says where.
- **Laptop gaps closed (2026-12-21 nightly: 26 FLAKY laptop>pc, run time doubled):** the sync now also carries
  mod/handmade, mod/eax_tuning.ini, plugins/*/src (static source checks), tasks/notes/training-tips.md (bundle `PARTS`)
  and the two music previews (`remote.FROM_MAIN`: from the main checkout when a worktree lacks them). A new worktree
  folder takes parts the bundle lacks from `C47-slots\C47` (laptop-local copy, not the network). SHARED files are
  looked up beside the main checkout too, and never deleted there when this PC can't find them (a `.claude\worktrees`
  sync used to delete c47_to_glb.py). `remote.LOCAL_ONLY` names what the laptop cannot do: scipy users, other Hitman
  games' sounds, GPU pixel limits, two wall-clock tests. A long test may raise its laptop limit with one source line
  `REMOTE_TIMEOUT = 600` (`remote.test_budget`; test_hunt_move, test_jungle_chase: 280 s there alone).
- **Screenshots on the laptop (2026-12-20):** `tools/laptop_jobs.py` runs tests inside the test account's SIGNED-IN
  session (sign in as c47runner on the laptop once after each boot, then switch back to your own account). It starts
  from c47runner's Startup folder (`python remote.py runner-install` puts the .vbs there; works while paused) and
  beats `C47-slots\jobs\runner.json` every 2 s; while that is fresh the agent hands each test to it (job files in
  `C47-slots\jobs`) instead of running it in session 0, and `remote.local_only` lets screenshot tests go to the
  laptop. `python remote.py caps` says whether it is up. `C47_LAPTOP_DIRECT=1` forces the old ssh-session path.
- **Dashboard:** `pythonw tools/sysmon.pyw` - PC / laptop / Qwen load, game slots here (headless.py writes
  `test-results/slots/<pid>.json` for each test that holds or waits for a slot), run_all progress, RAM by program;
  logs every 2 s to `test-results/sysmon/<date>.csv`.
- By hand: `python remote.py sync`, `python remote.py run tests/test_lockstep.py`, `python remote.py list`,
  `python remote.py drop <name>` (delete a removed worktree's laptop folder; ~0.8 GB each, the laptop has ~78 GB free).
- Refresh the base bundle on the laptop after big changes (fewer files to send for new worktrees): make_runner_bundle
  then `tar -cf - C47 | ssh c47laptop "tar -xf - -C C:\GameDev"` from Git Bash (never pipe binary through PowerShell 5.1).

**On the laptop: "Laptop tests" window (when is it safe to close the lid?).** Sign in to the laptop as yourself and
double-click `C:\GameDev\C47-slots\viewer\Laptop tests.bat` (pin it or put a shortcut on the desktop; every sync
refreshes it from `tools/laptop_viewer`). A small always-on-top window shows the 4 game slots (test, who sent it, how
long it has been running), the last 20 results, and a big line at the top: green **Safe to close** when no test is running and
nothing arrived in the last minute, red **Busy: N tests running, ~X min left** otherwise (X comes from each test's
last time on the laptop). Before closing the lid, press **Pause, I'm closing the laptop**: the PC then sends no new
tests or syncs (run_all says "laptop paused by its owner" and runs the rest on the PC), the running ones finish, and
the line turns green "Safe to close (paused)". **Resume** lets the PC use the laptop again. Closing the window changes
nothing. How it works: every agent call updates `C:\GameDev\C47-slots\status.json` (busy slots with a deadline, so a
test whose ssh died drops out; recent results; durations; last contact) under the laptop mutex `Local\C47LaptopStatus`,
and refuses work while `C47-slots\_control\pause.flag` exists (checked under the same lock as claiming a slot). The
agent gives BUILTIN\Users read on C47-slots and modify on `_control` once (icacls, marker `_control\acl_v1`), so your
own account can read the status and write the flag. The window is PowerShell 5.1 + WinForms (`laptop_viewer.ps1`),
because the laptop's test Python has no Tkinter and nothing extra gets installed there. `laptop_viewer.ps1 -Once`
prints what it would show (tests/test_remote_agent.py uses this with a fake laptop). env `C47_SESSION` sets the
sender name the window shows (default: the checkout folder name).

## How (all addresses at the DLLs' preferred bases; they load there)

| Problem | Fix |
|---|---|
| Hitman.ini must be edited per run | `hitman.exe @C:\path\run.ini` (re47 `WinMain`): each run writes its own ini to `re/headless_runs/` |
| one instance only (mutex `Hitboy`) | process created suspended; `je` at hitman.exe `0x401062` (GetLastError == ERROR_ALREADY_EXISTS) -> 6 NOPs |
| game pauses without focus | System.dll frame function `0xffae110` waits for messages while `sysinterface+0x3991` (focus flag, set by WM_SETFOCUS / WM_ACTIVATEAPP) is 0: `jne` at `0xffae12e` -> `jmp` |
| render DLL grabs focus and the mouse | its imports SetForegroundWindow / SetFocus / SetCapture / ClipCursor / SetCursorPos / ShowCursor -> stubs; ShowWindow -> wrapper forcing SW_SHOWNOACTIVATE. Patched the moment the DLL is mapped (2 ms polling) |
| window visible | moved to (-4000,-4000) without activation |
| games with sound crash each other (0xc0000005 at sound.dll+0x764a) | Sound.dll's stream thread waits on named events (`StartStream`, `StopStream`, `TerminateStreamThread`) that all programs of the Windows session share, the owner's game too: each game with a `SoundDll` line gets its own names when the DLL is mapped (`stream_name_patches`, 2026-12-25). By default headless runs leave `SoundDll` out of the ini (`sound=True` keeps it). NOTE: without Sound.dll the AI hears nothing (no Msg_Sound events: footsteps, shots, impacts) - tests of AI hearing need `sound=True` (and RUN_ALONE) |
| sound=True also loads the shipped plugins | the widescreen fix's ASI loader is dsound.dll (pulled in by Sound.dll), so with sound the TEST install's scripts\*.asi load like in a player's game: don't inject the same plugins too. `tests/test_real_loader.py` checks that path (loader brings c47hud/c47menu/c47turn/h1w, V and quick keys work) |
| A posted key press does nothing | a `plugin_call()` (remote thread) between presses in lockstep makes the next posted key press get lost: in input tests read plugin exports only at the end (shot() is fine) |
| `remote call timed out` while loading plugins | remote calls suspend every game thread; a plugin worker caught inside the loader lock (e.g. c47menu loading user32 at start) deadlocks the next remote LoadLibrary. Load c47menu (any plugin with a start-up worker) LAST. Harness-only: the real game never suspends threads |
| console input | `ZSysCom` vtable[14] `AddCmdText(fmt, ...)` called with a remote thread (cdecl) |
| script prints | `System.print` (gsc `0xfbf6bc1`) logs only if `sysinterface+0x398a` is set (ScriptDebugPrint); `ZSysCom::LogMessage` sends WM_COPYDATA to the ZDebug viewer hwnd at `syscom+0x1F` once `syscom+0x12` is 1 and the float `sysinterface+0xa75` (EnableDebugOptions) is non-zero. Each Game gets its own message-only listener window |
| game time | double at `sysinterface+0x37c5` |
| faster than real time | System.dll `0xffb1010` (sysinterface vtable[35]): dt = ticks / freq (`+0xa61`), clamped to 1 s, smoothed (0.3/0.7), capped at 0.1 s, then x float `sysinterface+0x398d` (1.0) -> write 8.0 for 8x. Tested up to 16x: same AI behaviour (Tzun warning sequence) |
| repeatable fast time (virtual clock) | `Game.virtual_clock(1/30)`: the 10 bytes at System.dll `0xffb105d` (`fild` wall ticks; `fdiv` freq) -> `fld qword [dt]`, so every frame steps exactly dt (x `speed()`). C1_4 runs ~164 fps headless -> 5.5x, with `speed(2)` 10.9x; Tzun sequence identical in shape (+-0.5 s). The engine's own fixed-step flag (`+0x38f1`) advances 1/30 per frame too but stalls script sleeps - don't use |
| repeatable random numbers | `Game(..., deterministic=1/30)`: virtual clock from the first frame + `SEED_PATCH`. The engine RNG (ZSysInterface vtable[0xf4], LCG `state*69069+1` on `sysinterface+0x3a37`, used by script `System.random` and the AI) is reseeded EVERY frame from a millisecond clock (System.dll `0xffb17bb`: vtable[0x128] -> vtable[0xf0]); the patch seeds it from the high dword of game time instead. Checked: two runs give the same RNG state at all 648 common frames (0 of 6 without). Still not frame-exact: posted input lands on whichever frame is current, which depends on CPU load |
| quit | `WM_CLOSE` (0.1 s). The `exit` console command does not end the process |
| shown text | Locale.dll `ResourceTableAdapter` vtable (`0xfbe0148`) slot 0 `GetEntry(prefix, key)` -> stub storing (game time, key) in a 4096-entry ring, then the original. Catches HUD warnings/info and prompts; dialogue subtitles are resolved elsewhere (HitmanDlc parses resources.xml itself) - scripted speech prints `RRSAY <key>` instead |
| private test levels | the engine loads a level zip under any name (`C1_HongKong/rrtest_<id>.zip`) -> tests never share files |
| input | posted WM_KEYDOWN/UP with scan codes in lParam (bindings are by scan code), WM_MOUSEMOVE relative to the window centre (the game re-centres the cursor itself; that is stubbed), WM_LBUTTONDOWN/UP (posted at the window centre = zero move). Menu/laptop cursor (lockstep): `menu_point` / `menu_click`, see Use |

Other findings on the way: `sysinterface+0x38f1` set = fixed 1/30 s timestep per frame (demo playback mode;
`RecordFile`/`PlayFile` ini keys record/play input). Console has `startscene`, `reloadengine`, `printstatus`.
`ip_timemultiplier` lives in the render DLL and does not change script time.

## Not done yet
- Dialogue subtitles as text for vanilla (non-RR) dialogue: Dialog.ShowText is a native interface implemented in
  HitmanDlc (descriptor table in gsc.dll). Our scripted speech prints `RRSAY <key>`. Only Locale.dll parses
  resources.xml, and its GetEntry(key) (vtable slot 1) calls GetEntry(prefix, key) (slot 0, hooked) through the
  vtable, so the hook sees every lookup - subtitles are therefore looked up earlier and cached. The subtitle itself
  is a ZLINEOBJ "SubTitles" created in HitmanDlc 0xfd43970 (SubTitles.cpp); hooking its text setter is the next step.
- NPC facing (positions work, below).
- Switching levels inside one process: the engine's reload path (sysinterface+0x3bca = 1, what the ini command
  `reloadengine` sets; `startscene` only stores the DefaultScene setting via [sysinterface+0x59]->vt[0x44](2, name, 0))
  shuts the engine down cleanly and then the process exits (code 1) instead of restarting. Console text never reaches
  these commands (they are ini/command-line only). A new process costs ~4.5 s, so tests just start one each.
- Truly no rendering (a null render DLL): not needed so far; a hidden 800x600 window costs little.
- Dying in a DefaultScene boot ends in "Game Release only supports packed scenes": use `god 1`.
- `C47_WIDE=1` (env): every Game runs like the owner's setup - the widescreen fix (private copy of
  mod/setup/scripts h1w.asi + h47.ini, loaded first) at 1280x720. `menu_point` / `menu_click` then write the menu
  cursor directly in layout units (ZWindows root +0xd6/+0xde; the 640x480 menus sit centred) instead of walking it
  with posted moves. Full-suite wide run 2026-11-30: 40 of 49 pass, no game deaths; the rest are assertions tuned to
  640x480 screenshots (diff thresholds, slider / row positions) - the tests that matter (controller, menu keys,
  messages, quick restart, menu click) pass at 1280x720 when run alone.
  `menu_px(x, y)` maps a 640x480 menu coordinate to the screenshot pixel. Update 2026-11-30: full wide suite 50/50
  (the laptop is centred in the wide logical screen like the menus; the old "4:3 laptop" note was a screenshot-crop
  artefact, see the C47_WIDE screenshots note below).
- Lockstep `shot()` runs frames with dt = 0. Don't take one in the middle of an animation you then keep playing with
  capture_log on: test_garrote_drag (removed 2026-12-20) crashed the engine's pool allocator (system.dll 0ffc767e) 4/4 that way and 0/4
  with the shot moved after the walk. Not reachable in real play (frame time is never 0).
- Real ASI loader + sound (Game(..., sound=True) on the test install, menu keys): the game sometimes dies with an
  access violation (EIP mid-instruction in HitmanDlc 0fdb7e40, called from 0fdb72c2; registers zeroed) - also with
  NONE of our plugins, only h1w (`scratch/gfx_c_crash.py --bare`, 2026-11-30). Not the mod; tests on that path retry a
  dead process (test_graphics_resolution part C).

## Keys the engine polls (2026-11-29)
system.dll's key query (ZSysInterface vtable +0x48) is `GetAsyncKeyState` - the physical keyboard. Posted
messages never reached it, and the user's own typing did. Every Game now points system.dll's import at a stub
reading a private 256-byte table that key_down/key_up keep current (`RR_NO_KEYTAB=1` = old behaviour). Most
game input is message-based (keymaps, laptop pages); the polled path matters for e.g. the laptop main state.
`g.menu_drag(x0, y0, x1, y1)` drags with the button held (sliders ignore clicks on the track).

- C47_WIDE screenshots (2026-11-30): `shot()` crops a wide render to the render size (sysinterface +0x21/+0x25; differs from the logical size under c47hud scale), not by bbox (the laptop leaves its right third black, which broke `menu_px`). Positions read from ZWindows objects are logical units: subtract ((lw-640)/2, (lh-480)/2) for menu coords. Tests that pass real screenshot pixels set `g.pixel_coords = True`.

- C47GFX_ASSUME_FOCUS=1 (headless.py sets it for every game, 2026-11-30): c47gfx gates the renderer's focus / cursor calls and drops input while the game is not the foreground window; a game on the hidden desktop never is, so it assumes it is in front. tests/test_focus_grab.py and test_run_background.py remove it. RR_NO_FOCUS_PATCH=1: the harness leaves System.dll's frame function alone (FOCUS_PATCH), so c47gfx's own RunInBackground patch is what keeps an unfocused game running. Note: a headless game counts itself focused (sysinterface+0x3991 = 1, active window of its own desktop) until it gets WM_ACTIVATE(0) / WM_ACTIVATEAPP(0).
- C47GFX_NO_DPI=1 (headless.py sets it for every game, 2026-11-30): c47gfx makes the game per-monitor DPI aware;
  on this machine's 125 % desktop an aware game's menus missed every posted-mouse click. Test games stay unaware;
  tests/test_dpi_aware.py removes the variable.

- C47_CRASHLOG=1 (run_all sets it for every test, 2026-11-30): each game gets the crash catcher (debugger) and
  close() prints `CRASHLOG: game died - exception ... at module+offset` when the game is gone; run_all shows it in
  FLAKY / FAIL lines. Tests that attach their own debugger (watch.trace_calls) set C47_CRASHLOG=0 (one debugger
  per process). "game died" = `headless.crash_verdict` (2026-12-21): an UNHANDLED (second-chance) fatal exception, an
  NTSTATUS exit code, or a fatal exception the game caught in its last 2 s outside kernel32's IsBad*Ptr probes. Before,
  the last handled first-chance exception of the run counted (c47menu's IsBadReadPtr probes made clean exits look like
  crashes, tasks/notes/exit-vs-crash.md). `re/soak.py --f5` also presses F5 (checkpoint save); it shares <game>\c47_checkpoint.bin with
  tests/test_checkpoint.py - never run them together.

- OPEN (2026-11-30): "read failed at 1d10a0" while the game is still ALIVE (test_shop_buy flakes; soak C2_1 on the
  crouch-applied PLAYTEST NEW copy, after a crouch / wheel / turn / fire sequence). 0x1d10a0 is inside the harness's
  own scratch area (inject.Remote VirtualAllocEx, ~0x1d0000: lockstep counters live there), so something in the game
  process frees or re-protects it. mem.read now says what the region became (FREE / protection / error code) -
  read that on the next occurrence. re/soak.py now also holds Ctrl (crouch) as a random action.

- FIXED 2026-11-30: the owner's real game closed silently whenever a test game was running. hitman.exe starts with
  CreateMutexA("Hitboy") and exits without a message if it already exists; MUTEX_PATCH only removed the CHECK in test
  games, they still CREATED "Hitboy". Now each test game renames it in memory first (MUTEX_NAME 0x4070f4 ->
  "T" + 5 hex): the owner can play while tests run.

- HIDDEN DESKTOP (2026-11-30, the owner's focus / keystrokes were taken by test games): non-visible games start on
  the desktop "C47Tests" (STARTUPINFO.lpDesktop; env C47_DESKTOP=0 = old behaviour). Windows there can never take the
  owner's foreground. Window lookups use EnumDesktopWindows; the log listener thread SetThreadDesktop's there. Windows
  doesn't compose a desktop nobody sees, so PrintWindow returns black: shot() instead reads the frame INSIDE the
  game - RenderOpenGL's SwapBuffers import -> wrapper calling glReadPixels(back buffer, render size) on request
  (_install_glcap / _gl_shot). tests/test_no_focus.py checks no game ever owns the foreground.

- (2026-11-30, likely cause found) with the crash catcher attached (C47_CRASHLOG=1) c47turn's disguise / garrote
  counters stayed 0 - test_disguise_drag and test_garrote_action failed with it. HitmanDlc does not always load at
  its preferred base 0x0fcc0000 (it varies run to run with what else sits there), and c47turn's checks of two
  sites with absolute addresses failed after a rebase, leaving those hooks off. Fixed in c47turn (reloc5); the
  tests still set C47_CRASHLOG=0 until re-checked with the catcher.
- C47_REBASE_DLC=1: the game is started with 64 KB reserved at 0x0fcc0000, so HitmanDlc always loads elsewhere.
  tests/test_rebased_hooks.py uses it; any plugin patch or test address must be written `va - 0x0fcc0000 + base`,
  including addresses INSIDE compared or patched bytes (push imm32 of a string, call [abs]).
