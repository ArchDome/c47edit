# Test audit, batch 12 (`test_smooth_head.py` .. `test_texrep.py`, 30 tests)

Claude, 2026-12-21, branch audit12, **game-free**: every row was checked against the plugin / build sources with lessons
1-34 of tasks/notes/test-audit-antigravity.md (the batch 6-8 method). Nothing was run, so every "ready" row is ready to
prove (`python tests/mutate.py <test>`), not proven. "new" = a module switch added for the sabotage; the normal run is
unchanged everywhere. All edited tests py_compile clean; `lint_tests.py` on the 31 matching files: 0 findings.

| Test | Verdict judges | MUTATE now | Status / notes |
|---|---|---|---|
| smooth_head | head smoothed on >= 10 levels, skin rules, round trip, idempotent | const STOCK=True (new) | ready: its --stock (apply nothing) lifted. **Leak fixed**: mkdtemp on C: never removed, a pack per level each run (lesson 20); now test-results, removed |
| smooth_head_ingame | skin pixels >= 85 % of control, alive | const STOCK=True (new) | ready: --stock = level 1 without restore groups, the first broken build (lesson 17) |
| soft_shadows | A: texrep(5) softened >= 1 + log + diff; B: contact darker | const SOFT=False; const CONTACT=0 (new) | ready. c47gfx via the ASI loader (start_early) and the test sets C47GFX_SOFT / post_param 8 itself (lessons 11, 34): ini / no_plugin would be NOT APPLIED. SoftTextures= is empty in the build's ini, so SOFT False really has nothing to soften. --stock exits FAIL before the checks (lesson 24, left). **Leak fixed**: C: temp folder (its c47gfx.ini there is dead: `plug` is only a plugin_call key) |
| sound_channels | static install round trip; engine settings block holds 16 | const STOCK=True (new) | ready. **Leak fixed**: --stock copied the clean Hitman.cfg over the SHARED TEST install's for the whole game while RUN_ALONE was False (every game started meanwhile got clean key bindings; a cfg_keys / cfg_keep snapshot taken then would have put the clean file back for good). STOCK now runs a private copy of the install under build/ (as test_startlog --game), removed after |
| sprint_modifier | 6 key combos speed / direction; drag kept / let go | ini c47turn [Move] SprintModifier=0; SprintBreaksDrag=0 | ready (lib.rs:1590 / :1613; shared plugins, copied by the harness; no plugin_call) |
| sprint_omni | RR run clips play, speeds, directions | ini c47turn [Move] SprintModifier=0; RunRateFix=0 | ready (run_clips only `if SPRINT_MOD`, lib.rs:457; RunRateFix lib.rs:579 = the playtest 004 slot rate). SKIPs (exit 0) without Contracts: prove where Contracts is installed |
| startlog | source: append+close per line, every stage wired; --game opt-in | - | no switch: a source check; its --stock reads `J:\GameDev\C47` (main), identical after a merge (as loader_ready) |
| steady_turn | patch site jumps, turn drift < 1 cm, walks | no_plugin c47turn | ready: the sway fix has no ini key (SteadyHead only adds the standing pose); no plugin_call. **Verdict fixed**: `ok = stock or (...)` passed --stock by construction (lesson 27); now judged in every mode |
| steam_map | every address maps to Steam; build_map.rs not stale | - | no switch (SKIP = pass without the Steam copy) |
| stencil | stencil bits, tris / quads > 0, vol darker | const STENCIL=False (new) | ready: start_early + the test's own env (lesson 34); False = C47GFX_STENCIL=0 in every run (stencil.rs:89, MODE 0) |
| strafe_pose | pose error / ankle step per clip | ini c47turn [Move] SneakLegs=0 (existing); StrafeRightClip=2 (added) | ready: the existing one only covered the 4 sneak cases. StrafeRightClip=2 = the old mirrored strafe right (27 cm step, lesson 17) |
| street_civilians | 4 found, walk early + late, no jump, on route | const STOCK=True (new) | ready (features.ini street_civilians = no, so the TEST C1_4 has none of its own: recheck if it is ever switched on, lesson 21) |
| street_civilians_journal | journal = generator, wired per civilian | const STOCK=True (new) | ready: its --stock (Path ops dropped) lifted |
| subtitle_clear | part 1: stuck HUD line taken off after 15 s; part 2: line down after a kill | const STOCK=True (new) | **partial**: STOCK = part 1 without c47menu (subtitles.rs has no ini switch; Subtitles=0 hides every line; no_plugin would crash in plugin_call). Part 2 cannot fail on stock (its docstring says so): a regression guard only |
| subtitle_hold | line held for its reading time, a new line wins | const STOCK=True (new) | ready: no ini switch for the hold; no_plugin would crash in plugin_call |
| suspicion | normal / easy / pro timing, needle + arrow side | ini [Menu] Suspicion=0; DetectionArrows=0 | ready (lib.rs:494 / :497; the private ini is edited after plugin_dir writes it). Its module STOCK has its own verdict (warning >= 1.5 s), fine |
| suspicion_all_levels | per level: sight + noise hooks in, fill sane, alive | ini [Menu] Suspicion=0; [Noise] Enabled=0 | ready, but a smoke test: it judges "hooks in" only (noise.rs:174; no [Throw] in its ini, so nothing else installs the noise hook) |
| suspicion_c5_suit | own suit in C5_1: fill <= 20, no full, no arrows, no hostile state | ini [Spotting] HostileSuits=Hero | **partial**: the playtest 038 fix (rate(): no zone = no rise in the own outfit; reacts_here) has no switch. HostileSuits=Hero (spotting.rs:102) only proves the checks see a rise (a positive control); Suspicion=0 would be red by set-up only ("sight hook never fired") |
| suspicion_disguise | d1 / d15 fill time + attack; d3 / other no rise | ini [Menu] Suspicion=0 | **partial**: d1 / d15 go red; the "nobody else examines him" half has no switch (the exam keys are read only with [Detection] Enabled=1). Its --stock exits FAIL first (lesson 24) |
| suspicion_gates | near: gun = instant; gated: gun beyond WeaponCm = nothing; body: instant | ini [Menu] Suspicion=0; [Detection] WeaponCm=100000 | ready. WeaponCm only bites in "gated" (the only case whose ini has [Detection] Enabled=1, dtn_init) = the old "gun at any range". Its --stock exits FAIL first (lesson 24) |
| syringe | hooks, in hand, hit, 1 use left, sedated | ini [Syringe] Enabled=0 | ready (sedative.rs:427). Its --stock (main's c47menu "without the module") stops being a fix-off once merged |
| syringe_sleep | asleep, nothing reported, shot finishes him | ini [Syringe] TargetPolicy=1; Enabled=0 | ready (policy 1 = the stock death, :430 / :447). **Fixed**: `len(res) == 9 + TARGET` ignored --snore's extra check, so `--snore` could never pass |
| syringe_sleep_saves | sleeper survives save / load, shot after load counts a kill | ini [Syringe] TargetPolicy=1; [Saves] Enabled=0 | **partial**: the core (a loaded sleeper put back in RRSedated, checkpoint.rs sleeper_state) has no switch. Shared writes (TEST C5_1.zip patched in place, C47Saves emptied) are RUN_ALONE and put back: left, but never run beside the saves tests (lesson 7) |
| takedown_garrote_coop | both install orders: takedown on, end-frame hooks, unlock writes 25.0 | ini c47turn [Garrote] PlayThrough=0; ini c47menu [Takedowns] Enabled=0 | ready (lib.rs:1620, takedown.rs:198; private folder under headless_runs, edited in place). no_plugin would crash (Bin / modules()). Leaves a tdcoop_* plugin folder in headless_runs per game (not shared; not fixed) |
| takedown_install | off: unchanged; on: clips in; again: unchanged | - | no switch: it proves itself both ways (feature off / on in its scratch features.ini). SKIP = pass without Contracts |
| takedown_port | 20 clips, fidelity < 1 deg, root step < 15 cm, frame counts | const MAX_ROOT_STEP_CM=6.0; MAX_FIDELITY_DEG=0.9 (existing) | **partial**: both only prove the limits (lesson 4); the tool under test has no off switch. SKIP = pass without Contracts |
| take_clothes | T takes the outfit, menu closed, hint text "(T)", quick cancel | ini [Menu] TakeClothesKey=0; KeyHints=0 | ready (lib.rs:549 / :657; a key at 0 also hides its native row, lesson 29). Its --stock raises "no CUI: FAIL" first (lesson 24) |
| take_menu_lock | 47 stays < 20 cm through the held half, outfit changes | ini c47turn [Move] DisguiseNoSkip=0 | ready (CL_ON, lib.rs:1614; plugin_handles[TURN] survives the copy via headless.MUTATED) |
| testdeps | fingerprints / skip rules of testdeps + ship state | - | no switch: tests the tool itself |
| texrep | hook in, >= 5 replaced, 0 unusable, log lines, picture differs | const REPLACE=False (new) | ready: start_early + the test's own C47GFX_TEXREP (lesson 34; baseline_ini keeps TextureReplace=0). Its --stock exits FAIL first (lesson 24). **Leak fixed**: C: temp folder |

**Counts:** 21 ready, 5 partial (subtitle_clear, suspicion_c5_suit, suspicion_disguise, syringe_sleep_saves,
takedown_port), 4 no switch (startlog, steam_map, takedown_install, testdeps). Leaks fixed: 4 (sound_channels shared
Hitman.cfg; smooth_head, soft_shadows, texrep C: temp). Judges nothing: none in the normal run; but sprint_omni,
steam_map, takedown_install and takedown_port pass as SKIP on a machine without Contracts / the Steam copy, and
suspicion_all_levels only judges "hooks in + alive". Verdicts that could not fail: steady_turn --stock (fixed),
syringe_sleep --snore (fixed); soft_shadows, texrep, take_clothes, suspicion_gates, suspicion_disguise exit FAIL in
--stock before any check (not used as a sabotage).

Other shared files checked: texrep / soft_shadows read the shared scripts/c47gfx_textures.log the loader's plugin writes
(old lines could satisfy the "log has ..." checks, but the plugin counters gate the verdict); suspicion_* and syringe_*
use private plugin folders under test-results (two runs of the SAME test at once collide, lesson 7); stencil / texrep
use baseline_ini (restores c47gfx.ini; stencil is RUN_ALONE, texrep sets only build values).

Possible plugin bugs: none found.

Lessons (batch 12):
(35) the c47gfx start_early tests still made `tempfile.mkdtemp()` folders on C: for `plug` - which is only a plugin_call
key there (the loader's copy is what runs), so the c47gfx.ini written into it is dead config too.
(36) a --stock that swaps a file of the SHARED test install in a non-RUN_ALONE test (sound_channels' Hitman.cfg) can
poison other tests' snapshots for good; give the stock run a private install copy (`headless.GAME = copy`, as
test_startlog --game) instead of making the normal run RUN_ALONE.
(37) a test that SKIPs as PASS without an optional install (Contracts, Steam) gives a green sabotage that proves
nothing on that machine: prove it where the install exists.
(38) a `len(res) == N` guard must count every optional flag's extra checks (syringe_sleep --snore never passed).
(39) a key read only behind another switch ([Detection] keys only with [Detection] Enabled=1) reaches only the cases
whose ini has that switch on: say which case goes red.
(40) a positive-control sabotage (HostileSuits=Hero: the guard now reacts) proves the checks can see a failure, not
that the fix is on: label it, and keep the row "partial" until a code mutation proves the fix.
