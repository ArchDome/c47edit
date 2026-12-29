# Which switches stay on in the next playtest (preset 024 on join-11f)

Written 12-29 from files only, no game run. Rule: a switch that no real game test has ever shown green stays off.
"in 045" = on in the build the owner played (e55b25cf9 with its own preset 023). **Not** today's playtest023.ini: that file got death_load, map_whole,
quiet_load_drops, wind_why, detection_clear and others after the playtest. A "no" means the switch did not exist in 045. Whether the code behind a "yes" has changed since was not checked.
My merge of the preset over features.ini is the same as features_11h.ini, line for line.

## Counts

| | switches |
|---|---|
| on in 024 | 219 (165 were on in 045, 54 are new) |
| green in a game at least once | 176 (newest green on 12-29: 28) |
| green by its own rows, file still red | 3 |
| **never green, new since 045** | **17** |
| never green, but on in 045 already | 23 (4 of them do nothing in this build) |
| off | 86 (and 3 values that are no switches) |

## On in 024 but no green game test, new since 045 (worst first)

| # | switch | test | last verdict | what is missing | proposal |
|---|---|---|---|---|---|
| 1 | pad_new_layout | test_pad_layout | FAIL 12-29 11:17, 19 of 41 checks | LS sneak shows the clip RR_Sneak_Forward where the test wants the hunched one (the test may expect the wrong clip), but B crouch, RB run, lean, B drop, LB holster and the pad map button failed too; cause open | OFF (a pad player meets it in the first minute) |
| 2 | limo_wait | test_limo_wait | FAIL 12-29 08:49, 4 rows | after an F9 in the wait the target never goes to the car (2 of 2 load cases); window 11.5 s, not 10. Perhaps the old script-buffer fault (gsc_clear, in join-11g): inferred, not shown | OFF; rerun on 11g |
| 3 | pablo_fight | test_pablo_fight | VOID 12-29 08:55, all 11 cases | 47 had no pistol in the test, so nothing of the fight was ever seen; it rewrites a whole boss fight | OFF |
| 4 | mouth_sync | test_mouths | FAIL 12-29 08:52 | "no voice came" for all 6 lines; the plugin did change faces (4273). Test or mod: open | OFF |
| 5 | menu_tv | test_menu_tv | FAIL 12-29 08:06 | coming back to the title, Credits is not at the left and the letters are 1.00, not 1.50; triage 12-29 08:49 calls it a mod fault | OFF |
| 6 | training_jump | test_training_wall | VOID 12-29 09:12, 11 events missing | 47 was never turned to the wall. ON by default in features.ini; it refuses the stock climb in the training, so a fault could stop a new player there (inferred) | OFF until one good run |
| 7 | blood_trail | test_blood_trail, _load | FAIL 12-29 11:30; load test GameGone 0xC0000005 14:22 | trail and marks seen; red: shot count, menu line, guard comes to the body. The crash is in the test's own ragdoll_kill, cause open | OFF |
| 8 | footprints | test_footprints | VOID 12-29 11:42 (twice) | the man did not die of 12 shots; no print judged. Needs blood_trail | OFF (goes with blood_trail) |
| 9 | bullet_penetration | test_penetration | FAIL 12-29 15:05 | couch, desk wall, frame time ok in the game; "the office door: stops" red for 47 and guards; bush case VOID | OFF by the rule; the door case settles it |
| 10 | hud_couch | test_hud_tv | FAIL 12-29 11:44 (4th red) | 720: wheel not up, item list not up. It only adds two sizes to choose, Auto is said to stay as it is | OFF |
| 11 | paper_fade | test_menu_gt_paper_fade | FAIL 12-29 08:57 | the fade itself works; red: mid-fade timing (958 / 996 where 850 is the most), Esc in mid-fade, contrast of the version line. ON by default | one run would settle it (after the test's timing is looked at); until then OFF |
| 12 | loading_tips | test_loading_tips_game | FAIL 12-29 08:08 (one row, 3 times); rerun VOID 11:23 | tips picked, drawn and in the picture; red is only "46 tips read" (the count). features.ini: the owner wanted no text on the curtain (12-15) | one run would settle it; until then OFF |
| 13 | high_places | test_high_places | traceback 12-29 14:21 | the picture part ran: the view from the crane's tip differs 35 to 44 % on / off, roof and arm not. The cost part dies on a set-up box | one run would settle it; until then OFF |
| 14 | target_away | test_target_away | VOID 12-29 09:04 (3 times) | I looked at target_away_sheet.png: "The target got away." stands there for 5 s, then "Mission failed". Only the test cannot read the panel. ON by default | ON, proven by picture (the test still has no PASS) |
| 15 | menu_codename | no game test (test_menu_codename_static) | - | lettering on the title. ON by default | one picture of the main menu settles it; until then OFF |
| 16 | deal_load | no game test (test_deal_load is static) | static PASS 12-27 | "not seen in the game yet" (features.ini). Off brings back the known fault: a save made while Ivan drives off fails the won mission | one run would settle it; until then OFF |
| 17 | pad_list_start | no game test of its own (test_controller_menus green 12-28 does not name it) | - | cure for the profile list with a pad | one run would settle it; until then OFF |

By the rule all 17 are off unless their run comes first; the one exception I propose is target_away. If blood_trail goes, footprints does nothing. With pad_new_layout off, the old controller layout stays.

### Special case: green by row only

| switch | test | verdict | proposal |
|---|---|---|---|
| item_list_pairs | test_item_list_045 | pairs rows ok 12-29 14:17 on the item-guard build; file FAIL only on the squares (key_squares_mid, off) | ON only on a build with a3-item-guard: on 11f / 11h this switch can freeze the item menu (C2_1, buy Beretta + 2x, take the world Beretta). It is in join-11g |
| quick_syringe_1 | test_item_list_045 | its row ok 12-29 08:40 and 14:17; file FAIL on another row | ON |
| quick_coin_7 | test_item_list_045 | both rows ok 12-29 14:17 (the 08:40 red had no coin in the kit) | ON |

## Never green, but on in 045 already (a different case: the owner has played with them)

Proposal: leave them on, except where he says otherwise; the strict rule would switch them off too.

| switch | test | remark | proposal |
|---|---|---|---|
| char_light | no game test | EXPERIMENTAL, "not yet tried in game" (features.ini, text older than 045) | picture on / off settles it |
| eax_reverb | test_eax_variants: opt-in, skips itself | every "PASS" on record is a 1 s skip; the installer test uses no game | one opt-in run settles it |
| no_invisible_walls | no game test (test_handmade_groups, static) | walking through is not covered | ON |
| level_edits | no game test (test_handmade_groups, static) | many small level fixes | ON |
| pier_ladder | no game test (static) | climbing never tried by a test | ON |
| hires_weapons | no game test | only pictures | ON |
| model_all_levels | no game test (static) |  | ON |
| handmade_levels | no game test (static) |  | ON |
| handmade_locale | no game test (static) |  | ON |
| restored_crosswalks | no game test (static) |  | ON |
| small_crosshair_all_levels | no game test (static) |  | ON |
| items_use_small_crosshair | no game test (static) |  | ON |
| tzun_deagle | no game test (test_tzun_golden_deagle says "Static test (no game)") | the never-green note counts it as green: wrong | ON |
| tzun_golden_deagle | no game test (as tzun_deagle) | as above | ON |
| detonator_grip | no game test (as tzun_deagle) | as above | ON |
| no_swat_radio | no game test (static) |  | ON |
| max_graphics | no game test (static) | works at the first install only | ON |
| menu_label_fix | no game test (static) |  | ON |
| c4_1_typo | no game test (static) | one word | ON |
| attract_demos | no game test (file check) | idle: no demo recordings shipped (features.ini) | ON, no effect |
| hires_suit | no game test | idle: the build switches it off with hd_textures = no | no effect |
| silenced_stats | no game test (static, was flaky 12-27) | idle with silverballer = no (build_mod has_sb) | no effect |
| loud_name | no game test (static) | idle with silverballer = no (the elif branch) | no effect |

## Green once, but look before the build

- **hideout_between** (in 045: no): ON only with a3-hideout-look (in join-11g): on 11h a hideout save loaded from the main menu cannot start the next mission; green there 12-29 09:59.
- **swat_id_checks** (in 045: yes): ON (old case), but take the cure: gun and walk red = probable mod fault since 12-23, being built.
- **swat_fair_search** (in 045: yes): ON (old case); red since 12-27, cause open, only one old green.
- **death_load** (in 045: no): ON, but run test_death_load again first: newest is red ("F9 over the body: no load came"), not looked into.
- **witness_reports** (in 045: yes): ON, but rerun: only real green is 12-25; crash (INT3) in its own case twice on 12-29, direct start; menu start owed.
- **item_wheel** (in 045: no): ON or OFF is the owner's key: 20 other rows ok, only "a tap opens the list" red; the green is 12-27, older build. One run would settle it.

## Every switch that is on in 024

Newest verdict = the newest run of each game test found in the sources (n = no run found by me, date from the never-green note). TIMEOUT = laptop time limit, no verdict. 12-27 10:42 stands for the whole night list of that date. ON without a remark = green and nothing newer against it.

| switch | in 045? | game test(s) | newest verdict | proposal |
|---|---|---|---|---|
| action_list_panel | no | test_action_menu | TIMEOUT 12-28 03:55 (last green 12-26 19:56) | ON |
| aim_lock_camera | no | test_aim_lock | PASS 12-27 13:14 | ON |
| air_speed | no | test_air_speed, test_air_steer, test_air_obstacles, test_sprint_jump, test_c52_shaft | air_speed: FAIL 12-29 10:05 (last green 12-28 18:08); air_steer: PASS 12-29 10:06; air_obstacles: FAIL 12-29 10:10 (never green); sprint_jump: PASS 12-29 10:11; c52_shaft: VOID 12-29 14:32 (never green) | ON; sprint_jump and air_steer green 12-29; two air_speed rows and the garbage can red |
| alert_levels | yes | test_alert_levels | FAIL 12-29 05:57 (last green 12-29 05:10) | ON; red only with the full ini, whose [Alert] Level1Range = 0 switches that part off (inferred) |
| armory | yes | test_armory, test_armory_groups, test_armory_previews, test_armory_traces | armory: PASS 12-28 02:44; armory_groups: TIMEOUT 12-28 01:53 (last green 12-27 10:42); armory_previews: PASS 12-28 02:57; armory_traces: PASS 12-28 04:02 | ON |
| armory_hires_deagle | yes | test_pistol_slides | FAIL 12-28 03:21 (last green 12-27 10:42) | ON; the red was read as test and build disagreeing on the shop laptops |
| attract_demos | yes | no game test (file check) | **never green** | ON, no effect |
| banana_cheat | yes | test_banana_cheat | PASS 12-28 02:23 | ON |
| basement_shift | yes | test_basement_shift | PASS 12-28 05:52 | ON |
| basement_way | yes | test_basement_shift | PASS 12-28 05:52 | ON |
| blood_trail | no | test_blood_trail, _load | **never green**: FAIL 12-29 11:30; load test GameGone 0xC0000005 14:22 | OFF |
| body_blame | yes | test_body_blame | PASS 12-28 03:29 | ON |
| brothel_patdown | yes | test_patdown | PASS 12-27 10:42 | ON |
| bullet_penetration | no | test_penetration | **never green**: FAIL 12-29 15:05 | OFF by the rule; the door case settles it |
| c4_1_typo | yes | no game test (static) | **never green** | ON |
| camera_sway | yes | test_screen_sway | PASS 12-28 03:16 | ON |
| challenge_thumbs | no | test_menu_gt_chal_thumbs | PASS 12-29 08:23 | ON |
| char_light | yes | no game test | **never green** | picture on / off settles it |
| cheats | yes | test_cheats, test_slowmo_cheat | cheats: PASS 12-28 02:59; slowmo_cheat: PASS 12-28 03:00 | ON |
| clone_orders | yes | test_dialog_variants | PASS 12-28 03:53 | ON |
| coin | yes | test_coin, test_coin_load_walk, test_coin_shop, test_coin_stays | coin: PASS 12-29 10:12; coin_load_walk: PASS 12-29 10:13; coin_shop: FAIL 12-29 10:15 (never green); coin_stays: FAIL 12-29 11:15 (never green) | ON; shop rows and G after F9 red |
| contracts_walk | yes | test_contracts_walk, test_contracts_walk_compare | contracts_walk: PASS 12-29 12:58; contracts_walk_compare: PASS 12-27 10:42 | ON |
| crouch_walk | yes | test_crouch, test_crouch_toggle | crouch: PASS 12-29 12:55; crouch_toggle: PASS 12-29 12:56 | ON |
| cut_chats | yes | test_cut_chats | PASS 12-28 03:49 | ON |
| deal_load | no | no game test (test_deal_load is static) | **never green**: static PASS 12-27 | one run would settle it; until then OFF |
| death_jingle | yes | test_death_music | PASS 12-28 04:24 | ON |
| death_load | no | test_death_load | FAIL 12-28 05:07 (last green 12-27 10:42) | ON, but run test_death_load again first: newest is red ("F9 over the body: no load came"), not looked into |
| debris_gravity | yes | test_glass_gravity | PASS 12-28 02:52 | ON |
| derringer_sounds | yes | test_derringer_live | PASS 12-28 03:50 | ON |
| detection_clear | no | test_detect_clear_game | PASS 12-28 16:34 | ON |
| detonator_grip | yes | no game test (as tzun_deagle) | **never green** | ON |
| dialog_variants | yes | test_dialog_variants | PASS 12-28 03:53 | ON |
| dinner_paths | yes | test_dinner_paths, test_dinner | dinner_paths: PASS 12-28 03:52; dinner: PASS 12-28 03:31 | ON |
| disarm | yes | test_disarm | FAIL 12-29 12:33 (last green 12-29 04:30) | ON; one row red 12-29 12:33 (gun lies in the wrong place), other build |
| disguise_enforcers | yes | test_enforcer | PASS 12-28 03:49 | ON |
| dock_guard_fights | no | test_dock_alert, test_guards_045 | dock_alert: PASS 12-28 17:41; guards_045: PASS 12-26 22:37 | ON |
| dodge_cooldown | yes | test_dodge_cooldown | PASS 12-27 10:42 | ON |
| dog_lines | yes | test_dog_lines | PASS 12-28 03:35 | ON |
| door_guard_teeth | yes | test_door_guard | PASS 12-28 03:13 | ON |
| doors_stay_open | yes | test_doors_stay_open | PASS 12-28 03:28 | ON |
| draw_distance_keys | yes | test_draw_distance_keys | FAIL 12-28 04:17 (last green 12-26 06:50) | ON; the red gave no first frame in time, no verdict |
| druglord_taunts | yes | test_taunt_subtitles | PASS 12-27 10:42 | ON |
| dual_pistols | yes | test_shop_dual, test_gun_first_copy | shop_dual: TIMEOUT 12-28 04:05 (never green); gun_first_copy: FAIL 12-28 05:43 (last green 12-28 05:42) | ON; bought 2x seen in the game 12-29 14:16 (item-guard build) |
| eax_reverb | yes | test_eax_variants: opt-in, skips itself | **never green** | one opt-in run settles it |
| eax_tuning | yes | test_feature_load | PASS 12-28 04:00 | ON; only "loads and lives" is tested |
| economy | no | test_economy | PASS 12-28 04:30 | ON |
| elevator_body_ride | yes | test_elevator_body_ride, test_elevator_drag_inout, test_elevator_drag_save | elevator_body_ride: PASS 12-29 10:16; elevator_drag_inout: FAIL 12-29 08:14 (never green); elevator_drag_save: PASS 12-29 10:17 | ON; the red was the test's start spot, player's way green 12-29 10:44 |
| elevator_knife_exit | yes | test_elevator_knife_exit | PASS 12-28 03:29 | ON |
| enforcers_all | yes | test_enforcers_all | PASS 12-28 03:37 | ON |
| fast_forward | yes | test_fast_forward | PASS 12-28 03:50 | ON |
| fence_shortcut | yes | test_fence | PASS 12-28 03:49 | ON |
| final_model | yes | test_glb_import | PASS 12-28 03:16 | ON |
| fine_dirt | yes | test_textures_v2 | PASS 12-28 03:09 | ON, idle here: needs hd_textures = yes |
| fire_escape | no | test_fire_escape, test_fire_escape_saves | fire_escape: PASS 12-29 10:45; fire_escape_saves: PASS 12-28 21:53 | ON |
| first_person | yes | test_first_person, test_first_person_aim, test_first_person_run | first_person: PASS 12-28 03:24; first_person_aim: PASS 12-28 03:14; first_person_run: PASS 12-28 03:13 | ON |
| first_person_draw | yes | test_fp_draw | PASS 12-29 14:32 | ON |
| first_shot_accuracy | yes | test_first_shot | PASS 12-28 02:42 | ON |
| fog_colours | yes | test_fog_grade | PASS 12-27 10:42 | ON |
| footprints | no | test_footprints | **never green**: VOID 12-29 11:42 (twice) | OFF (goes with blood_trail) |
| footstep_turn | yes | test_footstep_turn, test_footstep_turn_save | footstep_turn: CRASH/TRACEBACK 12-29 10:31 (never green); footstep_turn_save: FAIL 12-29 10:41 (last green 12-26 05:24) | ON (old case); newest runs cannot judge (the stock half fails too) |
| free_speech_guards | yes | test_dinner | PASS 12-28 03:31 | ON |
| furniture_break | yes | test_extras_in_game, test_feature_load | extras_in_game: CRASH/TRACEBACK 12-29 14:46 (last green 12-25 17:59); feature_load: PASS 12-28 04:00 | ON; its rows were ok on 12-29 11:03, the crash came in the witness part |
| furniture_physics | yes | test_feature_load | PASS 12-28 04:00 | ON; only "loads and lives" is tested, no look at the effect |
| garden_route | yes | test_garden_route, test_garden_sneak, test_garden_jumps | garden_route: FAIL 12-29 12:54 (last green 12-29 10:59); garden_sneak: PASS 12-28 06:53; garden_jumps: PASS 12-28 16:50 | ON; hops green, 5 rows of the rest red 12-29 12:54 |
| gate_lines | yes | test_gate_lines | PASS 12-27 10:42 | ON |
| graphics_menu | yes | test_graphics_menu | PASS 12-27 10:42 | ON |
| guard_aim_down | no | test_guards_045 | PASS 12-26 22:37 | ON; passed case by case, no newer run |
| guard_chat | yes | test_guard_chat | PASS 12-28 03:46 | ON |
| guard_close_in | no | test_guards_045 | PASS 12-26 22:37 | ON; passed case by case, no newer run |
| guard_curses | yes | test_guard_curses | PASS 12-28 03:22 | ON |
| guard_escort | yes | test_escort, test_escort_sight | escort: FAIL 12-28 06:47 (last green 12-28 03:21); escort_sight: PASS 12-28 06:28 | ON; the red was the test (a script line had moved), per AUTOPILOT 12-28 |
| guard_small_talk | yes | test_small_talk | PASS 12-28 03:33 | ON |
| handmade_levels | yes | no game test (static) | **never green** | ON |
| handmade_locale | yes | no game test (static) | **never green** | ON |
| hear_bark | yes | test_hear_bark | PASS 12-28 03:19 | ON |
| hero_voice | yes | test_pain_voice | PASS 12-27 10:42 | ON |
| hideout_between | no | test_hideout_trip, test_hideout_menu_load | hideout_trip: PASS 12-29 10:01; hideout_menu_load: FAIL 12-29 10:53 (last green 12-29 06:49) | ON only with a3-hideout-look (in join-11g): on 11h a hideout save loaded from the main menu cannot start the next mission; green there 12-29 09:59 |
| hideout_hub | no | test_new_player_e2e | PASS 12-29 15:07 | ON |
| high_places | no | test_high_places | **never green**: traceback 12-29 14:21 | one run would settle it; until then OFF |
| hires_suit | yes | no game test | **never green** | no effect |
| hires_weapons | yes | no game test | **never green** | ON |
| hitman_oneliners | yes | test_hitman_oneliners | PASS 12-28 03:37 | ON |
| house_stays_open | yes | test_house_open | TIMEOUT 12-28 04:14 (last green 12-27 10:42) | ON |
| hud_couch | no | test_hud_tv | **never green**: FAIL 12-29 11:44 (4th red) | OFF |
| hud_scale | yes | test_hud_scale | PASS 12-28 03:30 | ON |
| hunt_ai | yes | test_hunt_ai, test_hunt_move, test_hunt_hear | hunt_ai: PASS 12-28 03:37; hunt_move: PASS 12-27 10:42; hunt_hear: PASS 12-27 10:42 | ON |
| icons | yes | test_gun_choice | PASS 12-28 02:40 | ON, idle here: silverballer = no |
| ingame_graphics | yes | test_ingame_graphics, test_options_ingame | ingame_graphics: PASS 12-28 03:10; options_ingame: PASS 12-28 03:02 | ON |
| instinct | no | test_instinct_auto, test_instinct_game | instinct_auto: PASS 12-29 10:55; instinct_game: PASS 12-29 10:55 | ON |
| intro_lines | yes | test_intro_lines | PASS 12-28 03:24 | ON |
| inventory_rows | yes | test_quick_items | PASS 12-28 02:15 | ON |
| item_list_pairs | no | test_item_list_045 | pairs rows ok 12-29 14:17 on the item-guard build; file FAIL only on the squares (key_squares_mid, off) | ON only on a build with a3-item-guard |
| item_wheel | no | test_item_wheel, test_item_wheel_past64 | item_wheel: FAIL 12-29 14:13 (last green 12-27 01:30); item_wheel_past64: FAIL 12-29 10:58 (never green) | ON or OFF is the owner's key: 20 other rows ok, only "a tap opens the list" red; the green is 12-27, older build. One run would settle it |
| items_use_small_crosshair | yes | no game test (static) | **never green** | ON |
| ivan_body_reaction | yes | test_ivan | PASS 12-28 03:50 | ON |
| ivan_lines | yes | test_ivan | PASS 12-28 03:50 | ON |
| jump | yes | test_air_speed | FAIL 12-29 10:05 (last green 12-28 18:08) | ON; same test as air_speed |
| jungle_radio | yes | test_jungle_radio, test_radio_load | jungle_radio: PASS 12-28 03:25; radio_load: PASS 12-28 02:06 | ON |
| jungle_suit_hostile | yes | test_jungle_suit_hostile | PASS 12-28 03:49 | ON |
| keyhole | yes | test_keyhole, test_keyhole_fight, test_keyhole_menu | keyhole: PASS 12-28 03:36; keyhole_fight: PASS 12-27 10:42; keyhole_menu: PASS 12-26 22:27 | ON |
| kitchen_doors_open | yes | test_kitchen_doors | PASS 12-27 10:42 | ON |
| knives | yes | test_knife_flight, test_holster_knife | knife_flight: PASS 12-28 03:46; holster_knife: PASS 12-28 03:17 | ON |
| laptop_hires_previews | yes | test_laptop_previews | TIMEOUT 12-28 04:27 (last green 12-27 10:42) | ON |
| laptop_keys | yes | test_laptop_keys | PASS 12-28 03:10 | ON |
| laptop_space | yes | test_laptop_space | PASS 12-27 10:42 | ON |
| lean | yes | test_lean, test_lean_wall_shot | lean: PASS 12-28 03:30; lean_wall_shot: PASS 12-28 03:13 | ON |
| leehong_voice | yes | test_leehong_voice | PASS 12-27 10:42 | ON |
| lei_gate | yes | test_lei_gate | PASS 12-27 10:42 | ON |
| level_edits | yes | no game test (test_handmade_groups, static) | **never green** | ON |
| limo_wait | no | test_limo_wait | **never green**: FAIL 12-29 08:49, 4 rows | OFF; rerun on 11g |
| load_wake | yes | test_load_wake | PASS 12-28 05:27 | ON |
| loading_tips | no | test_loading_tips_game | **never green**: FAIL 12-29 08:08 (one row, 3 times); rerun VOID 11:23 | one run would settle it; until then OFF |
| loud_name | yes | no game test (static) | **never green** | no effect |
| loud_shot_sound | yes | test_sd_sounds | PASS 12-27 10:42 | ON, idle here: silverballer = no (inferred for new_silverballers) |
| m60_hires | yes | test_m60_model | PASS 12-27 10:42 | ON |
| mansion_patrols | yes | test_mansion_patrols, test_mansion_patrols_saves | mansion_patrols: PASS 12-28 05:00; mansion_patrols_saves: FAIL 12-28 03:37 (last green 12-27 10:42) | ON; the red was set-up (another test had left its C1_4), about 95 % |
| map_whole | no | test_map_whole | PASS 12-28 05:24 | ON |
| marks_on_drawn | no | test_marks | PASS 12-27 10:42 | ON |
| max_graphics | yes | no game test (static) | **never green** | ON |
| menu_codename | no | no game test (test_menu_codename_static) | **never green**: - | one picture of the main menu settles it; until then OFF |
| menu_keys | yes | test_menu_keys | PASS 12-28 03:03 | ON |
| menu_label_fix | yes | no game test (static) | **never green** | ON |
| menu_tv | no | test_menu_tv | **never green**: FAIL 12-29 08:06 | OFF |
| mercers_label | yes | test_laptop_mercers | PASS 12-28 03:19 | ON |
| midair_trophy | yes | test_midair_trophy | PASS 12-28 02:50 | ON |
| model_all_levels | yes | no game test (static) | **never green** | ON |
| mouse_keys | no | test_mouse_keys | PASS 12-29 10:46 | ON; test tool cured |
| mouth_sync | no | test_mouths | **never green**: FAIL 12-29 08:52 | OFF |
| new_silverballers | yes | test_silverballer_sd_model, test_pistol_slides | silverballer_sd_model: PASS 12-28 03:21; pistol_slides: FAIL 12-28 03:21 (last green 12-27 10:42) | ON; the red was read as test and build disagreeing on the shop laptops |
| newspaper | no | test_menu_gt_paper, test_menu_gt_paper_folder | menu_gt_paper: FAIL 12-29 11:01 (last green 12-28 13:17); menu_gt_paper_folder: FAIL 12-29 11:02 (never green) | ON; red rows: rating panel under it, contrast of the version line |
| no_invisible_walls | yes | no game test (test_handmade_groups, static) | **never green** | ON |
| no_swat_radio | yes | no game test (static) | **never green** | ON |
| noise_lure | yes | test_lure | PASS 12-28 02:59 | ON |
| noise_stance | yes | test_noise_stance | PASS 12-28 02:48 | ON |
| notoriety | yes | test_notoriety | PASS 12-28 03:06 | ON |
| npc_collision | yes | test_npc_collision | PASS 12-28 03:35 | ON |
| old_gear | no | test_old_gear | PASS 12-29 10:46 | ON; test cured, 14 of 14 |
| one_end_route | no | test_menu_gt_lean_route, test_new_player_e2e | menu_gt_lean_route: PASS 12-29 13:05; new_player_e2e: PASS 12-29 15:07 | ON |
| one_hit_knives | yes | test_damage | PASS 12-28 03:29 | ON |
| one_hit_sniper | yes | test_damage | PASS 12-28 03:29 | ON |
| own_car_exit | yes | test_own_car | PASS 12-28 09:20 | ON |
| pablo_fight | no | test_pablo_fight | **never green**: VOID 12-29 08:55, all 11 cases | OFF |
| pad_list_start | no | no game test of its own (test_controller_menus green 12-28 does not name it) | **never green**: - | one run would settle it; until then OFF |
| pad_new_layout | no | test_pad_layout | **never green**: FAIL 12-29 11:17, 19 of 41 checks | OFF (a pad player meets it in the first minute) |
| pair_death | yes | test_pair_death | PASS 12-27 10:42 | ON |
| paper_fade | no | test_menu_gt_paper_fade | **never green**: FAIL 12-29 08:57 | one run would settle it (after the test's timing is looked at); until then OFF |
| people_bleed | no | test_marks | PASS 12-27 10:42 | ON |
| perf_readout | yes | test_perf_overlay | PASS 12-27 10:42 | ON |
| pier_ladder | yes | no game test (static) | **never green** | ON |
| pistol_slide_at_rest | yes | test_pistol_slides, test_female_guard_slide | pistol_slides: FAIL 12-28 03:21 (last green 12-27 10:42); female_guard_slide: PASS 12-27 10:42 | ON; the red was read as test and build disagreeing on the shop laptops |
| pistol_whip | no | test_whip | PASS 12-29 08:58 | ON |
| poison_cut_voice | yes | test_poison_cut | PASS 12-28 03:45 | ON |
| portier_line | yes | test_portier_line | PASS 12-28 03:32 | ON |
| profiles | yes | test_profiles | PASS 12-28 03:09 | ON |
| quick_coin_7 | no | test_item_list_045 | both rows ok 12-29 14:17 (the 08:40 red had no coin in the kit) | ON |
| quick_items | yes | test_quick_items | PASS 12-28 02:15 | ON |
| quick_syringe_1 | no | test_item_list_045 | its row ok 12-29 08:40 and 14:17; file FAIL on another row | ON |
| quiet_load_drops | no | test_death_load | FAIL 12-28 05:07 (last green 12-27 10:42) | ON, rerun with death_load |
| rating | yes | test_badass_rating, test_rating_on_laptop | badass_rating: TIMEOUT 12-28 02:39 (last green 12-27 10:42); rating_on_laptop: PASS 12-27 13:14 | ON |
| rating_laptop | no | test_rating_laptop, test_menu_gt_pay_rating | rating_laptop: PASS 12-28 05:20; menu_gt_pay_rating: PASS 12-28 07:18 | ON |
| recognise_disguise | yes | test_suspicion_disguise, test_detect_clear_game | suspicion_disguise: PASS 12-28 03:53; detect_clear_game: PASS 12-28 16:34 | ON |
| recoil | yes | test_recoil | PASS 12-28 02:10 | ON |
| restored_crosswalks | yes | no game test (static) | **never green** | ON |
| right_mouse_aim | no | test_rmb_aim | PASS 12-27 13:14 | ON |
| roof_view | yes | test_roof_view | PASS 12-27 10:42 | ON |
| save_alert_goes_on | no | test_load_alert_goes_on | PASS 12-28 23:07 | ON |
| save_fetch_gun | no | test_load_guard_guns_cases | PASS 12-28 15:21 | ON |
| saves | yes | test_checkpoint, test_saves_menu_load | checkpoint: TIMEOUT 12-28 02:15 (last green 12-27 10:42); saves_menu_load: FAIL 12-28 05:20 (last green 12-27 13:14) | ON; many load tests green on 11h; saves_menu_load red once 12-28 |
| script_size_limit | yes | test_dock_alert | PASS 12-28 17:41 | ON |
| sd_sounds | yes | test_sd_sounds | PASS 12-27 10:42 | ON, idle here: silverballer = no (inferred for new_silverballers) |
| second_wind | yes | test_second_wind, test_second_wind_real | second_wind: PASS 12-29 06:14; second_wind_real: VOID 12-29 13:07 (last green 12-27 10:42) | ON; the real-shots test is VOID |
| second_wind_beat | no | test_second_wind_beat | PASS 12-29 15:50 | ON |
| settings_launcher | yes | test_settings_launcher | PASS 12-28 03:17 | ON |
| shop_fill_one | no | test_shop_m8 | PASS 12-26 21:36 | ON |
| silenced_stats | yes | no game test (static, was flaky 12-27) | **never green** | no effect |
| silverballer_shop_model | yes | test_laptop_silverballer | PASS 12-28 03:18 | ON |
| skip_lei_cutscenes | yes | test_skip_lei_cutscenes | PASS 12-28 03:38 | ON |
| skip_smith_cutscene | yes | test_skip_smith_cutscene, test_skip_prompt | skip_smith_cutscene: PASS 12-28 03:44; skip_prompt: PASS 12-28 03:16 | ON |
| sleep_sounds | yes | test_syringe_sleep | PASS 12-28 03:01 | ON |
| small_crosshair_all_levels | yes | no game test (static) | **never green** | ON |
| small_lines | yes | test_small_lines | PASS 12-28 03:22 | ON |
| smith_escape | yes | test_smith_escape | PASS 12-28 03:41 | ON |
| smooth_head | yes | test_smooth_head_ingame, test_round_skull_ingame | smooth_head_ingame: PASS 12-29 11:02; round_skull_ingame: FAIL 12-29 11:02 (never green) | ON; the red row is round_skull, which is off |
| smooth_head_2 | yes | test_smooth_head_ingame | PASS 12-29 11:02 | ON |
| smooth_limbs | yes | test_feature_load | PASS 12-28 04:00 | ON; only "loads and lives" is tested |
| smooth_signs | yes | test_textures_v2 | PASS 12-28 03:09 | ON, idle here: needs hd_textures = yes |
| sniper_swap | no | test_sniper_swap | PASS 12-27 13:14 | ON |
| sound_channels | yes | test_sound_channels | PASS 12-28 03:43 | ON |
| steady_turn | yes | test_steady_turn | PASS 12-28 03:48 | ON |
| step_even | yes | test_footstep_audibility | PASS 12-27 10:42 | ON |
| step_reach | yes | test_footstep_audibility | PASS 12-27 10:42 | ON |
| straight_in | no | test_menu_gt_lean_route, test_new_player_e2e | menu_gt_lean_route: PASS 12-29 13:05; new_player_e2e: PASS 12-29 15:07 | ON |
| street_civilians | yes | test_street_civilians | PASS 12-28 03:22 | ON |
| stun_gun | yes | test_stungun | PASS 12-28 03:54 | ON |
| suspicion | yes | test_suspicion, test_detection_tuning | suspicion: PASS 12-29 06:04; detection_tuning: PASS 12-27 10:42 | ON |
| swat_fair_search | yes | test_c5_swat_search | FAIL 12-29 14:50 (last green 12-23 08:17) | ON (old case); red since 12-27, cause open, only one old green |
| swat_id_checks | yes | test_c5_swat_ids | FAIL 12-29 14:49 (last green 12-28 02:55) | ON (old case), but take the cure: gun and walk red = probable mod fault since 12-23, being built |
| swat_walkie | yes | test_swat_walkie | PASS 12-27 10:42 | ON |
| swat_yell | yes | test_c5_swat_lockup | PASS 12-29 13:49 | ON |
| syringe | yes | test_syringe_sleep, test_stungun | syringe_sleep: PASS 12-28 03:01; stungun: PASS 12-28 03:54 | ON |
| talk_anims | yes | test_extras_in_game | CRASH/TRACEBACK 12-29 14:46 (last green 12-25 17:59) | ON; the 12-28 "PASS" was a 1 s skip, real green 12-25; the newest run crashed in the witness part |
| target_away | no | test_target_away | **never green**: VOID 12-29 09:04 (3 times) | ON, proven by picture (the test still has no PASS) |
| texture_filter_all | yes | test_filter_all | PASS 12-28 03:02 | ON |
| throw_any | yes | test_throw_any, test_throw_hits, test_throw_noise | throw_any: FAIL 12-29 04:31 (last green 12-28 03:44); throw_hits: PASS 12-28 03:55; throw_noise: PASS 12-28 03:45 | ON; red 12-29 04:31 on a side build (nothing in the hand) |
| training_jump | no | test_training_wall | **never green**: VOID 12-29 09:12, 11 events missing | OFF until one good run |
| training_tips | yes | test_training_tips | PASS 12-28 03:41 | ON |
| tzun_deagle | yes | no game test (test_tzun_golden_deagle says "Static test (no game)") | **never green** | ON |
| tzun_golden_deagle | yes | no game test (as tzun_deagle) | **never green** | ON |
| tzun_warnings | yes | test_tzun_warnings | PASS 12-28 03:44 | ON |
| waiter_chat | yes | test_waiter_chat | PASS 12-28 03:55 | ON |
| wall_blood | yes | test_wall_blood, test_wall_blood_load, test_wall_blood_angles | wall_blood: FAIL 12-29 14:54 (last green 12-28 05:11); wall_blood_load: PASS 12-29 11:04; wall_blood_angles: FAIL 12-29 14:57 (never green) | ON; red is "one spot": the camera sways 2 px |
| water_splash | yes | test_drown_walks | PASS 12-27 00:05 | ON |
| water_walls | yes | test_water_walls | PASS 12-28 03:37 | ON |
| weapon_sounds | yes | test_weapon_sounds_live | FAIL 12-28 03:11 (last green 12-26 06:41) | ON; the red was read as the quick key taking the Beretta for its second copy (dual_pistols), not the sounds |
| weapon_wheel | yes | test_weapon_wheel | PASS 12-29 05:10 | ON |
| wide_sea | yes | test_weapons_sink | PASS 12-28 03:39 | ON |
| wind_why | no | test_wind_why | PASS 12-27 13:14 | ON |
| witness_reports | yes | test_extras_in_game | CRASH/TRACEBACK 12-29 14:46 (last green 12-25 17:59) | ON, but rerun: only real green is 12-25; crash (INT3) in its own case twice on 12-29, direct start; menu start owed |
| world_weapons | no | test_world_weapons, test_world_rounds | world_weapons: FAIL 12-29 12:20 (last green 12-29 12:20); world_rounds: PASS 12-29 12:32 | ON; 9 of 12 levels green 12-29, C3_1, C4_1, C5_1 have one red item each |

## Off in 024: 86

alert_disguise, armory_free_shop, armory_kimbo, armory_unlock_page, bake_pistol_slides, basement_door_attack, blend_in, body_nudge, body_stack, boris_storage, c1_2_whole_map, c2_1_fixes, challenges_more, clean_music, clean_scene, contracts_axe_swing, derringer_python_shot, detection_tuning, dock_guard_alert, dodge_cooldown_all, double_drop_left, draw_distance_min, dummy_shoots, dying_sound, ending_film, ending_film_stair, epilogue, fire_axe, fire_through, fire_while_picking_up, first_person_aim_hold, first_person_gun_view, first_person_reload_view, first_shot_bend, guard_density, guards_drawn_where_held, hd_textures, helicopter_hunt, hideout_courses, hideout_desk, hideout_rack, hitman_pain_voice, hong_kong_key, item_list_scroll, jungle_suit_range, key_squares_mid, laptop_dates, laptop_space_hint, laundry_clothes, laundry_walk_in, mom, napkin, one_life, osp_carry, pad_aim_button, pad_aim_help, pad_follow_cam, patrol_again, playtest_debug, quiet_bomb, respawn_item, roof_ladder, roof_water_fog, round_skull, save_all_bodies, save_world_items, second_wind_sign, shadow_stealth, sharp_theatre_walls, ship_corridor_sight, ship_guard_shift, shop_tabs, silo_ladders, silverballer, squid_head, stash_recovery, stencil_shadows, stern_ladder, suspicion_gestures, suspicion_stages, tab_left_hand, take_with_use, takedown_anims, target_manhunt, water_route, who_fired.

second_wind_beat is on: features.ini has it under [levels] = no, the preset sets it under [fixes] = yes; the build ignores the section and the later line wins.

## Could not determine

- Whether each older green still holds for 11f / 11g code: most greens are from the 12-27 and 12-28 night runs on an older branch.
- join-11g adds gsc_clear = yes to features.ini (its preset is unchanged): not in this table; proven by the SWAT and transmitter runs, not by me.
- Which test belongs to which switch is taken from never-green-20261229.md, checked against the tests' own text; indirect ones are marked "loads and lives".
- Causes given as "inferred" were not shown in a game.
