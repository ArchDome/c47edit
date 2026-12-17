# Playtest 030: load screens, death, saves (worktree agent-ae8d515364c1e0382)

Newest first.

## Findings (from playtests/030 Feedback: session_2026-12-15.jsonl, the owner's C47Saves, Hitman.cfg)
- Stats reset after a load: the owner's only save `m8ceb25a8_01.sav` was made at 19:45:19 while the pause menu
  (`Push Scene OptionsScreen` 19:44:38 - 19:45:22) was up. Its header: spare[4] (scene values) = 0, spare[2] (world items)
  = 0. The message manager's vfunc 0x30 ("the scene db": scene store + name lookup) answers the TOP scene's db, and the
  pause menu is a pushed scene. The load then reset every RR_St* stat to its level-start value (saves.rs
  scene_restore). After the 19:54:26 load RR_StPlayMs restarted from ~0 (log).
  Fix: saves.rs `scene_db` + `db_note` (sv_swap remembers the mission's db while in play, checked by Items_Group);
  sv_save reads it while a menu is up over the same 47. RR_St* are saved first and always (MAX_SCENE 128).
- Black curtain (no splash / bar): loadscreen.rs took the load's level from the LAST scene pushed; before the 19:54:26
  load that was `OptionsScreen` (19:47:06), so LOAD_NAME = "optionsscreen_pre" never matched the capture -> black + the
  spinner only. The next load (19:54:41) came after `C1_4_Laptop` -> splash. Also the first load in a level had art only
  if its own _Pre frames got drawn (~0.1 s). Fix: airport.rs `am_level_scene` (last pushed scene with a folder) for
  ls_load_start; ls_draw reads the _Pre frame back at the level's own start too (curtain down).
- Silverballer mirrored: the turntable's slide text ("CUSTOM SLIDE", "CALIBER .45") and the Hitman logo read backwards
  on both sides: the glb keeps the engine's left-handed axes. blender_turntable.py `--mirror`. The splash itself is the
  game's own frame read back and drawn unflipped (glReadPixels -> glDrawPixels).
- Endless load (death 20:19:22, Enter 20:20:02): `Terminatelevel`, `Push Scene C1_4_Laptop`, then nothing until the game
  was restarted at 20:24. The other two deaths (20:06, 20:26) loaded the save (load_diff files; the laptop exits by itself
  3.7 s later). So 20:19 found no save of the current difficulty and took the "respawn at the mission start" route:
  restart.rs pressing through the laptop under the curtain (whose track is the main-menu theme = the "second theme").
  Fix: no save = the plain failed end (the laptop's mission status), no curtain.
- "Only 8 channels" = Hitman.cfg `<Sound NumBuffers="8">` (Options > Sound's SliderNrBuffers). The installer raised it to
  16 at 18:45 (Hitman.cfg.NumBuffers_before_RemasteredRestored = 8), then make_playtest.py copied the previous
  playtest's Hitman.cfg (8) over it (KEEP). Fixed in make_playtest.py. Not the jingle's problem: the jingle is
  PlaySoundA (its own winmm voice), outside the game's DirectSound buffers.
- Jingle heard once of 3: all 3 logged "jingle started (from memory)" (PlaySound returned ok). Music back on (MusicVol
  100) and two of the deaths were in firefights: drowned out is the likely cause. The game's own sound is now ducked
  -15 dB while the jingle plays (dsmute.rs ds_duck; lifted after the wav's length or when it stops; the curtain's
  mute wins over it).

## Commits
- f2901ee saves: stats from the pause-menu save; death with no save = the plain end
- 053bc12 load screen: the level from the last LEVEL scene pushed; the _Pre frame read back at the level's start;
  turntable re-rendered unmirrored (120 frames, 256 px) and shifted left
- e511d2e death jingle ducks the game -15 dB; make_playtest keeps the installer's NumBuffers 16
- (next) the curtain-down read-back limited to 3 frames per scene push. Reading back on EVERY frame broke the respawn
  (test_saves_respawn: after Enter the briefing laptop was never pressed through, "47 not found"). Bisected: main and
  f2901ee PASS, 053bc12 FAIL, HEAD without that line PASS. test_loadscreen_menu reworked: Esc menu, Esc close, F9
  (the owner's case: the load came after the menu had closed); the c47menu_ls frame field is bits 8..21 (0x3fff).

## Tests (headless, this worktree)
- PASS: test_saves_menu_stats (kills 2 back, time 59.4 s vs saved 57.8 s), test_death_no_save, test_saves,
  test_rating_saves, test_loadscreen, test_saves_load_theme (art, bar, turntable 120 frames, 4 cm), test_death_music,
  test_death_wait, test_saves_f9_early, test_saves_respawn (after the fix), test_loadscreen_menu (see the report).
- The worktree's test install lacked Sounds/DeathJingle.wav + LoadScreen.wav (copied in from the main TEST build); the
  first death_music / load_theme FAILs were that.

## Open
- The probe: [sysi+0x38f5]+0x1c vfunc 0x1ac (the driver channel count the Options slider is clamped to) answered 0 in
  the headless game (no real DirectSound device there, or not that vfunc). So: unproven whether Sound.dll caps
  NumBuffers below 16 on the owner's PC. The cfg value itself is now 16.
- dsmute is not hooked in headless runs (c47menu_dsm), so the duck is only checked when hooked: ear check in 031.
