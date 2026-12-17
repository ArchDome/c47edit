# Quick playtests + presets - 2026-12-03

## Use
```
python tools/make_playtest.py quick "<title>" --preset suspicion.forgiving
```
- **Build inputs unchanged since the last green ship** (ship_state.json: build, sanity, package, install-check and
  test all done for this tree; changes only to notes / docs / tests / playtest presets / the ship tools themselves
  don't count): the package of that ship is reused, after `re/sanity.py` (~15 s). No build, no tests.
- **Otherwise:** `ship.py --no-backup` runs first. The build steps resume where they can, and the test step runs only
  the changed tests (skip-unchanged). The playtest is made only if that ship is green.
- Then it's the same as `make_playtest.py new`: numbered folder, kept state, notes, shortcut. PLAYTEST NOTES.txt
  says QUICK BUILD (which ship's package) and the preset.

- `--known-fail test_a,test_b`: those tests are **not run** (run_all.py `C47_TEST_EXCLUDE`); last_run.txt gets a
  KNOWN row with their last recorded result, and the playtest notes say NOT FULLY GREEN and list them.
- **Test budget**: quick's test step starts no test after 900 s (`C47_QUICK_TEST_BUDGET`; run_all.py
  `C47_TEST_BUDGET`). Tests still queued then are CUT rows: not run, not recorded, listed in the notes; they run on the
  next ship. Tests already running finish (worst case one test's 900 s timeout; laptop tests ran 700-800 s on
  2026-12-03). A failure after the deadline is NOT re-run alone and stays a FAIL, so it blocks the playtest: the
  hung test_graphics_preset had cost 2 x 900 s with the re-run. A load flake after the deadline therefore needs
  another quick run (the next ship re-runs it). With a budget, PC-only starts wait in run_all for a free game slot (remote.local_free_slots), not inside
  headless.py, so a queued test can be cut.
- `--must-run test_a,test_b`: queued first and never cut by the budget (run_all `C47_TEST_MUST`); the notes say how
  each ended. A must test unchanged since its last pass is still skipped (SKIP). `--note "text"`: a line at the top
  of the playtest notes (e.g. "first playtest that starts C1_1 safely").
- A ship whose test step only has KNOWN / CUT rows still makes the playtest. Any FAIL row (a test, compile or smoke
  job), a failure in another step, or a stale last_run.txt means no playtest. KNOWN or CUT also make run_all exit 1,
  so ship_state never records such a run as green: the next quick ships again, and only what hasn't passed runs.
- An accepted NOT FULLY GREEN quick ship is recorded in test-results/quick_accepted.json (tree, known list, note).
  A later quick reuses its package (sanity only, same NOT FULLY GREEN note) when no ship ran since, the changes
  since are package-irrelevant (presets, notes, tests) and its --known-fail covers that ship's list. That's what
  keeps a preset-only playtest under 10 min after a quick ship that cut tests.
- Package + install-check run beside the tests (ship.py). They are skipped entirely only on the reuse path (build
  inputs unchanged). mod/*.ini are packaged, so a change there needs a new package; switches and plugin keys for a
  playtest go in a preset, which needs no package.
- The reuse check ignores changes outside the Python import closure of build_mod / build_plugins / package_nexus /
  the installer / re/sanity.py (e.g. re/headless.py, smoke, remote), besides notes / tests / presets. rr_*, c47_*,
  mod/, plugins/ and data files always count.
- PLAYTEST NOTES list the preset's numbers to tune (`tune =` line: the sections as installed). For TextureReplace
  presets they also say how many upscaled textures are in scripts\textures. mod/assets/textures is copied in when
  the installer didn't bring them; when it's missing, the notes say so. On 2026-12-03 it was missing: the pack is
  in source-art/textures/upscaled, and tools/c47_textures.py fills mod/assets/textures from it (done 2026-12-03 in
  the main checkout: 815 textures, 0 skipped, 282 name clashes where the larger image won).
  **Gap:** mod/assets/textures is git-ignored and not in mod/handmade, so ship.tree_hash doesn't see it. A
  texture-only change would reuse the old package. Rebuild (any build input change, or `ship.py --full`) after
  refreshing textures.

## 008e's 11 test failures (2026-12-03, for --known-fail)
All 11 are FAIL rows in 008e's last_run.txt: they failed in the parallel run **and** again alone. None is in 008e's
FLAKY list (the 11 FLAKY ones were others: dinner, sd_sounds, subtitle_clear, door_guard, first_person_run,
hud_fight, loadscreen, options_pages, rating_saves, respawns, weapon_wheel). Evidence is the first failure
(test-results/failed/*.txt); the class is my reading of it.
| test | class | evidence |
|---|---|---|
| real_loader | env | headless game: no ASI-loaded plugins, no dsound.dll (never loads Sound.dll, PC audio) |
| syringe_sleep_saves | opt-in feature | remote call timed out; the feature is off by default |
| filter_all | code, since fixed? | game crash c0000005, KeyError 'c47gfx.asi'; the TextureFilterAll key fix came after. Excluded, so the fix is untested by quick |
| eax_variants | env | PermissionError replacing dsound.dll in the TEST install (file in use) |
| options_menus | load / timing | remote call timed out |
| noise_stance | opt-in feature | rules ok, "stub called in the mission" FAIL |
| lure | opt-in feature? | RRLURE not logged, the guard stayed at his post; passed in the 11-30 wide run |
| lean_wall_shot | real (lean gate) | gate on: the wall side was not refused |
| controller_rebind | unclear | every check False, even "page opens" |
| drop_sound | unclear (setup) | the baseline shot reached no one |
| graphics_resolution | unclear (crash) | 3 process deaths; passed in the 11-30 wide run |

## Presets (tools/presets/playtest/*.ini)
| preset | switches (features.ini) | plugin keys |
|---|---|---|
| `suspicion` (+ `.stock` / `.forgiving` / `.harder`) | suspicion, detection_tuning, noise_stance, alert_levels, witness_reports, door_notice, patrol_checkin | the variant = tools/presets/suspicion.ini `[Detection.<V>]` as c47menu.ini `[Detection]` |
| `controller` | weapon_wheel, lean | c47menu `[Controller]` Enabled / Gameplay / Rumble = 1 |
| `graphics` | hd_textures, char_light, texture_filter_all | c47gfx `[Post]` `[Render]` `[Light]` = the graphics session's tools/presets/graphics.ini (`take =`) |
| `saves` | profiles | c47menu `[Saves]` AutosaveMinutes = 1 |

The suspicion preset also switches on notoriety and profiles (notoriety needs profiles); its notes list
[Detection] [Noise] [Alert] [Notoriety]. Controller: [Controller] [ControllerMap]. Button pictures and the new map
are defaults, not preset keys.
| `none` | as packaged | - |

These are first drafts, made from features.ini's comments. The owner or the feature sessions should tune them. The
file format is in the `tools/playtest_preset.py` docstring. `python tools/playtest_preset.py list` / `show <name>`.

**Switching on an existing playtest, without a rebuild:** every playtest (`new` and `quick`) gets
`playtest-preset.txt` and `Apply preset.bat`. The owner edits the first line, closes the game, and double-clicks
the bat:
- Switches: the playtest's own installer copy re-installs the **same build** with features.ini = as packaged + the
  preset's switches (the installer rebuilds the levels from its data; a few minutes).
  The copy is `build/playtest_installers/NNN`: hard links to the package, 0 bytes extra while the package is
  current. package_nexus deletes and rewrites its folder, so the links keep that build. Only the newest 3 are kept
  (each old one pins ~500 MB once the package moves on).
- Plugin keys: set after the install. The previous preset's keys go back to their earlier values, and keys no
  preset touches (the owner's own edits) stay. The installer rewrites scripts/*.ini, so they're copied to
  `*.ini.before-preset` first.
- It refuses while hitman.exe runs from that folder. With the same switches as now there's no re-install, only the
  keys.

Checked: `tools/tests/test_playtest_preset.py` (static, installer stubbed, 15 checks: hard-link copy, packaged
features.ini untouched, switch, undo, own edits kept, `none` restores byte-identical, variants, pruning). **Not run
for real yet:** a `quick` playtest and an `Apply preset.bat` re-install. Those are coordinator-only in the main
checkout. First real run: `make_playtest.py quick "preset trial" --preset controller`, then switch it to `none`
with the bat and check that the weapon wheel is gone. (Still not done: no Apply preset.bat re-install has run.)

## Real runs (2026-12-03, main checkout)
| run | path | time | result |
|---|---|---|---|
| 009 suspicion | ship (plugin change): build 96 s, sanity 10, package 11, install-check 111 beside tests, test 1268 s (900 budget + running ones), playtest 308 s | 1683 s | 11 known not run, 55 cut, 1 flaky; starts (smoke C1_4) |
| controller | ship (C1_1 UV fix): build 128 s, sanity 11, package 36, install-check 145, test 3873 s | 4015 s | must-run c1_1_menu_start + lightmap_uv_slots PASS; refused: test_graphics_preset crashed (c0000005) and hung at C1_2 twice (2 x 900 s). No folder (lane parked) |
| 010 graphics_max | reuse of the controller package (accepted by hand: its one FAIL is now --known-fail): sanity 50 s (slot wait), playtest 257 s | 308 s | starts: smoke C1_1 and C1_2 OK with its plugins + 815 textures (12 s lockstep each; slot waits of 431-497 s) |
Earlier attempts were stopped: the first suspicion run (old code, all tests), one controller run that found the
tree_hash bug (it rebuilt on every git change), one controller run without the C1_1 fix.
Lessons: the budget doesn't bound tests already running (laptop tests 700-800 s) -> no re-run after the deadline
(a44ae85); game slots shared with other sessions dominate short checks (sanity / smoke waited up to 8 min).

## Must everything ship at once to check compatibility?
**Yes for the integration build, no for each playtest.** The integration build (what ship.py builds and tests) is
always the full set of merged branches, with every new feature's switch default OFF. That is where compatibility
is checked: every feature's code is in the plugins and scripts, and the suite runs on it. A preset only flips
switches on that same build. It adds no code, so one green ship covers every preset. The risk a preset adds is
feature *interaction* when two OFF-by-default switches are on together; the default-OFF suite never sees that. So:
- a feature becomes default ON only after a ship with it ON passes (that ship then covers the other combinations);
- if a preset combination finds a bug, add a test that turns those switches on (as the feature tests already do
  for their own switch).
There's no need to ship features one at a time or hold them back. Merge them OFF, ship once, playtest them through
presets.

## Ship accelerators (ideas, by safety)
Done (this branch):
1. **Resume across notes / tests-only changes** (`ship.non_build`): a tree that differs from the last ship only in
   tasks/, *.md (outside mod/), tools/tests/, tools/presets/playtest/ or the ship / playtest tools keeps
   lint/plugins/build/sanity/package/install-check, and reruns only the test step (changed tests). Before, any
   change, even a note, rebuilt everything (~4 min build + ~3 min package). Everything else (all of mod/, plugins/,
   the rest of tools/) still counts as a build input.
2. **Tests in the background beside package + install-check**: the test step needs only the build. Packaging
   (PyInstaller) and the installer check use no game slots, so they now overlap the suite. That saves their ~5 min
   of wall time per full ship. `--serial` restores the old order. If package fails, the ship waits for the tests,
   so their passes are recorded, then stops. Checked with a stubbed flow (scratch ship_flow_check.py: parallel,
   resume after a failure, background failure, --serial, --no-package, notes-only, build change).
   Side effect: status.json's `ship` and `tests` sections are written by two processes. The read-modify-write can
   rarely drop one update; it is status only.
3. **The quick playtest** itself (above).
3b. **quick's test step: known failures not run, 900 s start budget** (above). Checked with scratch run_all_check.py
   (fake tests, 2 slots: KNOWN rows keep the last reason, budget cuts the queue, exit 1) and quick_accept_check.py
   (stubbed ship: KNOWN + CUT -> playtest; a test FAIL, a smoke FAIL, an unfinished package or rows missing -> none).

Not done (riskier or bigger):
4. **Batch fast tests in one game run**: many tests start their own game (~10-20 s each). One game per level, with
   tests as functions, would save most of that, but every test would have to be rewritten and isolated (state leaks
   between tests). Biggest win, most work.
5. **Cache build_mod per level**: the build is deterministic, so a level's output could be keyed by its inputs
   (handmade members + the scripts that touch it) and skipped. It needs exact per-level input lists from
   build_mod; a wrong list ships stale levels. Only worth it if build stays the slow step after 1.
6. **Laptop for more**: it already takes tests (remote.py). It could also take package_nexus, but the package
   needs the game data, which never leaves the machine.
7. **Affected-tests-only fast ship**: that's what skip-unchanged already does by default. A further step would be a
   ship that also skips tests whose last pass is younger than N hours regardless of inputs. Not recommended: it
   trades away safety.
