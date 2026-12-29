# Never-green list: playtest024 / playtest024_hideout switches and unswitched 11h changes (23e3fc942 vs 045 e55b25cf9)

**"no log found" does not mean broken**: the test may have passed and its log was overwritten (tasks notes record a few such passes).
For the rule only "ran, never passed" and "no log found" count as never.

Counts (277 rows): ran, never passed 20, no log found 20, no game test 30, green on older commit only 200, green on 11h 7. Built 12-29 05:47; the night runs are still going.

States: **green on 11h** = a game PASS since 23e3fc942 (12-28 23:02) in a tree that holds it (night11h.txt, gN logs, A3 branches). **green on older commit only** = a logged game PASS before that. **ran, never passed** = a FAIL / VOID log, no PASS anywhere. **no log found** = neither. A row takes the best state of its tests; the others are named. Paths are under J:/GameDev/C47-wt/ (C47/... = main checkout). Test-to-feature mapping is by hand.

## Players' every-minute features (none has run tonight yet: all six are queued in lane N, scratchpad never_jobs.txt)

| feature | tonight | last red, and fault | proving line |
|---|---|---|---|
| mouse_keys | not run yet | 12-28 22:54 (11g build): **not decided** (test or set-up vs feature). The live keys moved as wanted; Hitman.cfg still held old codes and the second start went back to them. The test ends the game without an exit that would write Hitman.cfg: check that first. | join-9e1-a3 g11g/gH1_mkeys.log: "old defaults: moved 0x1d, keys {... 'RRDualWield': 4 ...}" then "Hitman.cfg: {'RRFastForward': 358, 'RRDualWield': 15, ...}", "move: old default keys take the new ones FAIL" |
| pad_new_layout | not run yet | 12-28 23:07 (11g build): **not decided**; 15 of 41 checks failed, first the sneak stick (LS again does not stand him up), then wheel X, Y, lean. | g11g/gH3_pad.log: "FAIL S5 LS again: he stands, his own clip back  stance 1, state sneak bit 1, clip Sneak_Forward" |
| menu_tv | not run yet | never run in a game (the logged passes are the static part) | join-11f fl.menu_tv.txt: "30/30 PASS", no headless line |
| hud_couch (hud_tv) | not run yet | 12-28 11:34: **test** (likely): the action list was not open; db5b7821b (11:47) changed the test to press E only when the hold menu can open. Not re-run since. | g11l2/mr5_hud_tv.log: "FAIL 720: action list open" |
| loading_tips | not run yet | 12-28 06:58: **test**: it photographed its own curtain with nothing loading, which the plugin takes down after 300 ms; the test now shoots during a real F9. Not re-run since. | next n1228/live_results: "FAIL the curtain is up for the picture"; test_loading_tips_game.py docstring lines 14-16 |
| item_list_pairs (+ quick_syringe_1, quick_coin_7) | not run yet | no log; tasks/notes/item-wheel.md: pairs part seen passing, then the square part crashed | - |

## Red or void tonight (night11h.txt), verdict before any cure

| run | at fault | proving line |
|---|---|---|
| swat_keep (B2023, hang) | **feature**: our C5_1 SWAT scripts. Not yet split between rr_shown_keep / rr_swat_keep / rr_swat. | c51-status test-results/swk29/stock_pure/run_mod_going.log "VERDICT HANG scripts=mod"; run_swat_going.log "VERDICT FINE scripts=swat" (stock SWAT scripts, rest of the mod kept) |
| target_away (B2030, VOID) | **test**: it cannot read the panel. I looked at its sheet: "The target got away." shows, then "Mission failed / Press F11 twice". The feature is seen by picture; the run is still VOID. | nB2030: "the panel's text not proven readable"; target_away_sheet.png |
| target_away --stock (B2031, VOID 05:46) | **test**: same unreadable-panel VOID, so the red control gives no verdict either | "judge the sheet by eye (the panel's text was not proven readable" |
| c52_shaft (B2025) | **set-up** (likely): the test patches the built C5_2, which air_speed has already patched | "AssertionError: rr_c52_shaft.apply added nothing" |
| ending_continue (B2024) | **set-up**: the night hideout zip was not built first | "no night hideout at ...C0_1_HideoutNight.zip (run tools/tests/test_epilogue_end_static.py): FAIL" |
| saves_alert full ini (B2016) | **test** (likely): it counts *.sav in C47Saves itself, and the states were restored from a save; with the full ini profiles are on | "saved FAIL" with "states restored ok", "plugin restored 23 states" |
| load_states3 heli (B2002, VOID) | **test/set-up**: the alarm never showed a helicopter, so nothing was tested | "VOID: no helicopter object shown 25 s after the alarm" |
| load_states4 dead (B2012, B2013, B2021, VOID) | **test**: it found no man who is hidden at the level start | "B (hidden at the start, shown and killed by us) None" |
| load_states4 lift / ride --nofix (B2005, B2011) | **test**: the red control crashes on a memory read instead of failing a check (the clips / shown controls fail properly) | "FAIL ran to the end (OSError('read failed at ...'))" |
| stash_recovery (B2027; switch off in the preset) | **not decided** | "items at the look 0, taken 0" while the run stayed at stage 1 |
| playthrough_messy s101 / s202 / s303 | health "150 after the load": **test** (its own keep-alive; cured in d087c463b after these runs). Drag after a load (s303), body 56 cm lower (s202), item in hand (s101, s202): **not decided** | commit d087c463b cites fw_messy_s303.log line 101; nP3 "FAIL bodies draggable after a load ... dragging False" |
| hotel_marks run 2 (H3) | **set-up**: the owner was playing; the re-run H3b passed | "stopped: the owner is playing" |
| menu walk M1-M3 void, M6-M8 fail (a probe, not a feature test) | the stock talk race (commit 147a92202), not one of our switches; not re-proved by me | "FAIL: Red still in Begin after 260 s (the talk never began)" |
| knife_release (K1; a probe for a faster throw) | no feature in the preset; FAIL says the throw still takes 0.42 s; fast2 VOID is the probe's set-up | "the knife leaves 0.18 s or less after the click (0.421 s)" |
| natives_keep (swk29, 05:30, VOID) | **set-up**: the man did not attack even before the load | "TribeMemberAtBridge1 did not attack on sight even before the load: nothing to keep" |
| probe_c1_1_no_buy wire (VOID) | probe set-up | "no fibre wire in 47's kit" |


## The table

| feature | on in / unswitched | game test (for "no game test": how to prove it) | state | evidence |
|---|---|---|---|---|
| cut scene sound step crash fix (cut_sound.rs) | unswitched: c47menu | test_cut_sound | ran, never passed | 12-28 09:11 c51-status/tools/test-results/q11c.log [test_cut_sound] |
| load: items past 64 kept (47IT) | unswitched: saves | test_quick_items_past64 | ran, never passed | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_quick_items_past64] |
| rr_natives_keep (C4_2 script keep) | unswitched: C4_2 | test_natives_keep | ran, never passed | 12-29 05:30 c51-status/tools/test-results/swk29/natk_queue.log [test_natives_keep] |
| rr_swat_keep (C5_1 SWAT script keep) | unswitched: C5_1 | test_swat_keep | ran, never passed | 12-29 05:46 c51-status/tools/test-results/night11h.txt [test_swat_keep]; tonight: nB2023_swat_keep FAIL 05:09; 12-29 05:09 froze |
| blood_trail | ON: both presets | test_blood_trail, test_blood_trail_load | ran, never passed | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_blood_trail] |
| bullet_penetration | ON: both presets | test_penetration | ran, never passed | 12-28 23:07 join-9e1-a3/tools/test-results/q11go.log [test_penetration] |
| first_person_draw | ON: both presets | test_fp_draw | ran, never passed | 12-27 10:42 next/tools/test-results/nightly_20261227_all.txt [test_fp_draw] |
| footprints | ON: both presets | test_footprints | ran, never passed | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_footprints] |
| hideout_courses | ON: hideout preset only | test_maze_course, test_dummy_course | ran, never passed | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_maze_course]; test_dummy_course: no log found |
| high_places | ON: both presets | test_high_places | ran, never passed | 12-28 23:07 join-9e1-a3/tools/test-results/q11go.log [test_high_places] |
| hud_couch | ON: both presets | test_hud_tv | ran, never passed | 12-28 11:34 join-9e1-a3/tools/test-results/q11l2.log [test_hud_tv] |
| loading_tips | ON: both presets | test_loading_tips_game | ran, never passed | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_loading_tips_game] |
| mouse_keys | ON: both presets | test_mouse_keys | ran, never passed | 12-28 23:07 join-9e1-a3/tools/test-results/q11go.log [test_mouse_keys] |
| mouth_sync | ON: both presets | test_mouths | ran, never passed | 12-28 23:07 join-9e1-a3/tools/test-results/q11go.log [test_mouths] |
| old_gear | ON: both presets | test_old_gear | ran, never passed | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_old_gear] |
| pablo_fight | ON: both presets | test_pablo_fight | ran, never passed | 12-28 23:07 join-9e1-a3/tools/test-results/q11go.log [test_pablo_fight] |
| pad_new_layout | ON: both presets | test_pad_layout | ran, never passed | 12-28 23:07 join-9e1-a3/tools/test-results/q11go.log [test_pad_layout] |
| pistol_whip | ON: both presets | test_whip | ran, never passed | 12-27 22:32 join-9e1-a3/tools/test-results/g9e5/games.log [test_whip] |
| target_away | ON: both presets | test_target_away | ran, never passed | 12-29 05:46 c51-status/tools/test-results/night11h.txt [test_target_away]; tonight: nB2030_target_away VOID 05:30 |
| training_jump | ON: both presets | test_training_wall | ran, never passed | 12-28 23:07 join-9e1-a3/tools/test-results/q11go.log [test_training_wall] |
| bandana tails keep loose cloth with head turn | unswitched: c47turn | test_bandana_ingame | no log found | - |
| coin new size/look | unswitched: coin | test_coin_stays | no log found | - |
| failed main-menu load returns to page; player route | unswitched: saves | test_saves_main_menu_load_player | no log found | - |
| item message number no longer ends game (item_msg.rs) | unswitched: c47menu | test_item_msg | no log found | - |
| lift gate / body smoothing fixes, FPU foot getter | unswitched: c47turn | test_elevator_drag_inout | no log found | - |
| rr_alpha_snap (with graphics_menu; waterfall grass strip) | unswitched: C1_4 | test_riveredge_film | no log found | - |
| rr_hq_keep (C1_4 script keep) | unswitched: C1_4 | test_hq_keep | no log found | - |
| rr_park_keep (C1_1 script keep) | unswitched: C1_1 | test_park_keep | no log found | - |
| scene values past 128 / world items in save | unswitched: saves | test_saves_scene_ini, test_saves_world_items_game | no log found | - |
| scope/binoculars hold free camera (ScopeLockCamera=1) | unswitched: preset key | test_scope_lock | no log found | - |
| challenge_thumbs | ON: both presets | test_menu_gt_chal_thumbs | no log found | - |
| dummy_shoots | ON: hideout preset only | test_dummy_course, test_dummy_hideout_built | no log found | - |
| hideout_desk | ON: hideout preset only | test_hideout_desk | no log found | - |
| hideout_rack | ON: hideout preset only | test_hideout_rack | no log found | - |
| item_list_pairs | ON: both presets | test_item_list_045 | no log found | - |
| limo_wait | ON: both presets | test_limo_wait | no log found | - |
| menu_tv | ON: both presets | test_menu_tv | no log found | - |
| paper_fade | ON: both presets | test_menu_gt_paper_fade | no log found | - |
| quick_coin_7 | ON: both presets | test_item_list_045 | no log found | - |
| quick_syringe_1 | ON: both presets | test_item_list_045 | no log found | - |
| hires_suit | ON: both presets | cost 0: nothing to prove: only acts with hd_textures=yes, and the preset has hd_textures=no (features.ini note) | no game test | |
| Rust panic notes + loop/lock caps (all plugins) | unswitched: plugins | cost 1: existing test_panic_note, test_memory_guard (no game) | no game test | |
| attract_demos | ON: both presets | cost 1: existing test_attract_demos (no game, file check) | no game test | |
| c4_1_typo | ON: both presets | cost 1: existing test_menu_label_typo mentions C4_1 (no game) | no game test | |
| deal_load | ON: both presets | cost 1: existing test_deal_load (static only); F9 behaviour cannot be shown by a picture | no game test | |
| handmade_levels | ON: both presets | cost 1: existing test_handmade_groups (no game) | no game test | |
| handmade_locale | ON: both presets | cost 1: existing test_silverballer_names (no game, names only) | no game test | |
| items_use_small_crosshair | ON: both presets | cost 1: existing test_small_crosshair (no game, data; check it reads this switch) | no game test | |
| level_edits | ON: both presets | cost 1: existing test_handmade_groups (no game) | no game test | |
| loud_name | ON: both presets | cost 1: existing test_silverballer_names (no game); or a picture of the shop | no game test | |
| max_graphics | ON: both presets | cost 1: existing test_first_resolution (no game; check it covers the quality lines) | no game test | |
| menu_label_fix | ON: both presets | cost 1: existing test_menu_label_typo (no game; reads files) or the main-menu picture | no game test | |
| model_all_levels | ON: both presets | cost 1: existing test_pistol_models_all_levels (no game) | no game test | |
| no_invisible_walls | ON: both presets | cost 1: existing test_handmade_groups (no game); walking through is not covered | no game test | |
| no_swat_radio | ON: both presets | cost 1: existing test_no_swat_c1_2 (no game) | no game test | |
| pier_ladder | ON: both presets | cost 1: existing test_pier_ladder (no game); climbing itself needs a game | no game test | |
| restored_crosswalks | ON: both presets | cost 1: existing test_handmade_groups (no game); or a picture of the road in C1_2 | no game test | |
| silenced_stats | ON: both presets | cost 1: existing test_silenced_stats (no game, data) | no game test | |
| small_crosshair_all_levels | ON: both presets | cost 1: existing test_small_crosshair (no game, data) | no game test | |
| rr_gun_lists (with dual_pistols) | unswitched: levels | cost 2: existing test_gun_lists (no game); in game test_dual_quickkeys covers dual wield | no game test | |
| char_light | ON: both presets | cost 2: picture of 47 and a guard, switch on / off (features.ini calls it never tried in game) | no game test | |
| hires_weapons | ON: both presets | cost 2: picture: the per-level *_weapons.png sheets (tools/test-results) retaken on this build | no game test | |
| menu_codename | ON: both presets | cost 2: one picture of the main menu (test_menu_tv / menu test pictures already take one) | no game test | |
| smooth_head_2 | ON: both presets | cost 2: existing test_smooth_head_ingame (head drawn from every side; check the build has _2) + picture | no game test | |
| play statistics files and pages | unswitched: c47menu | cost 3: picture of the stats page; test_saves_menu_stats reads the saved stats | no game test | |
| pad_list_start | ON: both presets | cost 3: picture of the profile list with a pad in use; test_controller_menus drives that menu | no game test | |
| frame-cost: kept characters, one walk, stats on worker | unswitched: c47menu | cost 4: no picture; existing test_long_frames, test_perf_overlay show frame times | no game test | |
| probe-safe ok() (probe.rs) | unswitched: c47menu | cost 4: no picture; existing test_long_frames / any game test only shows nothing broke | no game test | |
| text box open = mod keys not swallowed | unswitched: c47menu | cost 4: no picture proof; existing test_plugin_units (rule only) | no game test | |
| unlocked camera on ladder keeps W/S | unswitched: c47turn | cost 4: picture pair on a ladder; test_saves_ladder gets 47 onto one | no game test | |
| F9 retry rules / slow arrival | unswitched: saves | test_saves_f9_slow_arrival, test_saves_f9_repeat | green on older commit only | 12-27 17:41 f9-second-read/tools/test-results/live_results.txt [test_saves_f9_slow_arrival]; test_saves_f9_repeat: no log found |
| SWAT man put to sleep mid ID check frees squad | unswitched: C5 | test_c5_swat_ids | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_c5_swat_ids] |
| bodies counted once, also across load (rr_stats) | unswitched: plugin+scripts | test_bodies_once | green on older commit only | 12-28 18:51 join-9e1-a3/tools/test-results/g11g/gB11j_bodies_once.log [test_bodies_once] |
| campaign / mode page on title | unswitched: c47menu | test_menu_gt_mode, test_menu_gt_campaign, test_menu_gt_campaign_first | green on older commit only | 12-28 13:17 clean-record/tools/test-results/pass_cache.json [test_menu_gt_mode] |
| character without model data can die (slot_guard.rs) | unswitched: c47menu | test_saves_bodies_game | green on older commit only | 12-28 09:11 c51-status/tools/test-results/q11c.log [test_saves_bodies_game] |
| close aim camera + gun left (AimCamera=1 preset key) | unswitched: preset key | test_aim_cam | green on older commit only | 12-27 13:14 join-1227/tools/test-results/j4/RESULTS.txt [test_aim_cam] |
| first person head hidden (FirstPersonHideHead=1) | unswitched: preset key | test_fp_hide_head | green on older commit only | 12-26 00:00 camera-045/tools/test-results/msg.txt [test_fp_hide_head] |
| garden rocks new look | unswitched: C1 garden | test_garden_jumps, test_garden_sneak, test_garden_route | green on older commit only | 12-28 23:07 join-9e1-a3/tools/test-results/q11go.log [test_garden_jumps] |
| guard puts own gun away before fetching (rr_secure) | unswitched: levels | test_throw_secure | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_throw_secure] |
| guard_small_talk only lines with audio | unswitched: levels | test_small_talk | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_small_talk] |
| imported guns' lit faces fix (armory groups) | unswitched: armory | test_armory_previews | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_armory_previews] |
| keyhole as door-menu entry (InMenu=1) | unswitched: preset key | test_keyhole_menu | green on older commit only | 12-26 00:00 action-menu-2/tools/test-results/khm2.log [test_keyhole_menu] |
| lean route: hold Esc to skip (HoldSkipMs) | unswitched: preset key | test_menu_gt_lean_route | green on older commit only | 12-28 13:42 clean-record/tools/test-results/pass_cache.json [test_menu_gt_lean_route] |
| load: C1_1 fire-escape skin walls | unswitched: saves | test_fire_escape_saves | green on older commit only | 12-28 23:07 join-9e1-a3/tools/test-results/q11go.log [test_fire_escape_saves] |
| load: F9 with another screen up waits (old end-screen crash) | unswitched: saves | test_saves_scene_many | green on older commit only | 12-28 09:11 c51-status/tools/test-results/q11c.log [test_saves_scene_many] |
| load: doubled gun hidden (uzi-double) | unswitched: saves | test_saves_uzis | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_saves_uzis] |
| load: guard's drawn gun back in his hand | unswitched: saves | test_load_guard_guns | green on older commit only | 12-28 13:24 join-9e1-a3/tools/test-results/q11e4.log [test_load_guard_guns] |
| load: keeps difficulty of profile / mission time | unswitched: saves | test_difficulty_sync_game | green on older commit only | 12-27 09:35 diff-sync/tools/test-results/lap_ds3.txt [test_difficulty_sync_game] |
| newspaper press photo (PressPhoto=1) | unswitched: preset key | test_menu_gt_paper | green on older commit only | 12-28 13:17 clean-record/tools/test-results/pass_cache.json [test_menu_gt_paper] |
| old saves / level prints still found | unswitched: saves | test_old_print_saves, test_level_print_rr | green on older commit only | 12-28 07:38 join-9d-sus-a3/tools/test-results/q11b_run.log [test_old_print_saves]; test_level_print_rr: no log found |
| quit boxes: 'in this mission', second box | unswitched: c47menu | test_pause_diff_confirm, test_pause_exit_popup | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_pause_exit_popup]; test_pause_diff_confirm: no log found |
| roof_view lane of houses | unswitched: C1_4 | test_roof_view | green on older commit only | 12-27 10:42 next/tools/test-results/nightly_20261227_all.txt [test_roof_view] |
| rr_chal_facts (with rating; challenge facts) | unswitched: levels | test_chal_more_gt, test_menu_gt_challenges | green on older commit only | 12-28 13:17 clean-record/tools/test-results/pass_cache.json [test_menu_gt_challenges]; test_chal_more_gt: no log found |
| rr_house_keep (C1_4 house script keep) | unswitched: C1_4 | test_house_keep | green on older commit only | 12-28 12:02 join-9e1-a3/tools/test-results/q11e3.log [test_house_keep] |
| save thumbnail sliced | unswitched: saves | test_saves_thumb_buffer | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_saves_thumb_buffer] |
| throw: who comes by walking distance (ByWalk=1) | unswitched: preset key | test_guards_045 | green on older commit only | 12-26 00:00 guards-045/tools/test-results/g045_run8.log (+ tasks/notes/guards-045.md table, case by case) [test_guards_045] |
| trespass warnings counted per guard (rr_trespass) | unswitched: C1_4 | test_warn_per_guard | green on older commit only | 12-27 13:14 join-1227/tools/test-results/j4/RESULTS.txt [test_warn_per_guard] |
| action_list_panel | ON: both presets | test_action_menu | green on older commit only | 12-26 00:00 action-menu-2/tools/test-results/q1.log [test_action_menu] |
| aim_lock_camera | ON: both presets | test_aim_lock | green on older commit only | 12-27 13:14 join-1227/tools/test-results/j4/RESULTS.txt [test_aim_lock] |
| air_speed | ON: both presets | test_air_speed, test_air_steer, test_air_obstacles, test_sprint_jump, test_c52_shaft | green on older commit only | 12-27 12:03 next-046/tools/test-results/game_queue_results.txt [test_air_speed]; test_air_steer: ran, never passed; test_air_obstacles: ran, never passed; test_sprint_jump: ran, never passed; test_c52_shaft: ran, never passed; tonight: nB2025_c52_shaft FAIL 05:10 |
| armory | ON: both presets | test_armory, test_armory_groups, test_armory_previews, test_armory_traces | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_armory] |
| armory_hires_deagle | ON: both presets | test_pistol_slides | green on older commit only | 12-27 10:42 next/tools/test-results/nightly_20261227_all.txt [test_pistol_slides] |
| banana_cheat | ON: both presets | test_banana_cheat | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_banana_cheat] |
| basement_shift | ON: both presets | test_basement_shift | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_basement_shift] |
| basement_way | ON: both presets | test_basement_shift | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_basement_shift] |
| body_blame | ON: both presets | test_body_blame | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_body_blame] |
| brothel_patdown | ON: both presets | test_patdown | green on older commit only | 12-27 12:03 next-046/tools/test-results/game_queue_results.txt [test_patdown] |
| camera_sway | ON: both presets | test_screen_sway | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_screen_sway] |
| cheats | ON: both presets | test_cheats, test_slowmo_cheat | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_cheats] |
| clone_orders | ON: both presets | test_dialog_variants | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_dialog_variants] |
| coin | ON: both presets | test_coin, test_coin_load_walk, test_coin_shop, test_coin_stays | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_coin]; test_coin_shop: ran, never passed; test_coin_stays: no log found |
| contracts_walk | ON: both presets | test_contracts_walk, test_contracts_walk_compare | green on older commit only | 12-27 10:42 next/tools/test-results/nightly_20261227_all.txt [test_contracts_walk] |
| crouch_walk | ON: both presets | test_crouch, test_crouch_toggle | green on older commit only | 12-28 23:07 join-9e1-a3/tools/test-results/q11go.log [test_crouch] |
| cut_chats | ON: both presets | test_cut_chats | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_cut_chats] |
| death_jingle | ON: both presets | test_death_music | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_death_music] |
| death_load | ON: both presets | test_death_load | green on older commit only | 12-27 10:42 next/tools/test-results/nightly_20261227_all.txt [test_death_load] |
| debris_gravity | ON: both presets | test_glass_gravity | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_glass_gravity] |
| derringer_sounds | ON: both presets | test_derringer_live | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_derringer_live] |
| detection_clear | ON: both presets | test_detect_clear_game | green on older commit only | 12-28 23:07 join-9e1-a3/tools/test-results/q11go.log [test_detect_clear_game] |
| detonator_grip | ON: both presets | test_tzun_golden_deagle | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_tzun_golden_deagle] |
| dialog_variants | ON: both presets | test_dialog_variants | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_dialog_variants] |
| dinner_paths | ON: both presets | test_dinner_paths, test_dinner | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_dinner_paths] |
| disarm | ON: both presets | test_disarm | green on older commit only | 12-26 08:16 pt-1227-step2/tools/test-results/step2_live_results_kept.txt [test_disarm] |
| disguise_enforcers | ON: both presets | test_enforcer | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_enforcer] |
| dock_guard_fights | ON: both presets | test_dock_alert, test_guards_045 | green on older commit only | 12-28 17:41 join-9e1-a3/tools/test-results/g11g/gF11b_dock_alert.log [test_dock_alert] |
| dodge_cooldown | ON: both presets | test_dodge_cooldown | green on older commit only | 12-27 10:42 next/tools/test-results/nightly_20261227_all.txt [test_dodge_cooldown] |
| dog_lines | ON: both presets | test_dog_lines | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_dog_lines] |
| door_guard_teeth | ON: both presets | test_door_guard | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_door_guard] |
| doors_stay_open | ON: both presets | test_doors_stay_open | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_doors_stay_open] |
| draw_distance_keys | ON: both presets | test_draw_distance_keys | green on older commit only | 12-26 06:50 pt-1227-step2/tools/test-results/rep/test_draw_distance_keys.txt [test_draw_distance_keys] |
| druglord_taunts | ON: both presets | test_taunt_subtitles | green on older commit only | 12-27 10:42 next/tools/test-results/nightly_20261227_all.txt [test_taunt_subtitles] |
| dual_pistols | ON: both presets | test_shop_dual, test_gun_first_copy | green on older commit only | 12-28 09:11 c51-status/tools/test-results/q11c.log [test_gun_first_copy] |
| eax_reverb | ON: both presets | test_eax_variants | green on older commit only | 12-26 08:16 pt-1227-step2/tools/test-results/step2_live_results_kept.txt [test_eax_variants] |
| eax_tuning | ON: both presets | test_feature_load | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_feature_load] |
| economy | ON: both presets | test_economy | green on older commit only | 12-28 07:38 join-9d-sus-a3/tools/test-results/q11b_run.log [test_economy] |
| elevator_body_ride | ON: both presets | test_elevator_body_ride, test_elevator_drag_inout, test_elevator_drag_save | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_elevator_body_ride]; test_elevator_drag_inout: no log found; test_elevator_drag_save: no log found |
| elevator_knife_exit | ON: both presets | test_elevator_knife_exit | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_elevator_knife_exit] |
| enforcers_all | ON: both presets | test_enforcers_all | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_enforcers_all] |
| epilogue | ON: hideout preset only | test_epilogue_end, test_epilogue_free_quit, test_ending_continue | green on older commit only | 12-28 20:39 c51-status/tools/test-results/q11gho.log [test_epilogue_free_quit]; test_epilogue_end: ran, never passed; test_ending_continue: ran, never passed; tonight: nB2024_ending_continue FAIL 05:09 |
| fast_forward | ON: both presets | test_fast_forward | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_fast_forward] |
| fence_shortcut | ON: both presets | test_fence | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_fence] |
| final_model | ON: both presets | test_glb_import | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_glb_import] |
| fine_dirt | ON: both presets | test_textures_v2 | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_textures_v2] |
| fire_escape | ON: both presets | test_fire_escape, test_fire_escape_saves | green on older commit only | 12-28 23:07 join-9e1-a3/tools/test-results/q11go.log [test_fire_escape] |
| first_person | ON: both presets | test_first_person, test_first_person_aim, test_first_person_run | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_first_person] |
| first_shot_accuracy | ON: both presets | test_first_shot | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_first_shot] |
| fog_colours | ON: both presets | test_fog_grade | green on older commit only | 12-27 12:03 next-046/tools/test-results/game_queue_results.txt [test_fog_grade] |
| footstep_turn | ON: both presets | test_footstep_turn, test_footstep_turn_save | green on older commit only | 12-26 00:00 hunt-hear/tools/test-results/hh_ft_save5.txt [test_footstep_turn_save]; test_footstep_turn: ran, never passed |
| free_speech_guards | ON: both presets | test_dinner | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_dinner] |
| furniture_break | ON: both presets | test_extras_in_game, test_feature_load | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_extras_in_game] |
| furniture_physics | ON: both presets | test_feature_load | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_feature_load] |
| garden_route | ON: both presets | test_garden_route, test_garden_sneak, test_garden_jumps | green on older commit only | 12-28 23:07 join-9e1-a3/tools/test-results/q11go.log [test_garden_jumps] |
| gate_lines | ON: both presets | test_gate_lines | green on older commit only | 12-27 10:42 next/tools/test-results/nightly_20261227_all.txt [test_gate_lines] |
| graphics_menu | ON: both presets | test_graphics_menu | green on older commit only | 12-27 10:42 next/tools/test-results/nightly_20261227_all.txt [test_graphics_menu] |
| guard_aim_down | ON: both presets | test_guards_045 | green on older commit only | 12-26 00:00 guards-045/tools/test-results/g045_run8.log (+ tasks/notes/guards-045.md table, case by case) [test_guards_045] |
| guard_chat | ON: both presets | test_guard_chat | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_guard_chat] |
| guard_close_in | ON: both presets | test_guards_045 | green on older commit only | 12-26 00:00 guards-045/tools/test-results/g045_run8.log (+ tasks/notes/guards-045.md table, case by case) [test_guards_045] |
| guard_curses | ON: both presets | test_guard_curses | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_guard_curses] |
| guard_escort | ON: both presets | test_escort, test_escort_sight | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_escort] |
| guard_small_talk | ON: both presets | test_small_talk | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_small_talk] |
| hear_bark | ON: both presets | test_hear_bark | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_hear_bark] |
| hero_voice | ON: both presets | test_pain_voice | green on older commit only | 12-27 12:03 next-046/tools/test-results/game_queue_results.txt [test_pain_voice] |
| hideout_hub | ON: both presets | test_new_player_e2e | green on older commit only | 12-28 10:54 join-9e1-a3/tools/test-results/g11l2/film_new_player_preset.log [test_new_player_e2e] |
| hitman_oneliners | ON: both presets | test_hitman_oneliners | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_hitman_oneliners] |
| house_stays_open | ON: both presets | test_house_open | green on older commit only | 12-27 10:42 next/tools/test-results/nightly_20261227_all.txt [test_house_open] |
| hud_scale | ON: both presets | test_hud_scale | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_hud_scale] |
| hunt_ai | ON: both presets | test_hunt_ai, test_hunt_move, test_hunt_hear | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_hunt_ai] |
| icons | ON: both presets | test_gun_choice | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_gun_choice] |
| ingame_graphics | ON: both presets | test_ingame_graphics, test_options_ingame | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_ingame_graphics] |
| instinct | ON: both presets | test_instinct_auto, test_instinct_game | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_instinct_auto]; test_instinct_game: no log found |
| intro_lines | ON: both presets | test_intro_lines | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_intro_lines] |
| inventory_rows | ON: both presets | test_quick_items | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_quick_items] |
| item_wheel | ON: both presets | test_item_wheel, test_item_wheel_past64 | green on older commit only | 12-27 00:00 item-wheel/tools/test-results/r_iww_on.txt [test_item_wheel]; test_item_wheel_past64: no log found |
| ivan_body_reaction | ON: both presets | test_ivan | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_ivan] |
| ivan_lines | ON: both presets | test_ivan | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_ivan] |
| jump | ON: both presets | test_air_speed | green on older commit only | 12-27 12:03 next-046/tools/test-results/game_queue_results.txt [test_air_speed] |
| jungle_radio | ON: both presets | test_jungle_radio, test_radio_load | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_jungle_radio] |
| jungle_suit_hostile | ON: both presets | test_jungle_suit_hostile | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_jungle_suit_hostile] |
| keyhole | ON: both presets | test_keyhole, test_keyhole_fight, test_keyhole_menu | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_keyhole] |
| kitchen_doors_open | ON: both presets | test_kitchen_doors | green on older commit only | 12-27 10:42 next/tools/test-results/nightly_20261227_all.txt [test_kitchen_doors] |
| knives | ON: both presets | test_knife_flight, test_holster_knife | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_knife_flight] |
| laptop_hires_previews | ON: both presets | test_laptop_previews | green on older commit only | 12-27 10:42 next/tools/test-results/nightly_20261227_all.txt [test_laptop_previews] |
| laptop_keys | ON: both presets | test_laptop_keys | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_laptop_keys] |
| laptop_space | ON: both presets | test_laptop_space | green on older commit only | 12-27 12:03 next-046/tools/test-results/game_queue_results.txt [test_laptop_space] |
| lean | ON: both presets | test_lean, test_lean_wall_shot | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_lean] |
| leehong_voice | ON: both presets | test_leehong_voice | green on older commit only | 12-27 10:42 next/tools/test-results/nightly_20261227_all.txt [test_leehong_voice] |
| lei_gate | ON: both presets | test_lei_gate | green on older commit only | 12-27 10:42 next/tools/test-results/nightly_20261227_all.txt [test_lei_gate] |
| load_wake | ON: both presets | test_load_wake | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_load_wake] |
| loud_shot_sound | ON: both presets | test_sd_sounds | green on older commit only | 12-27 10:42 next/tools/test-results/nightly_20261227_all.txt [test_sd_sounds] |
| m60_hires | ON: both presets | test_m60_model | green on older commit only | 12-27 10:42 next/tools/test-results/nightly_20261227_all.txt [test_m60_model] |
| mansion_patrols | ON: both presets | test_mansion_patrols, test_mansion_patrols_saves | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_mansion_patrols] |
| map_whole | ON: both presets | test_map_whole | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_map_whole] |
| marks_on_drawn | ON: both presets | test_marks | green on older commit only | 12-27 10:42 next/tools/test-results/nightly_20261227_all.txt [test_marks] |
| menu_keys | ON: both presets | test_menu_keys | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_menu_keys] |
| mercers_label | ON: both presets | test_laptop_mercers | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_laptop_mercers] |
| midair_trophy | ON: both presets | test_midair_trophy | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_midair_trophy] |
| new_silverballers | ON: both presets | test_silverballer_sd_model, test_pistol_slides | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_silverballer_sd_model] |
| newspaper | ON: both presets | test_menu_gt_paper, test_menu_gt_paper_folder | green on older commit only | 12-28 13:17 clean-record/tools/test-results/pass_cache.json [test_menu_gt_paper]; test_menu_gt_paper_folder: ran, never passed |
| noise_lure | ON: both presets | test_lure | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_lure] |
| noise_stance | ON: both presets | test_noise_stance | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_noise_stance] |
| notoriety | ON: both presets | test_notoriety | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_notoriety] |
| npc_collision | ON: both presets | test_npc_collision | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_npc_collision] |
| one_end_route | ON: both presets | test_menu_gt_lean_route, test_new_player_e2e | green on older commit only | 12-28 13:42 clean-record/tools/test-results/pass_cache.json [test_menu_gt_lean_route] |
| one_hit_knives | ON: both presets | test_damage | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_damage] |
| one_hit_sniper | ON: both presets | test_damage | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_damage] |
| own_car_exit | ON: both presets | test_own_car | green on older commit only | 12-27 13:14 join-1227/tools/test-results/j4/RESULTS.txt [test_own_car] |
| pair_death | ON: both presets | test_pair_death | green on older commit only | 12-27 10:42 next/tools/test-results/nightly_20261227_all.txt [test_pair_death] |
| people_bleed | ON: both presets | test_marks | green on older commit only | 12-27 10:42 next/tools/test-results/nightly_20261227_all.txt [test_marks] |
| perf_readout | ON: both presets | test_perf_overlay | green on older commit only | 12-27 10:42 next/tools/test-results/nightly_20261227_all.txt [test_perf_overlay] |
| pistol_slide_at_rest | ON: both presets | test_pistol_slides, test_female_guard_slide | green on older commit only | 12-27 10:42 next/tools/test-results/nightly_20261227_all.txt [test_pistol_slides] |
| poison_cut_voice | ON: both presets | test_poison_cut | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_poison_cut] |
| portier_line | ON: both presets | test_portier_line | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_portier_line] |
| profiles | ON: both presets | test_profiles | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_profiles] |
| quick_items | ON: both presets | test_quick_items | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_quick_items] |
| quiet_load_drops | ON: both presets | test_death_load | green on older commit only | 12-27 10:42 next/tools/test-results/nightly_20261227_all.txt [test_death_load] |
| rating | ON: both presets | test_badass_rating, test_rating_on_laptop | green on older commit only | 12-27 13:14 join-1227/tools/test-results/j4/RESULTS.txt [test_rating_on_laptop] |
| rating_laptop | ON: both presets | test_rating_laptop, test_menu_gt_pay_rating | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_rating_laptop] |
| recognise_disguise | ON: both presets | test_suspicion_disguise, test_detect_clear_game | green on older commit only | 12-28 23:07 join-9e1-a3/tools/test-results/q11go.log [test_detect_clear_game] |
| recoil | ON: both presets | test_recoil | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_recoil] |
| right_mouse_aim | ON: both presets | test_rmb_aim | green on older commit only | 12-27 13:14 join-1227/tools/test-results/j4/RESULTS.txt [test_rmb_aim] |
| roof_view | ON: both presets | test_roof_view | green on older commit only | 12-27 10:42 next/tools/test-results/nightly_20261227_all.txt [test_roof_view] |
| save_alert_goes_on | ON: both presets | test_load_alert_goes_on | green on older commit only | 12-28 23:07 join-9e1-a3/tools/test-results/q11go.log [test_load_alert_goes_on] |
| save_fetch_gun | ON: both presets | test_load_guard_guns_cases | green on older commit only | 12-28 15:21 join-9e1-a3/tools/test-results/q11fo.log [test_load_guard_guns_cases] |
| saves | ON: both presets | test_checkpoint, test_saves_menu_load | green on older commit only | 12-28 00:15 join-11e/tools/test-results/chal_page_fix_before/tools/scratch/suite_wide.txt [test_checkpoint] |
| script_size_limit | ON: both presets | test_dock_alert | green on older commit only | 12-28 17:41 join-9e1-a3/tools/test-results/g11g/gF11b_dock_alert.log [test_dock_alert] |
| sd_sounds | ON: both presets | test_sd_sounds | green on older commit only | 12-27 10:42 next/tools/test-results/nightly_20261227_all.txt [test_sd_sounds] |
| second_wind | ON: both presets | test_second_wind, test_second_wind_real | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_second_wind] |
| second_wind_beat | ON: both presets | test_second_wind_beat | green on older commit only | 12-27 13:14 join-1227/tools/test-results/j4/RESULTS.txt [test_second_wind_beat] |
| settings_launcher | ON: both presets | test_settings_launcher | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_settings_launcher] |
| shop_fill_one | ON: both presets | test_shop_m8 | green on older commit only | 12-26 00:00 armory-all/tools/test-results/m8_green.log [test_shop_m8] |
| silverballer_shop_model | ON: both presets | test_laptop_silverballer | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_laptop_silverballer] |
| skip_lei_cutscenes | ON: both presets | test_skip_lei_cutscenes | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_skip_lei_cutscenes] |
| skip_smith_cutscene | ON: both presets | test_skip_smith_cutscene, test_skip_prompt | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_skip_smith_cutscene] |
| sleep_sounds | ON: both presets | test_syringe_sleep | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_syringe_sleep] |
| small_lines | ON: both presets | test_small_lines | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_small_lines] |
| smith_escape | ON: both presets | test_smith_escape | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_smith_escape] |
| smooth_head | ON: both presets | test_smooth_head_ingame, test_round_skull_ingame | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_smooth_head_ingame]; test_round_skull_ingame: no log found |
| smooth_limbs | ON: both presets | test_feature_load | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_feature_load] |
| smooth_signs | ON: both presets | test_textures_v2 | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_textures_v2] |
| sniper_swap | ON: both presets | test_sniper_swap | green on older commit only | 12-27 13:14 join-1227/tools/test-results/j4/RESULTS.txt [test_sniper_swap] |
| sound_channels | ON: both presets | test_sound_channels | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_sound_channels] |
| steady_turn | ON: both presets | test_steady_turn | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_steady_turn] |
| step_even | ON: both presets | test_footstep_audibility | green on older commit only | 12-27 10:42 next/tools/test-results/nightly_20261227_all.txt [test_footstep_audibility] |
| step_reach | ON: both presets | test_footstep_audibility | green on older commit only | 12-27 10:42 next/tools/test-results/nightly_20261227_all.txt [test_footstep_audibility] |
| straight_in | ON: both presets | test_menu_gt_lean_route, test_new_player_e2e | green on older commit only | 12-28 13:42 clean-record/tools/test-results/pass_cache.json [test_menu_gt_lean_route] |
| street_civilians | ON: both presets | test_street_civilians | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_street_civilians] |
| stun_gun | ON: both presets | test_stungun | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_stungun] |
| suspicion | ON: both presets | test_suspicion, test_detection_tuning | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_suspicion] |
| swat_fair_search | ON: both presets | test_c5_swat_search | green on older commit only | 12-23 08:17 C47/tools/test-results/pass_cache.json [test_c5_swat_search] |
| swat_id_checks | ON: both presets | test_c5_swat_ids | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_c5_swat_ids] |
| swat_walkie | ON: both presets | test_swat_walkie | green on older commit only | 12-27 10:42 next/tools/test-results/nightly_20261227_all.txt [test_swat_walkie] |
| swat_yell | ON: both presets | test_c5_swat_lockup | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_c5_swat_lockup] |
| syringe | ON: both presets | test_syringe_sleep, test_stungun | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_syringe_sleep] |
| talk_anims | ON: both presets | test_extras_in_game, test_mouths | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_extras_in_game]; test_mouths: ran, never passed |
| texture_filter_all | ON: both presets | test_filter_all | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_filter_all] |
| throw_any | ON: both presets | test_throw_any, test_throw_hits, test_throw_noise | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_throw_any] |
| training_tips | ON: both presets | test_training_tips | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_training_tips] |
| tzun_deagle | ON: both presets | test_tzun_golden_deagle | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_tzun_golden_deagle] |
| tzun_golden_deagle | ON: both presets | test_tzun_golden_deagle | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_tzun_golden_deagle] |
| tzun_warnings | ON: both presets | test_tzun_warnings | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_tzun_warnings] |
| waiter_chat | ON: both presets | test_waiter_chat | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_waiter_chat] |
| wall_blood | ON: both presets | test_wall_blood, test_wall_blood_load, test_wall_blood_angles | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_wall_blood]; test_wall_blood_angles: no log found |
| water_splash | ON: both presets | test_drown_walks | green on older commit only | 12-27 00:05 j15-drown/tools/test-results/last_run_some.txt [test_drown_walks] |
| water_walls | ON: both presets | test_water_walls | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_water_walls] |
| weapon_sounds | ON: both presets | test_weapon_sounds_live | green on older commit only | 12-26 08:16 pt-1227-step2/tools/test-results/step2_live_results_kept.txt [test_weapon_sounds_live] |
| weapon_wheel | ON: both presets | test_weapon_wheel | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_weapon_wheel] |
| wide_sea | ON: both presets | test_weapons_sink | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_weapons_sink] |
| wind_why | ON: both presets | test_wind_why | green on older commit only | 12-27 13:14 join-1227/tools/test-results/j4/RESULTS.txt [test_wind_why] |
| witness_reports | ON: both presets | test_extras_in_game | green on older commit only | 12-28 07:42 next/tools/test-results/n1228/live_results_20261228.txt [test_extras_in_game] |
| world_weapons | ON: both presets | test_world_weapons, test_world_rounds | green on older commit only | 12-28 00:00 join-9e1-a3/tools/test-results/g11g/c11_world_rounds4.log [test_world_rounds]; test_world_weapons: no log found |
| crouched 47 gets hit (CrouchHit=1) | unswitched: c47menu | test_crouch_hit | green on 11h | c51-status/tools/test-results/night11h.txt (nB2028_crouch_hit 05:21) [test_crouch_hit] |
| first-hour once-per-profile lines | unswitched: c47menu | test_first_hour_game | green on 11h | c51-status/tools/test-results/night11h.txt (nB2029_first_hour_game 05:23) [test_first_hour_game] |
| loads: clip ammo, lift car, saved look (load-states-4) | unswitched: saves | test_load_states4 | green on 11h | c51-status/tools/test-results/night11h.txt (nB2020_load_states4_ride_full_ini 04:44) [test_load_states4]; tonight: nB2012_load_states4_dead VOID 04:27, nB2021_load_states4_dead_full_ini VOID 04:45 |
| loads: shown/hidden state, killed hidden man drawn (load-states-3) | unswitched: saves | test_load_states3 | green on 11h | c51-status/tools/test-results/night11h.txt (nB2003_load_states3_wind 04:12) [test_load_states3]; tonight: nB2002_load_states3_heli VOID 04:12 |
| rr_shown_keep (C1_1, C5_1 shown-state keep after load) | unswitched: C1_1 C5_1 | test_load_states3 | green on 11h | c51-status/tools/test-results/night11h.txt (nB2003_load_states3_wind 04:12) [test_load_states3]; tonight: nB2002_load_states3_heli VOID 04:12 |
| alert_levels | ON: both presets | test_alert_levels | green on 11h | c51-status/tools/test-results/night11h.txt (nB2026_alert_levels 05:10) [test_alert_levels] |
| hideout_between | ON: both presets | test_hideout_trip, test_hideout_menu_load | green on 11h | c51-status/tools/test-results/night11h.txt (nHP_hideout_trip 03:00) [test_hideout_trip]; test_hideout_menu_load: ran, never passed |

## Could not decide
- "green on 11h" for a log that is not in night11h.txt rests on its date and tree, not on a recorded build hash.
- scope/binocular camera: tasks/notes/camera-045.md says test_scope_lock passed; no log, so "no log found" unless another log exists.
- item_list_045 (item_list_pairs, quick_syringe_1, quick_coin_7): tasks/notes/item-wheel.md says the pairs part was seen passing in a run that then crashed.
- guards_045 rows: passes case by case (tasks/notes/guards-045.md), no single full-file PASS.
- Fixes without a switch inside saves.rs / c47turn may be missing or only partly exercised.
- Left out as off by default with no switch: AmmoFromSameGun=0, BackSnap=0. stencil_shadows is off.

## MO14: the cheap rows, run without a game (shift 12-29 16:40, on c51-status 18e1b3b03, release built 12-28 23:46 = 11h)
Logs: tools/test-results/mo14 (main checkout). "Red control" = the same test on the clean game's files, which must FAIL.
| Row | Test | 11h | Red control |
|---|---|---|---|
| Rust panic notes; loop/lock caps | test_panic_note, test_memory_guard | PASS, PASS (source and runner only; no panic was made) | none run |
| attract_demos | test_attract_demos | **SKIP: there are no recordings, so the switch does nothing** | - |
| c4_1_typo, menu_label_fix | test_menu_label_typo | PASS | FAIL, right |
| deal_load | test_deal_load | PASS | FAIL, right |
| handmade_levels, level_edits, no_invisible_walls, restored_crosswalks | test_handmade_groups | PASS, 304 changes in 13 levels | FAIL, right |
| handmade_locale, loud_name | test_silverballer_names | PASS (tests the function with silverballer=yes, not this build, where it is no) | FAIL, right |
| small_crosshair_all_levels | test_small_crosshair | PASS for this half: small in all 13 levels | FAIL, right |
| items_use_small_crosshair | test_small_crosshair | **FAIL in C0_1, C1_4, C2_2, C4_1, C4_2, C5_2**, see below | FAIL, right |
| max_graphics | test_first_resolution | PASS, but it covers only the way back at uninstall. The quality lines checked by hand: the 8 lines go in, a second run changes nothing | `--stock` PASSES: no red control exists |
| model_all_levels | test_pistol_models_all_levels | PASS, 13 levels | FAIL, right |
| no_swat_radio | test_no_swat_c1_2 | PASS | FAIL, right |
| pier_ladder | test_pier_ladder | PASS (guide stands; climbing needs a game) | FAIL, right |
| silenced_stats | test_silenced_stats | PASS; does nothing in this build because silverballer = no | FAIL, right |
| rr_gun_lists | test_gun_lists | PASS, 32 of 32 questions | FAIL (--old), right |
The one FAIL: AmmoSword, AmmoBlowDart and AmmoMachinegun still point at the old big crosshair. The armory step (rr_armory_groups) brings these ammo groups in AFTER
patch_level has moved the pointers. All weapons are right. By reading a player sees nothing, ammo is never held in the hand; not tried in a game. Stops no playtest.
