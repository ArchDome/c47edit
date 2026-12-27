# Test audit, batch 9: `test_plugin_patch_order.py` .. `test_respawns.py` (30 tests)

2026-12-21, branch audit9, game-free (no game was run). Same method as "Batch 6-8: Claude's source check" in
test-audit-antigravity.md, with lessons 1-34: every sabotage below was checked against the source (the key is read by
plugins/*/src where the test needs it, the plugin is really loaded through `Game(plugins=)` in that test, a const is a
real module-level assignment). Nothing here is proven yet: every row is "ready to prove" (`python tests/mutate.py <test>`)
or "no switch". "new" = a module switch added for the sabotage; the normal run is unchanged.

Two baselines already failed in the 12-21 04:06 nightly (main, before this audit), so they will not prove until fixed:
**test_quick_items** (ValueError in bar_row: a quick key did not open the item menu, no rows shown) and
**test_real_loader** (FAIL; the only kept log, 12-03, has the ASI loader loading none of the plugins). Not looked into
here (they need a game).

| Test | Verdict judges | MUTATE now | Status / notes |
|---|---|---|---|
| plugin_patch_order | pickup seen by c47menu (pq[4], cam[14]) and c47turn's action hooks in, in both forced load orders | ini c47turn [Garrote] NoActionBreak=0; feature_off first_person | ready. NoActionBreak=0 = GA_ON off (c47turn lib.rs:1619): garrote[1] stays 0. FirstPerson=0: no fpq_install (it sits in the FirstPerson block, lib.rs:411-472), pq[4] 0. The private ini folder is under headless_runs (not shared), so mutate edits it in place. **Weak at core**: the chaining itself has no switch, each sabotage kills one half. no_plugin would crash (Bin / modules()). Docstring said `--stock`, the code reads `--natural`: fixed |
| pointer_start | pointer inside Start game / Ok, put back in the level list | ini [Menu] PointerStart=0 | ready (lib.rs:688 MS_ON; private ini, the export stays). no_plugin would crash (plugin_call). Its --stock is plugins=[] and skips every plugin read: fine but not a const |
| poison_cut | static (patched Tzun script, guard hosts the lines, no PSCR entry) + live cut sequence order / timing | const STOCK=True (new) | ready, **static part only**: level-script feature (lesson 10). STOCK reads the clean C1_4 (checked: it has C1_4_Zun.sdl and Std/Guard.sdl, so it fails by verdict, not IndexError). The live part builds its copy from the release whatever STOCK says, so STOCK skips it |
| portier_line | 4G line held >= 3 s between RRPORTIER start / end | const STOCK=True (new) | ready: STOCK plays the clean C5_1 in a private copy (private_level, removed after): no RRPORTIER prints |
| post_ao_bands | plumbing, AO drawn, no bands, menu = no pass | const AO=0 (new) | ready, **weak at core**: the test switches the effects at run time (c47gfx_post_set), so an ini key is dead (lesson 11); AO=0 = the pass never draws AO (ao_ran 0). The half-texel band fix has no switch |
| post_bloom | brightness up, glow ring vs far, HUD unchanged | const BLOOM=0 (new) | ready (on = off: brightness x1.0 < 1.001) |
| post_crt | scanlines, aperture mask, curved corners, CRT over the HUD | const STOCK=True (new) | ready: its --stock (c47gfx loaded, presets never switched on) as a module const. Docstring calls it "c47gfx without the export": it is "never switched on". ini CRT=x is dead (the test sets CRT at run time) |
| post_fx | defaults unpatched; grade + grain measured; graded before the HUD | const GRADE=0; GRAIN=0 (new) | ready (each effect never drawn: d_grade / detail ratio red) |
| post_fxaa | detail down, edge step down, not a blur, HUD sharp | const FXAA=0 (new) | ready |
| post_grade_match | game grade = offline LUT per chapter | const CHAPTER_LUT=False (new) | ready: no LutFile<ch> handed over -> the built-in tones, which the offline LUT does not match |
| post_look | haze / tonemap change the picture, HUD not | const HAZE=0; TONE=0 (new) | ready. Docstring still says "WRITTEN, NOT RUN": it PASSES in the nightly (stale text) |
| post_modern | sharpen, vignette, Modern changes + chapters differ | const SHARP=0; VIG=0; PRESET=0 (new) | ready (PRESET=0 = c47gfx_preset(0): Modern = off) |
| post_ssao | AO only darkens, local, HUD unchanged | const AO=0 (new) | ready (st["ao"] stays 0) |
| profiles | module on, pick writes folder + [Last], record / gold / SA progress written | ini [Profiles] Enabled=0 | ready (profiles.rs:429; private ini; call() catches the missing export). Its --stock copies `J:\GameDev\C47\mod\assets\plugins` (main), which has profiles now: no longer a stock run (as notoriety, batch 8) |
| quick_items | '7' drops, keys 1/1/2/2/3/0 open the menu on the right row, click takes it | ini [Menu] QuickItems=0 | ready **after the baseline is fixed** (see top). Hardened: a key that opens no menu was a ValueError (min() of no rows) - now row "" = FAIL (the nightly failure becomes a readable FAIL). **Leak fixed**: cfg_keys bound RRBinoculars in the shared Hitman.cfg before Game(); a game that failed to start left it there. --stock crashes (plugin_call without the plugin): not used |
| quick_restart | one F11 harmless, F11 F11 = Prescene push + laptop again | ini [Menu] QuickRestartKey=0 | ready (lib.rs:640, 0 = no RS_KEY; a 0 key also hides its native row, so a Hitman.cfg binding can't bring it back - lesson 29). Shared ASI: mutate copies it (MUTATED keeps plugin_call working) |
| ragdoll_slowmo | B / C / D end as low as A, never slept high, peak alike, drawn smoothly | ini c47turn [Physics] RagdollTime=0 | ready (c47turn lib.rs:1636 RD_ON). no_plugin would crash in run D (modules()["c47turn.asi"]) |
| rast | probe status / polygons / colours; char light changes the frame, off = plain | const CHARLIGHT="0" (new) | ready. env C47GFX_CHARLIGHT is set and popped per game by run() (lesson 2), so a const. Its --stock exits FAIL before judging (lesson 24). Docstring "WRITTEN, NOT RUN" is stale (nightly PASS) |
| rating_level_tag | rating tag == level, slow-mo meter runs, in C3_1 / C4_1 / C5_1 | ini [Menu] Rating=0; ini [SlowMo] Meter=0 | ready, **weak at core**: each part off; the fix (pushed scene first, rating.rs load_level) has no switch |
| rating_load_rider | kills 2 (not the load's dead) after F9, deaths counted 2 | ini [Menu] Rating=0 | ready, **set-up only** (no kills counted at all). RR_StKDead has no switch. rmtree's the shared C47Saves (RUN_ALONE, lesson 7) |
| rating_saves | kills 2 / SA lost after F9, a load adds no alarm | feature_off saves; ini [Menu] Rating=0 | ready. Watch feature_off saves (lesson 6): with saves off F5 / F9 still go to checkpoint.rs (CheckpointSaveKey / LoadKey default F5 / F9). If it stays green, checkpoint lite restores the rating too and the test can't tell the two apart; then add CheckpointLoadKey=0 as batch 2 did. Its F5 leaves a quicksave in the shared C47Saves (lesson 7) |
| rating_screen | end held + screen up, Professional / 1 kill, Enter closes | ini [Menu] RatingScreen=0 | ready (rating.rs:561). Hardened: a game that dies at c47menu_rating_end_test (batch 1 saw that with Rating=0) is now a FAIL ("game alive"), not a Traceback |
| rating_stats | calm zeros, shots, 1 kill, alarm / witness, SA lost | ini [Menu] Rating=0 | ready (lib.rs:480). Docstring promises a `--stock`; the code has none (flag only) |
| rating_targets | target kill keeps SA, guard kill loses it, no rating in C0_1 | ini [RatingTargets] C1_2=""; ini [Rating] NoRating="" | ready (rating.rs:113-115). Its "training" check is `not stock and ...` (red by construction under --stock, lesson 24), but the C1_2 checks judge --stock properly |
| real_loader | the loader brought the 4 scripts; V -> first person; quick key 2 -> pistol | const SKIP="c47menu.asi" (new) | **partial**, and the baseline fails (see top). sound=True: ini / no_plugin are NOT APPLIED (lesson 13). SKIP maps c47menu through the loader but makes its DllMain a no-op (headless.SKIP_SCRIPTS, nothing renamed): the in-game checks must go red. The loader itself has no switch |
| rebased_hooks | c47turn hooks in, normal and rebased; menu / gfx states equal; disguise_noskip rebased | ini c47turn [Move] DisguiseNoSkip=0 | ready, **weak at core**: CL_ON off (lib.rs:1614) reddens A (disguise_state) and B (C47_MUTATE reaches the subprocess's game). The relocation fix (reloc5) has no switch; env C47_REBASE_DLC is set by the test itself (lesson 2) |
| rebind_hints | hints T / B, rebind panel writes the ini, hints follow K / G, no rescan | ini [Menu] KeyHints=0 | ready, **weak at core** (lib.rs:657 kh_init off: no hints at all). Hitman.cfg already put back (cfg_keep) |
| recoil | (existing) | feature_off recoil; ini [Menu] RecoilDeg=0 | ok: lib.rs:461-462, both read; plugin_dir is private (test-results/fp_aim_*), mutate edits after the test writes it. RecoilDeg=0 = no kick (not a moved limit) |
| remote_agent | remote.py / remote_agent / laptop viewer end to end, fake laptop | - | no switch (harness test, no game). **Verdict that could not fail, fixed**: `not slots and A or B` passed "slots free" whenever the recent order was PASS, FAIL, busy slots or not; now `not slots and (A or B)` |
| respawns | hook in, left = 0, no continue text, Space no respawn, failed end held | ini [Menu] LaptopKeys=0 | **set-up only**: rp_init sits in the LaptopKeys / NAV block (lib.rs:638-694); the 0 / 0 write has no switch of its own. --stock copies the main checkout's plugin, which has the fix now: no longer a stock run |

## Counts

30 tests: **26 ready to prove** (7 weak at core or set-up only: plugin_patch_order, post_ao_bands, rating_level_tag,
rating_load_rider, rebased_hooks, rebind_hints, respawns; poison_cut static part only), **2 partial / blocked**
(quick_items and real_loader: baselines fail in the nightly; real_loader's sabotage covers the in-game checks only),
**1 no switch** (remote_agent), **1 existing** (recoil, ok). Leaks fixed: **1** (quick_items Hitman.cfg when the game
fails to start). Judges nothing: **none**; one verdict that could not fail fixed (remote_agent "slots free").
Hardened (crash -> FAIL): quick_items, rating_screen. 14 new module switches (STOCK x3, effect-bit consts for the post
tests, CHAPTER_LUT, CHARLIGHT, SKIP).

Other shared files checked: patch_order and rating_level_tag only READ the test install's scripts/c47menu.ini;
profiles writes its own C47Saves folder and puts profiles.ini back (RUN_ALONE); rating_load_rider rmtree's C47Saves and
rating_saves leaves a quicksave there (both RUN_ALONE; never beside other saves tests, lesson 7); rebind_hints puts
Hitman.cfg back; the post tests write under test-results and pop their env; no test here writes to C:.

## Lessons (batch 9)

(35) The c47gfx post tests switch every effect at run time (c47gfx_post_set / _crt / _preset) after env C47GFX_POST=0:
ini keys are dead and no_plugin crashes in plugin_call. The effect bit the test passes, as a module const set to 0, is
the real "effect off" with the plumbing still on; the plain `--stock` (no plugin) only proves the plumbing check.
(36) A `--stock` that copies `J:\GameDev\C47\mod\assets\plugins\...` (profiles, respawns, notoriety) stops being stock
the day main gets the feature: never use it as the sabotage.
(37) Operator precedence in a verdict: `a and b or c` lets c alone pass the whole check (remote_agent).
(38) `with`-style helpers entered by hand (`keys.__enter__()`) before `Game()` leak when the game fails to start: put
the start inside the try that exits them.
(39) For sound=True / ASI-loader tests, headless.SKIP_SCRIPTS (a const naming one script) is the one sabotage that
reaches a plugin without touching the shared install.

Possible plugin bugs: none proven (game-free). To look at with a game: test_quick_items and test_real_loader fail in
the 12-21 nightly; batch 1's "c47menu_rating_end_test kills the game with the rating off" may show again in
rating_screen's RatingScreen=0 run (now reported as "game alive FAIL").
