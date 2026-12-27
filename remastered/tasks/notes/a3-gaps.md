# a3-gaps (account 3 helper, 2026-12-24): mod features with no test

Newest first.

## Run order for this evening (needs a built worktree or main: build/release, FRESH, mod/handmade)
The four static ones need no game slot (they read build/release); the two live ones need one slot each, not alone.
1. `python tools/tests/run_all.py menu_label_typo small_crosshair pistol_models_all_levels handmade_groups`
   (static, about 1 s / 10 s / 15 s / 1-3 min).
2. `python tools/tests/run_all.py kitchen_doors` (live C1_4, about 1-2 min).
3. `python tools/tests/run_all.py swat_walkie` (live C5_1, about 3-5 min).
4. Mutation proofs (each declares `MUTATE = [("const", "STOCK", True)]`): `python tools/tests/mutate.py <name>` for
   the six; the static ones are instant, kitchen_doors / swat_walkie are one more game run each.
If kitchen_doors fails in its fixed run with every door "stayed closed" and 0 refusals, the probe's script "OpenDoor"
may not open a door for 47 from afar: read its printed statuses before blaming the fix (see its docstring).

## Tests written (one commit each; none run in a game yet)
| test | what it checks | how long | RUN_ALONE | commit |
|---|---|---|---|---|
| test_handmade_groups | static: every change of the five [base] hand-made groups (hires_weapons, hires_suit, restored_crosswalks, no_invisible_walls, level_edits) is in build/release; a switched-off group has none | 1-3 min | no | cb6d72e6 |
| test_pistol_models_all_levels | static: model_all_levels - the Hardballer / Beretta 92SD frames are hi-res and the same model in every mission (donor's with silverballer = no) | ~15 s | no | bdefe3a3 |
| test_small_crosshair | static: small_crosshair_all_levels + items_use_small_crosshair - small HUD crosshair pictures in every mission, no item points at a stock one | ~10 s | no | e5d78580 |
| test_menu_label_typo | static: menu_label_fix (Intro.zip logo camera at z -360) + c4_1_typo (locale says "crashed a few days ago") | ~1 s | no | 81fcad3f |
| test_kitchen_doors | live C1_4: test-only lines in Lei's StartingPoint ask the three backyard doors to open for 47; they must open, no ProtectDoorOpen refusal, no "Locked" text (+ static: ProtectDoor sends nothing) | 1-2 min | no | ceee508b |
| test_swat_walkie | live C5_1: 47 at TriggerSwat starts the raid; after the go code the dispatcher's Walkie 1S-3S play in order >= 6 s apart, looked up by the engine, raid still runs (+ static: the lines are in SwatActivate.sdl) | 3-5 min | no | 484e06bf |

Static checks run (no game): all six py_compile, their MUTATE lists parse (mutate.declared / plan), lint_tests.py has no
findings. The four static tests and the --static parts of the two live ones were run once from this worktree against
the MAIN checkout's 12-23 build/release, FRESH and mod/handmade, read-only (this worktree has no build): all PASS, and
the four static ones FAIL with --stock (the clean files), as they should. Nothing was run through run_all or mutate.py.

## Found on the way (not changed: outside this job)
- swat_walkie ships unproven: tools/rr_cut_chats.py keeps C5_1 out of TARGETS "until seen live" (so test_cut_chats
  skips C5_1), but build_mod's own swat_walkie switch (default yes) patches SwatActivate.sdl anyway - the main build
  of 12-23 has the three RRSAY lines in it. test_swat_walkie is that first live look. The 20 s of sleeps only delay
  SwatActivator's switch to SwatCutDone (its "hot fix" re-send of SwatGoCode to rProfAss), not the raid's go code.
- kitchen_doors_open: the clean C1_4_Lei.sdl locks the three backyard doors (Door_Storage_01..03) in StartingPoint, at
  level start, and frees them only at the end of CutSeq_Ladder. rr_kitchen_doors.py's docstring and the features.ini
  comment say they were locked only while a cut sequence plays. The fix itself (ProtectDoor emptied) covers both.
- gun_choice's docstring says it checks "no ... SD stats" but its code never reads the SD stats: silenced_stats
  (only with silverballer = yes) has no test.
- Coverage scan limits: a "named in" hit below only means a test file contains the name; the rows marked NEW or
  hand-checked were read. Plugin ini keys were matched by name; c47gfx [Window] / [Post] and c47hud / c47turn keys were
  grepped by hand.

## Hard-wired plugin ini on/off keys (build_mod writes a fixed 0 / 1) that no test names
c47menu [Menu] FirstPersonPitch, FireModeClick, ShoulderRight, LoadBar, LoadSpin, PerfOverlay; [Saves] ExactStates,
IntMembers, QuitLevelRestart; [Controller] Stick; [Alert] Lockdown; [Noise] FootCrouch, HeardDoor;
c47gfx [Window] NoGhosting, [Render] TextureCache, TextureLog, TextureFilter, [Light] CharSoften, ShadowSoft;
c47turn SneakBackClip, SneakLookAhead. (Some may be exercised under other names - e.g. the loading screen tests cover
LoadScreen as a whole - but no test switches these keys.) Not written today: they are not features.ini switches.

## Coverage table: every mod/features.ini switch
Tests are tools/tests/test_<name>.py. "none" = no test at all.
| feature | features.ini default | how it is switched | tests that cover it |
|---|---|---|---|
| hires_weapons | [base] yes | build: level data (hand-made groups) | handmade_groups (NEW) |
| hires_suit | [base] yes | build: level data (hand-made groups) | handmade_groups (NEW) |
| restored_crosswalks | [base] yes | build: level data (hand-made groups) | handmade_groups (NEW) |
| no_invisible_walls | [base] yes | build: level data (hand-made groups) | handmade_groups (NEW) |
| level_edits | [base] yes | build: level data (hand-made groups) | handmade_groups (NEW) |
| skip_levels | [base] (empty) | build: levels left as the originals | handmade_groups honours it; nothing checks a skipped level stays original |
| handmade_levels | [base] yes | build: hand-made laptops / changelog | laptop_previews / laptop_mercers / laptop_silverballer (built laptops); changelog files: none |
| handmade_locale | [base] yes | build: hand-made locale.zip as the base | gun_choice, silverballer_names (read the hand-made locale) |
| silverballer | [silverballer] no | build: level data / scripts (build_mod) | gun_choice, silverballer_names, laptop_silverballer |
| model_all_levels | [silverballer] yes | build: level data / scripts (build_mod) | pistol_models_all_levels (NEW); gun_choice (C1_4 only) |
| final_model | [silverballer] yes | build: level data / scripts (build_mod) | named in: glb_import |
| bake_pistol_slides | [silverballer] no | build: level data / scripts (build_mod) | named in: fp_slide, gun_choice, pistol_slides, silverballer_sd_model, tzun_golden_deagle |
| pistol_slide_at_rest | [silverballer] yes | build: level data / scripts (build_mod) | named in: female_guard_slide, fp_slide, gun_choice, pistol_slides |
| armory_hires_deagle | [silverballer] yes | build: level data / scripts (build_mod) | named in: pistol_slides |
| m60_hires | [silverballer] yes | build: level data / scripts (build_mod) | named in: m60_model |
| icons | [silverballer] yes | build: level data / scripts (build_mod) | gun_choice (silverballer = yes run); other hits incidental |
| silenced_stats | [silverballer] yes | build: level data / scripts (build_mod) | none (only with silverballer = yes; gun_choice's docstring names SD stats but its code does not check them) |
| sd_sounds | [silverballer] yes | build: level data / scripts (build_mod) | sd_sounds |
| loud_shot_sound | [silverballer] yes | build: level data / scripts (build_mod) | named in: sd_sounds |
| derringer_sounds | [silverballer] yes | build: level data / scripts (build_mod) | named in: derringer_live, extra_sounds, hero_voice, jungle_radio, no_swat_c1_2, syringe_sleep ... |
| derringer_python_shot | [silverballer] no | build: level data / scripts (build_mod) | none (default off) |
| weapon_sounds | [silverballer] yes | build: level data / scripts (build_mod) | weapon_sounds, weapon_sounds_live |
| hero_voice | [silverballer] yes | build: level data / scripts (build_mod) | hero_voice; extra_sounds, jungle_radio, no_swat_c1_2, syringe_sleep, weapon_sounds |
| sleep_sounds | [silverballer] no | build: level data / scripts (build_mod) | named in: extra_sounds, playthrough_messy, stungun, syringe_sleep, syringe_sleep_saves |
| new_silverballers | [silverballer] no | c47load ShopSilverballers + level data | named in: fp_slide, pistol_slides, second_pistol_names, silverballer_sd_model |
| dual_pistols | [silverballer] no | c47load DualBuy + level data | named in: fp_slide, second_pistol_names |
| armory | [silverballer] no | level data + c47menu [Profiles] Enabled | armory, armory_groups, armory_previews, armory_traces; dual_quickkeys, fp_slide, laptop_texture_ids, pistol_slides, saves, stungun ... |
| loud_name | [silverballer] yes | build: level data / scripts (build_mod) | named in: silverballer_names |
| small_crosshair_all_levels | [crosshair] yes | build: level data / scripts (build_mod) | small_crosshair (NEW) |
| items_use_small_crosshair | [crosshair] yes | build: level data / scripts (build_mod) | small_crosshair (NEW) |
| one_hit_sniper | [balance] yes | build: level data / scripts (build_mod) | named in: damage |
| one_hit_knives | [balance] yes | build: level data / scripts (build_mod) | named in: damage |
| tzun_deagle | [levels] yes | build: level data / scripts (build_mod) | named in: tzun_golden_deagle |
| tzun_golden_deagle | [levels] yes | build: level data / scripts (build_mod) | tzun_golden_deagle |
| tzun_warnings | [levels] yes | build: level data / scripts (build_mod) | tzun_warnings; dinner, tzun_disguise |
| guard_escort | [levels] yes | build: level data / scripts (build_mod) | named in: dinner, escort, no_false_trespass, playtest007_lines |
| disguise_enforcers | [levels] yes | build: level data / scripts (build_mod) | named in: enforcer |
| smith_escape | [levels] yes | build: level data / scripts (build_mod) | smith_escape; playtest007_lines |
| kitchen_doors_open | [levels] yes | build: level data / scripts (build_mod) | kitchen_doors (NEW) |
| portier_line | [levels] yes | build: level data / scripts (build_mod) | portier_line |
| swat_fair_search | [levels] yes | build: level data / scripts (build_mod) | named in: c5_swat_lockup, c5_swat_search |
| swat_id_checks | [levels] yes | build: level data / scripts (build_mod) | named in: c5_swat_ids |
| swat_yell | [levels] yes | build: level data / scripts (build_mod) | named in: c5_swat_ids, c5_swat_lockup |
| swat_walkie | [levels] yes | build: level data / scripts (build_mod) | swat_walkie (NEW); cut_chats skips C5_1 (rr_cut_chats.TARGETS) |
| inventory_rows | [levels] yes | build: level data / scripts (build_mod) | named in: holster_knife |
| dinner_paths | [levels] yes | build: level data / scripts (build_mod) | dinner_paths; dinner, poison_cut |
| poison_cut_voice | [levels] yes | build: level data / scripts (build_mod) | named in: poison_cut |
| waiter_chat | [levels] yes | build: level data / scripts (build_mod) | waiter_chat |
| ivan_lines | [levels] yes | build: level data / scripts (build_mod) | named in: ivan |
| ivan_body_reaction | [levels] yes | build: level data / scripts (build_mod) | named in: ivan |
| dialog_variants | [levels] yes | build: level data / scripts (build_mod) | dialog_variants |
| clone_orders | [levels] yes | build: level data / scripts (build_mod) | named in: dialog_variants |
| intro_lines | [levels] yes | build: level data / scripts (build_mod) | intro_lines |
| small_lines | [levels] yes | build: level data / scripts (build_mod) | small_lines; poison_cut |
| cut_chats | [levels] yes | build: level data / scripts (build_mod) | cut_chats |
| dog_lines | [levels] yes | build: level data / scripts (build_mod) | dog_lines |
| training_tips | [levels] yes | build: level data / scripts (build_mod) | training_tips |
| wide_sea | [levels] yes | build: level data / scripts (build_mod) | named in: weapons_sink |
| detonator_grip | [levels] yes | build: level data / scripts (build_mod) | named in: playtest007_lines |
| skip_smith_cutscene | [levels] yes | build: level data / scripts (build_mod) | skip_smith_cutscene; skip_prompt |
| skip_lei_cutscenes | [levels] yes | build: level data / scripts (build_mod) | skip_lei_cutscenes |
| door_guard_teeth | [levels] yes | build: level data / scripts (build_mod) | named in: door_guard |
| brothel_patdown | [levels] yes | build: level data / scripts (build_mod) | named in: patdown |
| street_civilians | [levels] no | build: level data / scripts (build_mod) | street_civilians, street_civilians_journal |
| enforcers_all | [levels] no | build: level data / scripts (build_mod) | enforcers_all; alert_levels |
| noise_lure | [levels] yes | build: level data / scripts (build_mod) | named in: lure |
| body_blame | [levels] yes | build: level data / scripts (build_mod) | body_blame; testdeps |
| recognise_disguise | [levels] yes | build: level data / scripts (build_mod) | suspicion_disguise (d1 / d15: recognised = attacks) |
| rating | [levels] yes | build: level data / scripts (build_mod) | badass_rating, pause_rating, rating_level_tag, rating_load_rider, rating_saves, rating_screen, rating_stats, rating_targets; armory, guard_patch_stack, hud_bars, hud_toggle, pause_exit_popup, profiles ... |
| syringe | [levels] yes | c47menu.ini [Syringe] Enabled + level data | syringe, syringe_c1_4, syringe_sleep, syringe_sleep_saves, syringe_target; cinematic_cursor, disarm, extra_sounds, first_person_aim, first_person_pitch, first_person_run ... |
| stun_gun | [levels] yes | c47menu.ini [Stungun] Enabled | named in: stungun |
| second_wind | [levels] no | c47menu.ini [SecondWind] Enabled | second_wind |
| midair_trophy | [levels] no | c47menu.ini [Trophies] MidairGrab | midair_trophy |
| cheats | [levels] no | c47menu.ini [Cheats] Enabled | cheats; banana_cheat, slowmo_cheat |
| banana_cheat | [levels] no | build: level data / scripts (build_mod) | banana_cheat |
| recoil | [levels] no | c47menu.ini [Menu] Recoil | recoil; fire_mode_label |
| coin | [levels] no | c47menu.ini [Coin] Enabled + guard scripts | coin; c5_swat_lockup, c5_swat_search, hear_bark, keys_page, native_keys_clear, one_investigator ... |
| keyhole | [levels] yes | c47menu.ini [Keyhole] Enabled | keyhole; signatures |
| knives | [levels] no | c47menu.ini [Knives] Enabled | throwing_knives; disarm, elevator_knife_exit, holster_knife, knife_flight, saves_many_items, signatures ... |
| throw_any | [levels] no | c47menu.ini [Throw] Enabled + guard scripts | throw_any; elevator_knife_exit, knife_flight, knife_idle_kill, signatures, throw_arc, throw_g ... |
| elevator_body_ride | [levels] no | c47menu.ini [Elevator] BodyRide | elevator_body_ride; elevator_no_save, elevator_sill |
| elevator_knife_exit | [levels] no | c47menu.ini [Elevator] KnifeExit | elevator_knife_exit |
| hear_bark | [levels] yes | build: level data / scripts (build_mod) | hear_bark; leehong_voice, weapon_sounds |
| disarm | [levels] yes | c47menu.ini [Disarm] Enabled + level data | disarm; guard_patch_stack, pain_voice, saves_c1_4, signatures, water_guns |
| weapon_wheel | [levels] no | c47menu.ini [Menu] WeaponWheel | weapon_wheel |
| takedown_anims | [levels] no | c47menu.ini [Takedowns] Enabled | named in: takedown_install, takedown_port |
| profiles | [levels] no | c47menu.ini [Profiles] Enabled, PickAtStart | profiles; armory, armory_previews, markers, notoriety, notoriety_bad_ini, saves ... |
| water_walls | [levels] yes | c47menu.ini [Menu] Drown + level data | water_walls; c2_2_water_walk, water_guns, weapons_sink |
| water_splash | [levels] yes | build: level data / scripts (build_mod) | water_splash; c2_2_water_walk, feature_load, water_guns, weapons_sink |
| pier_ladder | [levels] yes | build: level data / scripts (build_mod) | pier_ladder |
| fog_colours | [levels] yes | build: level data / scripts (build_mod) | named in: fog_grade |
| eax_tuning | [levels] no | build: level data / scripts (build_mod) | eax_tuning; feature_load |
| suspicion | [levels] no | c47menu.ini [Menu] Suspicion | suspicion, suspicion_all_levels, suspicion_c5_suit, suspicion_disguise, suspicion_gates, suspicion_restart; blend_in, detection_warning, fp_always_aim, hud_bars, make_playtest_preset, noise_stance ... |
| detection_tuning | [levels] no | c47menu.ini (detection_tuning.ini_text) | none (default off) |
| noise_stance | [levels] no | c47menu.ini [Noise] Enabled | noise_stance |
| alert_levels | [levels] no | c47menu.ini [Alert] Enabled + guard scripts | alert_levels |
| notoriety | [levels] no | c47menu.ini [Notoriety] Enabled | notoriety, notoriety_bad_ini; saves, witness_report |
| witness_reports | [levels] no | build: level data / scripts (build_mod) | named in: witness_report |
| lean | [levels] no | c47menu.ini [Menu] Lean | lean, lean_wall_shot; controller_map, fp_look_snap, playthrough_messy |
| playtest_debug | [levels] no | c47menu.ini [Menu] PerfLog, PlaytestDebug | playtest_debug |
| perf_readout | [levels] yes | c47menu.ini [Menu] PerfOverlayKey | named in: perf_overlay |
| hd_textures | [levels] no | c47gfx.ini [Render] TextureReplace + textures/ | texrep, textures_v2, world_textures |
| fine_dirt | [levels] no | build: texture option (c47_tex_options.py) | none (default off; texture option, c47_tex_options.py) |
| smooth_signs | [levels] no | build: texture option (c47_tex_options.py) | none (default off; texture option) |
| sharp_theatre_walls | [levels] no | build: texture option (c47_tex_options.py) | none (default off; texture option) |
| furniture_physics | [levels] no | build: level data / scripts (build_mod) | named in: feature_load, furniture_break, furniture_shatter |
| furniture_break | [levels] no | build: level data / scripts (build_mod) | furniture_break; feature_load, furniture_shatter |
| smooth_head | [levels] yes | build: level data / scripts (build_mod) | smooth_head, smooth_head_ingame; feature_load, level_edit_ops, level_face_count, post_bloom, world_textures |
| smooth_head_2 | [levels] no | build: level data / scripts (build_mod) | named in: feature_load, level_edit_ops, level_face_count, smooth_head, smooth_head_ingame |
| smooth_limbs | [levels] no | build: level data / scripts (build_mod) | named in: feature_load, level_edit_ops, level_face_count, smooth_head, smooth_head_ingame |
| squid_head | [levels] no | c47gfx.ini [Render] TextureReplace (+ head textures) | none (default off) |
| char_light | [levels] no | c47gfx.ini [Light] CharLight / CharAmbient | rast (P1 character light; written, not run) |
| free_speech_guards | [levels] yes | build: level data / scripts (build_mod) | named in: dinner |
| druglord_taunts | [levels] yes | build: level data / scripts (build_mod) | named in: playtest007_lines |
| talk_anims | [levels] no | build: level data / scripts (build_mod) | named in: playtest007_lines |
| guard_small_talk | [levels] yes | build: level data / scripts (build_mod) | named in: alert_levels, playtest007_lines, small_talk |
| hitman_oneliners | [levels] yes | build: level data / scripts (build_mod) | hitman_oneliners; dinner, saves_members |
| hitman_pain_voice | [levels] no | build: level data / scripts (build_mod) | pain_voice, hitman_oneliners |
| guard_curses | [levels] yes | build: level data / scripts (build_mod) | guard_curses |
| guard_chat | [levels] yes | build: level data / scripts (build_mod) | guard_chat |
| jungle_suit_hostile | [levels] yes | build: level data / scripts (build_mod) | jungle_suit_hostile; detection_warning, hunt_ai, jungle_radio |
| jungle_suit_range | [levels] 0 | build: level data / scripts (build_mod) | none (a number, default 0; jungle_suit_hostile runs the default) |
| hunt_ai | [levels] yes | c47menu.ini [Hunt] Enabled + c47hunt.ini + scripts | hunt_ai; detection_warning, hunt_move, hunt_walls, jungle_chase, jungle_radio, jungle_root_guard ... |
| pair_death | [levels] yes | build: level data / scripts (build_mod) | pair_death |
| dodge_cooldown | [levels] yes | build: level data / scripts (build_mod) | dodge_cooldown |
| jungle_radio | [levels] yes | c47menu.ini (rr_jungle_radio.ini_text) + scripts | jungle_radio; radio_load |
| jungle_radio_range | [levels] 500 | build: level data / scripts (build_mod) | named in: jungle_radio, radio_load |
| npc_collision | [levels] yes | c47menu.ini [Npc] Collide | npc_collision |
| fence_shortcut | [levels] yes | build: level data / scripts (build_mod) | named in: fence |
| hud_scale | [fixes] yes | installs c47hud.asi + c47hud.ini | hud_scale, hud_margins |
| steady_turn | [fixes] yes | installs c47turn.asi + c47turn.ini | steady_turn, crouch_turn |
| ingame_graphics | [fixes] yes | c47menu.ini [Menu] InGameGraphics | ingame_graphics |
| crouch_walk | [fixes] yes | installer: crouch clip port | crouch, crouch_pose, crouch_slots (need the owner's Contracts) |
| contracts_walk | [fixes] no | installer: Contracts walk port | contracts_walk, contracts_walk_compare |
| saves | [fixes] yes | c47menu.ini [Saves] Enabled | rating_saves, saves, saves_alert, saves_all_levels, saves_ammo, saves_bodies, saves_browser, saves_c1_4, saves_c1_4_flags, saves_c1_4_staff, saves_c5_1_load, saves_dead, saves_doors, saves_drag, saves_f9_dying, saves_f9_early, saves_falling, saves_giveall_uzi, saves_guard_state, saves_held, saves_hotel_doors, saves_input_lock, saves_item_menu, saves_items, saves_load_fail, saves_load_hush, saves_load_theme, saves_lock_bridge, saves_main_menu_load, saves_main_menu_load_c5, saves_main_menu_load_guard, saves_many_items, saves_members, saves_menu_stats, saves_no_dialog_save, saves_objectives, saves_patrol_dir, saves_poison_dinner, saves_quicksave_after_load, saves_quicksaves, saves_ragdoll, saves_respawn, saves_scene, saves_special_bodies, saves_tick_wrap, saves_uzis, saves_waiters, syringe_sleep_saves; alert_shots, badass_rating, checkpoint, death_no_save, death_prompt, elevator_no_save ... |
| laptop_keys | [fixes] yes | c47menu.ini [Menu] LaptopKeys | laptop_keys |
| laptop_hires_previews | [fixes] yes | build: level data / scripts (build_mod) | named in: laptop_previews |
| mercers_label | [fixes] yes | build: level data / scripts (build_mod) | named in: laptop_mercers |
| silverballer_shop_model | [fixes] yes | build: level data / scripts (build_mod) | named in: laptop_silverballer |
| menu_keys | [fixes] yes | c47menu.ini [Menu] MenuKeys | menu_keys |
| first_person | [fixes] yes | c47menu.ini [Menu] FirstPerson | first_person, first_person_aim, first_person_pitch, first_person_run; ao_shimmer, camera_floor, fp_jitter, fp_look_snap, fp_lookdown_yaw, fp_move_snap ... |
| quick_items | [fixes] yes | c47menu.ini [Menu] QuickItems | quick_items; anisotropy, fast_forward, messages, options_menus, quick_restart, wheel_items |
| fast_forward | [fixes] yes | c47menu.ini [Menu] FastForwardKey | fast_forward |
| jump | [fixes] yes | c47menu.ini [Menu] JumpKey | jump, jump_clear; alt_beep, first_person_pitch, fp_look_snap, fp_move_snap, freelook_run, keyhole ... |
| first_shot_accuracy | [fixes] yes | c47menu.ini [Menu] FirstShotAccurate | named in: first_shot |
| debris_gravity | [fixes] yes | c47menu.ini [Menu] DebrisGravity | glass_gravity |
| doors_stay_open | [fixes] yes | c47menu.ini [Menu] DoorsStayOpen | doors_stay_open |
| script_size_limit | [fixes] yes | build: gsc.dll patch (big scripts) | named in: guard_patch_stack, jungle_radio, playtest007_lines |
| graphics_menu | [fixes] yes | installs c47gfx.asi + c47gfx.ini | graphics_menu; dpi_aware |
| settings_launcher | [fixes] yes | Setup.exe replaced (C47Settings) | settings_launcher; hrtf_switch |
| camera_sway | [fixes] yes | c47gfx.ini [Window] ScreenSway | screen_sway |
| max_graphics | [fixes] yes | installer: Hitman.ini keys | first_resolution (installer) |
| sound_channels | [fixes] yes | Hitman.cfg | sound_channels |
| step_even | [fixes] yes | build: level data / scripts (build_mod) | named in: footstep_audibility |
| step_reach | [fixes] yes | build: level data / scripts (build_mod) | named in: footstep_audibility |
| eax_reverb | [fixes] yes | installer: DSOAL | eax_install, eax_variants |
| menu_label_fix | [fixes] yes | build: Intro.zip camera | menu_label_typo (NEW) |
| c4_1_typo | [fixes] yes | build: locale.zip text | menu_label_typo (NEW) |
| leehong_voice | [fixes] yes | build: scripts + English.bin | leehong_voice; poison_cut |
| death_jingle | [fixes] yes | build: sound + c47menu [Menu] DeathJingle | named in: death_music |
| fight_music | [fixes] no | c47menu.ini [FightMusic] Enabled | fight_music |
| attract_demos | [fixes] yes | build: demo recordings | attract_demos |
| stencil_shadows | [fixes] no | c47gfx.ini [Render] BetterDepth, [Light] ShadowVolume | stencil |
| texture_filter_all | [fixes] no | c47gfx.ini [Render] TextureFilterAll | filter_all |
