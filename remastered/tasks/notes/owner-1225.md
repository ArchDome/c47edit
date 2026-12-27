# owner-1225: the owner's four notes on playtest 043 (branch owner-1225, off main 8b68703e)

Newest first. Pictures, probes and raw numbers: tools/scratch/o1225/ (in the worktree, not committed).

## 1. First person, looking down, full 360 (c47turn camera.rs / lib.rs, c47menu first_person.rs)
Two causes, both measured in C1_4 at 60 deg down, 400 deg each way:
- Empty hands: the body waited until the view was 40 deg round and then followed at 120 deg/s: view up to 41 deg off his
  chest, his shoulder / arm / shirt swept through the picture (the owner's own guess). Now, first person and more than 20 deg
  down (off again above 15): the body follows at once and turns in the standing pose. `[Camera] LookDownBody` (c47turn.ini).
  View against body now at most 5.8 deg.
- His mesh hangs on the geometry node ([hero+0x44]+8), which stands ~4 cm off his position (+0x8e8) towards one compass side.
  The eye was pinned to the position, so his chest circled under it: 38.4 .. 31.7 cm below the eye depending on the heading
  (shirt and tie at 135-225 deg, also with a gun). Now pinned to the node, 4 cm further ahead: 38.4 .. 38.6 cm at every heading.
  `[Menu] FirstPersonDownNode` (default 1).

## 2. Keyhole: a flash and back (c47menu keyhole.rs)
The peek ended as soon as any guard's suspicion was above 5 %; the owner's meter was full (F12 001). Forced full, 043 ended
3 of 3 peeks at once; calm, 3 of 3 stayed. Now only a RISE by SpottedPercent (50) during the peek, or from below 80 % to full,
ends it: 3 of 3 stay open with the meter full. A hit still ends it. A line says why for 2 s. `SpottedAbsolute=1` = old rule.

## 3. The death scene with no save (death.rs, saves.rs)
DeathCamSecs=4 was chosen for the wait before a respawn. A death with none to offer now plays the game's whole scene
(19.9 s, original 20.1). `[Menu] DeathCamNoSaveSecs` (0 = whole). A press after 1.5 s still skips. With a save: still 4 s.

## 4. Game over page, s after the laptop opens (C1_2, a picture every 0.1 s)
| line | original | 043 | now |
|---|---|---|---|
| "Mission Status" | 2.5 | 0.5 | 1.4 |
| first objective | 4.1-4.5 | 0.9 | 2.4 |
| second objective | 4.5-5.0 | 1.0 | 2.7 |
| "Failed" | 7.8 | 2.0 | 4.1 |
| Load / Restart buttons (ours) | - | 1.0 | 6.8 |
043's buttons came BEFORE "Failed". Now 2 x speed (`GameOverSpeed`, percent) and Enter / clicks / buttons wait
`GameOverReadMs` (1500) after "Failed".

## Tests (final build, Dec 25)
- The first version of FirstPersonDownNode hopped the eye 3.9 cm in one frame when 47 set off looking down: as a step starts
  the game puts his position at the step's END at once (128 cm ahead of the node), and the > 30 cm guard then dropped the
  offset. fp_node_ease keeps the last good offset, eased. Worst added step now 0.3-0.5 cm (fibre wire 1.4, limit 2).
  Found by test_fp_move_snap / test_fp_look_snap.
- Green on the final build: fp_move_snap, fp_look_snap, fp_lookdown_full (new), fp_lookdown_yaw, first_person, fp_draw,
  free_look, head_follow, signatures. Green on the build before that last fp_anchor change: keyhole 18/18, game_over 12/12,
  game_over_nuke, death_cam, death_grace, death_wait, death_prompt, death_reload, saves_respawn, steady_turn, crouch_turn,
  head_pitch. death_no_save: green on an earlier build of this branch.
- mutate.py proves keyhole, fp_lookdown_full, fp_lookdown_yaw (red with each switch back). lint_plugins, lint_tests clean.
- Test changes: game_over / game_over_nuke wait out GameOverReadMs before Enter; game_over "Failed" limit 3 -> 5 s and the
  whole scene 15-26 s, both on purpose (sections 3 and 4). Not run: the full suite.

## 5. After the review (12-25, midday)
- Keyhole, new rule from the owner ("why can't he just be peeking through and guards can still shoot him and detect him like
  normal? ... I dont like having to force the player to exit the keyhole"): neither a guard's look nor a hit ends the peek.
  Nothing is written on the screen (owner: "No need to say you were hit while in the peephole, respect the players
  intelligence. You should hear the guard shooting and 47s pain grunts"); test_keyhole_fight checks that the grunts play.
  It ends by the key, a movement key, a menu, a cutscene,
  a load, being pushed > 20 cm, death. The old ends are still there: [Keyhole] SpottedPercent=50, EndOnHurt=1.
- The game has no trouble with it: guards see, shoot and kill him as without a peek (test_keyhole_fight: 3 hits in 0.3-0.6 s,
  peek still up; death ends it and the death scene plays exactly as without a peek).
- claude-d0's finding, fixed: spotted() looked only at the highest suspicion, so a second guard was missed while a first was
  already alarmed. Each guard is judged by himself now (test_keyhole step 16).
- First person, looking down: the body no longer follows on a ladder or while leaning (test_fp_lookdown_full).
- Esc on the game over laptop during the read wait: tried in game, opens nothing, the page goes on.
- Not covered: being pushed by a hit from close range (> 20 cm ends the peek as before).
- Height: the owner found the picture low and asked for halfway up the door. Measured in the level files: 705 door leaves in 7
  levels, most 230-250 cm tall (C2_1 / C2_2: 200, a few 300). The camera sat 113 cm over the floor (hero+0x8ec is ~13 cm over
  it, Eye was 100); now 120 cm (Eye=107): 52 % of a 230 cm door, 48 % of 250, 60 % of 200, 40 % of 300. One height for all
  doors; the running game gives no door size we know how to read.

## 044 run: C5_1 crash on F9 (HitmanDlc +0xa28d8, soak seed 47) - ours, fixed, not run in a game yet
Cause (from the crash's stack and the engine's tables): keyhole.rs asks each listed door's geometry for its place (vfunc 0x190)
every 200 ms. After a load the heap still holds freed doors. A freed door's geometry address had become a QRigidBody component
(vtable 0x0febc95c). That IS a live engine object, so the 12-24 live check let it through; its table ends before +0x190, and the
word there (0x0febcaec) belongs to the next class: SetMatrix 0x0fd628c0, called with our output buffers. Stack: door_ahead+0x60f
(return of that call), menu::ok, vtable 0x0febc95c.
Fix: geom_world calls the slot only when it is the engine's plain geometry getter 0x0fd62120 (door geometry 0x0febfe48 has it).
Check: test_keyhole, test_saves_c1_4, and the soak that crashed (seed 47, C5_1), several times: it depends on heap reuse.
test_death_music: waits for the mission-failed page up to 30 s, as a death without a save now runs the whole scene.

## Every extra on (owner, 12-25: "Let's turn on all these features")
The preset playtest023 now also has second_wind, profiles, alert_levels, notoriety, witness_reports, enforcers_all, weapon_wheel,
lean, midair_trophy, street_civilians, furniture_physics / _break, smooth_head_2, smooth_limbs, sharp_theatre_walls, talk_anims,
eax_tuning, stencil_shadows, contracts_walk, fight_music, sleep_sounds. The set as it was before: preset fewer_extras
(write that name in playtest-preset.txt, then "Apply preset.bat"). mod/features.ini is unchanged. coin comes on with branch coin-shop.
Each passed its own tests in the 044 full run (12-25), except sleep_sounds and sharp_theatre_walls, which have none. NOT tested: all of them together.

Cut the same day (owner: "sounds more annoying than interesting. Let's cut it from the game"): door_notice, guards coming to look at an opened door.

Owner, same evening: hitman_pain_voice back off (the game already plays a grunt on each hit), second wind revives at 40 health instead of 25 (both presets).
