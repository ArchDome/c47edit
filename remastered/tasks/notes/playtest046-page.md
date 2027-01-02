> **NOT READY (01-02 10:56). = package 16s v5 (a3-16s-door bb134a1a6, c47menu 466c1ef4); waits for its last rows, the gate letter and the owner's yes. It is the SAFE FALLBACK for 2027-01-10; 15p and 16r are superseded.**
New: the title asks Campaign or Free Play, and a new game goes straight into the first mission.
New: a won mission ends with a front page about it. Then your rating and your pay come up on the laptop.
New: no guard shoots before his bar is full. An alarm no longer makes guards see through your suit faster.
New: when you are dead, F9 and the save list still work. After a load 47 drops nothing, and guards go on with what they were doing.
New: a save in which 47 could not walk after the load lets him walk again.
New: a load brings 47 back right beside an open door without trapping him there. [ONLY IF 16s IS GREEN]
New: the original run and textures, the pistol whip, an Instinct bar for slow motion (F), more loose weapons, loading tips.
New: in first person the gun hangs low; hold the right mouse button to raise it, in every view.
New: the right mouse button only aims. It never opens the action list; hold E for that.
New: on Professional 47 never reloads by himself. An empty gun clicks until you press the reload key.
New: Badass Assassin also needs a number of dead guards in each mission.
New: every animal you kill costs a fee and Silent Assassin. The jaguar in C4_2 costs a large fine.
New: an F5, F6, F9 or restart key that does nothing now says why.
New: the arrow keys no longer skip The Setup in the old mission list.
Try the mouse: middle button = left hand, Mouse 4 / 5 = time 4x / 8x, hold H = camera behind 47, hold F1 = film camera. F2 and I open the laptop.
Try the item wheel: tap Tab for your items page. Hold Tab, point with the mouse, scroll for the next of a kind, let go to take it.
Try sprint and jump: sprint is the run key plus a direction. Hold Left Alt, let go to jump. A running jump carries about 4.5 m.
Try the way home: after a win 47 goes to his hideout. E reads the paper, the laptop starts the next mission. Hold Esc 1 s on the front page to go straight home (by the code, not yet tried in a game).
Known: if you save while walking, 47 stands up to one step further back after the load.
Known: should 47 ever be unable to walk after a load, load an older save from the list (F6). F9 alone brings the same save back.
Known: a mansion guard who drew on you once draws again at once if you come back within 2 minutes, and warns. Come back a second time within those 2 minutes and he attacks.
Known: if you use the mouse wheel, a number key or the holster key in the first seconds after a load, the gun you had does not come back by itself. Take it again.
Known: in first person a shot can land beside the crosshair, most of all up close. 045 had this too.
Known: after a load, guards on long patrols (seen in C4_3) may walk to another point of their route. A cure is in, not yet seen in a game.
Known: the elevators in the hideout are shut off for now. One of them went up but not down again, so 47 could not get back to his laptop.
Known: in the hideout only, the Desert Eagle may show two slides while it fires (by the files, not seen in a game). Cured in the next build.
Known: 47 lets go of a body at an elevator door, as in the original game. Taking bodies along is switched off for now: they could fall down the shaft.
Known: after you load a save, bodies that already lay there can not be dragged. (In 045 they very likely stood up half way after a load; now they lie.)
Known: a gun from the shop comes empty when its Ammo box says 0000, as in the original game. Press Fill to buy rounds. In C2_1 the shop has a Hardballer ticked with 0000 rounds.
Known: an alarm raised before you save can stay up too long after you load that save. If you then load an older save too, guards can stay silent for a while (by the code, not seen in a game; cured in the next build).
Known, important: in C1_1, walk away from the kerb in the first minute. 47 starts where the first limousine drives: if he still stands there after about 67 seconds it runs him over and the mission fails. After you load a save the 67 seconds start again. The original game does the same.
Known: the Statistics page counts too much after a load: the kills and alarms in a save are counted again each time you load it. The mission rating uses its own count (by the code, not seen in a game; cured in the next version).
Known: once in a while the pause menu or the options can stand open right after a load. Press Esc, then go on; F9 says "Close the menu to load" while it is open (seen once in a long test of this version).
Known: in C1_1, about 80 seconds after you load a save, the two limousines arrive again and both short films (17 s each) play again. You cannot steer meanwhile, but no guard can hurt you either; a fight goes on right after the film. The first car's guards are pulled to it and walk back. 045 does the same. Cured in the next build. If you save DURING one of these films, guards can stand stiffly at the car after the load until the film has come again.
Known: in C1_2, if you press F9 during the limousine film, the save loads only when the film is over (up to about 25 seconds). Nothing is broken, just wait.
Known: in C5_2, don't save while you stand in the doorway of a double door. After loading, 47 can be stuck in it; load an older save then. Other doors were cured. The cure for these comes in the next version.
Known: Esc on the Campaign / Free Play page leads to the old title menu, with the old profile page and mission list. They work.
Known: a save made in 045 loads, but in C1_1 it keeps the old fault: guards who were already out are invisible and see nothing until the cars come again. New saves are fine.
Known: in C1_1 the meeting could stay away for ever in earlier builds. Cured, but if a save from 045 already waits for it, start the mission again.
Known, important: in C1_1, do not load a save made before the two gang men start talking. After F9 they wait for ever. Press F11 twice to start the mission again. Saves during the talk or after the kill are fine. Very likely the same in 045; a cure comes in the next build.
Known: the newspaper sometimes says things that did not happen, for example that a body was moved. Cured in a later build.
Known: a subtitle can come back for a moment after its line was cut off, and the round lamp can cover the start of a subtitle with two rows. Cured in the next build.
Known: if second wind starts while the slow motion of Instinct runs, the picture is slower than it should be. The song and your time stay the same. Cured in the next build.
Known: the first shots after a load, or after you take a gun, may be missing from your accuracy (by the code, not seen in a game). Cured in the next build.
Known: after the last mission the game still ends as in the original. The new endings are not in yet.

Checked against playtest025_10p.ini:
(16s is built from a3-16s-door bb134a1a6 with this preset, checked line by line 01-02. Older note: tree b9-prep e516fe40d, preset tools/presets/playtest/playtest025_10p.ini = 5d's preset (playtest024_trial at f54207e83) + pro_reload = yes, died_page = no, look_after_load = no. The inis were rendered with tools/tests/player_ini.py on that tree. Line-by-line evidence: tasks/notes/a2-046-page/NOTE.md.)
Cured since 5d, so no longer on the page: the C5_1 rating page, the faint "Front pages", R with two pistols, the crash at quit, the campaign page's done count, the number keys below row 28, the pump shotguns as misses, aiming on after F6, "Redo mission" after a bankrupt C3_1, the newspaper turning on walking keys, the Silent Assassin circle over subtitles. The Setup in the level list.
Left off on purpose (off in the preset): hud_couch, menu_tv, pad_new_layout, training_jump, footprints, blood_trail, bullet_penetration, limo_wait, pablo_fight, mouth_sync, high_places, first_shot_bend, c52_laptop, second_keys, key_tips, save_safe, debrief_text, ica_box, gate_password, wheel_3d, weapon_skins, gold_deagle_skin, blowpipe_hold, dynamic_camera, c4_2_escape, flee_hits, look_after_load, died_page.
