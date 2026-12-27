# all-on: every remaining extra of preset playtest023 together (branch all-on, 2026-12-25)

No game, no build_mod and no cargo ran for this. M = measured by a test without the game, R = read in code / scripts / the DLLs, G = guess.
door_notice is cut (owner, 12-25; code out with cut-door-notice 5045ad68): 22 extras left.

## 1. Faults found and fixed here
| what | how known | fix |
|---|---|---|
| eax_tuning: the packaged installer stopped (FileNotFoundError, mod/eax_tuning.ini not packed) = no playtest at all | M | package_nexus.DATA_FILES + fallback in c47_eax |
| street_civilians: the same with its journal | R, then M with the fix | the same |
| furniture_break + armory / new_silverballers: the C1_4 build stopped at the M60 (light-map slots) | M | c30b14bd from c14-all |
| fight_music: no FightMusic.wav ever reached a playtest: silent | R | playtest_preset.own_sounds |
| stencil_shadows: presets/graphics.ini wrote ShadowVolume=0 after the install: always off | R | line taken out |
| "Apply preset.bat" left the textures as they were when a texture switch changed | R | playtest_preset.own_textures |
| guards who secure a loose gun played Crouch_Down / Crouch_Up, which no skeleton has: they stood straight | M (script checker) | the pick-up clip of `disarm`, rr_secure.py |
| alert_levels: hint and "saw through" in the same moment (a poll can be 3 s, the time 1.5 / 0.8 s) | R | the hint always comes one poll earlier |
| second_wind: slow motion lost when the wheel, Focus or fast forward was on or ended | R | Rust, NOT COMPILED |
| second_wind: a save inside the window kept 47 at 1 health | R | no save while it is open. Rust, NOT COMPILED |
| second_wind: head shots into a dead man counted (three into one corpse = revived) | R | Rust, NOT COMPILED |
| midair_trophy: 900 ms of wall time, impossible in slow motion | R | game time. Rust, NOT COMPILED |

Second wind's open question of 12-03, by reading: the zone function (slot 0x57c) has one caller (slot 0x6c0, 0x0fd9c130), called only by the two
hit handlers (47 0x0fddf6f0, the others 0x0fdfe170). So never per frame and never without a hit; twice for one bullet on a living man (blood, then
damage), which the 150 ms make one. It does not know WHO shot: a guard who hits another man's head in the window also counts (rare, not changed).

The script checker's list with the preset (c14-all's question):
- 4 warning texts: false alarm. build_mod writes them into locale.zip when alert_levels / enforcers_all are on (checked: 1 each); the locale
  compared with came from a build with them off.
- 4 crouch clips: real, see the table. The two names stay as a fallback, on the ALLOW list.
- the pedestrian state: false alarm. C1_1's own Pedestrian.sdl, brought into C1_4; C1_4's clean level has none to compare with. On the ALLOW list.
New check: a `case` twice in one switch (gsc.dll's switch jumps at the first that fits, 0xfc190ba; the compiler takes both without a word).

## 2. How they meet (R)
- Guard scripts: one patch order, nothing left out on any level (M). enforcers_all and the suspicion meter want the same thing (attack 47); with the
  meter on it decides within 2.7 m. A bark and an attack in one poll: the last state wins, same target.
- A guard who sees through 47 raises the alarm: level 2 at once, and the outfit is blown (saved and restored).
- notoriety after a load with the level cooled to 0: may start on edge again (0 is not stored). Look in game.
- Second wind gives 25 health, fight_music plays under 35 %: it would loop to the mission's end after a second wind. Owner: ReviveHealth 40?
- hitman_pain_voice: the game's own pain grunt already plays on every hit (test_pain_voice), so 47 can grunt twice. Suggest: off. Owner.
- Keys and pad: none used twice. Coin has no pad button.
- furniture_physics does nothing once furniture_break is on (all 59 pieces are breakable).
- Heads: at most 4032 of 4096 points over 10 levels with smooth_limbs (M); the crouch and Contracts' walk are bone clips and do not care.
- Contracts: only contracts_walk needs the owner's install; make_playtest passes it.
- Owner's texture picks (fine_dirt, smooth_signs): on in features.ini and in the preset alike (M); the theatre textures share no file with them.
- stencil_shadows: straight down, 45 % dark, "crude" in the notes of 12-03 (wedges on walls, a streak on his head with lamp light). First time on.

## 3. Fair stealth on Normal (calculated from the ini numbers)
Possible and readable. Calm: only men in the same outfit look (hint 1.5 s, attack 5 s within 4 m). Level 1 (a body, a loud shot, a witness):
any guard within 5 m, hint 2 s, attack 4 s: walk past, don't stand. Level 2 (alarm, 3 bodies, 3 shots): 8 m, 1.5 s for 120 s, then level 1 for
300 s: passing a guard in a disguise is practically over, wait or go round. Outfit blown: 0.8 s until he changes. Notoriety 50+ starts at
level 1, 90+ at level 2. Hardest: the two minutes after one alarm, and a mission started at 90+.

## 4. Game round (when allowed)
SOUND ON everywhere guards matter (sound=True, muted by the harness): without Sound.dll no guard hears steps, shots or thrown things, so noise_stance,
alert_levels' heard shots, footstep_turn, the coin and secure gun's noise would look fine and test nothing. test_noise_stance, test_alert_shots,
test_second_wind_real have it; test_playthrough_messy and re/frame_pacing.py got --sound (not run yet). WITHOUT sound, so hearing never tested in them:
test_alert_levels (forces the level), test_notoriety, test_enforcers_all, test_saves_alert, test_throw_secure.
Loads with sound on do work in a test (test_saves_load_theme). Known: a game with sound sometimes dies at the start (HEADLESS.md): start again, note it.
1. cargo build + clippy of c47menu; build_mod; package_nexus; make_playtest with playtest023 (the installer must end without an error).
2. `tools/re/compile_check.py all`: MISSING 0. test_script_refs, test_playtest_preset, test_graphics_preset, test_eax_tuning (need a build).
3. test_second_wind, test_midair_trophy, test_saves, test_throw_secure (picture: he bends down).
4. test_second_wind_real (new, never run: the aiming will need tuning), then a short clip of it.
5. In second wind: wheel, Focus, fast forward opened and closed: scale stays 0.25; F5 refused; a corpse's head does not count.
6. Preset on in one install: test_playthrough_messy --sound per chapter (C1_2, C1_4, C5_1; C2_1, C3_1, C4_1 by hand route), save / load at alert 1 and 2,
   with a blown outfit and with the notoriety start.
7. re/frame_pacing.py C1_4 and C1_1 --sound, stand / walk / turn, preset against fewer_extras; then stencil_shadows alone off.
8. Pictures: 47's head and hands, shadows by day and night, a broken table and chair, the four civilians, C5_1's theatre.
9. By ear (owner): fight music, pain voice, reverb, snore, talk animations on a man with his gun up.

## 5. Tests here
test_installer_data (13 levels, the packaged installer's way), test_preset_own_files, test_script_refs --built, test_furniture_shatter, test_patch_anchors,
test_smooth_head, test_alert_levels --static, test_witness_report, test_talk_anims_units, lint_tests, lint_plugins.

## 2026-12-25 evening: review faults and the furniture, before the second build
- Furniture: a shot table left nothing, or only the piece that was hit fell. Two causes, both in the level data: the converted props' DBL had no
  "has references" flag (vase 5, ours 0), so the engine read BrokenGroup as 0; and our groups were live objects, so the pieces were already started and
  got no push. Now: flag set, groups in the clip tree, props in a group `RR_Breakable` in their room. In the game (clean C1_4 + furniture only, 2 runs):
  table 5 of 5 pieces, chair 4 of 4, all lying around the spot. Pieces are darker than the prop (no light map).
- Second wind, new plugin (cargo build of 12-25): three real headshots in the window -> 40 health, the next fatal bullet kills, no second window: PASS (1 run).
  Fight music (starts under 35 % of 150 = 52): at 40 it plays on, at 55 it stops (tests/test_second_wind.py --music N).
- Apply preset.bat: textures come last, only the pictures of a changed switch, notes in playtest-preset-applied.json (tex_switches, tex_files); the
  player's own pictures stay; a failure or a running build is a message (tests/test_preset_own_files.py, on stand-in files).
- Midair trophy: time is added up frame by frame, the pause menu's reset clock no longer drops the gun. Compiles, not yet played.
- NOT in the installer: Snore.wav, Derringer_Open / _Close.wav (recordings of Contracts / Hitman 2): owner's or coordinator's call. Until then the
  install log says so ("NO snore sound ...").
- Preset install: compile_check OK on all levels; test_patdown --extras PASS (needs the level of the install: --src), test_c5_swat_ids gun --silverballer PASS,
  test_syringe_sleep --snore PASS, talk PASS and with --stock FAIL as it should.
