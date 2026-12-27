# Test-Quality Audit (Antigravity)

Auditing `tools/tests/test_*.py` in alphabetical batches against `lint_tests.py`, `mutate.py`, and `QUARANTINE.txt`.
Stopped after: `test_derringer_live.py` (30/30 of batch 2; next: batch 3). Batches 2 and 3 proven by Claude 2026-12-21 (a table after each batch); batch 4 (proposals on the antigravity branch) proven below.

## Batch 1: `test_action_keys.py` .. `test_body_blame.py`

1. `test_action_keys.py` — Verdict checks all docstring claims (Tab/Ctrl dual-wield, F bullet time, B drag/drop + RMB drop + Run-breaks-drag); cannot pass when off. No `MUTATE` -> `MUTATE = [("no_plugin", "c47turn"), ("no_plugin", "c47menu")]`.
2. `test_airport_scenes.py` — Verdict checks `Airport_Pre`, `Airport`, `LevelControl == "C5_2"`, rewrites >= 2; cannot pass when off. No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Menu", "AirportMission", "0")]` (read at `plugins/c47menu/src/lib.rs:664`, default `0` in `tools/build_mod.py:1451`).
3. `test_alert_levels.py` — Verdict checks calm + forced alert + `RR_DressSeen`; cannot pass when off. No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Alert", "Enabled", "0")]` (read at `plugins/c47menu/src/alert.rs:218`, default `0` / `off` in `tools/build_mod.py:1712`).
4. `test_alpha_coverage.py` — Verdict checks A2C drew + flicker <= half of off + median noise + alive; cannot pass when off. No `MUTATE` -> `MUTATE = [("env", "C47GFX_A2C", "0")]`.
5. `test_alttab_focus.py` — Verdict checks `focus_bg`, zorder, clip releases, 47 not turning, back turning 47; cannot pass when off. Uses `time.sleep(0.02)` wall-clock loop for `FocusGraceMs` (`RUN_ALONE = True`). No `MUTATE` -> `MUTATE = [("no_plugin", "c47menu"), ("no_plugin", "c47gfx")]`.
6. `test_alttab_menu.py` — **Flag:** `ok = ... and (stock or (...))` skips `c47menu_focus_pass` checks in `--stock` mode, so `--stock` can pass on `d > 8` alone; no `MUTATE` -> `MUTATE = [("no_plugin", "c47menu")]`.
7. `test_anisotropy.py` — Verdict checks `used == 16 and per_texture`; cannot pass when off. No `MUTATE` -> `MUTATE = [("no_plugin", "c47menu")]`.
8. `test_ao_shimmer.py` — Verdict checks far forest flicker/darkness, steps blotch, contact shading; cannot pass when off. No `MUTATE` -> `MUTATE = [("ini", "c47gfx", "Post", "AmbientOcclusion", "0")]` (read at `plugins/c47gfx/src/post.rs:942`, default `0` in `tools/build_mod.py:1142`).
9. `test_armory.py` — Verdict checks unlock, shop row, no unlock on P2, cheat profile untouched; cannot pass when off. No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Armory", "Enabled", "0")]` (read at `plugins/c47menu/src/lib.rs:690`, default `0` / `off` in `tools/build_mod.py:1824`).
10. `test_armory_groups.py` — Verdict checks zip has groups, given, held, guns fire; cannot pass when off. No `MUTATE` -> `MUTATE = [("const", "WEAPONS", {})]`.
11. `test_armory_previews.py` — Verdict checks sword row + 3 previews (`_Hires` + std > 0); cannot pass when off. No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Armory", "Enabled", "0")]` (read at `plugins/c47menu/src/lib.rs:690` & `shop_rows.rs:66`, default `0` / `off` in `tools/build_mod.py:1824`).
12. `test_attract_demos.py` — Static-only placeholder (passes with `"no recordings in mod/assets/demos yet"` and intentionally fails if recordings exist without live check). No `MUTATE` needed yet.
13. `test_badass_rating.py` — Verdict checks all 6 steps (headshot kills, slip, F5/F9, end screen); cannot pass when off. No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Menu", "Rating", "0")]` (read at `plugins/c47menu/src/lib.rs:480`, default `1` in `tools/build_mod.py:1513`).
14. `test_banana_cheat.py` — Verdict checks banana model loaded, Berettas are bananas, slides hidden, `DamageMul == 0`, off restores all; cannot pass when off. No `MUTATE` -> `MUTATE = [("feature_off", "cheats")]` (in `mutate.py` `FEATURES`).
15. `test_bino_distance.py` — Verdict checks reading present + drops by walked distance (within 10% + 15 cm); cannot pass when off. No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Menu", "BinoDistance", "0")]` (read at `plugins/c47menu/src/lib.rs:476`, default `1` in `tools/build_mod.py:1401`).
16. `test_binoculars_key.py` — Verdict checks `with` (9 opens menu on Binoculars, click takes it) and `without` (no binoculars -> 9 does nothing); cannot pass when off. No `MUTATE` -> `MUTATE = [("no_plugin", "c47menu")]`.
17. `test_blend_in.py` — Verdict checks alone rises, not blending in, blend shows blending in + slope `0.30 +- 25%`; cannot pass when off. No `MUTATE` -> `MUTATE = [("const", "BLEND", 1.0)]`.
18. `test_body_blame.py` — Has `MUTATE = [("const", "TEST_COOLDOWN", 1000.0), ("const", "OLD_GATE", True)]`; verdict checks blame, cooldown, engaged guard doesn't forget while seen, unseen forgets; cannot pass when off. Clean.
19. `test_borderless_clip.py` — Verdict checks `c47gfx_bl_rect` geometry, `c47gfx_bl_state & 1`, and `c47gfx_clip_state` re-applications after focus loss/regain; cannot pass when off. No `MUTATE` -> `MUTATE = [("no_plugin", "c47gfx")]`.
20. `test_bvh_roundtrip.py` — Pure Python/Blender round-trip (`MAX_DEG = 0.15`, `MAX_CM = 0.05` vs `~0.01 deg` quantisation); cannot pass when broken. No `MUTATE` -> `MUTATE = [("const", "MAX_DEG", 0.0)]`.
21. `test_c1_1_menu_start.py` — Verdict checks `C1_1` loads through menu, no menu up, lives 30 s, 47 in level (`len(checks) >= 5`). Regression/crash test; no `MUTATE` needed.
22. `test_c2_2_water_walk.py` — Verdict checks `low < SURFACE - 100`, `hp() <= 0`, `drowned > d0`; cannot pass when water is solid (`--stock`). No `MUTATE` -> `MUTATE = [("const", "SURFACE", -1e9)]`.
23. `test_c5_1_elevator_door.py` — Verdict checks `LiftA` `SDoor01` slide time `== 0.35` (stock `0.78`); cannot pass when off. No `MUTATE` -> `MUTATE = [("no_plugin", "c47menu")]`.
24. `test_camera_keys.py` — Verdict checks all 7 camera-mode/shoulder/distance/tank-control checks; cannot pass when off. No `MUTATE` -> `MUTATE = [("no_plugin", "c47menu")]`.
25. `test_camera_modes.py` — Verdict checks classic turn, unlocked orbit, W walk-into-screen, V distances, return to classic; cannot pass when off. No `MUTATE` -> `MUTATE = [("no_plugin", "c47menu"), ("no_plugin", "c47turn")]`.
26. `test_camera_no_status_text.py` — Verdict checks `f1 == f0` (no toast on F3/V/F2) and `f2 > f1` (positive control `toast(7)` draws) and `len(seen) >= 4`; cannot pass when off. No `MUTATE` -> `MUTATE = [("no_plugin", "c47menu")]`.
27. `test_camera_unlock_key.py` — Verdict checks `(m0, m1, m2) == (0, 1, 0)` on F3; cannot pass when off. No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Menu", "CameraUnlockKey", "0")]` (read at `plugins/c47menu/src/camera.rs:37`, default `0x72`).
28. `test_caps_run.py` — Verdict checks `latched == 1`, `d1 > d0 * 1.5`, `d2 < d1 * 0.75`; cannot pass when off. No `MUTATE` -> `MUTATE = [("no_plugin", "c47menu")]`.
29. `test_casing_life.py` — Verdict checks `fcomp` operand `== 3.0 * 4` and counts `== [-40, -40]`; cannot pass when off. No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Menu", "CasingLifeMul", "1")]` (read at `plugins/c47menu/src/lib.rs:589`, default `4` in `tools/build_mod.py:1474`).
30. `test_cheats.py` — Verdict checks pause-menu phrase match, Turbo x2, toggle off x1, `need a medic` one-shot refill, ignored in play; cannot pass when off. No `MUTATE` -> `MUTATE = [("feature_off", "cheats")]` (in `mutate.py` `FEATURES`).

## Batch 1: Claude's proofs (2026-12-21)

Every proposal was checked against the plugin source (is the key read, does that value really switch the behaviour
off?) before use, then run with `python tests/mutate.py <test>` (PC + laptop). Verdicts: **proven** = baseline PASS
and every sabotage red by the test's own verdict; **crash-only** = red only by a Traceback; **weak** = a sabotage
stayed green. "Proposal" column: right / replaced / added (and why).

| Test | MUTATE used | Result | Proposal |
|---|---|---|---|
| action_keys | no_plugin c47menu; ini c47turn [Move] SprintBreaksDrag=0; ini c47menu [Menu] BulletTimeKey=0 | proven | no_plugin c47menu right. **no_plugin c47turn wrong**: the test reads the c47turn module's `c47turn_drag` export, so it would crash (KeyError), not fail; replaced by SprintBreaksDrag=0 (c47turn lib.rs:1613). BulletTimeKey=0 added (F check) |
| airport_scenes | ini [Menu] AirportMission=0 | proven | right (the test's private ini; same as --stock) |
| alert_levels | ini [Alert] Enabled=0 | proven | right (al_init returns early) |
| alpha_coverage | env C47GFX_A2C=0 | proven (after a test fix) | **would have stayed green**: burst() popped C47GFX_A2C after the "off" game, so the "on" game ran with A2C on whatever the sabotage said. burst() now restores the caller's value. (An ini sabotage would not apply here either: start_early loads c47gfx through the install's ASI loader, not Game(plugins=).) |
| alttab_focus | no_plugin c47menu; ini c47gfx [Window] FocusFix=0 | proven | no_plugin c47menu right; no_plugin c47gfx replaced by the finer FocusFix=0 (focus.rs:305) |
| alttab_menu | ini [Menu] FocusGraceMs=0; no_plugin c47menu | proven | **Flag real and fixed**: `--stock` reached the briefing (screen change 176 > 8) and PASSED - the playtest 007 hang does not reproduce on the hidden desktop, so d > 8 alone proves nothing. The focus_pass checks now apply in every mode (--stock now FAILs). no_plugin alone would have crashed (plugin_call KeyError); FocusGraceMs=0 (fh_hold off) added as the feature-off |
| anisotropy | ini [Menu] MaxAnisotropy=2 | proven | **no_plugin wrong** (plugin_call KeyError = crash). MaxAnisotropy=1 would also be dead (af > 1 gate keeps the default 16); 2 bites |
| ao_shimmer | const LEGACY=True; ini c47gfx [Post] AmbientOcclusion=0 | **baseline FAILS** (both red) | AO=0 kills the whole AO, not the 034 fix; LEGACY (the test's own --stock: white-noise rotation) is the real fix-off. Baseline fails on this tip on PC and laptop: far forest flicker 1.83-1.86 (need < 1.2), darkness 5.8 (< 5.0); last PASS nightly 04:06 (547c733). Suspect today's headless start-up commits (376ec72 / dd4809e) - needs a bisect |
| armory | ini [Armory] Enabled=0 | proven | right |
| armory_groups | const PLAY_BUILT=False (new) | proven | **WEAPONS = {} wrong**: an empty dict leaves only "zip has them" (all([]) = True) and "alive" - the test PASSES, nothing judged. New const PLAY_BUILT: the groups zip is still built and checked but the stock C1_2 is played, so the in-game checks must catch it (every weapon FAIL) |
| armory_previews | ini [Armory] Enabled=0 | proven | right |
| attract_demos | - | skipped | static placeholder (no recordings): agreed, nothing to sabotage |
| badass_rating | ini [Menu] Rating=0 | proven (after a hardening) | key right, but with Rating=0 the game DIES at `c47menu_rating_end_test` (OSError reading the dead process). The mission-end step now catches that and records FAIL; re-run: red (verdict). Possible plugin bug: the test export (rating screen) with the rating off kills the game - seen on the laptop |
| banana_cheat | feature_off cheats | proven | right |
| bino_distance | ini [Menu] BinoDistance=0 | proven | right |
| binoculars_key | ini [Menu] Quick8Key=0 | proven (after a hardening) | **no_plugin wrong**: the second game's plugin_call would crash. Quick8Key=0 first crashed in Q.bar_row (min() of no rows); the test now treats "no rows" as the menu not opening (FAIL) |
| blend_in | ini [Spotting] BlendCm=0; const BLEND=1.0 | proven | BLEND=1.0 only proves the tolerance bites; BlendCm=0 (spotting.rs:92, nobody near enough) added as the feature-off |
| body_blame | (existing) const TEST_COOLDOWN=1000.0; const OLD_GATE=True | proven | right ("clean") |
| borderless_clip | ini c47gfx [Window] DisplayMode=0; FocusFix=0 | proven | **no_plugin c47gfx wrong** (plugin_call KeyError = crash); replaced by the two ini keys of the private c47gfx.ini |
| bvh_roundtrip | const MAX_DEG=0.0 | proven | right (a tolerance proof; no game, no feature switch) |
| c1_1_menu_start | - | skipped | regression / crash test, no feature to switch off: agreed |
| c2_2_water_walk | const STOCK=True | proven | **SURFACE=-1e9 replaced**: it only makes the pass rule impossible (a tautology). STOCK=True builds the level with the water still solid = the real fix-off |
| c5_1_elevator_door | no_plugin c47menu | proven | right (elevator.rs C5_1_DOOR_S is unconditional: no ini key) |
| camera_keys | ini [Menu] CameraModeKey=0; ShoulderSwapKey=0; CameraDistanceKey=0 | proven | **no_plugin wrong**: `g.p.modules()["c47menu.asi"]` crashes. One key per part instead (camera.rs:36-40) |
| camera_modes | no_plugin c47turn; ini [Menu] CameraDistanceKey=0 | proven | no_plugin c47turn right; **no_plugin c47menu wrong** (modules() KeyError crash), replaced by CameraDistanceKey=0 |
| camera_no_status_text | no_plugin c47menu | proven, but **weak at its core** | no_plugin crashed (plugin_handles KeyError); the test now FAILs without c47menu. The core check (no toast on F2/F3/V) has no ini switch - only a code mutation in camera.rs could show it bites (listed) |
| camera_unlock_key | ini [Menu] CameraUnlockKey=0 | proven | right; the test now also FAILs (not KeyError) without c47menu |
| caps_run | no_plugin c47menu | proven | right after a hardening (the latched read crashed without c47menu); caps_run.rs has no ini key |
| casing_life | ini [Menu] CasingLifeMul=1 | proven | right |
| cheats | feature_off cheats | proven | right |

Harness fix found on the way (tools/re/headless.py): an `ini` sabotage of a SHARED plugin (mod/assets/plugins) loads a
copy from headless_runs/mut_*, and `plugin_handles` was keyed only by that copy - so every `plugin_call(ASI)` with the
path the test gave raised KeyError (crash-only for any such test, and `ASI in g.plugin_handles` guards read "no
plugin"). load_plugin now files the handle under both paths (`headless.MUTATED`).

Lessons for the next batches: (1) a `no_plugin` sabotage is only useful if the test survives a missing plugin - look
for `plugin_call`, `plugin_handles[...]`, `modules()["x.asi"]` and Bin(...).exports reads first; (2) an `env`
sabotage must survive the test's own env handling (setdefault / pop); (3) emptying a const list usually makes a test
vacuous (green), not red; (4) a const that only tightens the pass rule proves the rule, not the feature - pair it with
a feature-off; (5) a key whose "off" value is the same as "unset" (MaxAnisotropy <= 1) is dead config.


## Batch 2: `test_checkpoint.py` .. `test_derringer_live.py`

1. `test_checkpoint.py` — Verdict checks 47 pos/health/outfit, both NPCs dead/bodies, items, and curtain across game 1 F5/F9 + game 2 F9; cannot pass when off. Calls `c47menu_laptop_up`, so `no_plugin` would crash. No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Saves", "Enabled", "0")]` (default `on("saves")` in `tools/build_mod.py:1577`).
2. `test_cinematic_cursor.py` — Verdict checks redirected bullet vs `(hit - muzzle)` `< 1.5 deg`, `> 4 deg` off straight shot, and 47 yaw unchanged; cannot pass when off. No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Menu", "CinematicCursor", "0")]` (read at `plugins/c47menu/src/lib.rs:456`, default `0`).
3. `test_clip_insert.py` — Regression/crash test (`C1_4` with `clip` and `early` object inserts boots 10 s headless). No plugin, no feature switch; no `MUTATE` needed.
4. `test_coin.py` — Verdict checks `installed`, seen-not-fooled, unseen guard walks >= 1.5 m, 5 more throws; cannot pass when off. No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Coin", "Enabled", "0")]` (default `on("coin")` in `tools/build_mod.py:1593`).
5. `test_console_font.py` — Verdict checks `h_hi == 1080 and s_hi == 2.0 and s_lo == 1.0`; cannot pass when off. Does not call `plugin_call`. No `MUTATE` -> `MUTATE = [("no_plugin", "c47gfx")]`.
6. `test_contracts_walk.py` — Verdict checks `Walk_Forward` slot source range starts at `0`, `C47_Walk_Forward` kept, distance within 10%; cannot pass on stock. No plugin; `SKIP`s without Contracts install. No `MUTATE` needed (`--stock` covers stock).
7. `test_contracts_walk_compare.py` — Informational side-by-side comparison (exits 0 when both games run and port slot holds converted clip). No `MUTATE` needed.
8. `test_controller_game.py` — Verdict checks left stick walk `> 100`, right stick turn `> 60`, D-pad up pistol, RT fire + `rumbles == 2`; cannot pass when off. Calls `c47menu_fake_pad`, so `no_plugin` would crash. No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Controller", "Gameplay", "0")]` (read at `plugins/c47menu/src/pad_game.rs:114`, default `1` in `tools/build_mod.py:1560`).
9. `test_controller_hints.py` — Verdict checks keyboard `"Drag (B)"` -> pad `"Drag (L3)"` -> keyboard `"Drag (B)"`; cannot pass when off. Calls `c47menu_hint_text` / `c47menu_fake_pad`. No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Menu", "KeyHints", "0")]` (read at `plugins/c47menu/src/lib.rs:657`, default `1` in `tools/build_mod.py:1446`).
10. `test_controller_map.py` — Verdict checks `c47menu_padmap` matches `[ControllerMap]` and `held_with` matches `Y`/`X`/`RB`/`RT`/`LT`; cannot pass when off. Calls `c47menu_fake_pad`. No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Controller", "Gameplay", "0")]` (read at `plugins/c47menu/src/pad_game.rs:114`, default `1` in `tools/build_mod.py:1560`).
11. `test_controller_menus.py` — Verdict checks main menu D-pad Right x3 + A -> Options + B back, level list stick down x3 + A A -> `C1_2_Laptop`; cannot pass when off. Uses `Pad.ok = False` fallback if `c47menu` is missing, so `no_plugin` won't crash. No `MUTATE` -> `MUTATE = [("no_plugin", "c47menu")]`.
12. `test_controller_rebind.py` — Verdict checks `GlyphStyle=1`, `Controller buttons` page, `Reload=Y`, clear, `Drop=A` swap, `Esc`/`Backspace`, `B` back; cannot pass when off. Calls `c47menu_options`/`c47menu_page`. No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Controller", "Enabled", "0")]` (default `1` in `tools/build_mod.py:1560`).
13. `test_crash_report.py` — Verdict checks `Feedback/crash_*.txt` written with `0xe0c47001`, `c47menu.asi+0x`, `regs eip`, `stack refs`, `last events`, `n >= 1`, alive; cannot pass when off. No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Menu", "PlaytestDebug", "0")]` (read at `plugins/c47menu/src/lib.rs:613`, default `on("playtest_debug")` in `tools/build_mod.py:1577`).
14. `test_crouch.py` — Verdict checks `crouch_slots`, `restored`, `d_crouch < 0.6 * d_walk`, `d_after > 0.85 * d_walk`, `C4_1` `RR_Crouch_Forward`; cannot pass when off. Calls `c47menu_crouch` only for print (`dbg`). No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Menu", "CrouchKey", "0")]` (read at `plugins/c47menu/src/lib.rs:647`, default `0x11`).
15. `test_crouch_pose.py` — Verdict checks BVH `hips`, `sync`, and `pose` error `<= MAX_ERR` (`8.0`) across 6 crouch directions; cannot pass if pose breaks. No `MUTATE` -> `MUTATE = [("const", "MAX_ERR", 0.0)]`.
16. `test_crouch_slots.py` — Verdict checks `RR_Crouch_Forward`, bit 17, slot root motion `== crouch_rm`, `restored`, `CrouchSlotData=0` stale; cannot pass when off. Calls `c47menu_crouch`. No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Menu", "CrouchSlotData", "0")]` (read at `plugins/c47menu/src/lib.rs:650`, default `0`).
17. `test_crouch_toggle.py` — Verdict checks `[0, 1, 1, 0, 0]` in toggle mode and `[0, 1, 0, 1, 0]` in hold mode; cannot pass when off. Calls `c47menu_crouch`. No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Menu", "CrouchToggle", "0")]` (read at `plugins/c47menu/src/lib.rs:649`, default `0`).
18. `test_crouch_turn.py` — Verdict checks `turned > 30` and all sampled turn frames play `RR_Crouch_Turn90_*` / `RR_Sneak_Turn90_*` / `RR_Crouch_Ambient`; cannot pass when off. Does not call `plugin_call`. No `MUTATE` -> `MUTATE = [("ini", "c47turn", "Turn", "StayDown", "0"), ("no_plugin", "c47menu")]` (`StayDown` read at `plugins/c47turn/src/lib.rs:1589`, default `1` in `tools/build_mod.py:1057`).
19. `test_ctx_wheel.py` — Verdict checks `a1 == a0` (menu closed -> `WheelItems`) and `abs(abs(b1 - b0) - 120) < 1` (menu open -> game); cannot pass when off. Calls `c47menu_ctx` only when `not stock`. No `MUTATE` -> `MUTATE = [("no_plugin", "c47menu")]`.
20. `test_cut_chats.py` — Static checks `Bartender.sdl` / `SwatActivate.sdl` lines + no precompiled PSCR; live is a boot/compile smoke test unless `CUT_EXPECT=1`. Static part catches missing lines; no `MUTATE` needed.
21. `test_damage.py` — Verdict checks `RifleR93Tactical == 36.0` and `CloseCombatKnifeOyabun == 9.0` at 5 m; cannot pass when off. Does not call `plugin_call`. No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Menu", "DamageMulAllRanges", "0")]` (read at `plugins/c47menu/src/lib.rs:581`).
22. `test_dashboard.py` — Static test (no game): checks `127.0.0.1`, `/`, `/api/state`, 404, cached refresh `< 0.5 s`; cannot pass when broken. No `MUTATE` needed.
23. `test_death_cam.py` — Verdict checks `DeathCamSecs=4` held in `3.5..6.0 s`, not terminated, Enter -> laptop, and Enter at `1 s` -> held `<= 2.0 s`; cannot pass when off. Calls `c47menu_death`. No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Menu", "DeathCamSecs", "0")]` (read at `plugins/c47menu/src/lib.rs:663`, default `4`).
24. `test_death_music.py` — Has `MUTATE = [("const", "HEARD_WITHIN_S", 0.25), ("const", "PEAK_MIN", 1.01)]`; verdict checks `ducked`, `heard` (audio peak `> 0.1` within `9 s`, `< 0.05` before), `before`/`a`/`b`/`c` states, `mem`. Clean.
25. `test_death_no_save.py` — Verdict checks held, Enter -> laptop, no curtain/load/restart, `no_save_ends + 1`, `ButtonPower` shown; cannot pass when off. Calls `c47menu_sv_*`. No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Saves", "Enabled", "0")]` (default `on("saves")` in `tools/build_mod.py:1577`).
26. `test_death_prompt.py` — Verdict checks `held` and `MIN_WHITE = 1500` / `MIN_ROWS = 35` in top third of `death_prompt.png`; cannot pass with old tiny prompt. No `MUTATE` -> `MUTATE = [("const", "MIN_WHITE", 999999)]`.
27. `test_death_reload.py` — Verdict checks held after death, `F11`x2/`F9` refused, Enter -> laptop, new mission has no hold, Enter/click leave mission alone; cannot pass when off. Calls `c47menu_death`. No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Menu", "WaitAfterDeath", "0")]` (read at `plugins/c47menu/src/lib.rs:661`, default `1`).
28. `test_death_wait.py` — Verdict checks `ended_at is None` at 30 s, `held == 1`, `frames1 > frames0`, Enter -> laptop within 8 s; cannot pass when off. Calls `c47menu_death`. No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Menu", "WaitAfterDeath", "0")]` (read at `plugins/c47menu/src/lib.rs:661`, default `1`).
29. `test_decals_long.py` — Verdict checks `enginedata.dll` decal operands (`300.0`, `310.0`, `0.1`, `cap == 127`) and 3 shots + 5 s alive; cannot pass when off. Does not call `plugin_call`. No `MUTATE` -> `MUTATE = [("no_plugin", "c47turn")]`.
30. `test_derringer_live.py` — Live smoke test (`C1_4` and `C3_1` built with `derringer_sounds` survive 3 shots). Smoke test; no `MUTATE` needed.

## Batch 2: Claude's proofs (2026-12-21)

Same method as batch 1: every proposal checked against the plugin source, then `python tests/mutate.py <test>` (PC +
laptop). Commit c2dadd0 holds the MUTATE lines and the test changes.

| Test | MUTATE used | Result | Proposal |
|---|---|---|---|
| checkpoint | feature_off saves; ini [Menu] CheckpointLoadKey=0 | **baseline FAILS on the tip** (see below); with the pre-4c554a4 menu.rs: **weak** | Saves Enabled=0 alone is suspect: with it the old checkpoint route (checkpoint.rs, c47_checkpoint.bin) still answers F5 / F9 and can replay the same state. CheckpointLoadKey=0 added (lib.rs needs both keys: no quicksave keys at all): red (verdict). Run with the pre-4c554a4 menu.rs (baseline PASS): **feature_off saves STILL PASSES** (both games restored pos / health / outfit / NPCs / items through checkpoint.rs) - the test cannot tell the save system from the old checkpoint lite. Fix for the saves owner (I was told to leave its saves code alone): judge the printed "quicksave written" (m<level>_99.sav exists) and/or the sv_f5 result in the verdict, then re-prove |
| cinematic_cursor | ini [Menu] CinematicCursor=0 | proven | right (the test's own --stock) |
| clip_insert | - | skipped | regression / crash test of the level writer, no switch: agreed |
| coin | ini [Coin] Enabled=0 | proven | right (export all zero, no throws) |
| console_font | ini c47gfx [Window] ConsoleScale=1; no_plugin c47gfx | proven | no_plugin right (no plugin_call); ConsoleScale=1 (= stock size, focus.rs; 0 = auto) added as the finer feature-off |
| contracts_walk | const STOCK=True (new) | proven | "no MUTATE needed" replaced: a module const STOCK now picks the unconverted level (same as --stock) |
| contracts_walk_compare | - | skipped | informational side-by-side: agreed |
| controller_game | ini [Controller] Gameplay=0 | proven | right |
| controller_hints | ini [Controller] Enabled=0; ini [Menu] KeyHints=0 | proven | KeyHints=0 right but coarse (no hints at all); Controller Enabled=0 added: hints stay, the last-device switch is what goes |
| controller_map | ini [Controller] Gameplay=0 | proven | right (the map is still read for the options page; the held controls are not) |
| controller_menus | ini [Controller] Enabled=0; no_plugin c47menu | proven | no_plugin right (Pad.ok guards it); Enabled=0 added |
| controller_rebind | ini [Controller] Enabled=0 | proven | right |
| crash_report | ini [Menu] PlaytestDebug=0 | proven | right |
| crouch | ini [Menu] CrouchKey=0 | proven | right |
| crouch_pose | ini [Menu] CrouchKey=0 | proven | **MAX_ERR=0.0 replaced** (only tightens the limit, lesson 4). capture_bvh's plugin set is a private copy, so the ini sabotage reaches it: Ctrl does nothing, the pose is far from the crouch clip |
| crouch_slots | ini [Menu] CrouchSlotData=0 | proven | right |
| crouch_toggle | ini [Menu] CrouchToggle=0 | proven | right |
| crouch_turn | ini c47turn [Turn] StayDown=0; no_plugin c47menu | proven | right (no plugin_call in it) |
| ctx_wheel | ini [Menu] WheelItems=0; no_plugin c47menu | proven (after a hardening) | **no_plugin would have crashed**: plugin_call(c47menu_ctx) runs whenever not --stock. The test now FAILs without c47menu or without a CUI pointer. WheelItems=0 added. Weak at its core like camera_no_status_text: the routing fix itself (wheel to the game while the context menu is open) has no switch |
| cut_chats | - | skipped | static lines + boot smoke test; the feature can't be switched off without rebuilding the release levels: agreed |
| damage | ini [Menu] DamageMulAllRanges=0 | proven | right |
| dashboard | - | skipped | static, no game, no feature switch: agreed |
| death_cam | ini [Menu] DeathCamSecs=0 | proven | right (held ~19 s instead of 4) |
| death_music | (existing) const HEARD_WITHIN_S=0.25; const PEAK_MIN=1.01; + ini [Menu] DeathJingle=0 | proven | "clean" but both consts only prove the limits; DeathJingle=0 added as the feature-off |
| death_no_save | feature_off saves | proven, only by the counter | right, but only "counted as a no-save end" (the plugin's own counter) goes red: with saves off the plain failed end looks the same. The first baseline FAILED because my test_checkpoint run wrote a quicksave into the same install's C47Saves at the same time (respawns 1, load phase 2): both are RUN_ALONE and share C47Saves - never run them together. Alone: PASS |
| death_prompt | ini [Menu] Messages=0 | proven | **MIN_WHITE=999999 replaced** (a tautology). Messages=0 keeps the hold but draws no prompt: held True, 119 white pixels in 12 rows (need 1500 / 35) - the pixel check itself bites |
| death_reload | ini [Menu] WaitAfterDeath=0 | proven | right; the core (a hold never outlives its mission) has no switch |
| death_wait | ini [Menu] WaitAfterDeath=0 | proven | right (the test's own --stock) |
| decals_long | ini c47turn [Physics] DecalSeconds=0 | proven | no_plugin c47turn would work too; DecalSeconds=0 (= DC_ON off, lib.rs:1636) is the finer switch |
| derringer_live | const STOCK=True (new) | proven (after a strengthening) | **"no MUTATE needed" was wrong**: the test only booted the TEST install's levels, so it passed with derringer_sounds off. It now reads each level zip before the boot and needs RR_DR_Shot on the Derringer's PosBox_MuzzleExit; STOCK boots the clean install's levels from a private copy (None there) |

**test_checkpoint fails on the tip (plugin bug, menu.rs 4c554a4).** Plain run and the mutate baseline: the game dies
right after the first F9 load (`OSError: read failed ... error 299` in `run()` after power_briefing; F5 was taken, sv_f5 6),
3 of 3 runs. Same tip with plugins/c47menu/src/menu.rs taken from 4c554a4^ (before "c47menu probes with VirtualQuery
first", GOOD_PG cache in menu::ok): PASS 2 of 2. Last PASS in the 04:06 nightly. So the GOOD_PG change in menu::ok makes
the F9 load (level freed and rebuilt) crash the game - most likely a page cached as good is trusted after the reload
freed it. Owner of exit_vs_crash should look; the saves helper may see the same in its saves tests.

Lessons (batch 2): (6) an ini switch that turns the feature off can leave an OLDER route doing the same job
(Saves Enabled=0 -> checkpoint.rs still serves F5 / F9): check what else reads the same keys; (7) tests that share a
folder in the test install (C47Saves, Feedback) can poison each other even when each is RUN_ALONE in its own session -
my two runs at once did; (8) a test whose docstring says "smoke test, no MUTATE" may still be judging a feature it
never checks (derringer_live): ask "would this pass if the feature were off?" before agreeing.

## Batch 3 (`test_detection_warning.py` .. `test_extra_sounds.py`, 30/30)
*(Audited 2026-12-21; shared-file writes flagged)*

- `test_detection_warning.py`: verdict checks meter rise before attack + fill time within 25% of curve; no `MUTATE` -> propose `MUTATE = [("ini", "c47menu", "Spotting", "Enabled", 0)]` (`spotting.rs` `Enabled`; `build_mod.py` `[Spotting] Enabled=1`).
- `test_dialog_variants.py`: static + compile-check only (no variant playback); no `MUTATE` -> propose `MUTATE = [("feature_off", "dialog_variants")]`.
- `test_dinner.py`: verdict solid (Tzun HUD order + turn/reply gaps); has `MUTATE = [("const", "MIN_TURN_GAP_S", 30.0), ("const", "MIN_REPLY_GAP_S", 30.0)]`.
- `test_dinner_paths.py`: verdict solid (pole clearance + table reach); patches `rr_dinner_paths` itself so `feature_off` won't bite; no `MUTATE` -> propose `MUTATE = [("const", "TABLE", "np.array([0.0, 0.0])")]`.
- `test_disarm.py`: verdict solid (arm hit drops, re-arm fires); uses `plugin_call` and writes `PLUG/c47menu.ini` directly; no `MUTATE` -> propose `MUTATE = [("const", "POST", "missing")]`.
- `test_disguise_drag.py`: verdict solid (drag ends, swap >= 50f, held then walks); uses `c47turn_disguise`; no `MUTATE` -> propose `MUTATE = [("const", "STOCK", True)]`.
- `test_disguise_noskip.py`: verdict solid (held 4s, walks 8s, `plugin_call` state 3); no `MUTATE` -> propose `MUTATE = [("ini", "c47turn", "Movement", "DisguiseHold", 0)]` (`c47turn` `DisguiseHold`; `build_mod.py` `DisguiseHold=50`).
- `test_dog_lines.py`: static + compile-check only (no dog bite playback); no `MUTATE` -> propose `MUTATE = [("feature_off", "dog_lines")]`.
- `test_door_guard.py`: verdict solid (talk loop motion + final warning/attack + leave); builds its own `C1_4_DoorGuard.sdl` from `FRESH`; no `MUTATE` -> propose `MUTATE = [("const", "GUARD", "missing")]`.
- `test_door_notice.py`: static-only test (no game); no `MUTATE` (N/A).
- `test_doors_stay_open.py`: verdict solid (40s open + purpose close); uses `c47menu_doors` `plugin_call`; no `MUTATE` -> propose `MUTATE = [("ini", "c47menu", "Doors", "DoorsStayOpen", 0)]` (`doors.rs` `DoorsStayOpen`; `build_mod.py` `DoorsStayOpen=1`).
- `test_dpi_aware.py`: verdict solid (process + window DPI awareness == 2); **shared file**: temporarily renames `headless.GAME/scripts/c47gfx.asi` on `--stock` (restored in `finally:`); no `MUTATE` -> propose `MUTATE = [("no_plugin", "c47gfx")]`.
- `test_draw_distance.py`: verdict solid (Far == 2.5x + frame time); no `MUTATE` -> propose `MUTATE = [("ini", "c47menu", "Graphics", "DrawDistance", 100)]` (`lib.rs` `DrawDistance`; `build_mod.py` `DrawDistance=250`).
- `test_drop_flyer.py`: verdict solid (pickup, in hand, drop, world pos); no `MUTATE` -> propose `MUTATE = [("no_plugin", "c47menu")]`.
- `test_drop_sound.py`: RE probe + baseline (judges shot reaching someone, not drop); overwrites `PLUG/c47menu.ini`; no `MUTATE` -> propose `MUTATE = [("const", "tc", "None")]`.
- `test_dual_quickkeys.py`: verdict solid (slot 2 picks + both hands); uses wall-clock `Q.settle` (`RUN_ALONE = True`); no `MUTATE` -> propose `MUTATE = [("no_plugin", "c47menu")]`.
- `test_dual_reload.py`: verdict solid (5 cases + mirrored clip); writes `PLUG/c47menu.ini` directly; no `MUTATE` -> propose `MUTATE = [("const", "HERO_CLIP", 0)]`.
- `test_eax_install.py`: static-only test (temp dir copy); no `MUTATE` (N/A).
- `test_eax_tuning.py`: static-only test (temp zip); no `MUTATE` (N/A).
- `test_eax_variants.py`: opt-in (`C47_EAX_TEST=1`, else `SKIP`); **shared file**: swaps `dsound.dll` and `alsoft.ini` in `headless.GAME` (restored in `finally:`); fixed `time.sleep(8/3/6)`.
- `test_elevator_body_ride.py`: verdict solid (ride down + up, body finite & dragged); uses `c47menu_elev`; no `MUTATE` -> propose `MUTATE = [("const", "CAR", "(0.0, 0.0, 0.0)")]`.
- `test_elevator_knife_exit.py`: verdict solid (back wall stays, door flies out, car rides); writes `PLUG/c47menu.ini` directly; no `MUTATE` -> propose `MUTATE = [("const", "DOOR_X", 0.0)]`.
- `test_elevator_no_save.py`: verdict solid (F5 refused moving, saves at rest); uses `c47menu_sv_msg`/`c47menu_el_set`; no `MUTATE` -> propose `MUTATE = [("const", "MSG_ELEVATOR", 99)]`.
- `test_elevator_sill.py`: verdict solid (drag over sill + ride); uses `c47menu_el_set`/`c47menu_elev`; no `MUTATE` -> propose `MUTATE = [("const", "DOOR_X", 0.0)]`.
- `test_enforcer.py`: verdict solid (`RREnforcer` then `RREnforcerSpotted`); no `MUTATE` -> propose `MUTATE = [("feature_off", "disguise_enforcers")]`.
- `test_enforcers_all.py`: verdict solid (`RRCOLLEAGUE hint` then `spotted`, own suit silent); builds its own `rr_enforcers_all` patch; no `MUTATE` -> propose `MUTATE = [("const", "POST", "missing")]`.
- `test_esc_menu.py`: verdict solid (diff + std + bright + same hero); no `MUTATE` -> propose `MUTATE = [("no_plugin", "c47menu")]`.
- `test_escort.py`: verdict solid (`RRTrespass` -> `RRLeftArea`, guard follows, no hostile); no `MUTATE` -> propose `MUTATE = [("feature_off", "guard_escort")]`.
- `test_exit_vs_crash.py`: verdict solid (WM_CLOSE clean, TerminateProcess vanished); has `MUTATE = [("no_plugin", "c47menu"), ("const", "CLOSE_HOW", "crash")]`.
- `test_extra_sounds.py`: static-only test (Derringer + Snore); no `MUTATE` (N/A).

## Batch 3: Claude's proofs (2026-12-21)

Same method as batches 1-2: every proposal checked against the plugin / build source, then `python tests/mutate.py
<test>` (laptop through `remote.py run tests/mutate.py ...`; screenshot, saves and RUN_ALONE-timing tests on the PC).
"new" = a module switch added to the test for the sabotage (the test's own `--stock` as a constant).

| Test | MUTATE used | Result | Proposal |
|---|---|---|---|
| detection_warning | ini [Spotting] Enabled=0 | **baseline FAILS** (sabotage red, verdict) | key right (spotting.rs:78). Baseline d200 FAILS 4 of 4 (laptop 3, PC 1), identical numbers with the System.dll start gate on and off: in front of ColumbianSoldier_01 the meter fills in 0.33 s (= the 2 m curve) while the plugin's watcher distance c47menu_sus[8] says 332 cm -> curve 0.56 s. 12-20 runs: same soldier read 201 cm (PASS), other runs 0.22 vs 0.41 s and 1.34 vs 3.07 s. Two soldiers see 47: the meter follows the top watcher, but sus[8] / spot[9] are the LAST guard evaluated (suspicion.rs:187, "last distance"). spotting.rs / suspicion.rs are unchanged since the 04:06 nightly PASS. Not changed here (it would change which soldier is judged): the spotting owner should export the top watcher's distance, or the test should judge only spots with one watcher |
| dialog_variants | const STOCK=True (new) | proven | **feature_off dialog_variants wrong**: a level-script feature (build_mod on()), not in mutate.FEATURES (mutate exits). STOCK = the static checks read the clean install's levels. The live part stays a compile check (it would pass with the feature off) |
| dinner | const MIN_TURN_GAP_S=30; MIN_REPLY_GAP_S=30; + const STOCK=True (new) | proven | "solid", but both consts only prove the limits (lesson 4). STOCK puts the clean C1_4_Zun.sdl into the test copy (tzun_warnings off): no ZunWarning lines |
| dinner_paths | const STOCK=True (new) | proven | **TABLE const wrong** (moves the pass rule, lesson 4). The old `--stock` refused to run on a build with dinner_paths on (the default): it now takes the detour out with rr_dinner_paths' own texts |
| disarm | ini [Disarm] Enabled=0 | proven; baseline flaky under load | **const POST="missing" wrong**: POST comes from argv; "missing" makes place_near_post fail = crash. Enabled=0 is the private ini's switch (= --stock). Baseline failed 2 of 8 (PC under another helper's saves runs; once on the laptop): fetch "same gun back / under his group / no second gun / hand item drawn". Plain runs 5 of 5 PASS |
| disguise_drag | ini c47turn [Move] DisguiseFull=0; const STOCK=True | proven | STOCK right; DisguiseFull=0 added (cl_start's let-go of the body, c47turn lib.rs:1615) |
| disguise_noskip | ini c47turn [Move] DisguiseNoSkip=0 | proven | **[Movement] DisguiseHold=0 wrong**: the plugin reads [Move] (a [Movement] key is dead: mutate says "applied", nothing reads it); DisguiseHold=0 would only shorten the hold to the suit swap. DisguiseNoSkip=0 (CL_ON) is the off switch |
| dog_lines | const STOCK=True (new) | proven | **feature_off dog_lines wrong** (level-script feature); as dialog_variants |
| door_guard | const STOCK=True (new) | proven | **const GUARD="missing" wrong** (setup crash). STOCK = its --stock (no door watch, 47 dialog actor B) |
| door_notice | - | skipped | static test of rr_door_notice.patch on the clean levels, no switch: agreed |
| doors_stay_open | ini [Menu] DoorsStayOpen=0 | proven | **section wrong**: on() reads [Menu] (lib.rs:354, 586); [Doors] would be dead config (green) |
| dpi_aware | const STOCK=True (new) | proven (after a harness fix) | **no_plugin c47gfx wrong**: c47gfx comes in through the install's ASI loader (sound=True), not Game(plugins=) = NOT APPLIED; the env C47GFX_NO_DPI is popped by the test (lesson 2). Shared-file flag real: `--stock` renamed scripts\c47gfx.asi in the SHARED test install while its game started (RUN_ALONE False), so any game starting then lost c47gfx too. Now headless.SKIP_SCRIPTS makes the install copy's DllMain a no-op instead (nothing renamed) |
| draw_distance | ini [Menu] DrawDistance=100 | proven (after a hardening) | **section wrong** ([Graphics] -> dead; lib.rs:458 reads [Menu]). With 100 the plugin leaves the camera alone and reports level Far 0 -> ZeroDivisionError (crash-only); now a FAIL |
| drop_flyer | - | skipped | **no_plugin wrong** (ran: STILL PASSES): the flyer drops in the stock game (FIXES #90 not reproduced, no mod feature). A guard of stock behaviour, nothing to switch off |
| drop_sound | ini [Noise] Enabled=0 | proven | **const tc=None wrong**: tc is an import, not a top-level assignment = NOT APPLIED. Enabled=0: noise.rs counts no records, the baseline it judges fails |
| dual_quickkeys | ini [Menu] DualKey=0 | proven | **no_plugin wrong**: without c47menu "2" opens no menu and Q.bar_row's min() of no rows crashes |
| dual_reload | ini [Menu] DualReloadBoth=0 | proven | **HERO_CLIP=0 wrong** (breaks the clip-name reading, not the feature). DualReloadBoth=0 in the private ini with every check on (--stock skips some) |
| eax_install | - | skipped | static installer test: agreed. Fixed: each run left 3 temp folders on C: (25 found); removed at exit now |
| eax_tuning | const STOCK=True (new) | proven | "N/A" replaced: static, its --stock as a module const |
| eax_variants | - | skipped | opt-in (C47_EAX_TEST=1), can't pass headless (DSOAL 0xa004). Shared files (dsound.dll, alsoft.ini) are put back with retries: agreed. Its temp folder is removed now |
| elevator_body_ride | const STOCK=True (new) | proven | **CAR=(0,0,0) wrong**: 47 is in no car -> 3 setup flakes -> "no run", not a feature-off. ini [Elevator] BodyRide=0 would be dead: the test calls c47menu_el_set(1) at run time |
| elevator_knife_exit | ini [Elevator] KnifeExit=0 | proven | **DOOR_X=0 wrong** (moves the pass line: a tautology) |
| elevator_no_save | const STOCK=True (new) | proven | **MSG_ELEVATOR=99 wrong** (tautology); el_set at run time (as body_ride) |
| elevator_sill | const STOCK=True (new) | proven | **DOOR_X=0 wrong** (tautology) |
| enforcer | const STOCK=True (new) | proven | **feature_off disguise_enforcers wrong** (level-script feature). STOCK takes C1_4_TriadLeaderGuard.sdl from the clean install (placement and the test-only disguise line stay) |
| enforcers_all | const PATCH=False (new) | proven | **const POST="missing" wrong** (crash). PATCH=False = the colleague patch not applied (the default build has it off) |
| esc_menu | (no_plugin c47menu run, not kept) | skipped: weak at its core | **no_plugin wrong** (ran: STILL PASSES; menu vs game diff 169, std 85): the blank menu was a c47menu bug and no switch re-creates it - a regression guard like camera_no_status_text |
| escort | const STOCK=True (new) | proven | **feature_off guard_escort wrong** (level-script feature). STOCK puts every script rr_trespass patches back to the clean one |
| exit_vs_crash | (existing) no_plugin c47menu; const CLOSE_HOW="crash" | proven (no_plugin red by its verdict: no exit line; CLOSE_HOW crash: the crash verdict) | right ("has MUTATE": both kept) |
| extra_sounds | const STOCK=True (new) | proven | "N/A" replaced: static, its --stock as a module const |

Shared-file flags checked: dpi_aware was real (fixed above). eax_variants restores dsound.dll / alsoft.ini (opt-in,
RUN_ALONE). elevator_no_save empties C47Saves before and after (RUN_ALONE; never run it beside test_checkpoint /
death_no_save / saves tests - batch 2's lesson 7). exit_vs_crash reads Feedback (RUN_ALONE). drop_sound reads the
install's c47menu.ini and writes its own copy. The private plugin folders under test-results (disarm_plugins,
dual_reload_plugin, elevator_knife_plugins, exit_vs_crash_plugin, spotting_warn_*) are shared by two runs of the SAME
test: two at once fail with "PermissionError ... c47menu.asi" (I did that once with disarm).

Lessons (batch 3): (9) check the [Section] the plugin really reads - [Doors], [Graphics], [Movement] were all wrong
and a wrong section is silent (mutate adds it, prints "applied", nothing reads it); (10) level-script features
(build_mod on("...")) are not plugin keys: feature_off can't reach them; a module STOCK const that puts the clean
install's script(s) into the test copy can; (11) a test that switches its feature on at run time (el_set(1)) beats
any ini sabotage; (12) a const that moves the pass line (DOOR_X, MSG_ELEVATOR, TABLE) or breaks the set-up
(POST / GUARD = "missing", CAR = 0) is a tautology or a crash, never a feature-off; (13) plugins the install's ASI
loader brings in (sound=True games) ignore no_plugin / ini sabotages; (14) a failing baseline: run it plainly 2-3
times before calling it a regression (disarm 2 of 8 under load; detection_warning 4 of 4 = real).

## Batch 4 (`test_fast_forward.py` .. `test_furniture_break.py`, 30/30)
*(Audited 2026-12-21; shared-file writes & MUTATE proposals)*

- `test_fast_forward.py`: verdict solid (3.5-4.5x speed on Left Alt, 1x on release / T / Right Alt / console); no `MUTATE` -> propose `MUTATE = [("no_plugin", "c47menu")]` (no `plugin_call` used).
- `test_feature_load.py`: load/alive/non-black smoke test for `none`/`smooth_*`/`furniture_*`/`eax_tuning`/`water_splash`; no `MUTATE` needed (smoke test).
- `test_female_guard_slide.py`: static + live verdict solid (frame + Activate slide on drawn gun, `d < 0.01`); has `--stock` for static; no `MUTATE` -> propose `MUTATE = [("const", "MAX_COVER", -1.0)]` or `("feature_off", "pistol_slide_at_rest")`.
- `test_fence.py`: verdict solid (built `C4_3` crosses `FENCE_Z`, vanilla stops); no `MUTATE` -> propose `MUTATE = [("feature_off", "fence_shortcut")]`.
- `test_fight_music.py`: verdict solid (quiet at full, loops at 30%, stops within 6s wall-clock when healed); **shared file**: writes `headless.GAME/Sounds/FightMusic.wav` without restoring/removing it; uses `c47menu_fight_music`; no `MUTATE` -> propose `MUTATE = [("ini", "c47menu", "FightMusic", "Enabled", "0")]` (its own `--stock`).
- `test_filter_all.py`: verdict solid (`c47gfx_texrep(6) > 100`, `world > 100`, `on == 1`, `lum > 15`, `d < 12`); `RUN_ALONE = True`; no `MUTATE` -> propose `MUTATE = [("const", "MIN_LUM", 999)]` or `("ini", "c47gfx", "Texture", "FilterAll", "0")` (if wired, else `env C47GFX_FILTERALL=0`).
- `test_fire_mode_label.py`: verdict solid (`Operation` 2/3, auto > 3 shots + `(auto)`, X -> semi 1 shot + `(semi-auto)`, X -> auto, `tries >= 2`); uses `c47menu_fm`; no `MUTATE` -> propose `MUTATE = [("no_plugin", "c47menu")]`? No, uses `plugin_call` -> propose `MUTATE = [("ini", "c47menu", "Menu", "FireModeLabel", "0")]` (if wired, else `("const", "STOCK", True)`).
- `test_first_launch.py`: fresh-copy startup race test (2 rounds alive); `RUN_ALONE = True`; no `MUTATE` needed (race/smoke test).
- `test_first_person.py`: verdict solid (classic -> console F2 no-op -> F2x2 shoulder -> F1 first person + mouse turn/walk -> F1 back); no `MUTATE` -> propose `MUTATE = [("no_plugin", "c47menu")]` (only uses `c47menu_fpview` when `not stock`).
- `test_first_person_aim.py`: verdict solid (`gap < 40`, `|level| < 6`, `up > 10`, `down < -10`); `RUN_ALONE = True`; no `MUTATE` -> propose `MUTATE = [("no_plugin", "c47menu")]` (no `plugin_call`).
- `test_first_person_pitch.py`: verdict solid (`+-58..60.5` deg, eye height `< 4 cm`, ladder ease `-25` deg); `RUN_ALONE = True`; uses `c47menu_fpview`; no `MUTATE` -> propose `MUTATE = [("ini", "c47menu", "Menu", "FirstPerson", "0")]` (or `PitchMaxUp=0`).
- `test_first_person_run.py`: verdict solid (`MIN_AHEAD < ahead < 60`, `dy < 5` across standing/running/walking/back); `RUN_ALONE = True`; uses `c47menu_fpview`; no `MUTATE` -> propose `MUTATE = [("ini", "c47menu", "Menu", "FirstPersonAnchor", "0")]`.
- `test_first_resolution.py`: static-only test (fake folders under `test-results/first_resolution`); no `MUTATE` (N/A).
- `test_first_shot.py`: verdict solid (default `< 0.1` deg & `5 exact`, `FirstShotPauseMs=100000` `> 0.15` & `1 exact`, stock `> 0.15`); `RUN_ALONE = True`; no `MUTATE` -> propose `MUTATE = [("ini", "c47menu", "Menu", "FirstShotAccurate", "0")]`.
- `test_focus_grab.py`: verdict solid (in-front `SetCursorPos > 0` & turns; behind `0` calls & no turn & clip released; hidden desktop `0` calls); uses `c47gfx_focus_*`; no `MUTATE` -> propose `MUTATE = [("const", "STOCK", True)]` (sets `C47GFX_FOCUS_FIX=0`).
- `test_focus_hold.py`: verdict solid (0.3s away held+dropped, no menu; 3s away delivered); `RUN_ALONE = True`; uses `c47menu_focus`; no `MUTATE` -> propose `MUTATE = [("ini", "c47menu", "Menu", "FocusGraceMs", "0")]`.
- `test_focus_log.py`: verdict solid (`Feedback/focus_log.txt` has all 7 message types + 8 state fields + 1 `first WM_MOUSEMOVE`); `RUN_ALONE = True`; **shared file**: deletes `headless.GAME/Feedback` at start; no `MUTATE` -> propose `MUTATE = [("ini", "c47menu", "Menu", "PlaytestDebug", "0")]` (its own `--stock`).
- `test_fog_grade.py`: verdict solid (static fog colours + live `fog_follow` at 0/100/200% + `FOG_BOX` median G-R gain); no `MUTATE` -> propose `MUTATE = [("ini", "c47gfx", "Post", "FogFollowsGrade", "0")]` (its own `--stock`).
- `test_foliage_camo.py`: verdict solid (tree `CamoStill` 15% + `HIDDEN` + jitter back to 100% + leaves `CamoCrouch` 25%); uses `detection_rig`; no `MUTATE` -> propose `MUTATE = [("ini", "c47menu", "Spotting", "CamoStill", "100"), ("ini", "c47menu", "Spotting", "CamoCrouch", "100")]` (its own `--stock`).
- `test_foot_stance.py`: verdict solid (0 BAD stops, 0 shaky stops, `fe[6] == 1`, `fe[1] > 0`); uses `c47turn_feet`; no `MUTATE` -> propose `MUTATE = [("ini", "c47turn", "Move", "FootStance", "0")]` (its own `--stock`).
- `test_fov.py`: verdict solid (UI rows `RRFov`/`RRFpFov` + camera `+0x16e` scaling); `RUN_ALONE = True`; already has `MUTATE = [("ini", "c47menu", "Menu", "FieldOfView", "100"), ("ini", "c47menu", "Menu", "FirstPersonFov", "100")]`.
- `test_fp_always_aim.py`: verdict solid (`aim >= 0.8` vs `0.0`, holster off `<= 2.0s`, wire no aim, suspicion matches off run); `RUN_ALONE = True`; uses `c47menu_sus`/`hands`; no `MUTATE` -> propose `MUTATE = [("ini", "c47menu", "Menu", "FirstPersonAlwaysAim", "0")]` (for the `"on"` run).
- `test_fp_back_fov.py`: verdict solid (`abs(ahead - want) < 2.0`); `RUN_ALONE = True`; uses `c47menu_fpview`; no `MUTATE` -> propose `MUTATE = [("ini", "c47menu", "Menu", "FirstPersonBack", "0")]` (its own `--stock`).
- `test_fp_jitter.py`: verdict solid (165 fps walking/running/turning rel sd & spike limits + height jerk); `RUN_ALONE = True`; uses `c47menu_fpview`; no `MUTATE` -> propose `MUTATE = [("ini", "c47menu", "Menu", "FirstPersonSmooth", "0")]`.
- `test_fp_slide.py`: verdict solid (data check across all built missions + live draw of all pistols); `RUN_ALONE = True`; no `MUTATE` -> propose `MUTATE = [("feature_off", "pistol_slide_at_rest")]` (or `bake_pistol_slides`).
- `test_fp_third_person.py`: verdict solid (pickup stays in FP, F2/V/H unchanged, ladder bit stays FP & backs 25 cm); uses `c47menu_cam`/`pq`; no `MUTATE` -> propose `MUTATE = [("ini", "c47menu", "Menu", "FirstPersonThirdPerson", "1")]` (its own `--pickup3p` behaviour, which fails the default check).
- `test_fp_wire_view.py`: verdict solid (`c47menu_hands[4]` within 2 cm of `35` while primed, `<= 0.5` after release); `RUN_ALONE = True`; uses `c47menu_hands`; no `MUTATE` -> propose `MUTATE = [("ini", "c47menu", "Menu", "FirstPersonWireBack", "0")]`.
- `test_free_look.py`: verdict solid (classic input-off orbit + recovery, FP 12s no freeze, bullet-time deg/px within 15%); uses `c47menu_fpview`; no `MUTATE` -> propose `MUTATE = [("ini", "c47turn", "Camera", "FreeLook", "0")]` (its own `--old`).
- `test_free_speech.py`: verdict solid (`RRSAY` `NoEntrance` on doorway re-entry); no `MUTATE` -> propose `MUTATE = [("feature_off", "free_speech")]`.
- `test_furniture_break.py`: static-only test (`ZGEOM_QRigidBody` on `Chair*` in `C1_4`); no `MUTATE` (static).

## Batch 4: Claude's proofs (2026-12-21)

Antigravity's batch 4 list (`test_fast_forward.py` .. `test_furniture_break.py`, its branch `antigravity`) checked against
the plugin / build source with lessons 1-14, then `python tests/mutate.py <test>` (laptop through `remote.py run`; the
RUN_ALONE debugger / screenshot ones and female_guard_slide on the PC). Logs: tools/test-results/b4/. "new" = a module
switch added to the test for the sabotage (its `--stock` as a constant). Commit 01ba39d + this note.

| Test | MUTATE used | Result | Proposal |
|---|---|---|---|
| fast_forward | no_plugin c47menu; ini [Menu] FastForwardKey=0 | proven | no_plugin right (no plugin_call); FastForwardKey=0 (lib.rs:554, 0 = FF_ON off) added as the finer feature-off |
| feature_load | - | skipped | load / not-black smoke test of level edits, nothing to switch off: agreed (its docstring still says "WRITTEN, NOT RUN") |
| female_guard_slide | const STOCK=True (new) | proven (PC; baseline 399 s) | **both wrong**: MAX_COVER is test_pistol_slides' (P.MAX_COVER), not a top-level assignment here = NOT APPLIED; feature_off pistol_slide_at_rest is a build feature, not in mutate.FEATURES (mutate exits). STOCK = its --stock (static check on test_pistol_slides.stockify). PC only (scipy; remote.py's list - my first laptop mutate run went there anyway and crashed) |
| fence | const STOCK=True (new) | proven | **feature_off fence_shortcut wrong** (level-script feature, lesson 10). STOCK walks the clean install's C4_3 as the "built" level |
| fight_music | ini [FightMusic] Enabled=0 | proven | right (lib.rs:710, the test's private ini). Shared-file flag real, fixed (below; PC run: PASS, no FightMusic.wav left) |
| filter_all | const STOCK=True (new) | proven (PC; baseline waited ~12 min for the RUN_ALONE slots) | **all three wrong**: MIN_LUM is not a constant (literal 15) = NOT APPLIED; c47gfx reads no [Texture] FilterAll, only the env C47GFX_FILTERALL (texrep.rs:617), and it comes in through the ASI loader (lesson 13); env C47GFX_FILTERALL=0 is undone by run(), which pops it after the plain game and sets 1 for the filter game (lesson 2). STOCK = the filter game without the env |
| fire_mode_label | ini [Menu] FireModeLabel=0 | proven | right (lib.rs:446) |
| first_launch | - | skipped | start-up race regression test, no switch; its `--stock` loads main's plugins, which have the fix now, so it is no fix-off any more: agreed |
| first_person | feature_off first_person; no_plugin c47menu | proven (after a hardening) | **no_plugin wrong as it stood**: ran red (crash), `modules()["c47menu.asi"]` KeyError. The test now FAILs without c47menu (prints "not loaded") and both are kept |
| first_person_aim | no_plugin c47menu; feature_off first_person | proven (PC, ~5 min a game) | right (no plugin reference: the 150 cm stock camera fails gap < 40); feature_off added |
| first_person_pitch | feature_off first_person; ini [Menu] PitchMaxUp=75 | proven | FirstPerson=0 right; **PitchMaxUp=0 replaced**: clamped to 5 (lib.rs:463), only a different limit. 75 = the pre-015 limit the test guards against (owner: "47's face and chin") |
| first_person_run | ini [Menu] FirstPersonAnchor=0 | proven | right (the test runs the code defaults, Anchor=1; 0 = the trailing stock camera) |
| first_resolution | - | skipped | static installer test (fake folders under test-results): agreed |
| first_shot | ini [Menu] FirstShotAccurate=0 | proven (PC) | right (lib.rs:570; both private-ini games lose the exact first shot) |
| focus_grab | env C47GFX_FOCUS_FIX=0 | proven | **const STOCK=True wrong**: no top-level STOCK (stock is read in main) = NOT APPLIED. The env is its own --stock and the test never pops it (focus.rs:315) |
| focus_hold | ini [Menu] FocusGraceMs=0 | proven | right (lib.rs:706, 0 = off) |
| focus_log | ini [Menu] PlaytestDebug=0 | proven (PC) | right (its own --stock). Shared-file flag real, fixed (below) |
| fog_grade | const STOCK=True (new) | proven (after a test fix: the baseline FAILED) | **ini c47gfx [Post] FogFollowsGrade=0 wrong**: ran, STILL PASSES - the test switches fog_follow at run time (c47gfx_post_param 12, lesson 11). STOCK = its --stock (follow off + the old 100 % cap). Baseline failure below |
| foliage_camo | ini [Spotting] CamoStill=100; CamoCrouch=100 | proven | right (spotting.rs:94-95, the rig's private ini; each part red on its own) |
| foot_stance | ini c47turn [Move] FootStance=0 | **baseline FAILS** (sabotage red) | key right. Baseline FAILS on PC and laptop with identical numbers: 5 shaky stops (0.31-0.81 cm > 0.3) and 1 BAD stop (spot 003 +30, W 28: toe gap 11 cm). Known: FootStance is a parked WIP feature (off by default, known-fail list since 12-19, "5 shaky, BAD none"); the BAD stop is new since then (the System.dll gate changed the start timing; deterministic now). Not proven until feet.rs is picked up again |
| fov | (existing) ini [Menu] FieldOfView=100; FirstPersonFov=100 | proven | right ("has MUTATE": kept) |
| fp_always_aim | ini [Menu] FirstPersonAlwaysAim=0 | proven | right: the ini is forced in both runs' private folders, so the "on" run loses the aim pose |
| fp_back_fov | ini [Menu] FirstPersonBack=0 | proven | right (its --stock) |
| fp_jitter | const INI_EXTRA="FirstPersonAnchor=1;FirstPersonSmooth=1" (new) | proven | **FirstPersonSmooth=0 wrong**: ran, STILL PASSES - dead config, the test copies the shipped ini (FirstPersonAnchor=0, 006's camera) and the smoothing only runs on the anchor (first_person.rs fp_clamp). INI_EXTRA = the 008/009 view (anchor + 22 ms low-pass), the owner's jitter |
| fp_slide | const STOCK=True (new) | proven; game part weak | **feature_off pistol_slide_at_rest wrong** (build feature). STOCK = the data check on C1_2 / C1_4 copies with the slide fixes undone (unfix: stock state masks, nothing baked - stockify without the bake, which would pass as "baked"): 208-329 slide verts missing per pistol. The game part only checks "found, drawn, alive" (pictures not judged): a smoke test |
| fp_third_person | ini [Menu] FirstPersonThirdPerson=1; FirstPersonLadderThirdPerson=1 | proven | right; the ladder key added for the ladder part (lib.rs:442) |
| fp_wire_view | ini [Menu] FirstPersonWireBack=0 | proven | right |
| free_look | ini c47turn [Camera] FreeLook=0 | proven | right (its --old; c47turn lib.rs:1624). Item 1 (the --fp0 freeze) has no switch, only the patch |
| free_speech | const STOCK=True (new) | proven | **feature_off free_speech wrong** (level-script feature free_speech_guards). STOCK places 47 in the clean install's C1_4 (new place_near_post --src): no RRSAY |
| furniture_break | const STOCK=True (new) | proven | "static, no MUTATE" replaced: its --stock as a const. Each run left a 5.4 MB C1_4.zip in the C: temp folder (12 found, removed); it now writes under test-results and removes it |

**test_fog_grade failed on the tip (test, not plugin).** PC and laptop: fog colours written right (2a4223 / 305a2a),
but the far-fog check: median G-R gain +2.0 / +2.0 (need > 2 and > 1.5x). Bisect: the same tip with tools/re/headless.py
from 376ec72^ (before the System.dll gate) PASSES (+12 / +26). Like test_ao_shimmer this morning: the gate makes the start
deterministic, the camera ends somewhere else, and FOG_BOX (1060, 230, 1200, 400) now lies on a near trunk. The box
moved to the misty deep forest between the trunks right of 47 (950, 150, 1070, 350): laptop +10 / +17, PC +11 / +22;
FOG_D100 and the 1.5x rule unchanged; baseline PASS on both, STOCK red. The nightly PASS (04:06) was before the gate. Eyes-on: the grade100 /
grade200 frames show red specks in the leaves (C4 LUT at > 0 %?) - not judged by any test.

Shared-file flags (both real, both fixed): **test_fight_music** copied Sounds\FightMusic.wav into the shared test
install and left it (the build has it only with fight_music on, off by default): it now copies it only when missing and
removes what it added. **test_focus_log** deleted the whole Feedback\ folder at start (other games write snapshots and
session logs there; exit_vs_crash reads it): it now deletes nothing and judges only the lines appended to
focus_log.txt after its start (the plugin appends: playtest.rs open / seek end / write). Other writes checked: fp_jitter
and fp_third_person make their temp folders under test-results (removed); first_launch copies the install under
build\first_launch (removed); fog_grade / foot_stance / first_shot / fov / fp_* use private plugin folders - two runs of
the SAME test at once share them (lesson 7's PermissionError).

Lessons (batch 4): (15) a module-level switch is the only thing a const sabotage reaches - `stock = "--stock" in
sys.argv` inside main(), or a limit imported from another test (P.MAX_COVER), is NOT APPLIED: add `STOCK = ...` at the
top; (16) a key can be dead because ANOTHER key of the shipped ini routes around it (FirstPersonSmooth under
FirstPersonAnchor=0): read the code path for the test's actual ini, not the key alone; (17) when a test's sabotage
reproduces an old bad behaviour, use the old value (PitchMaxUp=75, Anchor=1 + Smooth=1), not 0 / a clamp; (18) the
System.dll gate (376ec72) moved every lockstep start: a test that judges fixed pixel boxes (ao_shimmer, fog_grade) may
now look at the wrong thing - bisect with the pre-gate headless.py before calling it a plugin regression; (19) remote.py keeps
PC-only tests (no scipy on the laptop: female_guard_slide, pistol_slides, levelmap; remote.py:65) off the laptop for
run_all, but `remote.py run tests/mutate.py <test>` bypasses that list - check it before sending a mutate run; (20) tempfile.mkdtemp() without dir= lands on C:.

## Batch 5 (`test_furniture_shatter.py` .. `test_hunt_ai.py`, 30/30)
*(Audited 2026-12-21; shared-file writes & MUTATE proposals)*

- `test_furniture_shatter.py`: static-only test (`furniture_break` in `tools/c47_furniture_break.py`); no `MUTATE` (static).
- `test_garrote_action.py`: verdict solid (action key does not break fibre-wire strangle); `RUN_ALONE = True`; no `MUTATE` -> propose `MUTATE = [("const", "STOCK", True)]` (or `c47turn` `[Garrote]` toggle if wired).
- `test_garrote_camera.py`: verdict solid (free camera during strangle); already has `MUTATE = [("no_plugin", "c47turn"), ("ini", "c47turn", "Camera", "FreeLook", "0")]`.
- `test_garrote_full.py`: verdict solid (strangle plays through to end); `RUN_ALONE = True`; no `MUTATE` -> propose `MUTATE = [("no_plugin", "c47turn")]` (no `plugin_call`).
- `test_glass_gravity.py`: verdict solid (skylight glass falls in `C1_4`); `RUN_ALONE = True`; no `MUTATE` -> propose `MUTATE = [("const", "STOCK", True)]` (level-script feature).
- `test_glb_import.py`: static/build test (`.glb` importer + Silverballer); `RUN_ALONE = True`; no `MUTATE` (N/A).
- `test_grade_keys.py`: verdict solid (colour grade debug keys); `RUN_ALONE = True`; uses `plugin_call` -> propose `MUTATE = [("ini", "c47gfx", "Post", "Enabled", "0")]` (or `GradeKeys=0` if wired).
- `test_graphics_menu.py`: verdict solid (`Options > Graphics` reflects real settings); `RUN_ALONE = True`; no `MUTATE` -> propose `MUTATE = [("no_plugin", "c47menu")]` (no `plugin_call`).
- `test_graphics_preset.py`: verdict solid (`tools/presets/graphics.ini` applied across levels); `RUN_ALONE = True`; uses `plugin_call`; reads `scripts/` (no write); no `MUTATE` -> propose `MUTATE = [("const", "STOCK", True)]`.
- `test_graphics_resolution.py`: verdict solid (`Options > Graphics` resolution list); `RUN_ALONE = True`; `sound=True` (ASI loader); **shared file**: swaps `dsound.dll` (restored); no `MUTATE` -> propose `MUTATE = [("const", "STOCK", True)]` (ASI loader ignores `no_plugin`).
- `test_graphics_restart.py`: verdict solid (`Restart now?` prompt on restart-only settings); `RUN_ALONE = True`; uses `plugin_call`; no `MUTATE` -> propose `MUTATE = [("ini", "c47menu", "Menu", "GraphicsMenu", "0")]` (if wired, else `("const", "STOCK", True)`).
- `test_guard_chat.py`: verdict solid (`C4_1` two-man banter); no `MUTATE` -> propose `MUTATE = [("const", "STOCK", True)]` (level-script feature `guard_chat`).
- `test_guard_curses.py`: verdict solid (`C4_1` Spanish curses); no `MUTATE` -> propose `MUTATE = [("const", "STOCK", True)]` (level-script feature `guard_curses`).
- `test_guard_patch_stack.py`: static-only test (`patch_level` guard-script edits stack); `RUN_ALONE = True`; no `MUTATE` (static).
- `test_gun_choice.py`: verdict solid (`features.ini` `[silverballer]` choice); `RUN_ALONE = True`; no `MUTATE` -> propose `MUTATE = [("const", "STOCK", True)]`.
- `test_h1w_draw_distance.py`: verdict solid (`c47menu` undoes widescreen draw-distance patch); `RUN_ALONE = True`; uses `plugin_call`; no `MUTATE` -> propose `MUTATE = [("ini", "c47menu", "Menu", "DrawDistance", "100")]` (`plugins/c47menu/src/lib.rs:458`).
- `test_head_follow.py`: verdict solid (`HeadFollow` smooth turn); `RUN_ALONE = True`; no `MUTATE` -> propose `MUTATE = [("ini", "c47turn", "Camera", "HeadFollow", "0")]` (`plugins/c47turn/src/camera.rs:41`).
- `test_head_textures.py`: static-only test (`tools/c47_head_textures.py`); no `MUTATE` (static).
- `test_hear_bark.py`: verdict solid (guard says "what was that" on noise); `RUN_ALONE = True`; no `MUTATE` -> propose `MUTATE = [("const", "STOCK", True)]` (level-script feature).
- `test_hero_voice.py`: static-only test (hit/death sounds in every level); `RUN_ALONE = True`; no `MUTATE` (static).
- `test_hitman_oneliners.py`: verdict solid (47's cut combat one-liners); no `MUTATE` -> propose `MUTATE = [("const", "STOCK", True)]` (level-script feature `hitman_oneliners`).
- `test_hold_context.py`: verdict solid (hold `E` context menu + wheel scroll); `RUN_ALONE = True`; uses `plugin_call`; no `MUTATE` -> propose `MUTATE = [("ini", "c47menu", "Menu", "HoldContext", "0")]` (`plugins/c47menu/src/lib.rs:654`).
- `test_holster_after_pickup.py`: verdict solid (`Q` holsters right after pickup); `RUN_ALONE = True`; no `MUTATE` -> propose `MUTATE = [("no_plugin", "c47menu")]` (no `plugin_call`).
- `test_holster_key.py`: verdict solid (`Q` = Holster); `RUN_ALONE = True`; **shared file**: reads/writes `Hitman.cfg` (verify restore in `finally:`); no `MUTATE` -> propose `MUTATE = [("no_plugin", "c47menu")]` (no `plugin_call`).
- `test_holster_knife.py`: verdict solid (`C1_3` kitchen knife stays in inventory); `RUN_ALONE = True`; no `MUTATE` -> propose `MUTATE = [("ini", "c47menu", "Menu", "InventoryRows", "0")]` (or `("const", "STOCK", True)`).
- `test_hud_bars.py`: verdict solid (slow-mo and suspicion bars don't overlap); `RUN_ALONE = True`; uses `plugin_call`; no `MUTATE` -> propose `MUTATE = [("const", "STOCK", True)]`.
- `test_hud_margins.py`: verdict solid (scaled HUD keeps stock edge gaps); `RUN_ALONE = True`; uses `plugin_call`; no `MUTATE` -> propose `MUTATE = [("const", "STOCK", True)]`.
- `test_hud_scale.py`: verdict solid (`c47hud` HUD scaling); no `MUTATE` -> propose `MUTATE = [("no_plugin", "c47hud")]` (no `plugin_call`).
- `test_hud_toggle.py`: verdict solid (`F4` hides/shows whole HUD); `RUN_ALONE = True`; uses `plugin_call`; no `MUTATE` -> propose `MUTATE = [("ini", "c47menu", "HUD", "HUDToggleKey", "0")]` (`plugins/c47menu/src/hud_hide.rs:12`, `lib.rs:565`).
- `test_hunt_ai.py`: verdict solid (hunting AI); already has `MUTATE = [("ini", "c47menu", "Hunt", "Enabled", "0"), ("ini", "c47menu", "Hunt", "FlankCm", "0")]`.

## Batch 5: Claude's proofs (2026-12-21)

Antigravity's batch 5 list checked against the plugin / build source with lessons 1-20, then `python tests/mutate.py
<test>`. The laptop ran garrote_*, glass_gravity, hold_context, hunt_ai, head_follow, guard_*, hitman_oneliners,
hear_bark and hud_scale (`remote.py run tests/mutate.py`). The PC ran the RUN_ALONE screenshot / menu tests one at a
time with no other game running, plus gun_choice (scipy) and the static ones. Logs are in
tools/test-results/b5/. "new" = a module switch added to the test for the sabotage.

Part A first (commit 3f43f57): test_graphics_resolution puts Hitman.cfg back after each game (run_all: no LEAK).
test_alpha_coverage's tree box goes through the measured projection (box(), BOX_PROJ as in test_ao_shimmer) and its
limits are unchanged: off 928 / 778, on 11 / 15 in 3 passes, and env C47GFX_A2C=0 is red (verdict).

| Test | MUTATE used | Result | Proposal |
|---|---|---|---|
| furniture_shatter | const STOCK=True (new) | proven | "static, no MUTATE" replaced: its --stock as a const. Each run left a 5.4 MB C1_4.zip in the C: temp folder (14 found, removed; lesson 20); it now writes under test-results and removes it |
| garrote_action | ini c47turn [Garrote] NoActionBreak=0 | proven (laptop) | **const STOCK wrong**: no top-level STOCK (NOT APPLIED, lesson 15). NoActionBreak (c47turn lib.rs:1619) is the switch; no_plugin c47turn would crash (counters() reads modules()["c47turn.asi"]) |
| garrote_camera | (existing) no_plugin c47turn; ini c47turn [Camera] FreeLook=0 | proven (laptop) | right |
| garrote_full | ini c47turn [Garrote] PlayThrough=0 | proven (laptop) | **no_plugin c47turn wrong**: export() reads c47turn's block from memory, so it would crash. PlayThrough (lib.rs:1620) is the switch: Carrot ends at ~120 frames |
| glass_gravity | ini [Menu] DebrisGravity=0; no_plugin c47menu | proven (laptop) | **const STOCK / "level-script feature" wrong**: it is a plugin feature (debris.rs, lib.rs:592 on("DebrisGravity")). There is no STOCK, only --stock in main (NOT APPLIED) |
| glb_import | - | skipped | agreed N/A: it tests the .glb importer itself. Part 2 runs G.apply on a copy, so there is no build switch to turn off |
| grade_keys | ini [Menu] GradeToggleKey=0; ini c47gfx [Post] ColorGrade=0 | proven | **c47gfx [Post] Enabled wrong**: c47gfx reads no such key (dead, lesson 9). GradeToggleKey=0 (lib.rs:552) = the keys are off; ColorGrade=0 (post.rs:938) = no grade |
| graphics_menu | no_plugin c47gfx | proven | **no_plugin c47menu wrong**: c47menu is not among this test's plugins (NOT APPLIED). Shared file: Options > Ok wrote the TEST Hitman.cfg as in graphics_resolution; it is now put back |
| graphics_preset | const APPLY=False (new) | proven (after a strengthening) | **const STOCK wrong** (none). It passed with ANY ini ("alive + not black"): it now also needs the preset's Bloom + Modern grade in c47gfx's effect mask (post_count 0; the install's ini has neither). **"reads scripts/ (no write)" wrong**: it rewrites the SHARED scripts/c47gfx.ini for the whole run, which every sound=True game from other tests would read, so it is now RUN_ALONE |
| graphics_resolution | const STOCK=True (new) | proven | STOCK right once added. **"swaps dsound.dll" wrong**: it never touches dsound.dll. The real shared writes were the Hitman.cfg leak (Part A) and --stock RENAMING scripts\c47gfx.asi in the shared install (as dpi_aware in batch 3); it now uses headless.SKIP_SCRIPTS |
| graphics_restart | const STOCK=True (new) | proven | **[Menu] GraphicsMenu wrong**: c47menu is not loaded here, and c47gfx has no switch for the question. no_plugin c47gfx would crash (plugin_call). STOCK = its --stock; the topmost game's plugin_call is skipped in stock. Hitman.cfg is put back too (Ok) |
| guard_chat | const STOCK=True (new) | proven (laptop) | right in spirit (level-script feature, lesson 10): STOCK reads the clean install's levels for the static AND the live part (no banter, no exchange) |
| guard_curses | const STOCK=True (new) | proven (laptop), **live part weak** | static part red. The live part is a compile check that passes with the feature off (the curse needs a fight: playtest) |
| guard_patch_stack | - | skipped | agreed: build regression guard (patch order), no switch; 25 min |
| gun_choice | const YES=False (new) | proven (PC: scipy) | STOCK (none) replaced: YES is the choice the "yes" build gets; False = the build ignoring the choice, and every Silverballer check is red |
| h1w_draw_distance | feature_off first_person | proven | **[Menu] DrawDistance=100 wrong**: h1w_undo puts h1w's bytes back whatever DrawDistance says. It runs from fp_record, which only exists with FirstPerson on (lib.rs:411) |
| head_follow | ini c47turn [Camera] HeadFollow=0 | proven (laptop) | right (its --stock also forces `ok = ... and not stock`, so --stock is red by construction: that alone proves nothing) |
| head_textures | const STOCK=True (new) | proven | "static" replaced: its --stock as a const |
| hear_bark | const STOCK=True (new) | proven (laptop) | right once added (Guard.sdl with rr_coin only) |
| hero_voice | const STOCK=True (new) | proven | "static" replaced: --stock reads the clean levels (5 lack the Hitman set) |
| hitman_oneliners | const STOCK=True (new) | proven (laptop), **live part not under it** | static part red (clean levels: not hooked, precompiled guard scripts). The live part builds from the release C1_4 either way |
| hold_context | ini [Menu] HoldContext=0 | proven (laptop) | right (lib.rs:654) |
| holster_after_pickup | no_plugin c47menu | proven (after a hardening) | **no_plugin would have crashed**: hand_types() reads c47menu_hands through plugin_handles. The test now FAILs ("not loaded") |
| holster_key | ini [Menu] HolsterDirect=0; no_plugin c47menu | proven (after a hardening) | no_plugin crashed the same way (sym()); hardened. HolsterDirect=0 added (Q opens the item menu again). **Hitman.cfg flag wrong**: it writes nothing. It only relies on Q -> EmptyHands in the shared cfg, which the state guard now protects |
| holster_knife | const STOCK=True (new) | proven (after a fix: STILL PASSED at first) | **InventoryRows=0 dead** (no such key anywhere). Its --stock played the TEST install's C1_3, which the build already gives the knife row (inventory_rows = yes), so it PASSED: no feature-off. STOCK now plays the clean install's C1_3 |
| hud_bars | ini [SlowMo] Meter=0; ini [Menu] SuspicionMeter=0 | proven, **weak at its core** | **const STOCK wrong**: none, and its --stock exits as FAIL before running anything (a tautology). Each meter off is red. The fix itself (vertical, no overlap) has no switch: only a code mutation would show those checks bite |
| hud_margins | ini [Menu] HudFixedMargins=0 | proven | **const STOCK wrong** (none, NOT APPLIED). HudFixedMargins=0 is its own HUD_MARGINS_OFF (lib.rs:577) |
| hud_scale | no_plugin c47hud | proven (laptop) | right (no plugin_call) |
| hud_toggle | ini [HUD] HUDToggleKey=0 | proven | right (the test install's Hitman.cfg holds no RR mapping that would win over the ini, native_keys.rs) |
| hunt_ai | (existing) ini [Hunt] Enabled=0; FlankCm=0 | proven (laptop) | right |

28 of 30 proven, 2 skipped (glb_import, guard_patch_stack). 3 are proven only in part: guard_curses and hitman_oneliners
(the live part is not judged under STOCK) and hud_bars (core). There were no baseline failures in this batch.

Shared-file flags: holster_key's "writes Hitman.cfg" is wrong (it only reads the mapping). graphics_resolution's
"swaps dsound.dll" is wrong, but it had two real shared writes that are now fixed: the Hitman.cfg leak and the --stock
rename of scripts\c47gfx.asi. Found on the way: graphics_menu and graphics_restart do the same Options > Ok cfg write
and now put Hitman.cfg back. graphics_preset rewrote the shared c47gfx.ini while not RUN_ALONE. furniture_shatter filled
the C: temp folder. holster_knife copies rrinv_C1_3.zip into the shared TEST install and removes it (unique name: left as is).
`run_all.py graphics_menu graphics_restart graphics_preset graphics_resolution holster_knife holster_key`: 6 of 6, no LEAK.

Lessons (batch 5): (21) a test whose --stock replays the TEST install's level only proves something if the build has the
feature OFF. When the build ships it (inventory_rows = yes), the stock run is the feature: use the clean install's file
(holster_knife). (22) Options > Ok writes the shared Hitman.cfg: every menu test that presses Ok in Options must put it
back (graphics_resolution, _menu, _restart); run_all's LEAK line is the check. (23) A test that rewrites a shared install
file (scripts/c47gfx.ini, a renamed .asi) must be RUN_ALONE or use a private path (SKIP_SCRIPTS). (24) `ok = ... and not
stock` or an early "stock run: FAIL" exit makes --stock red by construction: it proves nothing; find the ini switch.
(25) A smoke test ("alive + not black") passes with its input ignored: judge one number that only the input can produce
(graphics_preset's effect mask).

## Batch 6 (`test_ingame_graphics.py` .. `test_lint_plugins.py`, 30 tests)

Applied lessons 1–25.

1. `test_ingame_graphics.py` — Verdict checks `changed == [("ShadowDetail 2", "ShadowDetail 0")]`, `pos0 == pos1`, `t1 > t0`, `g.alive()`; cannot pass when off. `RUN_ALONE = True`, `own_profile=True`, no `plugin_call`. Note: `stock` is local to `main()` (not module-level `STOCK`). No `MUTATE` -> `MUTATE = [("no_plugin", "c47menu")]`.
2. `test_insert_object.py` — Offline `c47spk.Level.insert_object` test; checks object refs, `ZDEF`, and byte-identical `Pack.LGT`. No `MUTATE` needed.
3. `test_intro_lines.py` — Already has `MUTATE`.
4. `test_ivan.py` — Static + live `C2_1` test for `rr_ivan.py` (`ivan_lines`); uses `cached_level`. No `MUTATE` (level-script feature).
5. `test_jungle_chase.py` — Has module-level `STOCK = "--stock" in sys.argv`; verdict checks `>= 5` alerted directions and all-but-one catch up to `10 m`. No `MUTATE` -> `MUTATE = [("const", "STOCK", True)]`.
6. `test_jungle_radio.py` — Has module-level `STOCK = "--stock" in sys.argv`; verdict checks radio report zone, `>= 1` intercepting patrol moving `>= 40 m` closer, `>= 1` patrol staying on route. Private `PLUG = test-results/radio_plugins`. No `MUTATE` -> `MUTATE = [("const", "STOCK", True)]`.
7. `test_jungle_suit_hostile.py` — Has module-level `STOCK = "--stock" in sys.argv`; verdict checks Colombian soldier attacks in jungle suit and U'wa guard does not. No `MUTATE` -> `MUTATE = [("const", "STOCK", True)]`.
8. `test_key_squares.py` — Verdict checks every weapon/misc row has a square with the right digit and light/dark pixels in screenshot; calls `menu(g)` (`plugin_call`). `RUN_ALONE = True`. No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Menu", "InvSquares", "0")]`.
9. `test_keys_page.py` — Static source check + live Options > All mod keys page + rebind `Camera distance` -> `J`. Private `PLUG = test-results/keys_page_plugin`, calls `plugin_call` (`c47menu_keys_page`). `RUN_ALONE = True`. No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Menu", "OptionsRows", "0")]`.
10. `test_knife_damage.py` — Verdict checks every guard dies within `MAX_STABS = 4` started stabs and `c47menu_knife_hits > 0`; no `plugin_call`. No `MUTATE` -> `MUTATE = [("no_plugin", "c47menu")]`.
11. `test_knife_flight.py` — Verdict checks `reach`, `short`, `miss`, `wall`; private `PLUG = test-results/knife_flight_plugins`, calls `plugin_call`. No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Throw", "KnifeFlight", "0")]`.
12. `test_knife_idle_kill.py` — Verdict checks `idle` and `active` chest-hit kills (ragdoll, `Dead` state, kill credit); private `PLUG = test-results/knife_idle_kill_plugins`. No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Throw", "WakeIdle", "0")]`.
13. `test_laptop_buttons.py` — Verdict checks Backspace -> `ButtonBack` + click count, Esc -> `ButtonPower` + `Pop Scene`; calls `plugin_call`. `RUN_ALONE = True`. No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Menu", "LaptopKeys", "0")]`.
14. `test_laptop_keys.py` — Verdict checks Backspace returns to Mission page (`d1 < 2.5`) and Esc closes laptop (`Pop Scene`); no `plugin_call`. `RUN_ALONE = True`. No `MUTATE` -> `MUTATE = [("no_plugin", "c47menu")]`.
15. `test_laptop_mercers.py` — Verdict checks screenshot `MERCERS` vs `CREDIT` + static check of built laptops. `RUN_ALONE = True`, `--stock` swaps `C1_2_Laptop.zip` in `headless.GAME` and restores in `finally:`. Level-asset test; no `MUTATE` needed.
16. `test_laptop_previews.py` — Verdict checks all 6 laptops' `(i)` weapon previews have `*_Hires` model and bright pixels. `RUN_ALONE = True`. Level-asset test; no `MUTATE` needed.
17. `test_laptop_remember.py` — Verdict checks `kept` per page is `<page>Base` (never `StateMain`) and 2 close+reopen cycles keep game alive on kept page; calls `plugin_call`. `RUN_ALONE = True`. No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Menu", "LaptopRemember", "0")]`.
18. `test_laptop_silverballer.py` — Verdict checks `Hardballer_Hires_Slide` mesh and screenshot diff vs stock; `RUN_ALONE = True`, `private_level`. Level-asset test; no `MUTATE` needed.
19. `test_laptop_texture_ids.py` — Static test (no game) checking face texture ids in built `C4_1_Laptop.zip` and test install. No `MUTATE` needed.
20. `test_lean.py` — Verdict checks `0x800000` lean bit, eye moves >15 cm left/right and rolls, returns within 3 cm, double-tap, and `LeanWallDist=3000` refusal. Private `test-results/lean/scripts/c47menu.ini`. No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Menu", "Lean", "0")]`.
21. `test_lean_wall_shot.py` — Verdict checks wall-side lean is refused (`refusals > 0`) and `G` is still alive; private `TL.plugin_dir(1)`, calls `plugin_call`. `RUN_ALONE = True`. No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Menu", "LeanWallCheck", "0")]`.
22. `test_leehong_voice.py` — Static + live `C1_4` test for `rr_voice.py` (`leehong_voice`). Level-script/audio feature; no `MUTATE` needed.
23. `test_level_edit_boot.py` — Boots `import` and `c3dup` edited levels for 20 s, checks `g.alive()` and 47 within 2 m of start; `private_level`. Regression/smoke test for `c47lvl.py`; no `MUTATE` needed.
24. `test_level_edit_ops.py` — Static test (no game) for `c47lvl.py` / `c47lvl_check.py`. No `MUTATE` needed.
25. `test_level_editor_server.py` — Static test (no game) for `c47ed_server.py`. No `MUTATE` needed.
26. `test_level_face_count.py` — Static test (no game) checking `XTFP` face counts across `TEST` install. No `MUTATE` needed.
27. `test_level_journal.py` — Static test (no game) for `c47ed.py`. No `MUTATE` needed.
28. `test_levelmap.py` — Static test (no game) for `levelmap.py`. No `MUTATE` needed.
29. `test_lightmap_uv_slots.py` — Static test (no game) checking `uv2_overruns` across clean + built installs. No `MUTATE` needed.
30. `test_lint_plugins.py` — Static test (no game) for `tools/lint_plugins.py`. No `MUTATE` needed.

## Batch 7 (`test_loader_ready.py` .. `test_newgame.py`, 30/30)
1. `test_loader_ready.py` — Static test (no game) checking every game-facing plugin's `module()` on `c47load`. No `MUTATE` needed.
2. `test_loadscreen.py` — Verdict checks loading curtain (`loadscreen.rs`); calls `plugin_call`. No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Menu", "LoadScreen", "0")]` (`plugins/c47menu/src/lib.rs`: `LoadScreen`).
3. `test_loadscreen_f5f9.py` — Verdict checks loading curtain around real F5 / F9; calls `plugin_call`; `--dsoal` swaps `dsound.dll` in a private copy. No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Menu", "LoadScreen", "0")]`.
4. `test_loadscreen_menu.py` — Verdict checks load screen shows level splash + spinner; calls `plugin_call`. No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Menu", "LoadScreen", "0")]`.
5. `test_lockstep.py` — Infrastructure test checking lockstep runs are repeatable. No `MUTATE` needed.
6. `test_lr_modkeys.py` — Verdict checks L/R modifier keys fire when bound in `Hitman.cfg` (restored via `ExitStack`); calls `plugin_call` (`c47hud_scale_x100`, `c47menu_rs_armed`). No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Menu", "NativeKeys", "0")]` (`plugins/c47menu/src/lib.rs`: `NativeKeys`).
7. `test_lure.py` — Verdict checks noise lure (`feature noise_lure`, `tools/rr_lure.py`). Level-script feature; no `MUTATE` needed.
8. `test_map_hand.py` — Verdict checks laptop map pan hand is picked on every open; calls `plugin_call` (`c47menu_laptop_test_state`, `c47menu_map_hand`). No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Menu", "LaptopKeys", "0")]`.
9. `test_map_key.py` — Verdict checks in-mission map key (`M`) no longer pushes `ShowMapOnly`; calls `plugin_call` (`c47menu_map_redirects`). No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Menu", "NativeKeys", "0")]`.
10. `test_map_pad.py` — Verdict checks laptop map with controller (`c47menu_fake_pad`, `c47menu_map_pad`); calls `plugin_call`. No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Menu", "LaptopKeys", "0")]`.
11. `test_map_zoom.py` — Verdict checks laptop map zooms with mouse wheel; calls `plugin_call` (`c47menu_map_hand`). No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Menu", "LaptopKeys", "0")]`.
12. `test_map_zoom_anchor.py` — Verdict checks laptop map wheel zoom heads for mouse cursor; no `plugin_call`. No `MUTATE` -> `MUTATE = [("no_plugin", "c47menu")]`.
13. `test_markers.py` — Verdict checks Silent / Badass Assassin markers in level; no `plugin_call`. No `MUTATE` -> `MUTATE = [("no_plugin", "c47menu")]`.
14. `test_menu_click.py` — Infrastructure test checking `Game.menu_click` picks a level from main menu. No `MUTATE` needed.
15. `test_menu_grade.py` — Verdict checks no colour grade in any menu; calls `plugin_call` (`c47gfx_post_count`, `c47menu_menu_flag`). No `MUTATE` -> `MUTATE = [("feature_off", "color_grade")]`.
16. `test_menu_keys.py` — Verdict checks menus by keyboard (`feature menu_keys`); no `plugin_call`; restores `Hitman.cfg` after each game. No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Menu", "MenuKeys", "0")]`.
17. `test_menu_overlap.py` — Verdict checks nothing of ours overlaps stock menu text/controls; calls `plugin_call` (`c47menu_op_rows`, `c47menu_options`, `c47menu_page`). Layout/smoke check; no `MUTATE` needed.
18. `test_messages.py` — Verdict checks on-screen messages; calls `plugin_call` (`c47menu_toast`). No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Menu", "Messages", "0")]`.
19. `test_midair_trophy.py` — Verdict checks trophy "Midair Grab" (`feature midair_trophy`); no `plugin_call`. No `MUTATE` -> `MUTATE = [("no_plugin", "c47menu")]`.
20. `test_mission_failed_text.py` — Verdict checks "Mission failed" info text names the player's keys; calls `plugin_call` (`c47menu_mf_text`), restores `Hitman.cfg`. No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Menu", "NativeKeys", "0")]`.
21. `test_mouse_look.py` — Verdict checks mouse keeps turning 47 after laptop; no `plugin_call`. No `MUTATE` -> `MUTATE = [("no_plugin", "c47menu")]`.
22. `test_mouse_turn.py` — Verdict checks Mouse 5/4 turn 47 right/left; calls `plugin_call` (`c47menu_mouse_turn`). No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Menu", "MouseTurn", "0")]`.
23. `test_msaa.py` — Verdict checks `c47gfx` MSAA (`[Render] MSAA=N`); calls `plugin_call` (`c47gfx_pixfmt`). No `MUTATE` -> `MUTATE = [("ini", "c47gfx", "Render", "MSAA", "0")]`.
24. `test_msaa_text.py` — Verdict checks no stray 1-px vertical lines in HUD text under MSAA; no `plugin_call`. No `MUTATE` -> `MUTATE = [("no_plugin", "c47gfx")]`.
25. `test_mute_audio.py` — Infrastructure test checking headless `sound=True` games are inaudible. No `MUTATE` needed.
26. `test_native_gfx_rows.py` — Verdict checks Options > Graphics "HUD size", "HUD", "Centre dot"; calls `plugin_call` (`c47menu_native_gfx`, `c47menu_op_rows`). No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Menu", "Menu", "0")]`.
27. `test_native_keys.py` — Verdict checks mod's keys are rows of the game's own key menu; calls `plugin_call`, restores `Hitman.cfg`. No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Menu", "NativeKeys", "0")]`.
28. `test_native_subtitles.py` — Verdict checks Options > Sound "Subtitles" is a native game row; calls `plugin_call` (`c47menu_native_subs`). No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Menu", "Subtitles", "0")]`.
29. `test_native_version_text.py` — Verdict checks main menu shows mod's version text box; calls `plugin_call` (`c47menu_nv_text`). No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Menu", "Menu", "0")]`.
30. `test_newgame.py` — Verdict checks new-game screen shows each difficulty's rules; calls `plugin_call` (`c47menu_difficulty`, `c47menu_newgame`). No `MUTATE` -> `MUTATE = [("ini", "c47menu", "Menu", "NewGameRules", "0")]`.

## Batch 8: `test_no_auto_drag.py` .. `test_playthrough_messy.py` (30 tests, lessons 1-25)

- `test_no_auto_drag.py`: static-only test (checks `features.ini` + built `being.sdl` for `DragdeadBody`/`iRRStrangled`); no `MUTATE` (static).
- `test_no_false_trespass.py`: verdict solid (no `RRTrespass*` / `Alarmed` HUD messages on balcony); no `MUTATE` -> propose `MUTATE = [("feature_off", "guard_escort")]` (level-script feature).
- `test_no_focus.py`: verdict solid (foreground window never belongs to game); no `MUTATE` (harness/window-hook invariant).
- `test_noise_stance.py`: verdict solid (`c47menu_noise_rule` + live `C1_2`); `RUN_ALONE = True`; copies `c47menu.asi` to `test-results/noise_plugin` and writes own `INI` (no `plugin_call` if `--stock`, but `STOCK_ASI` is hardcoded); no `MUTATE` -> propose `MUTATE = [("ini", "c47menu", "Noise", "Enabled", "0")]` (writes own `INI`, needs a module-level `ENABLED = 1` or `STOCK = False` const).
- `test_notoriety.py`: verdict solid (notoriety carried between missions); `RUN_ALONE = True`; **shared file**: writes/restores `C47Saves/profiles.ini` and `pdir` in `finally:`; writes own `INI`; no `MUTATE` -> propose `MUTATE = [("const", "STOCK", True)]` (needs module-level `STOCK`, since `stock` is local to `main()`).
- `test_npc_collision.py`: verdict solid (Zun clearance >= 20 cm from poles); writes own `NPC_INI`; no `MUTATE` -> propose `MUTATE = [("const", "STOCK", True)]` (needs module-level `STOCK`, since `NPC_INI` is local).
- `test_one_investigator.py`: verdict solid (single investigator + `RRGLANCE` + `victim_drop`); writes own `c47menu.ini`; no `MUTATE` -> propose `MUTATE = [("const", "STOCK", True)]` (needs module-level `STOCK`, since `stock` is local to `main()`).
- `test_options_ingame.py`: verdict solid (Esc -> Options rows in mission); `RUN_ALONE = True`; uses `plugin_call`; writes own `c47menu.ini`/`c47hud.ini`; no `MUTATE` -> propose `MUTATE = [("no_plugin", "c47hud")]` (no `plugin_call` on `c47hud`) or `("const", "STOCK", True)`.
- `test_options_menus.py`: verdict solid (main menu Options rows); `RUN_ALONE = True`; **shared file**: snapshots/restores `Hitman.cfg` in `finally:`; uses `plugin_call`; no `MUTATE` -> propose `MUTATE = [("const", "STOCK", True)]` (needs module-level `STOCK`, since `stock` is local to `main()`).
- `test_options_pad.py`: verdict solid (keyboard/controller navigation on Options rows); `RUN_ALONE = True`; uses `plugin_call`; no `MUTATE` -> propose `MUTATE = [("ini", "c47menu", "Controller", "Enabled", "0")]` (writes own `c47menu.ini`, needs module-level `ENABLED = 1` or `STOCK = False`).
- `test_options_pages.py`: verdict solid (Post FX & camera / Mod & controller pages); `RUN_ALONE = True`; uses `plugin_call` on `c47menu` and `c47gfx`; writes own inis; no `MUTATE` -> propose `MUTATE = [("const", "STOCK", True)]` (needs module-level `STOCK`).
- `test_options_pointer.py`: verdict solid (mouse pointer visible over More settings); `RUN_ALONE = True`; uses `plugin_call`; no `MUTATE` -> propose `MUTATE = [("const", "STOCK", True)]` (needs module-level `STOCK`, since `stock` is local to `main()`).
- `test_pad_game.py`: verdict solid (D-pad Down map / Back laptop, no dual-key Ctrl / drag); `RUN_ALONE = True`; uses `plugin_call`; writes own `c47menu.ini`; no `MUTATE` -> propose `MUTATE = [("const", "STOCK", True)]`.
- `test_pad_mission.py`: verdict solid (left stick walk, View zoom/unlock, R3 sides, Start pause); `RUN_ALONE = True`; uses `plugin_call`; no `MUTATE` -> propose `MUTATE = [("const", "STOCK", True)]`.
- `test_pad_slowmo.py`: verdict solid (Y toggles bullet time `0.1`/`1.0`); `RUN_ALONE = True`; uses `plugin_call`; no `MUTATE` -> propose `MUTATE = [("const", "STOCK", True)]` (needs module-level `STOCK`, since `stock` is local to `main()`).
- `test_pad_sticks.py`: verdict solid (radial dead zones, left stick walk, right stick look); `RUN_ALONE = True`; uses `plugin_call`; **shared file**: creates/removes `padtest/` inside `headless.GAME` in `finally:`; no `MUTATE` -> propose `MUTATE = [("const", "STOCK", True)]`.
- `test_patdown.py`: verdict solid (C1_4 brothel patdown accept/walk_away/disguise); no `MUTATE` -> propose `MUTATE = [("const", "STOCK", True)]` (needs module-level `STOCK`, since `stock` is passed to `build()`).
- `test_pause_difficulty.py`: verdict solid (Esc pause menu `RRDifficulty` + `Save / Load` row); `RUN_ALONE = True`; uses `plugin_call`; no `MUTATE` -> propose `MUTATE = [("const", "STOCK", True)]` (needs module-level `STOCK`, since `stock` is local to `main()`).
- `test_pause_exit_popup.py`: verdict solid (SA stats panel hidden under Exit confirm box); `RUN_ALONE = True`; uses `plugin_call`; no `MUTATE` -> propose `MUTATE = [("const", "STOCK", True)]`.
- `test_pause_rating.py`: verdict solid (rating panel in Esc pause menu, none on briefing laptop); `RUN_ALONE = True`; uses `plugin_call`; writes own `c47menu.ini`; no `MUTATE` -> propose `MUTATE = [("const", "STOCK", True)]`.
- `test_perf_overlay.py`: verdict solid (FPS/frame pacing readout + cost); `RUN_ALONE = True`; already has `MUTATE = [("feature_off", "perf_readout"), ("const", "MAX_COST_MS", 0.0)]`.
- `test_pickup_head_follow.py`: verdict solid (`PickupHeadFollow=1` head turn during pickup); `RUN_ALONE = True`; uses `plugin_call`; writes own `c47turn.ini`; no `MUTATE` -> propose `MUTATE = [("const", "STOCK", True)]` (needs module-level `STOCK`, since `stock` is local to `main()`).
- `test_pier_ladder.py`: static-only test (`C2_2` second ladder guide `T1Guide_Stairs_02`); no `MUTATE` (static).
- `test_pistol_slides.py`: static-only by default (`--game` optional); `MUTATE = [("const", "STOCK", True)]` (already has `STOCK = "--stock" in sys.argv`? No, check: it uses `"--stock" in sys.argv` without a module-level `STOCK`—needs `STOCK = "--stock" in sys.argv` if mutated).
- `test_pixfmt.py`: verdict solid (`c47gfx` BetterDepth=1 + AO); uses `plugin_call`; no `MUTATE` -> propose `MUTATE = [("const", "STOCK", True)]` (needs module-level `STOCK`, since `stock` is local to `main()`).
- `test_playtest007_lines.py`: static-only test (built `release` checks); skips when feature off in `mod/features.ini`; no `MUTATE` (static).
- `test_playtest_debug.py`: verdict solid (`PlaytestDebug=1` F12 snapshots, session log, launch timer); `RUN_ALONE = True`; **shared file**: deletes/writes `Feedback/`; uses `plugin_call`; no `MUTATE` -> propose `MUTATE = [("const", "STOCK", True)]` (needs module-level `STOCK`, since `stock` is local to `main()`).
- `test_playtest_level_label.py`: verdict solid (F12 snapshot/log level label follows `C2_2`/`C1_4`); `RUN_ALONE = True`; **shared file**: deletes/writes `Feedback/`; no `MUTATE` -> propose `MUTATE = [("const", "STOCK", True)]` (needs module-level `STOCK`).
- `test_playtest_preset.py`: static-only test (`tools/playtest_preset.py` with stubbed installer); no `MUTATE` (static).
- `test_playthrough_messy.py`: verdict solid (seeded soak test); `RUN_ALONE = True`; already has `MUTATE = [("const", "SV_SKIP_LOADS", 1), ("const", "DRAG_SETTLE", 0.0), ("const", "HELD_VT", 0x0fec7900)]`.

## Batch 6-8: Claude's source check (2026-12-21, game-free)

Antigravity's batch 6-8 lists above were checked against the plugin / build sources with lessons 1-25. **No game was
run**: every row below is "ready to prove" (`python tests/mutate.py <test>`) or "no switch". It is not proven yet.
Branch audit68. "new" = a module switch added to the test so the sabotage can reach it (the normal run is unchanged).
The STOCK switches that read the clean install use `<C47>/Hitman Codename 47 GOG FRESH`. The audit68 worktree has no
link to it, so prove them in the main checkout or in a worktree that ran worktree_setup.py.

### Batch 6 (test_ingame_graphics .. test_lint_plugins)

| Test | Proposal | Verdict | MUTATE now |
|---|---|---|---|
| ingame_graphics | no_plugin c47menu | ok (no plugin_call); added the finer InGameGraphics=0 (lib.rs:373). g.ini is the run's private ini, own_profile: no shared write | ini [Menu] InGameGraphics=0; no_plugin c47menu |
| insert_object | none (offline) | fixed: its --stock (the old Pack.LGT remap applied, the old behaviour as in lesson 17) is now a module STOCK | const STOCK=True (new) |
| intro_lines | existing const LINE_BY_S=8.0 | **fixed**: 8.0 is below DELAY, so it only moves the pass line (a tautology, lesson 12). New STOCK = the clean C1_1 / C4_1 (no RRIntro; build() copies the clean script unchanged, cache key has STOCK) | const STOCK=True (new) |
| ivan | none (level script) | fixed: level-script feature (lesson 10). New STOCK = the clean C2_1 (Ivan.sdl has the same Init shape, so the test copy still builds; static + RRSAY red) | const STOCK=True (new) |
| jungle_chase | const STOCK | ok (module STOCK: stock Guard.sdl + empty c47hunt.ini) | const STOCK=True |
| jungle_radio | const STOCK | ok (STOCK drops the [Radio] ini text; the verdict is judged in every mode) | const STOCK=True |
| jungle_suit_hostile | const STOCK | ok (the clean C4_1 as a private copy) | const STOCK=True |
| key_squares | ini [Menu] InvSquares=0 | **wrong key** (none such: NOT APPLIED-silent, lesson 9). The key is KeySquares (lib.rs:632, needs Messages on; inv_squares.rs:27 SQ_ON) | ini [Menu] KeySquares=0 |
| keys_page | ini [Menu] OptionsRows=0 | ok, **weak at core**: op_init (options.rs:437) off makes "page opens / drawn / rebind" red. The rows export (keys_page.rs kp_rows) has no switch. Hitman.cfg is already put back (cfg_keep) | ini [Menu] OptionsRows=0 |
| knife_damage | no_plugin c47menu | **wrong**: `g.p.modules()["c47menu.asi"]` would crash (KeyError). [Menu] KnifeWeaponDamage=0 (damage.rs:44) = no kd_hook, knife_hits 0 | ini [Menu] KnifeWeaponDamage=0 |
| knife_flight | ini [Throw] KnifeFlight=0 | ok (throw_any.rs:942, = its --stock; private plugin folder, mutate edits it after the test writes it) | ini [Throw] KnifeFlight=0 |
| knife_idle_kill | ini [Throw] WakeIdle=0 | ok (throw_any.rs:940, = its --stock) | ini [Throw] WakeIdle=0 |
| laptop_buttons | ini [Menu] LaptopKeys=0 | ok (lib.rs:377). no_plugin would crash in plugin_call | ini [Menu] LaptopKeys=0 |
| laptop_keys | no_plugin c47menu | ok (no plugin_call); added LaptopKeys=0 | ini [Menu] LaptopKeys=0; no_plugin c47menu |
| laptop_mercers | none (level asset) | fixed: its --stock (the clean C1_2 laptop for the run) as a module STOCK. **Shared write** (not flagged by the proposal): --stock / STOCK copies the clean laptop over the TEST install's C1_2_Laptop.zip for the run. It is put back in finally and the test is RUN_ALONE, so it is left as is | const STOCK=True (new) |
| laptop_previews | none (level asset) | fixed: its --stock (the clean laptops, private copies) as a module STOCK | const STOCK=True (new) |
| laptop_remember | ini [Menu] LaptopRemember=0 | **wrong**: the test drives the page logic through its own exports (c47menu_laptop_cur / _test_go do not look at LP_ON, lappage.rs:152-176), so it stays green (lesson 11). New STOCK = its --stock (the old kept name StateMain = the playtest 017 crash). **Its --stock was red by construction**: `mapok` was only set `if alive and not stock`. The map check now runs in every mode. **Weak at core**: the kept-name choice (lp_page_state) has no switch | const STOCK=True (new) |
| laptop_silverballer | none (level asset) | fixed: its --stock (the clean C2_1 laptop as the "new" one) as a module STOCK | const STOCK=True (new) |
| laptop_texture_ids | none (static) | **no switch**: its --stock reads playtest 032's laptops, but only playtest 040 is kept now. It would be red only by "level zips found" = False (no data), which proves nothing. Also its PLAYTESTS fallback `C47/../../../playtests` is J:\playtests from a worktree, which does not exist | - |
| lean | ini [Menu] Lean=0 | ok (lean.rs:49, = its --stock); added LeanWallCheck=0 (lean.rs:55) for the stage 2 part | ini [Menu] Lean=0; LeanWallCheck=0 |
| lean_wall_shot | ini [Menu] LeanWallCheck=0 | ok (lean.rs:55: no gate, refusals stay 0; the test only sets LeanWallDist live) | ini [Menu] LeanWallCheck=0 |
| leehong_voice | none (level script / audio) | fixed: level-script feature (lesson 10). New STOCK = the clean install (no speech entries, no RRTaunt; the test copy still builds). The death-jingle size check is skipped under STOCK, so it fails on the lines and does not crash on a missing file | const STOCK=True (new) |
| level_edit_boot | none (smoke) | no switch: crash guard for edited levels. Note lesson 25: it would also pass if the edits were not applied at all (it judges "alive + 47 near the start"). test_level_edit_ops checks the edit content | - |
| level_edit_ops | none (static) | fixed: its --stock breaks the saved file the two ways old tools did, so the gate must refuse it. That is a real proof that the gate bites. Now a module STOCK | const STOCK=True (new) |
| level_editor_server | none (static) | no switch: its --stock appends a copy of the move op to the journal itself. That fakes the outcome (lesson 12); coalescing is not turned off | - |
| level_face_count | none (static) | fixed: its --stock smooths C3_1 with the old playtest 015 count rule (lesson 17) and is now a module STOCK | const STOCK=True (new) |
| level_journal | none (static) | no switch: its --stock leaves the gate ON and then asserts that the bad journal builds, so it is red by construction (lesson 24). c47ed.py has no switch to turn the gate off | - |
| levelmap | none (static) | agreed: tests the tool's own output | - |
| lightmap_uv_slots | none (static) | agreed: invariant over the built install (the clean install must pass too) | - |
| lint_plugins | none (static) | agreed: proves itself with deliberately bad samples | - |

Batch 6: 23 ready to prove (2 weak at core: keys_page, laptop_remember), 7 no switch. No shared-file leak needed a fix.
12 proposals were wrong (InvSquares, LINE_BY_S, LaptopRemember, no_plugin knife_damage, and 8 "no MUTATE needed" where a
--stock mode or a clean-install STOCK existed).

### Batch 7 (test_loader_ready .. test_newgame)

| Test | Proposal | Verdict | MUTATE now |
|---|---|---|---|
| loader_ready | none (static) | no switch: a source check; its --stock reads main's sources, which are the same after a merge | - |
| loadscreen | ini [Menu] LoadScreen=0 | ok (lib.rs:722: ls_init returns early, loadscreen.rs:44; private plugin folder) | LoadScreen=0 |
| loadscreen_f5f9 | LoadScreen=0 | ok (S.plugin_copy is a private folder; ls_show does nothing while LS_ON=0) | LoadScreen=0 |
| loadscreen_menu | LoadScreen=0 | ok, **weak at core**: turns the whole curtain off; the playtest 030 fix (which scene's art is shown) has no switch | LoadScreen=0 |
| lockstep | none | no switch: harness test | - |
| lr_modkeys | [Menu] NativeKeys=0 | **wrong**: the same keys then come from the test's own ini (DragKey=163 etc.), so it stays green. A key set to 0 hides its native row, so the Hitman.cfg binding is never applied (native_keys.rs:522, lib.rs:548/640). The L/R split itself has no switch | DragKey=0; QuickRestartKey=0 |
| lure | none (level script) | fixed: new module STOCK (the clean C1_2 via place_near_post --src, lure not patched in; STOCK in the cache key) | const STOCK=True (new) |
| map_hand | [Menu] LaptopKeys=0 | ok (lib.rs:377: no build_map_zoom, so no map_hand_tick) | LaptopKeys=0 |
| map_key | NativeKeys=0 | **wrong**: map_redirect (lappage.rs:114) reads no key. Its verdict was `stock or n >= 1`, so --stock passed on "alive" alone. The redirect count is now judged in every mode (read only when the plugin is loaded) | no_plugin c47menu |
| map_pad | LaptopKeys=0 | ok; added [Controller] Enabled=0 (input.rs:190: pad_init returns) | Controller Enabled=0; LaptopKeys=0 |
| map_zoom | LaptopKeys=0 | ok (no_plugin would crash in plugin_call) | LaptopKeys=0 |
| map_zoom_anchor | no_plugin c47menu | ok (no plugin_call); added LaptopKeys=0 | LaptopKeys=0; no_plugin c47menu |
| markers | no_plugin c47menu | **wrong** (plugin_call crash). [Profiles] Enabled=0 (profiles.rs:429: the markers only draw with a profile); the test creates the profile folder itself, so this fails by verdict, not FileNotFoundError | Profiles Enabled=0 |
| menu_click | none | no switch: harness test | - |
| menu_grade | feature_off color_grade | **wrong**: color_grade is not in mutate.FEATURES (mutate.py would exit). The menu-flag code (modern.rs lvl_tick) has no ini switch. The c47menu read is now skipped when the plugin is not loaded | no_plugin c47menu |
| menu_keys | MenuKeys=0 | ok (lib.rs:395); Hitman.cfg already put back after each game | MenuKeys=0 |
| menu_overlap | none (layout) | no switch: layout check | - |
| messages | [Menu] Messages=0 | ok (lib.rs:631/747: no overlay installed) | Messages=0 |
| midair_trophy | no_plugin c47menu | **wrong** (plugin_call crash). [Trophies] MidairGrab=0 (trophy_air.rs:149) | Trophies MidairGrab=0 |
| mission_failed_text | NativeKeys=0 | **wrong**: the ini also says QuickRestartKey=120, so the text stays "F9". [Menu] KeyHints=0 (kh_init: the text slot is never filled) | KeyHints=0 |
| mouse_look | no_plugin c47menu | **wrong**: `g.p.modules()["c47menu.asi"]` KeyError. KeepMouseControl=0 and FirstPersonTurnSpeed=0 (camera.rs:74-75) | KeepMouseControl=0; FirstPersonTurnSpeed=0 |
| mouse_turn | MouseTurn=0 | ok (lib.rs:652) | MouseTurn=0 |
| msaa | ini c47gfx [Render] MSAA=0 | **wrong**: start_early loads c47gfx through the install's loader (NOT APPLIED, lesson 13) and the test sets C47GFX_MSAA=4 itself. New const MSAA_ENV="4"; "0" falls back to the baseline ini (pixfmt.rs:204) | const MSAA_ENV="0" (new) |
| msaa_text | no_plugin c47gfx | **wrong** (start_early: NOT APPLIED). New STOCK = MSAA2D=1. **Leak fixed**: probe.shoot rewrites the SHARED scripts/c47gfx.ini and h47.ini for its game while the test was RUN_ALONE=False; now RUN_ALONE=True | const STOCK=True (new) |
| mute_audio | none | no switch: harness test | - |
| native_gfx_rows | [Menu] Menu=0 | **wrong**: no such key. OptionsRows=0 (lib.rs:699), **weak**: nr_gfx_build has no ini gate, so it goes red through the c47menu_options checks, not the rows | OptionsRows=0 |
| native_keys | NativeKeys=0 | ok (lib.rs:701 nk_init; Hitman.cfg backed up and restored) | NativeKeys=0 |
| native_subtitles | [Menu] Subtitles=0 | **wrong**: it only flips the value the row shows, which moves the pass line. OptionsRows=0, **weak** as above. Its --stock is an early "stock run: FAIL" exit (lesson 24) | OptionsRows=0 |
| native_version_text | [Menu] Menu=0 | **wrong**: no such key. [Menu] NativeVersionText=0 (native_ui.rs:146) | NativeVersionText=0 |
| newgame | NewGameRules=0 | ok (lib.rs:697); added DifficultyFromProfile=0 (lib.rs:694) for the mission part | NewGameRules=0; DifficultyFromProfile=0 |

Batch 7: 25 ready to prove (3 weak at core: loadscreen_menu, native_gfx_rows, native_subtitles), 5 no switch, 1 leak
fixed (msaa_text). 9 proposals were wrong. Other shared files: lr_modkeys and mission_failed_text bind keys in Hitman.cfg
and put it back (cfg_keys). markers puts profiles.ini back. loadscreen_f5f9 deletes the shared C47Saves (RUN_ALONE,
lesson 7). msaa rewrites c47gfx.ini through baseline_ini with the build's own values (harmless).

### Batch 8 (test_no_auto_drag .. test_playthrough_messy)

| Test | Proposal | Verdict | MUTATE now |
|---|---|---|---|
| no_auto_drag | none (static) | ok, no switch: the feature was removed | - |
| no_false_trespass | feature_off guard_escort | no switch: level-script feature, not in mutate.FEATURES; with it off nobody warns, so it would still pass | - |
| no_focus | none | ok, no switch: harness rule; turning the guards off would open windows on the owner's desktop | - |
| noise_stance | ini [Noise] Enabled=0, "needs a const" | ok: key right (noise.rs:175). No const needed: mutate edits the test's own ini after the test writes it. no_plugin would crash | [Noise] Enabled=0 |
| notoriety | const STOCK | fixed: no module STOCK, and its --stock uses main's plugin, which has the feature now. notoriety.rs:115. profiles.ini already restored | [Notoriety] Enabled=0 |
| npc_collision | const STOCK | **no switch, judges nothing in run_all**: without `--fixed` no plugin loads and it always passes, though npc_collision ships on. Fixing it changes the normal run (make --fixed the default); then [Npc] Collide=0 (npc_collide.rs:181). Left for the owner | - |
| one_investigator | const STOCK | fixed: its own --stock value (coin.rs:194) | [Throw] OneInvestigator=0 |
| options_ingame | no_plugin c47hud | **wrong**: it passes without c47hud. OptionsRows=0 (lib.rs:699). **Leak fixed**: the Pistols -> 7 rebind writes the shared TEST Hitman.cfg (native_keys.rs:451); now saved and put back | [Menu] OptionsRows=0 |
| options_menus | const STOCK | fixed: its --stock exits FAIL before any check (lesson 24). Hitman.cfg already restored | OptionsRows=0 |
| options_pad | [Controller] Enabled=0, "needs a const" | ok (input.rs:190); added OptionsRows for the keyboard part | OptionsRows=0; Controller Enabled=0 |
| options_pages | const STOCK | fixed: the test has no stock mode | OptionsRows=0; Controller Enabled=0 |
| options_pointer | const STOCK | fixed, **setup only**: the arrow itself (gl_arrow) has no switch | OptionsRows=0 |
| pad_game | const STOCK | fixed (pad_game.rs:114), **setup only** for the no-Ctrl / no-drag checks | [Controller] Gameplay=0 |
| pad_mission | const STOCK | fixed: no STOCK, only `--old` | Gameplay=0 |
| pad_slowmo | const STOCK | fixed (pad_game.rs:372); no_plugin would crash in plugin_call | Gameplay=0 |
| pad_sticks | const STOCK; padtest/ flag | fixed; padtest/ is removed at the end (ok) | Gameplay=0 |
| patdown | const STOCK | fixed: new module STOCK (the clean pimp script); level-script feature | const STOCK=True (new) |
| pause_difficulty | const STOCK | fixed (pause_diff.rs:254 / :255) | PauseDifficulty=0; PauseSaves=0 |
| pause_exit_popup | const STOCK | fixed, **setup only**: "stats hidden under the box" has no switch | PauseDifficulty=0 |
| pause_rating | const STOCK | fixed: the test has no stock mode | Rating=0; PauseDifficulty=0 |
| perf_overlay | existing | ok (proven red 2026-12-20) | existing |
| pickup_head_follow | const STOCK | fixed: its --stock is red by construction (`and not stock`, lesson 24). c47turn lib.rs:1626 | c47turn [Camera] PickupHeadFollow=0 |
| pier_ladder | none (static) | fixed: module STOCK existed. **Leak fixed**: its zip went to the C: temp folder (lesson 20); now test-results | const STOCK=True |
| pistol_slides | const STOCK | fixed: new module STOCK. PC only (scipy, lesson 19) | const STOCK=True (new) |
| pixfmt | const STOCK | fixed: new module DEPTH="1". c47gfx comes through the install's loader (ini / no_plugin NOT APPLIED) and the test sets the env itself. Assumes the TEST install's c47gfx.ini keeps BetterDepth=0 (the build default) | const DEPTH="0" (new) |
| playtest007_lines | none (static) | fixed: new STOCK reads the clean install's levels | const STOCK=True (new) |
| playtest_debug | const STOCK; Feedback/ flag | fixed (lib.rs:613); Feedback/ is cleared before use, RUN_ALONE | PlaytestDebug=0 |
| playtest_level_label | const STOCK; Feedback/ flag | fixed, **setup only**: the level-label fix has no switch | PlaytestDebug=0 |
| playtest_preset | none (static) | ok, no switch: tests the tool itself | - |
| playthrough_messy | existing | ok: the 3 consts are real module-level names | existing |

Batch 8: 25 ready to prove (4 only show the set-up fails: options_pointer, pad_game, pause_exit_popup,
playtest_level_label), 5 no switch, 2 leaks fixed (options_ingame Hitman.cfg, pier_ladder C: temp). "const STOCK True"
was proposed 15 times; 12 of those tests had no module-level STOCK (NOT APPLIED).

### Totals and what next

90 tests: **73 ready to prove** (9 of them weak at core or set-up only), **17 no switch**, **3 leaks fixed**
(msaa_text, options_ingame, pier_ladder). Two --stock modes were red by construction and now judge in every mode
(laptop_remember, map_key). One test judges nothing in run_all (npc_collision: owner's call). Prove order:
the RUN_ALONE menu / laptop / pad tests one at a time with no other game running; pistol_slides on the PC (scipy); the
STOCK ones that read the clean install from a checkout that has it.

Lessons (batches 6-8):
(26) "No MUTATE needed: static / level asset" is usually wrong. When the test has a --stock (the clean file, an old
algorithm, the old remap), lift it to a module STOCK: insert_object, level_edit_ops, level_face_count, laptop_*.
(27) A --stock that fakes the result (appends the bad op itself, asserts the bad build passes, `stock or n >= 1`,
`if alive and not stock`) is a tautology. Look for it in the verdict lines, not only in `ok = ... and not stock`.
(28) A test that drives the mechanism through its own test exports (laptop_remember's _test_go, lean_wall_shot's
LeanWallDist) does not see the ini gate those exports skip. Find the switch inside the path the exports really run.
(29) NativeKeys=0 is not "keys off": the same keys come back from the test's own ini. A key set to 0 is the per-key off.
(30) Keys proposed from a guessed name (InvSquares, [Menu] Menu, Subtitles as an on/off) are silent no-ops: grep
`b"Key\0"` in plugins/*/src before using one.
(31) A --stock that reads an old playtest folder dies when the playtest is pruned: check the data still exists
(laptop_texture_ids: 032 is gone).
(32) Rebinding a key on the mod's own key panels also writes the shared Hitman.cfg, not only Options > Ok (options_ingame).
(33) A test that applies its pass rule only under an opt-in flag (npc_collision --fixed) judges nothing in run_all.
(34) Tests that start c47gfx through start_early / the ASI loader need a module const for the env or ini value they set
themselves (msaa, msaa_text, pixfmt): ini / no_plugin sabotages are NOT APPLIED there.

Possible plugin bugs: none found in batches 6-8.

## Batches 6-8: Claude's proofs (2026-12-21)

`python tests/mutate.py <test>` from the main checkout (705a251; the STOCK switches need its GOG FRESH link), PC and laptop
(`remote.py run tests/mutate.py`), RUN_ALONE tests one at a time per machine (headless slots). Logs: main
tools/test-results/b68/. Tests whose only change in 705a251 was the MUTATE line and which PASSed in the last full run
(2026-12-21 04:06) ran with `--no-baseline` (the 01:00 full run re-checks their baseline); every test with a real edit
(new STOCK / const, hardening) ran its baseline and passed it.

| Test | MUTATE used | Result |
|---|---|---|
| ingame_graphics | ini [Menu] InGameGraphics=0; no_plugin c47menu | proven (PC) |
| insert_object | const STOCK=True | proven (PC, static) |
| intro_lines | const STOCK=True | proven (laptop) |
| ivan | const STOCK=True | proven (laptop) |
| jungle_chase | const STOCK=True | proven (PC) |
| jungle_radio | const STOCK=True | proven (PC) |
| jungle_suit_hostile | const STOCK=True | proven (PC) |
| key_squares | ini [Menu] KeySquares=0 | proven (PC) |
| keys_page | ini [Menu] OptionsRows=0 | proven (PC), weak at core (source check) |
| knife_damage | ini [Menu] KnifeWeaponDamage=0 | proven (PC) |
| knife_flight | ini [Throw] KnifeFlight=0 | proven (PC) |
| knife_idle_kill | ini [Throw] WakeIdle=0 | proven (PC) |
| laptop_buttons | ini [Menu] LaptopKeys=0 | proven (PC) |
| laptop_keys | ini [Menu] LaptopKeys=0; no_plugin c47menu | proven (PC) |
| laptop_mercers | const STOCK=True | proven (PC) |
| laptop_previews | const STOCK=True | proven (PC) |
| laptop_remember | const STOCK=True | proven (PC), weak at core (source check) |
| laptop_silverballer | const STOCK=True | proven (PC) |
| lean | ini [Menu] Lean=0; LeanWallCheck=0 | proven (PC) |
| lean_wall_shot | ini [Menu] LeanWallCheck=0 | **weak**: red only by a crash in its SET-UP ("no wall set-up found"): the test finds its wall with c47menu_lean_ray, and lean_ray's scene pointer (LEAN_SCENE_IAT) is only set when the gate installs, so with the check off the finder sees no walls. The refusal itself is never reached. Needs a switch inside the gate (or a finder that does not use the gated ray) |
| leehong_voice | const STOCK=True | proven (PC; its baseline FAILED once on the laptop: taunt length / escape line, a FLAKY in the last run too) |
| level_edit_ops | const STOCK=True | proven (PC, static) |
| level_face_count | const STOCK=True | proven (PC, static) |
| loadscreen | ini [Menu] LoadScreen=0 | proven (PC) |
| loadscreen_f5f9 | ini [Menu] LoadScreen=0 | proven (PC) |
| loadscreen_menu | ini [Menu] LoadScreen=0 | proven (PC), weak at core (source check) |
| lr_modkeys | ini [Menu] DragKey=0; QuickRestartKey=0 | proven (PC) |
| lure | const STOCK=True | proven (PC) |
| map_hand | ini [Menu] LaptopKeys=0 | proven (PC) |
| map_key | no_plugin c47menu | proven (PC) |
| map_pad | ini [Controller] Enabled=0; LaptopKeys=0 | proven (PC) |
| map_zoom | ini [Menu] LaptopKeys=0 | proven (PC) |
| map_zoom_anchor | ini [Menu] LaptopKeys=0; no_plugin c47menu | proven (PC) |
| markers | ini [Profiles] Enabled=0 | proven (PC) |
| menu_grade | no_plugin c47menu | proven (PC). Its first baseline FAILED (mission / back in the mission: flag stayed 1, no grade) while other sessions' games ran; the re-run alone passed (26 s). Watch it in the full run |
| menu_keys | ini [Menu] MenuKeys=0 | proven (PC) |
| messages | ini [Menu] Messages=0 | proven (PC) |
| midair_trophy | ini [Trophies] MidairGrab=0 | proven (PC) |
| mission_failed_text | ini [Menu] KeyHints=0 | proven (PC) |
| mouse_look | ini [Menu] KeepMouseControl=0; FirstPersonTurnSpeed=0 | proven (PC) |
| mouse_turn | ini [Menu] MouseTurn=0 | proven (PC) |
| msaa | const MSAA_ENV="0" | proven (PC) |
| msaa_text | const STOCK=True | proven (PC) |
| native_gfx_rows | ini [Menu] OptionsRows=0 | proven (PC), weak at core (source check) |
| native_keys | ini [Menu] NativeKeys=0 | proven (PC) |
| native_subtitles | ini [Menu] OptionsRows=0 | **fixed**: red only by a crash (OSError reading a freed row pointer after the Sound page never came up). Now FAILs at once when the Sound page does not come up. Weak at core as in the source check. Fix on proofs68, re-prove after merge |
| native_version_text | ini [Menu] NativeVersionText=0 | **fixed**: red only by a crash (OSError at 0x3c: obj = 0, then obj + 0x3c read). The shown flag is now 0 when there is no object, so it FAILs by verdict. Fix on proofs68, re-prove after merge |
| newgame | ini [Menu] NewGameRules=0; DifficultyFromProfile=0 | proven (PC #0, laptop #1) |
| noise_stance | ini [Noise] Enabled=0 | proven (laptop) |
| notoriety | ini [Notoriety] Enabled=0 | proven (laptop) |
| one_investigator | ini [Throw] OneInvestigator=0 | proven (PC) |
| options_ingame | ini [Menu] OptionsRows=0 | proven (PC) |
| options_menus | ini [Menu] OptionsRows=0 | proven (laptop) |
| options_pad | ini [Menu] OptionsRows=0; [Controller] Enabled=0 | proven (laptop) |
| options_pages | ini [Menu] OptionsRows=0; [Controller] Enabled=0 | proven (laptop) |
| options_pointer | ini [Menu] OptionsRows=0 | proven (laptop), set-up only (source check) |
| pad_game | ini [Controller] Gameplay=0 | proven (laptop), set-up only for the no-Ctrl / no-drag checks |
| pad_mission | ini [Controller] Gameplay=0 | proven (laptop) |
| pad_slowmo | ini [Controller] Gameplay=0 | proven (laptop) |
| pad_sticks | ini [Controller] Gameplay=0 | proven (laptop) |
| patdown | const STOCK=True | proven (PC) |
| pause_difficulty | ini [Menu] PauseDifficulty=0; PauseSaves=0 | proven (laptop) |
| pause_exit_popup | ini [Menu] PauseDifficulty=0 | proven (laptop), set-up only (source check) |
| pause_rating | ini Rating=0; PauseDifficulty=0 | proven (laptop) |
| perf_overlay | feature_off perf_readout; const MAX_COST_MS=0.0 | **fixed**: on the laptop MAX_COST_MS=0.0 STILL PASSED: its "uncapped" frames stayed at 16.67 ms (vsync held), so the cost was noise (-0.002 ms) and beat a 0.0 limit. On the PC (frames ~2 ms) it is red (+0.38 ms). The cost is now only judged when the hidden-readout median is under UNCAPPED_MAX_MS = 10 ms, else FAIL. feature_off was red by a crash both times (laptop: read failed; PC: game exited during startup 0xc0000005); a third run with PerfOverlayKey=0 alone was red by verdict ("P shows it", "readout measured" FAILED) with no crash, so the crash is a startup flake, not the key. Fix on proofs68, re-prove after merge (PC only) |
| pickup_head_follow | ini c47turn [Camera] PickupHeadFollow=0 | proven (laptop) |
| pier_ladder | const STOCK=True | proven (PC, static) |
| pistol_slides | const STOCK=True | proven (PC: scipy) |
| pixfmt | const DEPTH="0" | proven (PC) |
| playtest007_lines | const STOCK=True | proven (PC, static) |
| playtest_debug | ini [Menu] PlaytestDebug=0 | proven (laptop): mutate calls it "crash" because the test prints a caught Traceback ("no exception" check), but it FAILs by its own verdict (every check FAILED) |
| playtest_level_label | ini [Menu] PlaytestDebug=0 | proven (laptop), set-up only (source check) |
| playthrough_messy | existing (3 consts) | not run: the laptop's baseline hit its 870 s limit; on the PC it needs ~4 x 7 min alone, which did not fit before the 00:30 stop |

73 tests: **68 proven** (the 9 weak-at-core / set-up-only rows from the source check are among them), **3 fixed**
(perf_overlay, native_subtitles, native_version_text: test-only hardening on proofs68, re-prove after merge), **1 weak**
(lean_wall_shot: red only in its set-up), **1 not run** (playthrough_messy). No sabotage was NOT APPLIED.

Plugin bugs: none found. perf_overlay's two start-up crashes with PerfOverlayKey=0 did not repeat in a third run
(red by verdict, no crash).

Lessons (batches 6-8 proofs): (35) a cost measured in "uncapped" lockstep frames is noise when vsync holds the frames
at the refresh (laptop): check the frames really ran uncapped before judging a cost limit (perf_overlay). (36) A test
that finds its set-up with the plugin's own export (lean_ray) can lose the set-up to the same switch as the feature:
then the sabotage is red at set-up, not at the judged check. (37) the laptop marks mutate.py itself "failed on the
laptop lately" after any proof that ends non-zero (NOT proven, a timeout; remote_agent.py keys the mark by the script
FILE, and every proof runs mutate.py): one bad proof made the next 20 laptop proofs skip in about a second each. Run
`remote.py forget mutate.py` before each laptop proof.
