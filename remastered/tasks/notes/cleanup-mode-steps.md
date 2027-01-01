# Cleanup mode in six evening steps (Coordinator's row 3; wishes W116, W120-W122; a page only)

Base: a2-casings 1c98eefcd (join12 plus the cleaners' bill of casings and broken things). No game was run. Nothing was
built. Every file named below was only read. This page is our own game design: nothing in it comes from later games.

## The idea in one paragraph
A loud mission leaves a mess: casings, blood, bodies. 47 can clean some of it himself (steps 1 and 2). The map page
tells him what is still there (step 3). When everyone who counts is dead, a cleaner comes in a van (steps 4 and 5) and
calm music plays (step 6). The money rule: **the cleaners bill only what is still lying when they come. What 47 cleans
himself leaves the bill at once. What the cleaner cleans stays on the bill: that is his work.**

## How the steps fit
- Each step has its own switch. Every switch ships "no". Each step is playable when it lands on top of the steps before it.
- Steps 1, 2 and 3 work in every mission. They need no cleaner and no van.
- Step 4 brings the start of the mode (everyone dead, then 10 s of quiet). Steps 5 and 6 hang on that start.
- Steps 4 and 5 are for C2_1 first (ghost_pure.rs FIRST_LEVEL; Ivan never counts there).
- Every Rust step: built with cbuild.sh, test_plugin_units passes, and a unit that is RED on the code before it.
- Game tests are written for A3 to run. No event seen = VOID (void_lib.py). Loads and restarts use curtain_lib.py.
  A test that presses F5 sets a difficulty (f5_lib.py).

## What the tree already has (read only)
| part | file | state |
|---|---|---|
| casings stay on the floor, 47's counted once | casings.rs, casings_pure.rs (switch clean_scene) | built, off |
| the one writer of the mess counts (RR_StMessA casings field) | mess.rs, mess_pure.rs | built |
| the cleaners' bill of casings and breaks | econ_pure.rs bill_tidy, mess_pure.rs bill_counts, broken.rs (switch mess_bill) | built, off |
| blood trails and the napkin (wipe, pool under the first mark goes too) | blood_trail.rs, bt_pure.rs (switches blood_trail, napkin) | built, off |
| blood on walls, removed with vfunc 0x368 | wall_blood.rs remove() | built, on |
| bloody footprints | footprints.rs | built |
| the laptop map, whole, shown floor named | map_full.rs, map_pure.rs (switch map_whole) | built, off |
| Ghost Town rules: who counts, van after 10 s, notice, crew | ghost_pure.rs | units only, no `mod` line in lib.rs |
| the shredder van rules | shred_pure.rs | units only, no `mod` line |
| the film player (camera keys, people, skip, never locks) | film_player.rs, film_pure.rs, tools/rr_film.py (switch ending_film) | built, off |
| calm music: the rule and the player track | clean_music.rs, clean_music_pure.rs (switch clean_music) | built, nothing calls it |
| the van's way and 3 camera places in C2_1 | tools/re/ghost_arrival.py, test_ghost_arrival_static.py | numbers only |
| the cleaner: man, clips, look | tools/re/cleaner_cast.py, tools/cleaner_look.py (notes a2-ghost-town section 6) | data and pictures only |
| the van as our own mesh | tools/van_mesh.py (note a2-van-mesh) | OBJ only, in no level |
| a guard walks to a spot the plugin names | tools/rr_blood_trail.py (Msg_Sound 38 / 39 / 41) | built |
| the live map | branch a2-live-map (plan only) | not in this base |

Two name traps found while reading:
- The pile code of the clean-scene plan (`cs_pure.rs` on branch a2-clean-scene-rules 50578f7f) has the same file name as
  carry_scan's `cs_pure.rs` in this base. If it is ever brought in, it needs a new name (for example `pile_pure.rs`).
- ghost_pure.rs says "the mission clock stands still" during the film (FILM_S comment). W122 says the mission timer never
  stops. Step 5 follows W122; that comment should be corrected when ghost_pure gets its `mod` line.

---

## Step 1: pick up casings (switch `casing_pickup`)
**What the player sees and does.** With casings on the floor (clean_scene on), 47 walks to a pile and presses the pick-up
key. He crouches. Every casing within 1.5 m of him goes, a few a second, with a soft clink. A short line says
"Casings picked up: 7". The bill on the pause menu ("bill so far") drops by the fee of each casing of his.

**What ends by itself.** The pick-up stops when nothing is left in reach, when 47 is hit, starts dragging, or stands up.
A man who sees him at it wonders why (the napkin's rule: blood_trail.rs `wiping`, sus_heard 0.12).

**The bill rule (the Coordinator's).** A casing 47 picks up takes itself off the bill:
- mess.rs gets `ms_casings_picked(n)`. It takes n off RR_StMessA's casings field. mess.rs stays its one writer.
- mess_pure.rs `casings_left()` already reads that field, and `bill_counts()` feeds econ_pure `bill_tidy()`. So the bill,
  the pause menu's "bill so far", the payout line "Casings n x fee", the clean report and the newspaper all see the
  lower number with no change of their own.
- Only 47's casings lower the field. Guards' casings are picked up too (the floor is clean), but they were never counted.
- The field is a saved scene int, so F5 / F9 keeps the lowered count. A load never counts a picked casing again.

**Builds on.** casings.rs `cs_frame` (it already writes only to the casing whose frame is running, and already removes a
casing by setting its fTime to GONE, 0.001: the engine deletes it itself); casings_pure.rs Table (states FLY, KEPT, EVICT);
mess.rs / mess_pure.rs; blood_trail.rs (the napkin's crouch, stop rules and its own key, [BloodTrail] Key).

**What is new.**
- casings_pure.rs: a state PICK and `pick_at(hero, reach)`. While a pick-up runs, each KEPT casing in its own frame reads
  its spot (the world_spot call casings.rs already makes at the first frame) and, when within 1.5 m, gets Act::Evict and
  counts as picked (mine or not). A few per frame at most, so it looks like hands at work.
- mess.rs `ms_casings_picked`; mess_pure.rs `after_pick(a, n)` (saturating, never below 0).
- The key: its own key on the keys page, none by default, as the napkin's. The pad gets it through the same row. The use
  key E is not taken in step 1 (E picks up a gun lying in the same spot). If E is used later, it must first ask
  gp_pure::action_e (the lean's E is never ours).
- c47menu.ini [CasingPickup] Enabled (build_mod.py, one key per line). Label (at most 45 / 130 letters):
  "Pick up casings" / "Crouch at spent casings and pick them up. Yours picked up are off the cleaners' bill. Needs Casings stay on the floor."

**Honest limits.**
- Past Kept (200 on the floor) the oldest casing goes but stays counted (the Owner's "beyond it only counted"). Those can
  not be picked up, so they stay on the bill. A heavy run (about 200 shots) reaches it. Open for the Owner: raise Kept
  while mess_bill is on, or let an evicted casing leave the bill.
- After a load the count comes back but the casings on the floor do not (clean-scene note: no file beside the save yet).
  Those casings then can not be picked up and stay billed. The fix is the .cln file of the clean-scene plan; it is not
  one evening and is not in these six steps.

**Tests.**
- Units (RED on 1c98eefcd, where PICK / pick_at / after_pick do not exist): casings_pure `pick_takes_kept_in_reach_only`,
  `pick_never_counts_again`; mess_pure `picked_casings_leave_the_bill` (5 left, 3 picked: bill_counts gives 2; econ_pure
  bill_tidy on Normal drops by 3 x 5 = 15); `pick_below_zero_is_zero`.
- Static `test_casing_pickup_static.py`: mess.rs is still the only writer of RR_StMessA; casings.rs writes only to the
  running object; the label lengths; the ini line. --stock on 1c98eefcd = FAIL.
- Game row `test_casing_pickup.py` (C1_2, about 5 minutes, RUN_ALONE): clean_scene, casing_pickup, economy, mess_bill on.
  6 silenced shots at a wall, wait until they rest (c47menu_casings kept +6), 47 placed at the pile, pick-up asked through
  the test export: kept -6, casings field -6, c47menu_mess_bill casings 0. Then F5, F9 (curtain_lib): the field is still
  the lowered value. No casing landed = VOID.

**Must not break.** clean_scene counting (test_clean_scene_static), the bill of breaks (test_mess_bill_static), the
napkin's two uses, a gun lying on casings can still be picked up with E, saves.

---

## Step 2: mop (switch `mop`)
**What the player sees and does.** 47 stands at blood (a trail, a pool, a stain on a wall beside him) and presses the
mop key. He crouches and wipes, mark by mark, as with the napkin. The blood goes. "Blood mopped up" shows when the last
mark of that spot is gone. No held mop yet (see "Later"), so this first version looks like the napkin with no use limit.

**What ends by itself.** The same as the napkin: hit, drag, stand up, or walk away for 4 s. Wall stains also fade by
themselves after the decal life (c47turn DecalSeconds); the count follows.

**The bill.** The bill has no blood fee today (econ_pure bill: guards, civilians, bodies found, witnesses, alarms,
animals, and the a2-casings tidy fee). So mopping changes no money now. If a blood fee comes, the step 1 rule holds:
what 47 mops leaves the bill.

**Builds on.** blood_trail.rs `wiping`, `drop_mark`, `drop_pool` (finds the engine's BloodPool objects by name and removes
them with vfunc 0x368); wall_blood.rs `remove`, its ring of stains; footprints.rs (prints out of a pool).

**What is new.**
- blood_trail.rs: with the mop on, the napkin's use count is not spent (the napkin stays as it is when the mop is off).
- A pool with no trail (a man shot where he stood): mop it through `drop_pool` at 47's spot.
- wall_blood.rs: a small `wb_near(spot, reach)` that gives the nearest stain of the ring, so the mop can call `remove`.
- Footprints: the prints of a mopped pool stay. They are left for step 4's cleaner (not in this step).
- c47menu.ini [Mop] Enabled. Label: "Mop up blood" / "Wipe up blood trails, pools and wall stains as often as you like. Needs Blood trails for trails."

**Tests.**
- Units: a pure rule in bt_pure.rs `mop_spends_nothing` and `napkin_still_spends` (RED on 1c98eefcd: no mop flag there).
- Static `test_mop_static.py`: the napkin's "uses" line is untouched when mop is off; the label lengths; the ini line.
- Game row `test_mop.py` (C1_2, about 6 minutes): blood_trail, mop, wall_blood on. Kill a guard beside a wall with a
  silenced pistol (a stain on the wall, a pool). Mop the pool: c47menu_bt [21] pools removed +1. Mop the wall: the ring's
  count -1. Napkin uses spent stay 0. No stain made = VOID.

**Must not break.** test_blood_trail_static, test_wall_blood, test_blood_trail_load (marks laid again after a load must not
bring back mopped marks: the wiped bits are in the scene ints already).

---

## Step 3: the count on the map (switch `clean_map_count`)
**What the player sees and does.** He opens the map (the laptop's map page in a mission). In a corner a small box lists
what is still there: "Casings 12, Blood 3, Bodies 5, Guns 1", and one line for the nearest thing: "Nearest: casings,
14 m north-east, one floor up". When nothing is left: "Spotless". Nothing else changes on the map.

**What ends by itself.** The box goes when the map closes. Each number falls as things are cleaned or fade.

**Builds on.** map_full.rs (laptop.rs map_hand_tick runs every map frame); overlay.rs (text drawn over any screen at
SwapBuffers, ov_draw_pos); ghost_pure.rs kinds (BODY, BLOOD, CASING, GUN must be cleaned; holes and glass may stay) and
`height()` (up / down past 2.5 m); mess.rs counts; blood_trail.rs trails; wall_blood.rs ring; drop_spot.rs guns 47 dropped.

**What is new.**
- ghost_pure.rs gets its `mod` line in lib.rs (its units already run in test_plugin_units).
- casings_pure.rs Table keeps each kept casing's spot (read once, when it comes to rest; casings do not move after).
- A pure `nearest(things, hero)` and `compass(dx, dz)` (eight words, no sqrt needed: squared distances, no_std).
- Marks on the map itself are NOT in this step. The stock map is a 3D scene with its own camera (a2-live-map plan), and
  how to put our marks on it is not known. Marks come with the live map (W107).
- c47menu.ini [CleanMapCount] Enabled. Label: "Mess count on the map" / "The map page lists the casings, blood, bodies and guns still lying in the mission, and where the nearest is."

**Tests.**
- Units: `nearest` and `compass` cases; `spotless_when_only_holes_and_glass` (RED: no such functions on 1c98eefcd).
- Static `test_clean_map_count_static.py`: the box is drawn only while the map page is up; the label lengths.
- Game row `test_clean_map_count.py` (C1_2, about 5 minutes): clean_scene and clean_map_count on. Fire 4 shots, open the
  map through the map key: the export says casings 4 and a compass word. Pick them up (step 1): casings 0. No map page
  seen = VOID.

**Must not break.** map_whole (test_map_whole), the map's own pan and floor names, the laptop's keys and pad.

---

## Step 4: the cleaner (switch `cleaner`)
The largest step. If one evening is not enough, cut it after 4a.

**What the player sees and does.**
- 4a: In C2_1, 10 s after the last death of everyone who counts, the blue box says "Nobody will notice if there's nobody to
  notice." A man in a white suit walks in through the yard gate. He is never alarmed and never attacks.
- 4b: He walks to the nearest thing (step 3's list), crouches (Hide_Crouch, then Caretaking for blood, PickUp_Floor_Right
  for casings and guns) and it goes. He works through the list. When 5 things are left (ghost_pure `notice_at`), the blue
  box says "Almost spotless. The rest is on your map." The rest he cannot reach (roofs, water, locked rooms) is 47's.
  Bodies are not his in this step (the van's, later).

**What ends by itself.** He walks back to the gate and goes when his list is empty. Killed, he is one more body (ghost_pure
`counts`: a dead cleaner is a body) and his work stops.

**The bill.** What he cleans stays on the bill: that is what the cleaners are paid for. The bill only ever drops when 47
cleans (steps 1 and 2).

**Builds on.** ghost_pure.rs (`everyone_dead`, `van_due` with SILENCE_S 10, `notice_due`, the two texts, C2_1_NEVER_COUNTS);
tools/rr_blood_trail.py (a man walks where the plugin says: Msg_Sound 38 walk there, 41 go back); tools/re/cleaner_cast.py
(the bath attendant from C3_1 on Skeleton_07; all 7 clips he plays are in C2_1's Pack.ANM: the A3 rule passes); the
DisplayInfo text keys the way tools/rr_training_tips.py adds them; step 1's pick-up and step 2's mop as the removal calls
(one removal code for 47 and the cleaner, only the bill flag differs).

**What is new.**
- clean_mode.rs: the start (ghost_pure rules fed from the dead list rating.rs already polls), the cleaner's list and his
  next target. A test export for the game test.
- tools/rr_cleaner.py: imports the bath attendant into C2_1 (c47lvl.import_subtree), held in Being.SleepForEver until the
  start, with the Msg_Sound walk cases of rr_blood_trail.py and a "work here" case that plays the clip.
- Two resource keys C2_1/Info/RRGhostArrive and RRGhostNotice with the owner's texts.
- c47menu.ini [Cleaner] Enabled. Label: "Cleaner comes" / "In C2_1, once everyone who counts is dead, a cleaner walks in and cleans casings, blood and guns. You still pay for his work."

**Tests.**
- Units: clean_mode_pure `start_needs_quiet` (a death at 9 s restarts the 10 s), `cleaner_never_billed_off`,
  `next_target_is_nearest_reachable` (RED: the file does not exist on 1c98eefcd).
- Static `test_cleaner_mode_static.py`: the man's sets and clips are in C2_1's Pack.ANM (test_cleaner_static's check, on
  the built level); the two resource keys exist; the script keeps the GSC rules (no else-if chains).
- Game row `test_cleaner_mode.py` (C2_1, about 12 minutes, RUN_ALONE): the test kills everyone who counts through the
  test export (not by play), waits: start seen within 11 s of the last death, the man is alive and walks; one casing pile
  and one pool placed near the gate go within 60 s; the bill's casing count does not drop. No start = VOID. A load
  (curtain_lib) during his work: he is back in SleepForEver or at work, never doubled.

**Must not break.** The level's own scripts (Ivan, the stripper rule); C2_1 load (the A3 crash rule on animation sets);
saves while he walks; the rating's dead count (a living cleaner never counts).

---

## Step 5: the van's film (switch `van_film`)
**What the player sees and does.** At the start (step 4), before the cleaner walks in, a 9 s film plays: a low shot past the
nearest body, a wide shot of the car slowing, then the door side as the cleaner gets out with his bucket. Any fresh key or
pad button after half a second skips it. The blue text follows it (also after a skip).

**What ends by itself.** The film ends at 9 s, or at the skip. **The mission timer keeps running** (W122): the film runs by
the game clock and does not pause the game; it only holds 47's input, as the ending film does.

**The car.** The white van mesh (tools/van_mesh.py) is not in any level yet, and no level mesh writer is used yet. So the
first film uses a stand-in: C2_1's own gang car (Car_02_DutchGang), sent along GangPath_A by a few script lines with the
Msg_Vehicle2 commands C2_1's cars already use. The real van is a later step, outside these six.

**Builds on.** film_player.rs / film_pure.rs (camera keys, people keys for the cleaner, skip rule, never locks);
tools/rr_film.py (json to c47film.ini, one more section [Film_van]); tools/re/ghost_arrival.py (the van's way, the stop at
(13525, 31, -5964), the 3 camera places checked by computed sight, FILM_S 9); C1_2_Limo.sdl's pattern (SetTrack, Start,
CarArrived).

**What is new.**
- tools/re/van_film.json made from ghost_arrival.py's numbers; [Film_van] in c47film.ini.
- clean_mode.rs starts the film at the start instead of the text, then shows the text.
- The gang car's few lines in tools/rr_cleaner.py (step 4's script file).
- c47menu.ini [VanFilm] Enabled. Label: "Cleaner's arrival film" / "A short film of the cleaner's car arriving in C2_1 before he starts. Skip it with any key. The mission clock keeps running."

**Tests.**
- Units: film_pure parses [Film_van] (its 3 cuts, its length 9000 ms); `text_after_skip` (RED: no van film on 1c98eefcd).
- Static: test_film_player_static covers the new section; test_ghost_arrival_static still matches the json's camera places.
- Game row `test_van_film.py` (C2_1, about 10 minutes, RUN_ALONE): start as in step 4. The film starts, the camera is at
  camera 1's place (within 50 cm), the mission clock moves by about 9 s across the film (W122), the text shows after it.
  Second run: a key at 1 s skips it, the text still shows. No film start = VOID.

**Must not break.** the ending film and its stair start (test_film_player), the mission clock, the pause menu after an
alt-tab during a film (a2-stuck-film rules).

---

## Step 6: calm music (switch `clean_music`, which already exists)
**What the player sees and does.** At the start (step 4), the game's fight and alarm music fades out over 3.5 s and the
calm loop fades in. It stays calm for the rest of the mission. Killing the cleaner stops it dead for a moment, then it
fades back in.

**What ends by itself.** It ends at the level's exit or the next mission start; the game's own music comes back then with
the Options slider's value.

**Builds on.** clean_music.rs (cm_blue_text, cm_cleaner_killed, cm_exit, cm_mission_start, cm_tick, cm_prepare; built,
never called), clean_music_pure.rs (the rule and its units), swb_player.rs track T_CLEAN, tools/clean_mode_song.py (the
loop made from the player's own game at install time).

**What is new.**
- clean_mode.rs calls cm_blue_text at the start, cm_cleaner_killed when the cleaner dies, cm_exit at the exit; lib.rs's
  worker calls cm_tick next to pl_tick; cm_prepare when C2_1 loads with the cleaner on.
- The game music hold (vtable +0x5c, percent) is a new engine call. The PC must measure it first (a2-clean-mood NOTE).
  Until then step 6 plays our loop and leaves the game's music as it is (the rule's game_write is not called).
- The help text of clean_music changes from "Nothing plays it yet" to say when it plays. Name and switch stay.

**Tests.**
- Units: clean_music_pure's existing cases; a new clean_mode unit `music_calls_in_order` (start, killed, exit; RED: no
  caller on 1c98eefcd).
- Static: test_clean_music_wire_static and test_clean_mood_static still pass; a new check that clean_mode.rs is the only
  caller of cm_blue_text.
- Game row `test_clean_mode_music.py` (C2_1, about 10 minutes, RUN_ALONE; silent: the test reads the player's state
  export, not the sound): start as in step 4, T_CLEAN playing within 4 s; kill the cleaner through the test export:
  stopped, then playing again after the stop time; exit: stopped. No start = VOID.

**Must not break.** second wind's song, the death jingle and the load theme (they cut our track, never the other way);
low-health fight music stays cut; the Options music slider.

---

## Later (not in these six)
- The held mop (branch a2-mop-item plan: the RHand slot, the hold clip) and his look (a2-cleaner-look textures).
- The real van mesh in the level, the shredder (shred_pure.rs), bodies for the crew, more men on big levels
  (ghost_pure crew_by_bodies).
- Marks on the map (the live map, W107). The .cln file so casings come back after a load.
- The Ghost Town rating (a2-vanish-rating, not joined).

## Open for the Owner
1. Casings past Kept 200: stay on the bill (today) or leave it when the engine takes them?
2. After a load the casings are gone from the floor but still billed (until the .cln file). Fine for now?
3. Step 5's stand-in car: the gang car, or wait for the real van?

## Proven / not proven
- Proven (read here, no game): every "builds on" part exists in this base where the table says; the bill reads the casings
  field through mess_pure bill_counts, so lowering that field lowers the bill; casings.rs already removes a casing through
  its own frame (fTime GONE); the napkin removes trail marks and the engine's pools; clean_music.rs is built and not called;
  ghost_pure.rs and shred_pure.rs have no `mod` line; the live map is not in this base.
- Not proven: all of the new parts (nothing is written); every game row (written here as a plan, not as files); whether
  SetTrack moves the parked gang car to its track's start; whether the bath attendant loads in C2_1 (no dry-run import
  yet); the time each step really takes.
- Only a game can show: the pick-up and mop feel, the cleaner's walk, the film's camera, the music hand-over.
