# saves-browser (2026-12-23) - the main menu's save browser, permanent saves, debug sidecars

Owner 12-23 (via coordinator): "very important ... click on a mission and you can see all of the saves you've ever made
for that mission, grouped ... like the date where you did that mission ... set up some cool scenarios for me to test ...
I can send you this save ... make it so that these loads are properly saved permanently and can be used for debugging."
Built on saves-menu (Q51/Q52, merged bfd89b7c). Design notes: tasks/notes/saves-menu.md ("owner's fuller design").

## What it does
- Main menu -> Load game = a tree: missions (each with its save count and newest date) -> its playthroughs (start
  date/time, difficulty, saves) -> that playthrough's saves (kind, number, time) -> Enter loads. Esc goes up a level
  (and closes at the top). [Saves] Browser=0 = the flat Q52 list.
- Playthrough = one run of a mission: a fresh 47 that no load or respawn made (mission start, restart, Start game)
  starts one; a load continues the loaded save's; a respawn keeps it. Id = its start (seconds since 2020, local).
  Stored per save in levels.ini [Runs] <file stem>=id. Saves from before this build: "Older saves".
- Sidecar <save>.json beside every save: file, mission, title, slot, kind (quicksave / save / autosave), difficulty,
  saves_used, playthrough + its start, saved_at, level_print, and "state" = the F12 snapshot JSON of the moment
  (47, characters within 30 m with script states, events, script log, the ini) - playtest mode only, else null.
- Permanent: a delete on the F6 / Load game screen, an overwrite and the 5-minute autosave MOVE the old files to
  <save folder>\archive\<stem>_<yyyymmdd-hhmmss>.sav/.bmp/.json. (The archive is not in the browser yet.)
  The title shows the disk use once saves + archive + loads >= 200 MB. Slots: still 98 per mission; F5 says
  "slots full - delete one" then (the delete archives).
- Scenarios: <game>\C47Saves\Scenarios\<name>.sav/.bmp/.json with "question" + "mission" (tools/make_scenario.py
  SAVE NAME "QUESTION" GAME_DIR). Listed under "Scenarios" (any profile), the question as the label (whole under the
  picture); Enter copies it into a free slot of its mission and loads it.
- F12 (playtest mode): the snapshot takes the newest save of the profile along: Feedback\<snapshot>_save.sav/.bmp/.json.
- Load record (for "a guard turns round on load"): 2 s after a load is done, the scene (snapshot JSON) goes to
  <save folder>\loads\<save>_<time>.json, to set against the save's sidecar. No facings yet: playtest.rs's
  character list has positions + script states only.

## Files
- saves_menu.rs (mine): playthroughs, sidecar, archive, scenarios, F12 copy, load record, disk use.
- saves.rs: hooks (sm_run_new on a fresh 47, sm_loaded at a load's start, sm_load_done, sm_archive before a write and
  on delete, sm_note_level args), the tree (ALL list -> tree_view, tree_up, SV_TREE*), scenario load, sv_any_path.
- playtest.rs: pt_state_json (wrapper of build_json; coordinator OK 12-23) + one call in snapshot (F12 copy).
- tests: test_saves_browser.py (new), test_saves_main_menu_load (Enter x3), test_saves.save_files (exact counts skip
  archive\ loads\ Scenarios\).

## Status
- Builds, lint clean. NOT run in game yet (test freeze 04:30-08:00): test_saves_browser + its mutate (Browser=0),
  test_saves_main_menu_load, test_saves_quicksaves, test_saves to run after 08:00.
- 12-23 ~14:40, stopped for the PC restart: 3cf248fb (flat list skips scenarios) builds, lint clean; a build_mod
  was cut off, so rebuild first. Still NOT game-run. Resume: merge main (has guard 81e8cdd5, menu route 84bf0703,
  f9_early scene check) into this branch, build_plugins + lint + build_mod, then ONE at a time (memory is low):
  run_all test_saves_browser, test_saves_quicksaves, test_saves_main_menu_load, then tests/test_saves.py directly
  (run_all's substring match would pick up every saves test), then mutate test_saves_browser
  (C47_TEST_TIMEOUT=3600). tools/test-results was created.

## 12-23 evening: main 40e2d8a0 merged (039bb119), game-run one at a time (C47_SLOTS=1, C47_REMOTE=0)
- Merge fixes: main's 3-arg sm_note_level (mission start, levels.ini only) renamed sm_note_mission; the save path
  keeps the browser's sm_note_level. sm_snapshot_save takes SNAP_JSON (main writes the snapshot on a thread);
  pt_state_json returns nothing while SNAP_BUSY (the thread owns JBUF) -> the sidecar's state is null then.
- Results: main_menu_load, _c5, _guard, quicksaves PASS; test_saves PASS; the other 38 test_saves_* 48/48 parts PASS
  (poison_dinner FLAKY: passed alone; tick_wrap CUT by the 22:00 budget, not run). mutate test_saves_browser
  (Browser=0) red at level 0 + the scenario load: proven red.
- test_saves_browser FAIL, one check: "the scenario loaded (B's spot, health 70)". 47 cm from B (< 50 ok), health 70
  ok, load done, but TWO new saves: m7e3d9a38_04.sav (the scenario's copy) + m7e3d9a38_00.sav (an autosave).
  Hypothesis (not game-checked): Easy autosave timer SV_AUTO_AT is re-armed only on a fresh 47 outside a load
  (saves.rs ~1580); after the main-menu/scenario load the old deadline is long past (667 s test) -> an autosave
  right after the load. Fix idea: re-arm SV_AUTO_AT when a load completes; or the test ignores slot 00. Decide,
  then rerun test_saves_browser + test_saves_tick_wrap. NOT READY to merge.

## 12-23 22:00-22:35: latest main (08656946) merged clean; autosave fix 89762dca
- Fix: every finished load (saves.rs, after sm_load_done) re-arms SV_AUTO_AT a full AutosaveMinutes ahead.
- test_saves_browser PASS (184 s; the scenario load now makes exactly one new save). test_saves PASS.
  Browser mutate not rerun (it sabotages Browser=0, which the fix does not touch; red before the fix).
- test_saves_tick_wrap FAIL twice (22:19, 22:35), same check both times: "load 2 done" - no load done in 240 s,
  ck_end 2, the scene list shows c1_hongkong\c1_4_pre pushed; load 1 fine, the wrap was met. On main it is FAIL
  (8470e0ed, laptop>pc) / FLAKY (e21467d9); main's saved failure (11:15) was another check ("met the wrap").
  Not known if this branch causes the load-2 failure: next step = run tick_wrap on main's build once; if main
  passes, diff what load 2 does here (sv_menu_load / sm_note_level / the re-arm). NOT READY.
