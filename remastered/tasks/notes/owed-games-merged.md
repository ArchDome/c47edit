# Owed games, merged (written 2026-12-28 from join-11e tools/owed_games.txt)

Read-only plan: no game, build or test was run. Row N = line N of join-11e tools/owed_games.txt as it stood at 07:27:17 (md5 ffd95c82, 186 lines; lines 1, 113, 162 are '#' lines, not games). The file was edited three times while this was written: if it has changed again, the commands and the grouping still hold, the row numbers may not. Every merge was checked by reading the script (its argv handling, CASES / PARTS / RUN_ALL_SPLIT), not from names. Run from the worktree's tools/ with the 1228 note's environment (C47_LOW_PRIO=1 C47_ALONE=0 C47_STEP_TIMEOUT=240), one game at a time.

| | count |
|---|---|
| old rows with a command | 183 |
| new entries (commands to run) | 148 |
| rows answered by another row (its checks are inside the other's) | 7 (rows 36, 82, 168, 169, 170, 171, 172) |
| other rows folded into an entry's command (same script, its cases in one run) | 28 |
| entries on a build other than B0 | 29 |
| entries that are RUN_ALONE (or contain RUN_ALONE files) | 99 |

Most scripts still start a fresh game per case: a merge saves command lines and set-ups, not always game starts; the entry says how many games where the script shows it. No two DIFFERENT test files were found where one's checks hold the other's. Pairs read for that: saves_bodies / _game / _c1_4_game, second_wind / _beat / _sign, first_person / _aim / _run / _pitch, guard_density / _saves / _perf, mansion_patrols / _saves / patrol_again, footstep_turn / _save, the elevator tests, maze_course / courses / dummy_course, hideout_trip / _menu_load, escort_sight / rule9_keep, coin_stays / coin, saves_held / saves_case_c1_1, cut_sound / saves_scene_many, item_wheel_past64 / keyhole_menu / action_menu. The containments found are a run_all name match (row 36) and a script's own wider run (rows 82, 168-172).

Builds (owed-games-1228.md): B0 = join-11e features.ini as it is; PT = playtest024 preset with the 045 answers; S97 = B0 + [Move] StrafeRightPace=97 in the test install's c47turn.ini by hand; X = the off switches of group 4 / X on; C22 = the C2_2 switches on (air_speed stays on); OL = one_life on, alone. EP (row 178) and OP (row 186) are new in the list and not described in the 1228 note.

Alone column: RUN_ALONE = the file has RUN_ALONE = True; (timing) = RUN_ALONE = "timing"; - = may share the machine (laptop lane if B0); run_all rows give how many of their files are RUN_ALONE. A build other than B0 is in bold in the note; 'own ini' = an ini set by hand.

## Merged list (original order, by the first row of each entry)

| # | rows | grp | build | alone | command | note |
|---|---|---|---|---|---|---|
| - | 1 | - | - | - | (not a game row) | Before every build: python tests/test_script_parse_static.py on the tip that is built must be green (one process, 8 GB free, 2 to 3 min). |
| 1 | 2 | 1 | B0 | - | `python tests/probe_c2_1_water_death.py a b --start menu --level C1_3 --difficulty 1` | join-11e's probe has NO --level option: as written this runs C2_1 cases A and B, not C1_3. The probe with --level C2_1/C1_3 is on c51-status ad584f258 (also join-9e1-a3): take that copy first. |
| 2 | 3 | 1 | B0 | RUN_ALONE (timing) | `python tests/test_rebased_hooks.py` |  |
| 3 | 4 | 1 | B0 | - | `python tests/test_vp_race.py` |  |
| 4 | 5 | 1 | B0 | RUN_ALONE | `python tests/test_first_launch.py` |  |
| 5 | 6 | 1 | B0 | RUN_ALONE | `python tests/test_respawn_page_out.py` |  |
| 6 | 7 | 1 | B0 | - | `python tests/test_signatures.py` | Its live half starts games. The 1228 note also asks one run on each build that adds a call (X, C22). |
| 7 | 8 | 1 | B0 | RUN_ALONE | `python tests/test_saves_bodies_game.py` |  |
| 8 | 9 | 1 | B0 | RUN_ALONE | `python tests/test_saves.py` |  |
| 9 | 10 | 1 | B0 | RUN_ALONE | `python tests/test_saves_bodies.py` |  |
| 10 | 11 | 1 | B0 | RUN_ALONE | `python tests/test_death_load.py` |  |
| 11 | 12 | 1 | B0 | RUN_ALONE | `python tests/test_saves_respawn.py` |  |
| 12 | 13 | 1 | B0 | RUN_ALONE | `python tests/test_game_over.py` |  |
| 13 | 14 | 1 | B0 | RUN_ALONE | `python tests/test_quick_restart.py` |  |
| 14 | 15 | 1 | B0 | RUN_ALONE | `python tests/test_playthrough_messy.py --seed 47 --levels C1_2` |  |
| 15 | 16, 17, 18, 19 | 1 | B0 | run_all: 4 of 4 RUN_ALONE | `python tests/run_all.py test_saves_main_menu_load` | The guard, c4 and c5 files are 13-line wrappers that call test_saves_main_menu_load.main(level, guard); the name matches exactly these four files. 4 games one after another (all RUN_ALONE). No --bare: the curtain stays on. Covers: row 16 `test_saves_main_menu_load_guard.py`; row 17 `test_saves_main_menu_load.py`; row 18 `test_saves_main_menu_load_c4.py`; row 19 `test_saves_main_menu_load_c5.py` |
| 16 | 20 | 1 | B0 | RUN_ALONE | `python tests/test_saves_browser.py` |  |
| 17 | 21 | 1 | B0 | RUN_ALONE | `python tests/test_old_print_saves.py` | Not joined with the next row: --men changes the level of the second game. |
| 18 | 22 | 1 | B0 | RUN_ALONE | `python tests/test_old_print_saves.py --men` |  |
| 19 | 23 | 1 | B0 | RUN_ALONE | `python tests/test_saves_c2_2_bomb.py` |  |
| 20 | 24 | 1 | B0 | RUN_ALONE | `python tests/test_saves_c4_1_chief.py` |  |
| 21 | 25 | 1 | B0 | RUN_ALONE | `python tests/test_saves_hotel_doors.py` |  |
| 22 | 26 | 1 | B0 | RUN_ALONE | `python tests/test_r12_difficulty_game.py` | Red run: --old with join-11 5d95a76a's c47menu.asi. |
| 23 | 27, 28 | 1 | B0 | RUN_ALONE | `python tests/test_end_screen_shot.py save shot dead late` | main() runs the named cases in the order given, a fresh game each. `save` is wanted 3 times: then `test_end_screen_shot.py save` twice more. Covers: row 27 `test_end_screen_shot.py save`; row 28 `test_end_screen_shot.py shot dead late` |
| 24 | 29 | 1 | B0 | RUN_ALONE | `python tests/test_cut_sound.py` | Take test_cut_sound.py from a3-runs-11e first, else VOID. |
| 25 | 30 | 1 | B0 | RUN_ALONE | `python tests/test_saves_scene_many.py` | Run 3 times. |
| 26 | 31 | 1 | B0 | RUN_ALONE | `python tests/test_saves_held.py` |  |
| 27 | 32 | 1 | B0 | RUN_ALONE | `python tests/test_saves_case_c1_1.py` | join-11d ac737a826 changes this test: take it first. |
| 28 | 33 | 1 | B0 | RUN_ALONE | `python tests/test_saves_thumb_buffer.py` |  |
| 29 | 34 | 1 | B0 | - | `python re/frame_pacing.py C1_2 --secs 20 --res 2560x1440 --tag after` | Not a test (no PASS line): read the output. Needs a screen that allows 2560x1440. |
| 30 | 35 | 1 | B0 | - | `python tests/test_guard_patch_stack.py C1_4 C4_1` | Static, no game. |
| 31 | 36, 37 | 2 | PT | run_all: none RUN_ALONE | `python tests/run_all.py crouch` | **build PT.** test_crouch_hit.py is answered by `run_all.py crouch`: the name 'crouch' matches it and run_all runs it with no arguments, the same as its own row. It also runs test_crouch, _pose, _slots, _toggle, _turn and test_lock_crouch_static. Judge CrouchHit's fight first. Covers: row 36 `test_crouch_hit.py`; row 37 `run_all.py crouch` |
| 32 | 38 | 2 | S97 | - | `python tests/test_strafe_mirror.py` | **build S97.** Own ini: StrafeRightPace=97 set by hand in the test install's c47turn.ini (build S97). |
| 33 | 39 | 2 | S97 | RUN_ALONE | `python tests/test_walk_feet.py --only strafe_r` | **build S97.** Own ini, as the row above (the test has no option for the pace): run on the same install right after it. |
| 34 | 40, 41 | 2 | B0 | - | `python re/compile_check.py C1_HongKong/C1_4.zip C1_HongKong/C1_1.zip --errors` | compile_check takes several levels; it boots one headless game per level, up to 4 at once (--jobs 4). Covers: row 40 `compile_check.py C1_HongKong/C1_4.zip --errors`; row 41 `compile_check.py C1_HongKong/C1_1.zip --errors` |
| 35 | 42, 43, 44 | 2 | B0 | - | `python tests/test_fire_escape.py` | No --part = stairs, ambush, mission in a row (PARTS default). mission is wanted 3 times: then `--part mission` twice more. Covers: row 42 `test_fire_escape.py --part mission`; row 43 `test_fire_escape.py --part stairs`; row 44 `test_fire_escape.py --part ambush` |
| 36 | 45, 46, 47 | 2 | B0 | RUN_ALONE | `python tests/test_fire_escape_saves.py` | No --part = stairs, walk, guards in a row. guards is wanted 3 times: then `--part guards` twice more. Covers: row 45 `test_fire_escape_saves.py --part stairs`; row 46 `test_fire_escape_saves.py --part walk`; row 47 `test_fire_escape_saves.py --part guards` |
| 37 | 48, 49, 50 | 2 | B0 | run_all: 1 of 1 RUN_ALONE | `python tests/run_all.py test_new_player_e2e` | Its RUN_ALL_SPLIT is exactly these three (640x480, 1920x1080, 640x480 --pad): 3 games. Copy mod/test-setup/Hitman.sav over the test install's once first: each run plays on a private copy and puts the shared file back. Covers: row 48 `test_new_player_e2e.py --res 640x480 --pad`; row 49 `test_new_player_e2e.py --res 640x480`; row 50 `test_new_player_e2e.py --res 1920x1080 --pad` |
| 38 | 51 | 2 | B0 | - | `python tests/test_hand_read_game.py` | Take the rewritten test (a2e933af7, a3-runs-11e) first, else VOID. |
| 39 | 52 | 2 | B0 | run_all: 3 of 8 RUN_ALONE | `python tests/run_all.py test_fire_mode_label. test_fire_mode_toggle. test_recoil. test_pad_magnet. test_throwing_knives. test_knife_aim. test_syringe. test_first_bend_turn.` |  |
| 40 | 53 | 2 | B0 | RUN_ALONE | `python tests/test_gun_first_copy.py` | Not the --both row: that is build PT. |
| 41 | 54 | 2 | B0 | RUN_ALONE | `python tests/test_badass_rating.py` |  |
| 42 | 55 | 2 | B0 | RUN_ALONE | `python tests/test_checkpoint.py` |  |
| 43 | 56, 57 | 2 | B0 | run_all: 1 of 1 RUN_ALONE | `python tests/run_all.py test_saves_dead_gun` | Its RUN_ALL_SPLIT = [--giveall --guns 2] and [] = these two rows. 2 games. Covers: row 56 `test_saves_dead_gun.py`; row 57 `test_saves_dead_gun.py --giveall --guns 2` |
| 44 | 58 | 2 | B0 | RUN_ALONE | `python tests/test_shop_dual.py` |  |
| 45 | 59 | 2 | B0 | - | `python tests/test_patdown.py --extras` |  |
| 46 | 60 | 2 | B0 | RUN_ALONE | `python tests/test_item_wheel_past64.py` |  |
| 47 | 61 | 2 | B0 | RUN_ALONE (timing) | `python tests/test_action_menu.py` | Also in the hud run_all row of build X: both stay. |
| 48 | 62 | 2 | B0 | - | `python tests/test_scope_lock.py` |  |
| 49 | 63 | 2 | B0 | - | `python tests/test_fp_hide_head.py` |  |
| 50 | 64 | 2 | B0 | RUN_ALONE | `python tests/test_bandana_ingame.py` | Not joined with --take: that flag changes how every case takes the clothes. |
| 51 | 65 | 2 | B0 | RUN_ALONE | `python tests/test_bandana_ingame.py --take` | See the row above. |
| 52 | 66 | 2 | B0 | run_all: 3 of 3 RUN_ALONE | `python tests/run_all.py test_head_follow. test_head_pitch. test_pickup_head_follow.` |  |
| 53 | 67, 68 | 2 | B0 | run_all: none RUN_ALONE | `python tests/run_all.py test_drown_walks` | The script takes one level per run; its RUN_ALL_SPLIT runs C2_1, C2_2 and also C4_1 (one extra short game). Without the extra: the two row commands. Covers: row 67 `test_drown_walks.py C2_1`; row 68 `test_drown_walks.py C2_2` |
| 54 | 69 | 2 | B0 | - | `python tests/test_coin_stays.py` | Neither this nor the next row (test_coin.py, the only match of 'test_coin.') holds the other: test_coin checks the guards and 'never runs out' by the coin key only; this one tries six ways (Y, G tap / hold, engine drop, throw_any tap / hold). |
| 55 | 70 | 2 | B0 | run_all: 1 of 1 RUN_ALONE | `python tests/run_all.py test_coin.` |  |
| 56 | 71 | 2 | B0 | - | `python tests/test_air_steer.py` |  |
| 57 | 72 | 2 | B0 | - | `python tests/test_air_obstacles.py` |  |
| 58 | 73 | 2 | B0 | run_all: 4 of 6 RUN_ALONE | `python tests/run_all.py test_air_speed. test_saves_air. test_jump. test_jump_clear. test_alt_beep. test_saves_falling.` |  |
| 59 | 74 | 2 | B0 | - | `python tests/test_garden_jumps.py --film` |  |
| 60 | 75 | 2 | B0 | RUN_ALONE | `python tests/test_garden_route.py` |  |
| 61 | 76 | 2 | B0 | RUN_ALONE | `python tests/test_garden_sneak.py round drain right caught front` |  |
| 62 | 77 | 2 | B0 | RUN_ALONE | `python tests/test_mansion_patrols.py` |  |
| 63 | 78 | 2 | B0 | RUN_ALONE | `python tests/test_basement_shift.py` |  |
| 64 | 79, 80 | 2 | B0 | - | `python tests/test_lei_gate.py way sneak` | main() runs the named parts in the order given (WANT). Covers: row 79 `test_lei_gate.py sneak`; row 80 `test_lei_gate.py way` |
| 65 | 81 | 2 | B0 | - | `python tests/test_skip_lei_cutscenes.py` |  |
| 66 | 82, 83 | 2 | B0 | - | `python tests/test_hunt_ai.py --verbose  (3 times)` | `--hearing --verbose` is answered by the plain run: --hearing only leaves out live(); without it the script runs static, live() and hearing() (a-e). --verbose only adds prints; the 'd, try n' lines print anyway. The --hearing row wants 3 runs, so 3 runs of this. Covers: row 82 `test_hunt_ai.py --hearing --verbose`; row 83 `test_hunt_ai.py` |
| 67 | 84 | 2 | B0 | - | `python tests/test_hunt_ai.py --sound` | Not answered by the plain run: with Sound.dll, and check c may pass on PersueRunningSuspect instead. |
| 68 | 85 | 2 | B0 | run_all: none RUN_ALONE | `python tests/run_all.py test_hunt_hear. test_jungle_radio.` |  |
| 69 | 86 | 2 | B0 | RUN_ALONE | `python tests/test_c5_swat_search.py` |  |
| 70 | 87 | 2 | B0 | RUN_ALONE | `python tests/test_first_person_pitch.py` |  |
| 71 | 88 | 2 | B0 | RUN_ALONE | `python tests/test_wall_blood.py` |  |
| 72 | 89 | 2 | B0 | run_all: 3 of 3 RUN_ALONE | `python tests/run_all.py test_saves_trespass_warning. test_warn_per_guard. test_detect_clear_game.` |  |
| 73 | 90 | 2 | B0 | RUN_ALONE | `python tests/test_pause_exit_popup.py` |  |
| 74 | 91 | 2 | X | RUN_ALONE | `python tests/test_death_prompt.py` | **build X.** Own ini: the test has no HUD size option, set Large / TV by hand (hud_couch, build X). |
| 75 | 92 | 2 | B0 | run_all: 4 of 9 RUN_ALONE | `python tests/run_all.py test_fp_always_aim. test_fp_draw. test_hold_context. test_take_clothes. test_keyhole. test_rmb_aim. test_aim_cam. test_scope_zoom. test_dual_reload.` |  |
| 76 | 93 | 2 | B0 | RUN_ALONE | `python tests/test_bodies_once.py` |  |
| 77 | 94 | 2 | B0 | - | `python tests/test_guard_density.py` |  |
| 78 | 95 | 2 | B0 | RUN_ALONE | `python tests/test_guard_density_saves.py` |  |
| 79 | 96 | 2 | B0 | RUN_ALONE | `python tests/test_mansion_patrols_saves.py` |  |
| 80 | 97 | 2 | B0 | RUN_ALONE | `python tests/test_saves_patrol_dir.py` |  |
| 81 | 98 | 2 | B0 | RUN_ALONE | `python tests/test_saves_waiters.py` |  |
| 82 | 99 | 2 | B0 | RUN_ALONE | `python tests/test_saves_c1_4_staff.py` |  |
| 83 | 100 | 2 | B0 | - | `python tests/test_guard_density_perf.py` |  |
| 84 | 101 | 2 | B0 | - | `python tests/test_first_person.py` |  |
| 85 | 102 | 2 | B0 | RUN_ALONE | `python tests/test_first_person_aim.py` |  |
| 86 | 103 | 2 | B0 | RUN_ALONE | `python tests/test_first_person_run.py` |  |
| 87 | 104 | 2 | B0 | - | `python tests/test_guards_045.py` |  |
| 88 | 105 | 2 | B0 | RUN_ALONE | `python tests/test_item_list_045.py` |  |
| 89 | 106 | 2 | B0 | RUN_ALONE (timing) | `python tests/test_keyhole_menu.py` | Not inside test_keyhole (the fp run_all row): this one checks the action-menu entry. |
| 90 | 107 | 2 | B0 | RUN_ALONE (timing) | `python tests/test_ammo_take.py` |  |
| 91 | 108 | 2 | B0 | RUN_ALONE | `python tests/test_map_whole.py` |  |
| 92 | 109 | 2 | B0 | - | `python tests/test_marks.py` |  |
| 93 | 110 | 2 | B0 | - | `python tests/test_shop_m8.py` |  |
| 94 | 111 | 2 | B0 | RUN_ALONE | `python tests/test_grade_chapter.py` |  |
| 95 | 112 | 2 | B0 | RUN_ALONE | `python tests/test_second_wind_beat.py` |  |
| - | 113 | - | - | - | (not a game row) | 2/PT/(no test yet: write one) 045 rows 27 and 28: the failed page - Options opens and comes back, the row under the pointer lights up |
| 96 | 114 | 3 | PT | RUN_ALONE | `python tests/test_gun_first_copy.py --both` | **build PT.** Preset with new_silverballers banana_cheat dual_pistols. |
| 97 | 115 | 3 | B0 | RUN_ALONE | `python tests/test_second_wind.py` |  |
| 98 | 116 | 3 | B0 | RUN_ALONE | `python tests/test_footstep_turn.py` |  |
| 99 | 117 | 3 | B0 | RUN_ALONE | `python tests/test_footstep_turn_save.py` |  |
| 100 | 118 | 3 | B0 | RUN_ALONE | `python tests/test_suspicion_all_levels.py` |  |
| 101 | 119 | 3 | B0 | - | `python tests/test_elevator_drag_inout.py --trace` |  |
| 102 | 120 | 3 | B0 | RUN_ALONE | `python tests/test_elevator_drag_save.py` |  |
| 103 | 121 | 3 | B0 | run_all: 1 of 4 RUN_ALONE | `python tests/run_all.py test_elevator_sill. test_elevator_body_ride. test_elevator_knife_exit. test_elevator_no_save.` |  |
| 104 | 122 | 3 | B0 | run_all: 2 of 2 RUN_ALONE | `python tests/run_all.py test_ragdoll_slowmo. test_saves_ragdoll.` |  |
| 105 | 123 | 4 | B0 | RUN_ALONE | `python tests/test_saves_bodies_c1_4_game.py` |  |
| 106 | 124 | 4 | B0 | RUN_ALONE | `python tests/test_patrol_again.py` |  |
| 107 | 125 | 4 | B0 | RUN_ALONE | `python tests/test_instinct_game.py` |  |
| 108 | 126 | 4 | B0 | RUN_ALONE | `python tests/test_instinct_auto.py` |  |
| 109 | 127, 128 | 4 | B0 | RUN_ALONE | `python tests/test_mom_game.py on off` | Both named (or none) = on, then off. Empty the test install's C47Saves first, or step 8 is VOID. Covers: row 127 `test_mom_game.py on`; row 128 `test_mom_game.py off` |
| 110 | 129 | 4 | B0 | - | `python tests/test_whip.py` |  |
| 111 | 130 | 4 | B0 | RUN_ALONE | `python tests/test_second_wind_sign.py` |  |
| 112 | 131 | 4 | B0 | RUN_ALONE | `python tests/test_maze_course.py` | join-11d ac737a826 changes this test and the course: take it. |
| 113 | 132 | 4 | B0 | - | `python tests/test_courses.py` |  |
| 114 | 133 | 4 | B0 | - | `python tests/test_dock_alert.py walk rock` |  |
| 115 | 134 | 4 | B0 | RUN_ALONE | `python tests/test_escort_sight.py save save_unseen` |  |
| 116 | 135 | 4 | B0 | RUN_ALONE | `python tests/test_rule9_keep.py` | join-11d ac737a826 changes this test: take it. |
| 117 | 136 | 4 | B0 | - | `python tests/test_target_manhunt.py course saves` |  |
| 118 | 137 | 4 | B0 | RUN_ALONE | `python tests/test_hideout_trip.py` |  |
| 119 | 138 | 4 | B0 | RUN_ALONE | `python tests/test_hideout_menu_load.py` |  |
| 120 | 139 | 4 | B0 | - | `python tests/test_economy.py bankrupt bankrupt_net keep` | Take bankrupt-click cc0797c3 / 762121c4 first (then add cases won_click keep_click). |
| 121 | 140 | 4 | B0 | run_all: none RUN_ALONE | `python tests/run_all.py test_strafe_pose. test_walk_directions.` |  |
| 122 | 141 | 4 | B0 | - | `python tests/test_world_weapons.py` |  |
| 123 | 142 | 4 | B0 | - | `python tests/test_tex_options.py` | Needs a texture pack. |
| 124 | 143 | 4 | X | RUN_ALONE (timing) | `python tests/test_hud_tv.py 720 1080 deck 960 uw loads` | **build X.** join-11d ac737a826 changes this test: take it. |
| 125 | 144 | 4 | X | run_all: 5 of 6 RUN_ALONE | `python tests/run_all.py test_hud_bars. test_hud_scale. test_hud_margins. test_hud_toggle. test_options_menus. test_action_menu.` | **build X.** |
| 126 | 145 | 4 | X | RUN_ALONE | `python tests/test_menu_gt_chal_thumbs.py` | **build X.** |
| 127 | 146 | 4 | X | RUN_ALONE | `python tests/test_limo_wait.py` | **build X.** |
| 128 | 147, 148, 149 | 4 | X | - | `python tests/test_roof_ladder.py --shots` | **build X.** No part = data views over skip gun load (PARTS default); --shots only adds pictures. data and views start no game. Covers: row 147 `test_roof_ladder.py data views`; row 148 `test_roof_ladder.py over skip gun --shots`; row 149 `test_roof_ladder.py load` |
| 129 | 150, 151 | 4 | X | RUN_ALONE (timing) | `python tests/test_laundry_guard_game.py clothes dressed walkin save` | **build X.** main() runs the named cases in a row (CASES). Covers: row 150 `test_laundry_guard_game.py clothes dressed walkin`; row 151 `test_laundry_guard_game.py save` |
| 130 | 152 | 4 | X | - | `python tests/test_fire_axe.py --shots` | **build X.** --shots, --sedated and --save are separate modes (if / else at the script's end): three runs. Stop at the first red one. |
| 131 | 153 | 4 | X | - | `python tests/test_fire_axe.py --sedated` | **build X.** See the --shots row. |
| 132 | 154 | 4 | X | RUN_ALONE | `python tests/test_fire_axe.py --save` | **build X.** See the --shots row. RUN_ALONE only in this mode. |
| 133 | 155 | 4 | X | run_all: 5 of 7 RUN_ALONE | `python tests/run_all.py test_holster_after_pickup. test_quick_items. test_saves_items. test_glass_gravity. test_throw_any. test_throw_g. test_item_wheel.` | **build X.** |
| 134 | 156 | 4 | X | - | `python tests/test_fp_guns_input.py` | **build X.** |
| 135 | 157 | 4 | X | - | `python tests/test_fp_guns_view.py` | **build X.** |
| 136 | 158, 159, 160 | 4 | X | - | `python tests/test_fp_guns_reload.py` | **build X.** No --part = every gun (--part i/3 only takes a third of the list). About 3 times as long as one row. Covers: row 158 `test_fp_guns_reload.py --part 0/3`; row 159 `test_fp_guns_reload.py --part 1/3`; row 160 `test_fp_guns_reload.py --part 2/3` |
| 137 | 161 | 4 | X | - | `python tests/test_round_skull_ingame.py` | **build X.** |
| - | 162 | - | - | - | (not a game row) | C2_2 quiet way: from the start. Every PASS before 12-28 07:20 is VOID: the crew had no AI on that build (tasks/notes/script-parse.md) |
| 138 | 163, 164, 165 | 4 | C22 | RUN_ALONE | `python tests/test_c22_quiet_way_game.py` | **build C22.** The three rows name all 11 cases; no case = all 11 with `action` first (CASES order), a fresh game each. Believe nothing else in the output until `action` passes. Covers: row 163 `test_c22_quiet_way_game.py action`; row 164 `test_c22_quiet_way_game.py save nobody relief boris`; row 165 `test_c22_quiet_way_game.py ladder corridor watch coin nocoin below` |
| 139 | 166 | 4 | C22 | - | `python tests/test_c22_water_route.py` | **build C22.** Expect 'unseen' red once (Sniper10). |
| 140 | 167 | 4 | C22 | RUN_ALONE | `python tests/test_c22_water_route_saves.py` | **build C22.** |
| 141 | 168, 169, 170, 171, 172, 173 | 4 | C22 | - | `python tests/test_c22_shadow.py` | **build C22.** The five --case rows are answered by the plain run: with no arguments it runs static, every held case (dark, limit, light, near, sneak-far, sneak-near, run, gun, loud shot, silent shot, known; a new game each) and patrol. --case X runs only held case X. `--case patrol` as written runs NOTHING: 'patrol' is not a held case, so it passes empty; the patrol part is inside the plain run. Covers: row 168 `test_c22_shadow.py --case known`; row 169 `test_c22_shadow.py --case gun`; row 170 `test_c22_shadow.py --case "loud shot"`; row 171 `test_c22_shadow.py --case "silent shot"`; row 172 `test_c22_shadow.py --case patrol`; row 173 `test_c22_shadow.py` |
| 142 | 174 | 4 | OL | RUN_ALONE | `python tests/test_one_life.py` | **build OL.** Build OL alone: with one_life on the campaign cannot get past the hotel. |
| 143 | 175 | 4 | OL | RUN_ALONE | `python tests/test_contract_shuffle_game.py` | **build OL.** |
| 144 | 176 | 4 | OL | - | `python tests/test_contract_cast.py steal 28` | **build OL.** One case per run (kind, row): not joined with the next row. The test sets [OneLife] Enabled and the code in its own c47menu.ini and adds the cast to a private C3_1 copy. |
| 145 | 177 | 4 | OL | - | `python tests/test_contract_cast.py leave 27` | **build OL.** See the row above. |
| 146 | 178 | 4 | EP | RUN_ALONE | `python tests/test_epilogue_end.py` | **build EP.** Needs the night hideout zip from test_epilogue_end_static.py first (or its path as the first argument). |
| 147 | 179, 180, 181, 182, 183, 184, 185 | 4 | B0 | RUN_ALONE | `python tests/test_heli_hunt_game.py` | --case takes ONE case (the first --case); no --case = cases 1-8 in a row at --diff 1 (the default, as the case 1 row). The rows are cases 1, 3, 4, 5, 2, 7, 8: the run adds case 6 (F5 / F9, needs the hunt in the INSTALLED C1_1). On a B0 install without helicopter_hunt case 6 VOIDs and the exit code is then not the verdict: read the 'case N:' lines. Cases 1-5 and 7 put the hunt on a private copy themselves, 8 uses the clean level. join-11e.md says the heli runs want helicopter_hunt = yes (tasks/notes/heli-fix.md); with that build case 6 is judged too. Covers: row 179 `test_heli_hunt_game.py --case 1 --diff 1`; row 180 `test_heli_hunt_game.py --case 3`; row 181 `test_heli_hunt_game.py --case 4`; row 182 `test_heli_hunt_game.py --case 5`; row 183 `test_heli_hunt_game.py --case 2`; row 184 `test_heli_hunt_game.py --case 7`; row 185 `test_heli_hunt_game.py --case 8` |
| 148 | 186 | 4 | OP | RUN_ALONE | `python tests/test_dummy_course.py` | **build OP.** Not inside test_maze_course: this one adds the shooting dummies (dummy_shoots + hideout_courses); RUN_ALONE. |

## Rows answered elsewhere (none dropped without its reason)

| row | answered by | the check |
|---|---|---|
| 36 `test_crouch_hit.py` | row 37 `run_all.py crouch` | run_all's name match includes test_crouch_hit.py, run with no arguments = this row exactly |
| 82 `test_hunt_ai.py --hearing --verbose` | row 83 `test_hunt_ai.py` (+ --verbose) | --hearing only leaves out live(); the hearing game a-e and its 'd, try n' lines are the same; run it 3 times as this row asks |
| 168 `test_c22_shadow.py --case known` | row 173 `test_c22_shadow.py` | the full run plays held case 'known' in its own fresh game, exactly as --case does |
| 169 `test_c22_shadow.py --case gun` | row 173 `test_c22_shadow.py` | the full run plays held case 'gun' in its own fresh game, exactly as --case does |
| 170 `test_c22_shadow.py --case "loud shot"` | row 173 `test_c22_shadow.py` | the full run plays held case 'loud shot' in its own fresh game, exactly as --case does |
| 171 `test_c22_shadow.py --case "silent shot"` | row 173 `test_c22_shadow.py` | the full run plays held case 'silent shot' in its own fresh game, exactly as --case does |
| 172 `test_c22_shadow.py --case patrol` | row 173 `test_c22_shadow.py` | as written it checks nothing (no held case is named 'patrol': it passes empty); the patrol part runs inside the full run |

## Flags for the coordinator
- Row 2: join-11e's probe_c2_1_water_death.py has no --level, so `--level C1_3` is ignored and the row runs C2_1 (cases A, B). Take the probe from c51-status (ad584f258) or join-9e1-a3 first.
- Row 172 (`test_c22_shadow.py --case patrol`) is a dead row as written; the patrol part alone would be `python tests/test_c22_shadow.py patrol`.
- Rows 179-185 (heli hunt) are marked B0 but join-11e.md asks helicopter_hunt = yes for them; the merged run adds case 6, which needs that build.
- Rows 176 / 177 (contract_cast) set OneLife in their own ini and patch a private C3_1: they may not need build OL. Not moved here; someone should read the test before moving them to B0.
