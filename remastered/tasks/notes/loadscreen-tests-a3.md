# Game tests that respawn or load without LoadScreen=1 (A3, 12-28 06:52)

This is a grep-based, read-only survey of a3-runs-11c (c51-status). It is for A2's a2-loadscreen-tests job.

## Where LoadScreen is set

- **The shipped value:** `tools/build_mod.py:2366` writes `LoadScreen=1` in the `[Menu]` section (header at :2151) of
  `release/scripts/c47menu.ini`. The TEST install has the same line at `scripts/c47menu.ini:441`.
- **Default:** `mod/assets/plugins` holds no ini, so the plugin's own default applies, which is off (`lib.rs:983`, 0).
- **Nothing sets 0:** no test sets `LoadScreen=0`, apart from mutate.py's MUTATE entries.

## Not 1, group A: no ini at all, LoadScreen missing (68 files)

These load the shared `mod/assets/plugins/c47menu.asi` directly, through one of:
- `tc.ASI` (`test_checkpoint.py:27`);
- `test_death_wait.ASI` (:23);
- `sal.ASI` (`test_saves_all_levels.py:33`);
- `silo_drive.PLUG` (:14).

The files:
- **Probes:** probe_cut_f9, probe_f9_fail, probe_f9_rt, probe_q44_ammo_ext, probe_q44_selbar.
- **Other tests:** test_c1_2_whole_map, test_death_no_save, test_elevator_drag_save, test_garden_route,
  test_guard_density_saves, test_house_open, test_lei_gate, test_mansion_patrols_saves, test_osp_carry_game,
  test_own_car, test_rating_load_rider, test_rating_saves, test_load_wake, test_death_music, test_silos_saves, and
  test_saves_poison_dinner when run without `--curtain`.
- **47 test_saves_* files:** after_restart, air, all_levels, ammo, bodies, c1_4_flags, c1_4_staff, c2_2_bomb, c4_1_chief,
  c4_3_plane, c5_1_load, cut_file, dead, dead_gun, drag, f9_dying, f9_early, f9_killed, f9_repeat, giveall_uzi, guard,
  held, input_lock, item_menu, key_words, ladder, load_fail, many_items, objectives, patrol_dir, ql_fall_guard,
  quicksave_after_load, quicksaves, ragdoll, respawn, rolls, scene_many, special_bodies, stairs_lead, stale_pointer,
  tick_wrap, uzis, waiters, while_waiting, case_c1_1, hotel_marks, long_sleep.

## Not 1, group B: the test writes its own ini without the key (18 files)

- **Respawn and death hold:** test_respawns.py:42, test_death_reload.py:30, test_game_over.py:90.
- **F9 or load:**
  - test_action_menu.py:155/218;
  - test_c5_1_elevator_restart.py:42;
  - test_game_clock.py:155;
  - test_hud_tv.py:48;
  - test_item_wheel.py:35;
  - test_mom_game.py:60;
  - test_saves_hotel_doors.py:108;
  - test_saves_log_rebase.py:34;
  - test_saves_menu_load.py:41;
  - test_shop_dual.py:93;
  - test_stash_recovery.py:106 (`ini()` at :95);
  - test_draw_distance_keys.py (INI at :30).
- **Through a Rig helper:**
  - test_wall_blood_load uses `test_wall_blood.Rig` (test_wall_blood.py:88), which writes `[WallBlood]` only;
  - test_blood_trail_load uses `test_blood_trail.Rig` (test_blood_trail.py:39), which writes `[BloodTrail]` only.

## Fine (about 45 files)

- **An unchanged copy of the TEST install's ini:**
  - `menu_gametest_lib.plugin_dir` (:71, used as L/ML);
  - `ww_probe_lib.plugin_dir` (:36);
  - test_coin_shop (:44);
  - `test_basement_shift.plugin`, `test_keyhole.plugin`, `test_respawn_item.plugin`;
  - `test_playthrough_messy.write_plugin`;
  - `test_escort_sight.install_ini`;
  - about a dozen tests that read `GAME/scripts/c47menu.ini` themselves (e.g. test_radio_load, test_suspicion_restart,
    test_fall_death).
- **LoadScreen=1 forced:** `test_saves_c1_4.plugin_copy`, `test_saves_load_theme.plugin_copy`,
  `curtain_lib.curtain_copy` (used by test_respawn_page_out and test_saves_main_menu_load), test_death_load and
  test_loading_tips_game.

## Not checked

These tests show no clear load call: test_second_wind*, test_death_wait, test_death_cam, test_death_prompt.
