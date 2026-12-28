# Why the owed RUN_ALONE games must run alone (written 2026-12-28, read-only)

Source: the 99 entries of tasks/notes/owed-games-merged.md that are RUN_ALONE or contain RUN_ALONE files ('#' column = entry number there; its row numbers are in that note). Code read in J:/GameDev/C47-wt/join-11e/tools (proof lines are tools/tests/<file>:<line> unless another file is named). No game, test or build was run; no mark was changed.

| class | test files | meaning |
|---|---|---|
| a | 33 | could run beside others today: writes nothing shared |
| b | 53 | writes the shared install's C47Saves / Hitman.cfg / Hitman.sav: a PrivateInstall would separate it |
| c | 33 | truly alone: the verdict depends on the wall clock / frame time, or on mouse input under load |
| total | 119 | RUN_ALONE files in the 99 entries (8 more files in those run_all entries say RUN_ALONE = False; test_fire_axe is alone only with --save) |

Entries (games): **23** of 99 could run beside others today (all their RUN_ALONE files are a), **47** more with a private install (a + b), **29** stay blocked by a c file (6 of those only by a c that rests on its comment alone, marked 'weak').

## How RUN_ALONE is honoured, and what is shared
- headless.py:597-607: a test whose `__main__` has RUN_ALONE = True takes all 4 machine places (named mutexes); RUN_ALONE = "timing" takes one place plus a machine-wide timing gate only when C47_GATES=1, else it is alone too. C47_ALONE=0 (work runs) makes every RUN_ALONE test take one place (pass counts, a failure is re-run alone). C47_SHARED_FIRST=1 (run_all --share, tests/SHARE_OK.txt) the same for the listed tests' first run.
- run_all.py:881-899 splits files by the line: `RUN_ALONE = True` -> the alone chain, `RUN_ALONE = "` -> gate, anything else (False, or test_fire_axe's `any(...)`) -> parallel jobs. The laptop and the Linux lanes are second / third alone lanes (run_all.py:70-82, 907-915).
- What every headless game keeps to itself: its own ini on the command line (headless.py:13, 1111-1121), the hidden desktop and posted window messages, no focus / cursor calls (headless.py:19-20, 1124-1125), a private key table (headless.py:2012), own_profile = its own rr????.sav in place of Hitman.sav (headless.py:1103-1107), private level copies (headless.private_level / cached_level), test plugin folders in headless_runs or test-results.
- What is shared: the test install's **C47Saves** (one folder for every game: most saves tests `shutil.rmtree(ts.SAVES)` first, which also deletes another game's saves), **Hitman.cfg** (headless.cfg_keys writes it, headless.py:848-871; run_all's LEAK guard watches it and scripts/*.ini, run_all.py:444-470), **Hitman.sav** when a test writes the engine record (menu_gametest_lib.EngineRecord, menu_gametest_lib.py:226-246), and any other install folder a test writes (challenges\, MissionPictures\, Sounds\).
- private_install.py copies C47Saves (:98) and every top file under 1 MB, so Hitman.cfg and Hitman.sav (:105), and use() moves every tools path constant under the install, e.g. test_saves.SAVES, EngineRecord paths made after it (:124-137). Not separated: other top folders are junctions to the shared install (:104) - a test that writes challenges\, MissionPictures\ or Sounds\ must name that folder as a 'chapter'; a chapter's files are hard links (:102), so writing an existing file in place goes through to the shared one - only put() is safe; plugins loaded straight from mod/assets/plugins write their ini beside the DLL (headless.py:1092-1097) outside any install.
- Already done this way: test_guard_density_saves, test_old_print_saves, test_epilogue_end, test_hideout_trip, test_hideout_menu_load (pi.use() before the saves are touched). test_fire_escape_saves and test_playthrough_messy make one only in some modes, so the owed runs still use the shared C47Saves.
- Caveat for every class: c47menu's worker reads a wall clock (saves.rs:333-362, TICKS), so a loaded PC slows the plugin relative to lockstep frames in every game. Where a test only waits for it (settle / wall / tc.run), that is a flake risk (a fail, never a false pass) and is noted, not counted as c. c is kept for tests whose feature is timed in wall ms (hold E, second-wind window, drain, key schedule), that measure frame or start-up time, that lose mouse input under load, or whose comment says wall-clock plugin logic.

## Per test file

| file | entries (#) | reason found | class | proof (file:line) |
|---|---|---|---|---|
| test_air_speed.py | 58 | unmarked reason; lockstep at set fps, private plugin copy | a | :41 plugin_set (mkdtemp, test_fp_jitter.py:65); :46 ini in that tmp; :47 lock=True; :63 fps by _vdt |
| test_bandana_ingame.py | 50, 51 | unmarked; lockstep, own plugin folder | a | :33-35 RUNS/bandana_<id> + its c47turn.ini; no saves/cfg/profile write |
| test_c5_swat_search.py | 69 | unmarked; already in SHARE_OK.txt | a | :113-114 own PLUG ini; SHARE_OK.txt:11 |
| test_coin.py | 55 | unmarked; cutscene wait sleeps so the plugin's 300 ms wall window runs out, coin itself is game time | a | :45-56 cached private level + PLUG; :28-36 sleep only as a wait; coin.rs:57 DT 1/60 game step |
| test_death_prompt.py | 74 | 'real menu route' (menu in lockstep, posted keys) | a | :33-35 own plugin dir; :35 own_profile; no saves |
| test_detect_clear_game.py | 72 | unmarked; private level + plugin | a | :34-37 own plugin dir; :73 private_level; no wall reads, no saves |
| test_dual_reload.py | 75 | unmarked; settle() waits give the worker wall time (flake risk only) | a | :42-44 PLUG; Q.settle :62,:66 (test_quick_items.py:29-31) |
| test_epilogue_end.py | 146 | everything already in a private install | a | :105-106 PrivateInstall + use() before the profile and record :269-282 |
| test_first_person_run.py | 86 | unmarked; own plugin dir | a | :34-35 own dir + ini; no saves |
| test_footstep_turn.py | 98 | unmarked; sound=True (per-game Sound.dll names since 12-25) | a | :76-84 PLUG; :86 own_profile, sound=True; headless.py:21-23; no saves |
| test_fp_always_aim.py | 75 | unmarked; settle() waits (flake risk only) | a | :29-38 plugin_dir; :42-43 private_level |
| test_garden_sneak.py | 61 | unmarked; Rig = private plugin + private level | a | :129 T.Rig -> test_garden_route.py:395 plugin_set tmp, :417 own level removed; no saves |
| test_glass_gravity.py | 133 | 'timing under load (11-30)' but fully lockstep, no wall reads | a | :96 private level copy; :148 lock=True deterministic=1/fps |
| test_guard_density_saves.py | 78 | 'saves folder, menus': saves already private | a | :75-78 PrivateInstall + use() before rmtree(ts.SAVES); menus only :109 |
| test_head_follow.py | 52 | unmarked; already in SHARE_OK.txt | a | :42-44 RUNS dir; :51 lockstep; SHARE_OK.txt:12 |
| test_head_pitch.py | 52 | unmarked; same harness as head_follow | a | :48-50 RUNS dir; :54 lockstep deterministic |
| test_hideout_menu_load.py | 119 | whole run in a private install; T.wall() waits (flake risk only) | a | :98-100 PrivateInstall + use(); :13 saves/profile/record there only |
| test_hideout_trip.py | 118 | private install; wall() waits (flake risk only) | a | :176-177 PrivateInstall + use(); :132-134 wall() |
| test_holster_after_pickup.py | 133 | unmarked; settle() wait | a | :30-31 plugin_dir (test_fp_always_aim.py:29) |
| test_hud_bars.py | 125 | unmarked; already in SHARE_OK.txt | a | :33-40 PLUG ini; :77 own_profile; SHARE_OK.txt:15 |
| test_hud_margins.py | 125 | unmarked; menu route in lockstep | a | :46-50 RUNS plug; :55 own_profile |
| test_instinct_auto.py | 108 | unmarked; private level + plugin | a | :54-67 plugin_dir; :73-74 private_level |
| test_mansion_patrols.py | 62 | unmarked; cached private level, private plugin copies | a | :51 os.replace on the cached copy; :65-72 plugin copies |
| test_map_whole.py | 91 | unmarked; map menu clicks in lockstep | a | :25-26 OUT plugin; :56 menu_click |
| test_old_print_saves.py | 17, 18 | 'saves folder, installed C1_4': both already private | a | :90-92 PrivateInstall put + use() before rmtree(ts.SAVES) |
| test_patrol_again.py | 106 | unmarked; private level | a | :47 private_level |
| test_pause_exit_popup.py | 73 | unmarked; menus in lockstep | a | :31 own_profile; no saves/cfg write |
| test_pickup_head_follow.py | 52 | unmarked; own plugin dir | a | :21-25 RUNS dir |
| test_ragdoll_slowmo.py | 104 | 'timing: long lockstep runs': length, not sharing | a | :58 fps by _vdt; no wall reads in file |
| test_rebased_hooks.py | 2 | 'timing': B = test_disguise_noskip, which is lockstep too | a | :31-33 player_ini.plugin_copy; :38 lock=True; test_disguise_noskip.py:28 lock=True |
| test_suspicion_all_levels.py | 100 | unmarked; private level + plugin | a | :27-30 plugin_dir; :43-44 private_level |
| test_syringe.py | 39 | unmarked; private level + plugin | a | :64 private level build; :68-69 PLUG |
| test_walk_feet.py | 33 | unmarked; already in SHARE_OK.txt (S97: the hand edit of the install ini is the build, not the test) | a | :69-97 tmp c47turn.ini; :119 lockstep fps; SHARE_OK.txt:20 |
| test_badass_rating.py | 41 | F5/F9 into the shared C47Saves (no clean-up) | b | :49 menu route; :12-13 steps 4-5 F5 / F9 (docstring) |
| test_basement_shift.py | 63 | save case: shared C47Saves: rmtree of the install's C47Saves + F5/F9 there | b | :318-319 rmtree(ts.SAVES) |
| test_bodies_once.py | 76 | shared C47Saves: rmtree of the install's C47Saves + F5/F9 there | b | :32 rmtree(ts.SAVES); :33 own_profile |
| test_c22_quiet_way_game.py | 138 | save cases: shared C47Saves: rmtree of the install's C47Saves + F5/F9 there | b | :213 rmtree(ts.SAVES); :219-223 quick_saves |
| test_c22_water_route_saves.py | 140 | shared C47Saves: rmtree of the install's C47Saves + F5/F9 there (its comment: saves folder, menus) | b | :6, :25 rmtree(ts.SAVES) |
| test_contract_shuffle_game.py | 143 | shared C47Saves: rmtree of the install's C47Saves + F5/F9 there | b | :259 rmtree(ts.SAVES) |
| test_cut_sound.py | 24 | shared C47Saves: rmtree of the install's C47Saves + F5/F9 there (no sound despite the name) | b | :64, :102 rmtree(ts.SAVES) |
| test_death_load.py | 10 | shared C47Saves: rmtree of the install's C47Saves + F5/F9 there | b | :35, :107 rmtree(ts.SAVES) |
| test_dummy_course.py | 148 | the course records go into the profile folder in C47Saves (maze harness) | b | :152 ML.plugin_dir; :169 MC.Game; test_maze_course.py:117-120 PDIR in ML.SAVES |
| test_elevator_drag_save.py | 102 | shared C47Saves: rmtree of the install's C47Saves + F5/F9 there (comment: saves folder) | b | :7, :23, :68 rmtree(ts.SAVES) |
| test_elevator_no_save.py | 103 | shared C47Saves: rmtree of the install's C47Saves + F5/F9 there (comment: saves folder) | b | :11, :31, :87 |
| test_end_screen_shot.py | 23 | shared C47Saves: rmtree of the install's C47Saves + F5/F9 there | b | :51 rmtree(ts.SAVES) + F5 |
| test_escort_sight.py | 115 | save cases: shared C47Saves (comment: menu route, wall-clock load waits = bounds) | b | :84; :541-545, :582-586 quick_saves |
| test_fire_axe.py | 132 | --save: rmtree + copytree of the shared C47Saves | b | :299-302, :310, :318 |
| test_fire_escape_saves.py | 36 | shared C47Saves: rmtree of the install's C47Saves + F5/F9 there; its private install is only made with C47_FE_BASE | b | :46 rmtree(ts.SAVES); :107-112 PrivateInstall only under C47_FE_BASE |
| test_footstep_turn_save.py | 99 | shared C47Saves: rmtree of the install's C47Saves + F5/F9 there; sound=True | b | :39, :105 rmtree(ts.SAVES); :41 sound=True |
| test_game_over.py | 12 | shared C47Saves: rmtree of the install's C47Saves + F5/F9 there (comment: menu clicks) | b | :92 rmtree(ts.SAVES); :160 |
| test_garden_route.py | 60 | save part: shared C47Saves: rmtree of the install's C47Saves + F5/F9 there | b | :47; :820, :864 rmtree(ts.SAVES) |
| test_gun_first_copy.py | 40, 96 | shared C47Saves: rmtree of the install's C47Saves + F5/F9 there | b | :96, :161 rmtree(ts.SAVES) |
| test_heli_hunt_game.py | 147 | case 6 only: shared C47Saves: rmtree of the install's C47Saves + F5/F9 there | b | :57; :601 rmtree(ts.SAVES) |
| test_jump_clear.py | 58 | writes the install's Hitman.cfg (cfg_keys + direct write) | b | :55 open(cfg,'wb'); :130-133 cfg_keys (headless.py:848-871) |
| test_limo_wait.py | 127 | case 4 only: shared C47Saves: rmtree of the install's C47Saves + F5/F9 there | b | :48; :304, :334, :350 |
| test_mansion_patrols_saves.py | 79 | shared C47Saves: rmtree of the install's C47Saves + F5/F9 there | b | :67 rmtree(ts.SAVES) |
| test_menu_gt_chal_thumbs.py | 126 | engine record into the install's Hitman.sav, profile in C47Saves, card files into the install's challenges\ (MissionPictures\ with --fallback) | b | :134 make_files; :119 ensure_page_files; menu_gametest_lib.py:233-246 EngineRecord, :148 PDIR |
| test_mom_game.py | 109 | shared C47Saves: rmtree of the install's C47Saves + F5/F9 there + profile copies in the install folder | b | :76 ts.SAVES; :274 copy into headless.GAME; :276 VOID if other saves |
| test_one_life.py | 142 | shared C47Saves: rmtree of the install's C47Saves + F5/F9 there (comment: menus) | b | :94 rmtree(ts.SAVES) |
| test_options_menus.py | 125 | item-key rebinds go into the install's Hitman.cfg | b | :37-40 cfg kept; :99 written back |
| test_playthrough_messy.py | 14 | shared C47Saves: rmtree of the install's C47Saves + F5/F9 there; private install only for C5_1 (the owed run is C1_2) | b | :1027-1031 pi only if C5_1, then rmtree(ts.SAVES) |
| test_r12_difficulty_game.py | 22 | shared C47Saves: rmtree of the install's C47Saves + F5/F9 there + profile copies in the install folder (comment: menus, C47Saves) | b | :25; :71, :118 copy into GAME; :176, :190 |
| test_rule9_keep.py | 116 | F5 into the shared C47Saves | b | :57-58 quick_saves |
| test_saves_air.py | 58 | shared C47Saves: rmtree of the install's C47Saves + F5/F9 there | b | :46, :100 |
| test_saves_bodies.py | 9 | shared C47Saves: rmtree of the install's C47Saves + F5/F9 there | b | :31, :81 |
| test_saves_bodies_c1_4_game.py | 105 | shared C47Saves: rmtree of the install's C47Saves + F5/F9 there | b | :118, :148 |
| test_saves_bodies_game.py | 7 | shared C47Saves: rmtree of the install's C47Saves + F5/F9 there | b | :54, :107 |
| test_saves_browser.py | 16 | shared C47Saves: rmtree of the install's C47Saves + F5/F9 there + Scenarios\ there (comment: menus, saves folder) | b | :20; :93, :139, :203 |
| test_saves_c1_4_staff.py | 82 | shared C47Saves: rmtree of the install's C47Saves + F5/F9 there | b | :62 |
| test_saves_c2_2_bomb.py | 19 | shared C47Saves: rmtree of the install's C47Saves + F5/F9 there | b | :27; :71, :165, :224 |
| test_saves_c4_1_chief.py | 20 | shared C47Saves: rmtree of the install's C47Saves + F5/F9 there | b | :22; :72, :226 |
| test_saves_case_c1_1.py | 27 | shared C47Saves: rmtree of the install's C47Saves + F5/F9 there | b | :48, :95 |
| test_saves_dead_gun.py | 43 | shared C47Saves: rmtree of the install's C47Saves + F5/F9 there | b | :66, :135 |
| test_saves_falling.py | 58 | shared C47Saves: rmtree of the install's C47Saves + F5/F9 there | b | :8; :36, :122 |
| test_saves_held.py | 26 | shared C47Saves: rmtree of the install's C47Saves + F5/F9 there | b | :53, :109 |
| test_saves_main_menu_load.py | 15 | shared C47Saves: rmtree of the install's C47Saves + F5/F9 there (comment: menus, saves folder) | b | :21; :64, :197 |
| test_saves_main_menu_load_c4.py | 15 | wrapper of test_saves_main_menu_load | b | :10 (calls its main) |
| test_saves_main_menu_load_c5.py | 15 | wrapper of test_saves_main_menu_load | b | :10 (calls its main) |
| test_saves_main_menu_load_guard.py | 15 | wrapper of test_saves_main_menu_load | b | :11 (calls its main) |
| test_saves_patrol_dir.py | 80 | shared C47Saves: rmtree of the install's C47Saves + F5/F9 there | b | :56, :102 |
| test_saves_ragdoll.py | 104 | shared C47Saves: rmtree of the install's C47Saves + F5/F9 there | b | :109 |
| test_saves_scene_many.py | 25 | shared C47Saves: rmtree of the install's C47Saves + F5/F9 there | b | :38, :42, :91 |
| test_saves_trespass_warning.py | 72 | shared C47Saves: rmtree of the install's C47Saves + F5/F9 there (Run of test_saves_escort_smith) | b | :32 Run(); test_saves_escort_smith.py:26 |
| test_saves_waiters.py | 81 | shared C47Saves: rmtree of the install's C47Saves + F5/F9 there | b | :94 |
| test_shop_dual.py | 44 | F5/F9 into the shared C47Saves | b | :291 |
| test_warn_per_guard.py | 72 | shared C47Saves: rmtree of the install's C47Saves + F5/F9 there (Run of test_saves_escort_smith) | b | :30 Run(); test_saves_escort_smith.py:26 |
| test_action_menu.py | 47, 125 | timing: hold time is wall-clock in the worker (also one part uses the shared C47Saves: b) | c | :35; :332, :390 rmtree saves |
| test_ammo_take.py | 90 | timing: hold E on the wall clock | c | :28; :59-65 wall() |
| test_checkpoint.py | 42 | timing: real menu route + wall-clock plugin logic (load time measured in wall s); also shared C47Saves: rmtree of the install's C47Saves + F5/F9 there | c | :26; :50-55; :248, :295 |
| test_first_bend_turn.py | 39 | input: mouse moves + breakpoints (stated) | c (weak) | :33; :97, :101 |
| test_first_launch.py | 4 | timing: start-up time of fresh install copies | c | :23; :35-46 |
| test_first_person_aim.py | 85 | input: mouse pitch lost under other games' load (window made inactive by another game starting) | c | :18, :54 |
| test_first_person_pitch.py | 70 | input: mouse pitch timing (as first_person_aim) | c | :33; :77-79 |
| test_grade_chapter.py | 94 | timing: wall-clock checks once a second | c | :17; :29-30 |
| test_hold_context.py | 75 | timing: hold time wall-clock (worker) | c | :23; :66-68 wall() |
| test_hud_toggle.py | 125 | timing: wall-clock plugin timing | c | :20; :33, :43 |
| test_hud_tv.py | 124 | timing (wall() waits on the plugin; 'loads' case also saves) | c | :30; :151-152 |
| test_instinct_game.py | 107 | timing: the bar drains in real time | c | :27; :71-73 |
| test_item_list_045.py | 88 | timing: wall-clock plugin timing (item wheel rig) | c | :21 |
| test_item_wheel.py | 133 | timing: wall-clock plugin timing | c | :23; :44-45 |
| test_item_wheel_past64.py | 46 | timing: wall-clock plugin timing | c | :18 |
| test_keyhole_menu.py | 89 | timing: hold E wall-clock | c | :27; :87, :97 |
| test_laundry_guard_game.py | 129 | timing: context menu stepped on the wall clock (save case also b) | c | :22; :101; :154 |
| test_maze_course.py | 112 | timing: wall-clock waits around F9 and the second game (plugin worker); also profile folder in C47Saves (b) | c | :58, :185; :118, :428 |
| test_new_player_e2e.py | 37 | timing: the plugin's watch and route run on wall-clock timers; also profile.ini / profile folders in C47Saves (b) | c | :22; :577-602 |
| test_quick_items.py | 133 | timing: plugin works in wall time (also writes Hitman.cfg: b) | c | :13, :25; :119 cfg_keys |
| test_quick_restart.py | 13 | timing: the plugin times its key presses on the wall clock | c | :20, :60; restart.rs:15-20 |
| test_recoil.py | 39 | timing: recoil recovery ticks in wall time | c (weak) | :77 |
| test_respawn_page_out.py | 5 | timing (stated): wall-clock plugin logic; also shared C47Saves: rmtree of the install's C47Saves + F5/F9 there | c (weak) | :27; :90, :154 |
| test_saves.py | 8 | timing (stated only): 'real menu route + wall-clock plugin logic'; else b (shared C47Saves: rmtree of the install's C47Saves + F5/F9 there) | c (weak) | :26; :62, :169 |
| test_saves_hotel_doors.py | 21 | timing (stated; frame times printed around F5); else b (shared C47Saves: rmtree of the install's C47Saves + F5/F9 there) | c (weak) | :31; :146-148; :103, :210 |
| test_saves_items.py | 133 | timing (stated only); else b (shared C47Saves: rmtree of the install's C47Saves + F5/F9 there) | c (weak) | :26; :45, :108 |
| test_saves_respawn.py | 11 | timing (stated only); else b (shared C47Saves: rmtree of the install's C47Saves + F5/F9 there) | c (weak) | :23; :39, :118 |
| test_saves_thumb_buffer.py | 28 | timing: wall-clock frame times, microseconds | c | :30; :88-92 |
| test_second_wind.py | 97 | timing: the window counts down in wall ms | c | :67-68; second_wind.rs:39, :103 |
| test_second_wind_beat.py | 95 | timing: wall-ms window, sound on; also writes Hitman.cfg and Sounds\SecondWind.wav into the install (b) | c | :41-66, :258; second_wind.rs:29 |
| test_second_wind_sign.py | 111 | timing: pictures at the plugin's wall-ms age | c | :4, :50-54; second_wind.rs:39 |
| test_take_clothes.py | 75 | timing: the plugin steps the menu on the wall clock | c | :21; :36 |
| test_wall_blood.py | 71 | input: mouse aiming (stated, as test_lure) | c (weak) | :31; :135 |

## Per entry

- Free today (only a files): #2, #17, #18, #33, #50, #51, #52, #55, #61, #62, #69, #73, #74, #78, #86, #91, #98, #100, #106, #108, #118, #119, #146
- Free with a private install (a + b): #7, #9, #10, #12, #14, #15, #16, #19, #20, #22, #23, #24, #25, #26, #27, #36, #40, #41, #43, #44, #58, #60, #63, #72, #76, #79, #80, #81, #82, #96, #99, #102, #103, #104, #105, #109, #115, #116, #126, #127, #132, #138, #140, #142, #143, #147, #148
- Blocked by c: #4 (first_launch); #5 (respawn_page_out); #8 (saves); #11 (saves_respawn); #13 (quick_restart); #21 (saves_hotel_doors); #28 (saves_thumb_buffer); #37 (new_player_e2e); #39 (first_bend_turn, recoil); #42 (checkpoint); #46 (item_wheel_past64); #47 (action_menu); #70 (first_person_pitch); #71 (wall_blood); #75 (hold_context, take_clothes); #85 (first_person_aim); #88 (item_list_045); #89 (keyhole_menu); #90 (ammo_take); #94 (grade_chapter); #95 (second_wind_beat); #97 (second_wind); #107 (instinct_game); #111 (second_wind_sign); #112 (maze_course); #124 (hud_tv); #125 (action_menu, hud_toggle); #129 (laundry_guard_game); #133 (item_wheel, quick_items, saves_items)

## Biggest wins
1. **One private-install step for the saves tests** (PrivateInstall([]) + use() before `shutil.rmtree(ts.SAVES)`, as test_guard_density_saves.py:75-78 does; best put once in a helper the saves tests already import, e.g. test_saves / test_checkpoint): frees 47 entries (53 b files). The menu_gametest_lib harness needs the same (EngineRecord + Profile after use()) and test_menu_gt_chal_thumbs must also name challenges\ / MissionPictures\; jump_clear / options_menus need only the cfg copy (Hitman.cfg is copied).
2. **Drop the mark on the 33 a files** (or list them in tests/SHARE_OK.txt first, as the 12-24 rule asks): frees 23 entries today, among them #2 rebased_hooks, #17/#18 old_print_saves, #52 head_follow + head_pitch + pickup_head_follow, #62 mansion_patrols, #100 suspicion_all_levels, #118/#119 hideout trip / menu load, #146 epilogue_end. Five of the a files already write only into a private install; four are in SHARE_OK.txt already.
3. **RUN_ALONE = True -> "timing" for the wall-clock-only c files** (item_wheel, item_wheel_past64, item_list_045, quick_items, hud_toggle, second_wind*, instinct_game, recoil, quick_restart): with C47_GATES=1 they then run beside normal games, alone only among timing tests (headless.py:599-603). Not for first_launch, saves_thumb_buffer (they measure the PC's own speed) or the mouse tests.
4. Check the four 'weak' saves tests (test_saves, saves_respawn, saves_items, saves_hotel_doors) and respawn_page_out: their only c evidence is the boiler-plate comment 'real menu route + wall-clock plugin logic'; if it means only the worker waits every saves test has, they are b and 4 more entries open (#5, #8, #11, #21). The other weak marks (first_bend_turn, recoil, wall_blood: stated mouse / worker timing) hold #39 and #71.
