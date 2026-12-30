New: the title asks Campaign or Free Play, and a new game goes straight into the first mission.
New: a won mission ends with a front page about it. Then your rating and your pay come up on the laptop.
New: no guard shoots before his bar is full. An alarm no longer makes guards see through your suit faster.
New: when you are dead, F9 and the save list still work. After a load 47 drops nothing, and guards go on with what they were doing.
New: the original run and textures, the pistol whip, an Instinct bar for slow motion (F), more loose weapons, loading tips.
Try the mouse: middle button = left hand, Mouse 4 / 5 = time 4x / 8x, hold H = camera behind 47, hold F1 = film camera.
Try the item wheel: tap Tab for your items page. Hold Tab, point with the mouse, scroll for the next of a kind, let go to take it.
Try sprint and jump: sprint is the run key plus a direction. Hold Left Alt, let go to jump. A running jump carries about 4.5 m.
Try the way home: after a win 47 goes to his hideout. E reads the paper, the laptop starts the next mission. Hold Esc 1 s to skip to the next briefing.
Known: a won C5_1 shows no rating page after the front page. The win is still saved.
Known: "Front pages" shows faintly on the Free Play and campaign pages. On Free Play a click on it opens the folder, and Enter then starts the mission under it.
Known: with two pistols, the right one empty and the left loaded, R does nothing until the left one is empty too.
Known: rarely the game crashes as it quits. Quitting from the title, and Alt+F4 in a level, were tested clean: nothing lost.
Known: a mansion guard who drew on you once draws again at once if you come back within 2 minutes. He still warns before he shoots.
Known: the campaign page's "done" count may stay at the number of your first pick.

Checked against playtest024_trial.ini:
(Tree J:/GameDev/C47-wt/a3-lod2, read only: join-11g 529222087, preset tools/presets/playtest/playtest024_trial.ini. A switch with no line in the preset comes from mod/features.ini; every value below was also read in the merged file the build used, tools/test-results/j11g/b4/features_trial_merged.ini. "New" = not on in playtest 045's preset, playtest023.ini at 615173dbb "Merge pt-1227-round2 into main for playtest 045", 12-26.)
1. Mode page + straight in: [features.ini levels] hideout_hub = yes, profiles = yes; [features.ini fixes] straight_in = yes. hideout_hub was not in 045's preset.
2. Front page, rating, pay: newspaper = yes, rating = yes, economy = yes; [c47menu.ini Menu] RatingLaptop = 1; [c47menu.ini Newspaper] PressPhoto = 1. All three new since 045.
3. Detection: detection_clear = yes (owner's 045 rule F1); [c47menu.ini Alert] Level1Range = 0, Level2Range = 0, Level1Suspicion = 1000, Level2Suspicion = 1000 (owner's 045 note D4).
4. Dead and loads: death_load = yes, quiet_load_drops = yes, save_alert_goes_on = yes. All new since 045.
5. Also new: [fixes] contracts_walk = yes (walk and poses only since 73ce8e25f, 12-27: "the original run is back"); hd_textures = no (was yes in 045); pistol_whip = yes, syringe = yes; [fixes] instinct = yes, [c47menu.ini SlowMo] Meter = 1; world_weapons = yes; [fixes] loading_tips = yes.
6. Mouse: [fixes] mouse_keys = yes (middle button = left hand, Mouse 4 / 5 = x4 / x8, H held, F1 held); fast_forward = yes (no line, default yes). F1 + A camera spin cured in build 5 (AUTOPILOT 12-30 03:25).
7. Item wheel: item_wheel = yes, with mouse_keys = yes (tap Tab = items page); needs quick_items = yes (no line, default yes) and OpenGL (graphics.ini, taken by the preset, is the OpenGL renderer).
8. Sprint and jump: steady_turn = yes (no line, default; c47turn.ini [Move] SprintModifier default 1, not set by the preset); jump = yes (no line, default; Left Alt); air_speed = yes (no line, default; the preset's header says it stays on; new since 045). NOT promised: training_jump = no (the training wall jump).
9. Way home: hideout_between = yes; [c47menu.ini Hideout] Between = 1, UseKey = 69 (E); [c47menu.ini LeanRoute] HoldSkipMs = 1000. NOT promised: hideout_desk, hideout_rack, hideout_courses, dummy_shoots, epilogue, ending_film = no (defaults, no line).
10. Won C5_1, no rating page: rating = yes, RatingLaptop = 1, newspaper = yes; c52_laptop (the cure) is not in join-11g. Source: AUTOPILOT 12-30 04:08 and 04:26; cure in join-11h2.
11. Front pages: hideout_hub = yes, newspaper = yes. Source: AUTOPILOT 12-30 07:32 and 07:47, MP11; hidden in join-11h2.
12. Two pistols, R: dual_pistols = yes, new_silverballers = yes. Source: AUTOPILOT 12-30 09:36 (found in pro-reload work, 09:29); cure in join-11h2.
13. Quit crash: no switch (the game's follow camera at exit). Source: AUTOPILOT 12-30 08:51 (cause), 09:14 (cure 30c8b23b4, join-11h2), 09:58 (build 5 quit games clean, nothing lost).
14. Mansion guard comes back: alert_levels = yes, detection_clear = yes. Source: AUTOPILOT 12-30 03:39 (coordinator's decision, cure for join-11h2; about 13 s to the attack on Normal).
15. Done count: hideout_hub = yes. Source: AUTOPILOT 12-30 08:26 ("build 5 most likely the same"; cure in join-11h2, seen 12/12 on 11h2 build 4).

Left off the page on purpose:
- Off in the preset, so not promised: hud_couch (bigger HUD), menu_tv (bigger main menu), pad_new_layout, training_jump, footprints, blood_trail, bullet_penetration, limo_wait, pablo_fight, mouth_sync, high_places.
- Not known to touch build 5: the item key tap that no longer opens the list (join-11h2 build 4 only, AUTOPILOT 12-30 10:48 and 11:36); C1_3's attack 3 s sooner after a load (MP8, open, not yet compared on build 5, 12-30 10:16); the pad's follow camera taking a sprint for standing still (pad only, 12-30 10:44).
