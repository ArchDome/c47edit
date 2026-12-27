# Test audit, batch 11: `test_saves_respawn.py` .. `test_smith_escape.py` (30 tests)

Claude, 2026-12-21, game-free (branch audit11). Same method as "Batch 6-8: Claude's source check" in
test-audit-antigravity.md, lessons 1-34: every sabotage checked against the plugin / build sources (key read, right
[Section], plugin really loaded in that game, const = a real module-level name, no_plugin only where the test survives a
missing plugin). **No game was run**: every row is "ready to prove" (`python tests/mutate.py <test>`) or "no switch".
"new" = a module switch added for the sabotage; the normal run is unchanged. This worktree has no `Hitman Codename 47
GOG FRESH` link and no TEST install: the STOCK / PATCH switches that read the clean install (skip_lei_cutscenes,
smith_escape, small_lines, small_talk, settings_launcher) must be proven from the main checkout or a set-up worktree.
All 26 edited tests pass py_compile; every MUTATE list parses with mutate.declared / mutate.plan and every const names
a top-level assignment.

| Test | What it judges | Verdict | MUTATE now |
|---|---|---|---|
| saves_respawn | new save on another difficulty takes a free slot; F5 quicksave (m..._99.sav, 3 used); death -> Enter respawns at the quicksave (pos, health 80, 10 s later still 80); Professional: no respawn | ready. Saves Enabled=0 (saves.rs:146 sv_init returns, SV_ON 0): no .sav files, "other difficulty kept" red. RespawnsNormal=0 (saves.rs:150, respawns_left on Normal = 0): Enter = plain fail, "respawn loads newest" red. no_plugin would crash (plugin_call) | feature_off saves; ini [Saves] RespawnsNormal=0 |
| saves_scene | RR_TestInt / RR_TestFloat set through the scene store come back after an F6 save + load; only a few values saved; plugin set them | ready. feature_off saves = no save. **new** const SV_SKIP (16 = c47menu_sv_skip's scene bit, saves.rs:687): the save works, the scene restore is skipped - the finer switch for the scene-value step | feature_off saves; const SV_SKIP=16 (new) |
| saves_special_bodies | dragged / stripped / closet bodies after F5 (while dragging) + F9: places, dead + asleep, nude, outfit, door, re-drag | ready. feature_off saves: the F5 writes no .sav (checkpoint.rs writes c47_checkpoint.bin, not *.sav: lesson 6 does not bite here), "quicksave written" red. **Leak fixed**: it emptied the shared C47Saves at the start but left its quicksave at the end; now removed in finally | feature_off saves |
| saves_uzis | after F5 / F9 in C1_4: inventory as saved, the killed guards' Uzis as saved, no drop, bodies dead and in place | ready. feature_off saves: no load -> "load done" red (the inventory check alone would stay green with no load at all). **Leak fixed**: same C47Saves leftover; now removed in finally | feature_off saves |
| scope_wheel_burst | 8 fast notches = one binocular zoom start, fine-step wheel = one notch, sniper one level | partial, **weak at core**: ScopeWheel=0 (lib.rs:475, no scope_install, scope_wheel returns false) makes the binocular zoom never start. The burst tolerance itself is a Rust const (camera.rs SC_BURST_MS = 250): no switch | ini [Menu] ScopeWheel=0 |
| scope_zoom | binoculars: W walks and leaves the zoom, wheel starts / stops / limits; sniper: one level per notch, W walks | ready. ScopeWheel=0 (zoom part) and ScopeMove=0 (lib.rs:477, W zooms instead of walking). The test's private per-pid ini; with ScopeWheel=0 cam() is 0 and zoom() returns nan (FAIL, not a crash). no_plugin would crash (modules()["c47menu.asi"]) | ini [Menu] ScopeWheel=0; ini [Menu] ScopeMove=0 |
| screen_sway | phase speed 0.3 rad/s at 30 and 120 fps; default size = 0.5 x full; ScreenSway off < 5 % | partial. SwayStrength=100 (focus.rs:310, the old full size, lesson 17): strength reads 100, default/full = 1. env C47GFX_SWAY=0 (focus.rs:317): the test only pops the env keys of its own runs, so the default run keeps it: default/full ~ 0. The speed fix (sway_install, unconditional) has no switch; no_plugin would crash (plugin_call c47gfx_sway) | ini c47gfx [Window] SwayStrength=100; env C47GFX_SWAY=0 |
| sd_sounds | silverballer = no (default build): every pistol / UZI state names the clean level's sound, no RR_SD / RR_SB; silverballer = yes: the owner's SD sounds wired; live: C1_2 survives 3 shots | partial. **new** const SB (None = features.ini): SB=True judges the Silverballer checks on the default build (no RR_SD sounds) = red, i.e. those checks bite. The default "original" half has no switch (it guards that the build leaves the sounds alone; its --stock passes on the clean levels). Live part = smoke | const SB=True (new) |
| second_pistol_names | static: every <item>2 locale string equals its first copy's | ready. **new** const DUAL (was a hard-coded True): DUAL=False = the locale built without dual_pistols, the <item>2 resources are missing | const DUAL=False (new) |
| second_wind | gunshot death opens the window, 3 headshots revive at 25, once per mission, timeout dies, non-gunshot not caught | ready. [SecondWind] Enabled=0 (second_wind.rs:208) = mutate.FEATURES second_wind; the test's private ini | feature_off second_wind |
| settings_launcher | Setup.exe is the settings window (selftest, banner); reset gives 800x600 window + effects off + backup + idempotent; C1_1 and the menu boot after the reset | ready. **new** module STOCK (= its --stock: the stock Setup.exe, "window opens" red). **Leak fixed**: part 3 runs safe_defaults on the SHARED test install (Hitman.ini, Hitman.cfg, scripts\*.ini) for two game boots while RUN_ALONE was False - any game starting then read the reset files (lesson 23). Now RUN_ALONE = True. It also deleted the whole `_C47Settings_backups` folder of the test install; now only its own backup (and the folder if empty) | const STOCK=True (new) |
| shift_esc | Shift+Esc: no scene switch, same 47, alive | ready. The swallow in window.rs has no ini key; no plugin_call / modules() in the test, so no_plugin is a clean red | no_plugin c47menu |
| shop_buy | laptop shop: ticking knife / Desert Eagle flips both boxes and the mission starts with exactly those | no switch: no mod plugin is loaded (stock shop + harness clicks), a stock-behaviour guard like drop_flyer. Its Hitman.sav backup / restore in the shared install is redundant (own_profile) but harmless | - |
| shop_fill | [FILL] label on the page, fill grows a row via "+", second fill no change | ready. AmmoFill=0 (lib.rs:687, af_init returns): no label, "label on the page" red. Its --stock (the main checkout's plugin) is stale: main has [FILL] now | ini [Menu] AmmoFill=0 |
| shop_menu_fixes | no SA / BA markers on the shop page; the 2x boxes overlap no text and stay on their rows after scrolling | partial, **set-up only**: DualBuy=0 (lib.rs:685) -> no 2x boxes, "2x boxes found" red. The marker suppression (markers.rs:45, unconditional) and the box layout have no switch. Shared C47Saves\profiles.ini / profile folder / Hitman.sav are put back (RUN_ALONE) | ini [Menu] DualBuy=0 |
| shop_rows_static | static: HitmanDlc's item table, relocations, row-count compares, free pistol bits (TEST, clean, Steam) | no switch: an invariant of the game binary that shop_rows.rs relies on (the clean DLC must pass too), like lightmap_uv_slots | - |
| shop_stale_state | a fake stale Equipment-page state is dropped, the game lives | partial, **set-up only**: AmmoFill=0 -> "real page seen" red. The stale-pointer guard itself has no switch (its `--asi` = an unfixed build) | ini [Menu] AmmoFill=0 |
| side_step | strafe: feet never cross, alternate, 60-130 cm/s, no saw-tooth | ready. c47turn [Move] SideStep=0 (lib.rs:1594) = its --nosidestep; the plugin folder is the test's private fpj_* copy under test-results (edited in place after the test writes SideStep=1) | ini c47turn [Move] SideStep=0 |
| signatures | every transmute'd engine call / hooked slot declares the stack args the function pops (static + 2 live games) | no switch: an invariant table; a sabotage would have to edit a declared count in the list (not a module const) | - |
| silverballer_names | patch_locale with silverballer = yes: GunHardBaller = "Silverballer", the SD = "Silverballer SD" in both sections | ready. **new** module STOCK (its --stock: the hand-made locale unpatched). **Leak fixed**: the patched locale went to the C: temp folder (lesson 20); now test-results | const STOCK=True (new) |
| silverballer_sd_model | static mesh / preview / icon / sound checks of the new pistols + game + shop previews | **judges nothing in run_all**: the default build has new_silverballers = no, so with no --dir it prints "nothing to check" and PASSES. Only a preset build (`--dir`) is judged. No switch reachable without a build | - |
| skin_roundtrip | static: c47skin rewrites every HEAD block of the clean levels byte-identically (>= 300 blocks) | ready. **new** module STOCK (its --stock: to_bytes writes nothing): proves the comparison bites (a tool-break sabotage, as level_edit_ops) | const STOCK=True (new) |
| skip_lei_cutscenes | Esc ends Lei's ladder / goodbye sequences within 1.5 s, 47 and Lei where a full viewing leaves them | ready. **new** module STOCK. Its --stock raised SystemExit on a build with the switch on (the default) - never a fix-off in run_all. Under STOCK the script now comes from the clean install when the build is patched (MustFinish forced 1 as before; START_OLD 1x and END_OLD 2x checked in the clean C1_4_Lei.sdl) | const STOCK=True (new) |
| skip_prompt | a key during a cutscene shows "Esc to skip" bottom left for ~4 s | ready. [Menu] Messages=0 (lib.rs:631/747: no overlay, cs_text never drawn): prompt frames 0. Plugins are the shared mod/assets copies (copied by mutate; plugin_call keyed by both paths) | ini [Menu] Messages=0 |
| skip_smith_cutscene | Esc ends the free-Smith sequence within 1.5 s, the agent runs off, 47 walks | ready. **new** module STOCK (its --stock: MustFinish forced back to 1 on the test copy - works on a build with the switch on) | const STOCK=True (new) |
| slowmo_cheat | "bullet time" cheat: bar stays full in bullet time; typed again: the bar empties and ends it | ready. [Cheats] Enabled=0 = mutate.FEATURES cheats (private ini) | feature_off cheats |
| slowmo_meter | mission timer holds under the pause block; meter + live box drawn; bar drains, ends bullet time, refills 35 on a headshot | ready. [SlowMo] Meter=0 (slowmo.rs:55 via rating.rs:54): no meter, no drain, no end. The timer part ("no restart in menus") has no switch of its own | ini [SlowMo] Meter=0 |
| small_lines | static: target scripts in build/release say their Dialog.OneLiner and have no precompiled entry; live: C1_4 / C3_1 / C5_1 run 15 s without script errors | partial. **new** module STOCK = the static part reads the clean install (checked: all 4 target scripts exist there and are precompiled, so red by verdict, not IndexError). The live part is a compile check (lesson 25) | const STOCK=True (new) |
| small_talk | a C1_2 door guard says a Provocation / Repel / GoAway line to 47 | ready. **new** module STOCK: place_near_post --src the clean install's C1_2 (guard_small_talk is a level-script feature, lesson 10) | const STOCK=True (new) |
| smith_escape | Smith runs out through the basement, the street and the roadblock gap, round the corner; guards shoot, one curse soon after "out", no stops | ready. **new** const PATCH. Its --stock is no sabotage twice over: it refuses a build with smith_escape on (the default) and its verdict PASSES the stock behaviour (`far < 150`). PATCH=False puts the clean install's CIA agent script in the test copy (OLD_WAIT present once, checked) and keeps the FIXED verdict | const PATCH=False (new) |

## Counts

30 tests: **20 ready** (saves_respawn, saves_scene, saves_special_bodies, saves_uzis, scope_zoom, second_pistol_names,
second_wind, settings_launcher, shift_esc, shop_fill, side_step, silverballer_names, skin_roundtrip,
skip_lei_cutscenes, skip_prompt, skip_smith_cutscene, slowmo_cheat, slowmo_meter, small_talk, smith_escape),
**6 partial** (scope_wheel_burst and screen_sway weak at core / in part; sd_sounds the Silverballer half only;
shop_menu_fixes and shop_stale_state set-up only; small_lines static only), **4 no switch** (shop_buy,
shop_rows_static, signatures, silverballer_sd_model). **4 leaks fixed** (saves_special_bodies and saves_uzis left
quicksaves in the shared C47Saves; settings_launcher reset the shared install's settings while not RUN_ALONE and
deleted its whole backups folder; silverballer_names wrote to the C: temp folder). **1 judges nothing in run_all**
(silverballer_sd_model on the default build). No test had a MUTATE list before; none needed a plugin edit.

Other shared files checked, left as they are: saves_respawn / saves_scene empty C47Saves before and after (RUN_ALONE,
lesson 7: never beside checkpoint / death_no_save / other saves tests). shop_menu_fixes puts back profiles.ini, its
profile folder and Hitman.sav. shop_buy restores Hitman.sav. The private plugin folders (scope_plugin_<pid>,
second_wind_plugin, shop_*_plugin, slowmo_*_plugin, side_step's fpj_* temp folders, never removed) are under
test-results: two runs of the SAME test at once share the fixed-name ones (lesson 7's PermissionError).

## Prove order

RUN_ALONE (menu / laptop / saves / wall-clock): the four saves tests (one at a time, nothing else using C47Saves),
second_wind, settings_launcher, shop_fill, shop_menu_fixes, shop_stale_state, side_step, skip_prompt, slowmo_cheat,
slowmo_meter, screen_sway ("timing"). Static and quick: second_pistol_names, silverballer_names, skin_roundtrip,
sd_sounds (static + one boot), small_lines. Level-copy ones from a checkout with the clean install: skip_lei_cutscenes,
skip_smith_cutscene, smith_escape, small_talk, small_lines.

## Lessons (batch 11)

(35) A --stock that asserts the STOCK behaviour as its pass (smith_escape: `far < 150`) is a check of the old game, not
a fix-off: lifting it to a const proves nothing. Add a separate const that swaps the input and keeps the fixed verdict.
(36) A --stock that refuses a build with the switch on (`SystemExit("--stock needs a build with ... off")`) never runs
on the default build: read the clean install's script instead (skip_lei_cutscenes, smith_escape).
(37) Test-only exports that skip one part of a load (c47menu_sv_skip's bit mask) are the finer switch for a
sub-feature: a module const that calls them only when non-zero leaves the normal run alone (saves_scene).
(38) A saves test that empties C47Saves at the start must empty it at the end too, or the next saves test in the same
install starts with its quicksave (saves_special_bodies, saves_uzis).
(39) A test that rewrites the shared install's settings and puts them back afterwards is still a shared write while it
runs: RUN_ALONE (settings_launcher; lesson 23 again).
(40) A test gated on a build feature that is OFF by default (silverballer_sd_model, sd_sounds' Silverballer half) judges
nothing (or half) in run_all. A const that forces the "yes" checks on the default build proves they bite (sd_sounds SB).

Possible plugin bugs: none found in this batch.
