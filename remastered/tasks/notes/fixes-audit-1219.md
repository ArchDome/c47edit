# FIXES.md open-item audit (2026-12-19)

Read-only audit of 194 open items in tasks/FIXES.md against git log --all (1875 commits) and tools/tests. DONE = a commit message clearly covers the item. FIXES.md was not edited.

- DONE: 34
- PARTLY: 67
- OPEN: 75
- UNCLEAR: 18

| FIXES line | Item | Class | Evidence |
|---|---|---|---|
| 43 |  (fixed, test_alttab_focus PASS; owner to confirm) Alt-Tab bac | DONE | 2798243, 2c0486f; test_alttab_focus.py (4d0befe); owner to confirm |
| 45 |  (fixed, test_recoil PASS; owner to feel it) Recoil seems acti | DONE | 2c0486f third-person recoil kick; test_recoil.py |
| 86 |  "Only 8 channels" (Options > Sound?): explain / raise. | DONE | a2c7fb9 sound channels 8 -> 16 |
| 88 |  Same-outfit detection faster (owner tested Normal). | DONE | 26530a7 ExamRate 0.66 -> 1.0; test_suspicion_disguise.py |
| 89 |  Many guards still investigate the same thrown-object sound (o | DONE | 4553982, d89c7a2 one investigator per sound; test_throw_noise.py (a89c681) |
| 92 |  Elevator body drag: from outside in, the body shakes at an in | DONE | 6664f4e, c1ed66e elevator_body_ride (266c545); test_elevator_body_ride.py, test_elevator_sill.py |
| 103 |  Voice notes while playing: record the owner's spoken observat | DONE | 9fca6dc playtest companion local Whisper voice notes (no test) |
| 116 |  DRAW DISTANCE (F12 010-014): a far building is missing until  | DONE | 1336bf9 undo far-plane patch, c5fc382 DrawDistance default 250; test_draw_distance.py |
| 128 |  Load screen: replace the spinning Silverballer with a hi-res  | DONE | 456dd3f turntable of owner's Silverballer, 053bc12, a78868e; test_loadscreen.py |
| 168 |  F12 009: one thrown knife drew ~4 guards. A sound in range: n | DONE | 4553982, d89c7a2 (same claim as item 89); test_throw_noise.py |
| 177 |  HUD zoom: right element (inventory) drifts inward when zoomed | DONE | c7301d5 stock edge gaps at any HUD scale; test_hud_margins.py |
| 263 |  NEXT LANE (queued by owner 2026-12-08): load speed. Owner: le | DONE | 97a7e69 texture cache + faster decode, f603ef4 load 62 s -> 15 s, 04654c1 |
| 306 |  **Graphics: the world disappears, some characters look comple | DONE | 5b99f12 smooth_head 'world disappeared' face-count fix; test_smooth_head.py |
| 363 |  The main menu gets a colour grade that goes away on Start gam | DONE | aaa4d40, b843606, f47592f no grade in any menu; test_menu_grade.py |
| 381 |  Bring back 47's damage noises. | DONE | e59e081 hero_voice (47's pain sounds); test_hero_voice.py |
| 460 |  **C1_4 poison cutscene plays mute**: ZunPoisonCut/1 (Lee + Zu | DONE | 384ea2a poison_cut_voice (Tzun's soup cut lines) |
| 2390 |  "Fix muted derringer audio" (C1_4): the Derringer's weapon pr | DONE | 886b64d derringer_sounds, 7099b0a, 17eac73; test_derringer_live.py, test_weapon_sounds.py |
| 3030 |  Mouse pointer appears in the screen centre and pauses; clicki | DONE | 2c0486f hide pointer after Alt-Tab return; test_alttab_focus.py |
| 3050 |  C1_4: a female guard used a male guard's cut "standing too cl | DONE | f375304 female guards keep quiet (playtest 007 dialogue fixes) |
| 3051 |  C1_4: Smith's escape: the "damn you" line comes too late (sho | DONE | f375304 Smith's curse on time (playtest 007); test_skip_smith_cutscene.py is about skipping |
| 3068 |  Syringe: do NOT refuse targets; knocked out = asleep (ragdoll | DONE | 9c17112 Syringe sleep TargetPolicy=2; test_syringe_sleep.py |
| 3071 |  Trophy: kill a guard and grab his weapon midair. | DONE | a41db43 midair_trophy; test_midair_trophy.py |
| 3074 |  Tzun gets the owner's golden Deagle (source art) in gameplay  | DONE | 1dfc49e tzun_golden_deagle (default off); test_tzun_golden_deagle.py |
| 3075 |  Lean-shooting through walls: 47's arm sticks through a wall ( | DONE | 0c3d337 Lean stage 2: no leaning into walls |
| 3080 |  Edge case: quick-item number icons stay on screen over the la | DONE | 7152879 quick-item squares hidden while laptop up (not testable headless) |
| 3082 |  Crash log system for playtests: on a game crash write module+ | DONE | 3b80a3f playtest crash report Feedback/crash_<time>.txt; test_crash_report.py |
| 3087 |  Bodies the player killed are GONE after a load: they must be  | DONE | 7557542, 7dcb254, 1f9710a dead bodies stay after load; test_saves_special_bodies.py |
| 3093 |  Health HUD stays enabled in auto-hide mode (health shows and  | DONE | 844eade HUD auto-hide mode deleted for good (item moot) |
| 3096 |  The suspicion mechanic is buggy / too easy to (text cut off). | DONE | 0e707a6 suspicion bar + warning triangle; test_suspicion.py |
| 3103 |  Full sound effects for the Derringer. | DONE | 886b64d derringer_sounds, 7099b0a |
| 3109 |  ALT-TAB: 'still having issues with not being able to mouse ba | DONE | 2798243, 4d0befe, 2c0486f; test_alttab_focus.py, test_alttab_menu.py |
| 3142 |  BANANA CHEAT (owner): a cheat that swaps every Beretta in the | DONE | c6a5461 banana cheat; test_banana_cheat.py |
| 3173 |  Console spam: 7448 x "ZGeom.cpp:3386 Warning: unable to locat | DONE | ab48528 cooldown no longer zeroes engaged target (7448x object 0 spam) |
| 3194 |  C5_1 (owner, playtest 040): after "Dr. Kolback's office is up | DONE | 4f197c0, 77be1f1 C5_1 orderly line 4G plays out; owner to confirm |
| 80 |  Shop / menus: use the owner's Silverballer models in the menu | PARTLY | 0817c94, a22c305 owner Silverballer in shop preview (SD); test_silverballer_sd_model.py; check other menus/previews |
| 91 |  Waiters frozen mid-walk during their conversation (snapshot 0 | PARTLY | e1e89b4 idle waiters placement cancels walk (saves context); standing-idle blend not found |
| 115 |  Flickering tree leaves outside the restaurant (C1_4). | PARTLY | 3d19457, 983b369 alpha-to-coverage: flicker ~128 -> ~6 px/frame |
| 120 |  Head follow, one more pass (F12 007-009): range is better and | PARTLY | 8ed53f2 head follow (neck limit 60, eased); test_pickup_head_follow.py; owner pass pending |
| 123 |  Movement animations: complaints from 020/021 still stand (ver | PARTLY | 646e894, 800065d walk-compare research; d7f6d12 CrouchSteps (off); no full fix |
| 145 |  Remove steady turn. Locked camera: chest + legs stay still, t | PARTLY | 8ed53f2 head follow replaces steady turn partly; 'remove steady turn' not confirmed |
| 153 |  Crouch walk: diagonals loop smoother but one foot points down | PARTLY | d7f6d12 CrouchSteps (default off), test_crouch_pose fails; 421bb37 notes |
| 181 |  Assistive HUD option (master toggle + each sub-feature): key/ | PARTLY | 3995108 GlyphStyle + procedural button pictures on controller page; 0ad4d89 spec; no master assistive toggle |
| 199 |  (movement) lower the angle before the body follows; same head | PARTLY | 8ed53f2 head follow tuning; gun-out gaze not confirmed |
| 204 |  BUY MENU (new lane, queued): add Silverballer + silenced Silv | PARTLY | 717ca89 new_silverballers (default off), 0817c94, a22c305; test_silverballer_sd_model.py |
| 216 |  Recoil: each shot kicks the camera up and a little sideways ( | PARTLY | c6befd1 first-person recoil (off), 2c0486f third-person; test_recoil.py; sideways kick / difficulty not found |
| 249 |  Laptop text streaks: better but thin vertical lines remain be | PARTLY | 4577dbc FontNearest, 6e40106 research notes; item says thin lines remain |
| 279 |  Died with a knife in hand; after the respawn the knife was go | PARTLY | 7557542, 7dcb254 held item restored after load; knife-after-death-respawn not explicitly tested |
| 326 |  **Text overlap in the mod's UI**: find and fix every overlap  | PARTLY | 9850e29 options pages stop above stock menu; test_menu_overlap.py |
| 327 |  **Convert all mod menu UI to native in-game objects**, page b | PARTLY | d64f6b5, 9850e29 native key rows / options; not all menus |
| 331 |  Crash on the FIRST launch of every new playtest (owner suspec | PARTLY | 1a101f1 plugins wait for loader, 2a2dce0 test_first_launch.py, 94d71f7 WER dump |
| 357 |  Intro cutscenes with the v3 pack: restore the original EIDOS  | PARTLY | 61ed928, 60e50d6 intro 2D effect textures skip forced filtering |
| 364 |  Dark horizontal bands stacked across the whole screen, moving | PARTLY | 52e57d1, f47592f AO bands fixed; other banding not confirmed |
| 366 |  Options menus still overlap each other and get so tall they o | PARTLY | 9850e29 options pages stop above stock menu |
| 379 |  C1_4: a few civilians walking the streets outside (reuse the  | PARTLY | 4f21d2e, ba96f06 street_civilians WIP, default no |
| 388 |  Clean up "Playtest NNN - what to test.txt"; list exactly what | PARTLY | e67c583 curated 'what to test' txt via make_playtest; list policy ongoing |
| 411 |  test_suspicion easy / pro: 'first rise <= 0.6 s' flips under  | PARTLY | dcca06e first-rise limit 1.2 s; item still about load flake |
| 425 |  test_hud_toggle + test_door_guard: pass alone, fail under shi | PARTLY | 2b75612 hud-toggle fix (26562ea says fixed alone); door_guard load flake remains |
| 442 |  **Bands across the screen after 16 -> 24 bit depth** (graphic | PARTLY | 52e57d1 AO bands, 27513f7 BetterDepth (default off) |
| 445 |  **Smoother characters** (graphics, owner 2026-12-05): 47's fa | PARTLY | 6ca99ce, cc75652 CharLight=3, 5b99f12 smooth_head; test_smooth_head.py |
| 449 |  **C0_1 keeps saves** (owner decision): fix the F9 stall; add  | PARTLY | 434bcda, 3f98370 C0_1 soft load (F9 stall fixed); 81df0fc checkpoint plan only |
| 463 |  **47's combat one-liners**: AllLevels/Hitman OnelineFight 1H- | PARTLY | rr_hitman_oneliners exists (3eb4697, 9979b9c); 3235191 one-liners off; test_hitman_oneliners failing |
| 465 |  **Attract-mode demo player**: HitmanDlc has DemoMode / PlayDe | PARTLY | 7bd6e30 attract_demos wiring |
| 482 |  Profiles + leaderboards + time trophies (spec asked from Anti | PARTLY | 8053c98, f8bcbe1 meta progression 1-2 (SA/BA markers); no leaderboards |
| 483 |  Controller key mapping (rebinding + glyphs) and, as a stretch | PARTLY | cf9b515 default mapping, 3995108 glyphs, 891f8a8 RE notes; no rebinding/wheel |
| 487 |  Weekly physical backup to the external drive: reminder set up | PARTLY | 543ee40 weekly_backup_folder.py; scheduler task not verifiable |
| 490 |  Owner ideas inbox: `IDEAS INBOX.txt` in the C47 folder; Claud | PARTLY | 6baac57, eec2dbf inbox file + sorting; standing process item |
| 493 |  **First person: switch to third person during the pickup anim | PARTLY | 661bc0b third-person camera during pickup, 4e251e3; ladders not confirmed |
| 1069 |  **Full save system (owner after playtest 005, 2026-12-01; bra | PARTLY | f2901ee, 1f9710a, 7557542, 12d2701 saves system; whole-spec not confirmed |
| 1598 |  Higher-resolution HUD elements, especially the laptop briefin | PARTLY | 3c7fc02 hi-res laptop previews, f0db075 |
| 1901 |  **Input actions + controller support (planned, asked 2026-11- | PARTLY | cf9b515, 3995108, 55d5768 controller; not full action system |
| 2027 |  **In-mission save / load (asked 2026-11-29; BACK BURNER)**: t | PARTLY | F5/F9 saves exist (saves series, 3f98370); supersedes this back-burner item |
| 2338 |  C1_4 render distance: gameplay camera far clip is 40 m (`NewF | PARTLY | 1336bf9, c5fc382 DrawDistance; test_draw_distance.py |
| 2355 |  Turning jitter -> `steady_turn` (position sway fixed; head ro | PARTLY | 8ed53f2 head follow |
| 2418 |  "Make the sea wider than a puddle" (C1_4): the sea is one pla | PARTLY | d7d7114 wide_sea switch, 29e0b5d note; not seen in game at commit time |
| 2517 |  **Display modes** (later goal): "Sharp" = full resolution, Hi | PARTLY | e54a49d settings window with display mode |
| 2554 |  Silverballer as a separate shop item instead of a replacement | PARTLY | 717ca89 new_silverballers (default off) |
| 2693 |  Ship test debt 018 (2026-12-07): test_options_pad NEW fail al | PARTLY | 8eea81e, 31ae4a6 test_options_pad fixed; 72a51b3, 9c44590 throw_any; rest unmatched |
| 2694 |  Gun storage after a load (owner 2026-12-07): secure_gun.rs ig | PARTLY | 312c027 Secure off, f0142b9, 534d1f4 secure_gun fixes |
| 2700 |  **Mission statistics, ratings and the economy (asked 2026-11- | PARTLY | 8053c98, f8bcbe1, f2901ee, fac7176 progress and stats; economy not found |
| 2734 |  **First-person mode (asked 2026-11-29)**: walk around and sho | PARTLY | 69168a8, b617f91, 661bc0b first person built; item scope broad |
| 3026 |  Save/load must roll EVERYTHING back (C4_1: progress talking t | PARTLY | 12d2701 int members restored, 7557542, 1f9710a rollback; Lei Ling/Madam scene not confirmed |
| 3029 |  Alt-tab to the game: blue loading wheel cursor, nothing click | PARTLY | 2798243, c7973a1 Alt-Tab focus fixes |
| 3032 |  Load must be seamless: no menuing through the laptop screens  | PARTLY | b73d4d1, 5c22704, 053bc12 load curtain / splash |
| 3036 |  Fire mode: no HUD text (it popped up on the laptop in C4_3);  | PARTLY | c9a799e fire mode label above weapon box, 0e13249 click |
| 3048 |  Crouch-walk animation broken: fine until the back right leg g | PARTLY | d7f6d12 CrouchSteps (off) |
| 3052 |  C1_2: bomb-placing cutscene not skippable; can 47 be detected | PARTLY | f375304 bomb cutscene prompt + detonator grip (playtest 007); skippability not confirmed |
| 3057 |  Esc-to-skip cutscene: no 'Press Esc to skip' tooltip on the f | PARTLY | 529ba9e 'Esc to skip' prompt; test_skip_prompt.py; first-press / bottom-left not confirmed |
| 3059 |  Rotterdam harbour levels: items and bodies stop at the water  | PARTLY | 1b24eae, 49725d9, 3fbceff water_splash / weapons sink; test_weapons_sink.py; bodies not confirmed |
| 3069 |  Blood Money coin: infinite coins, throw to distract guards (g | PARTLY | 9c17112, 72442b8 coin feature (off); test_coin.py |
| 3078 |  Steady-turn script is robotic (47 turns on a dime): use the C | PARTLY | 8ed53f2 head follow |
| 3091 |  The mod's options pages clash with the original menu style: u | PARTLY | 9850e29 ui-native |
| 3097 |  REMOVE the patrol-guard mechanic (guards on edge when the lea | PARTLY | 0e707a6 meter bar bottom left; patrol_checkin removal not confirmed |
| 3099 |  First person is jacked up and jittery: it felt much better 2- | PARTLY | 69168a8 eye rides on 47 (jitter); bisect not confirmed |
| 3102 |  Unconscious bodies should make sleeping sounds (take them fro | PARTLY | 886b64d sleep_sounds (default off) |
| 3110 |  Upscale ALL textures with Real-ESRGAN (approved download at J | PARTLY | dddfbe6 Real-ESRGAN pipeline + pack (v2 pack test); full coverage not confirmed |
| 3112 |  Higher-polygon-count CHARACTER MODELS: smooth_head (2 levels) | PARTLY | 5b99f12, 4e25e1e smooth_head; bodies not done |
| 3176 |  Guards step through trees: tree collision for characters (C4_ | PARTLY | 3ea3ec3, 09e8c21 npc_collision (default off, on for 039); trees not specifically |
| 3177 |  (PROTOTYPE merged 3ea3ec3: switch npc_collision, default off; | PARTLY | 3ea3ec3, 09e8c21 npc_collision; test_npc_collision.py; needs playtest |
| 3179 |  Run-stop-run jitter: hunters stop at every path node; chain n | PARTLY | 5cd2a01, ac82431, 3eb77b1; test_hunt_move.py; path-wait left |
| 3181 |  Hunters seem to know 47's exact position (005/006): check the | PARTLY | a429353 hunt_ai last known position; bf8ac9d levelmap tool |
| 3192 |  Dual pistols: reloading must reload both. OWNER (2026-12-19): | PARTLY | dd4df16, d217f1c, 547adce; test_dual_reload.py; needs eyes in playtest |
| 9 |  test_cinematic_cursor fails in the ship batch twice (038, 038 | OPEN | only diagnosis (7d48d87, dc0dc3d: not the crash catcher); no fix |
| 57 |  (2026-12-17 helper: NOT reproduced headless with max graphics | OPEN | 174f81d notes: not reproduced; no guard added |
| 90 |  Can't drop the flyer. | OPEN | no commit on dropping the flyer |
| 94 |  Stun gun: 47 only holds his arm out; see how Contracts does i | OPEN | no stun gun animation commit |
| 147 |  F3 unlocked camera = camera-relative movement: A/D turn 47's  | OPEN | no commit for camera-relative F3 movement |
| 149 |  Zoomed-out camera looking up peeks through the floor on some  | OPEN | no commit |
| 150 |  Foot placement (F12 001-008): feet bias to stay together, one | OPEN | walk-compare research only (800065d); no fix |
| 160 |  LATER, WITH THE OWNER (go through it together, not now): the  | OPEN | c144dd1 'review with owner later' |
| 173 |  OWNER PICKED (2026-12-10): SA stats font = New Rocker (A2 hud | OPEN | fb5cf56 only picked New Rocker in FIXES; no font implemented |
| 175 |  SA stats text italic + font options with pizzazz (bring the o | OPEN | 0bb7349 proposal write-up only; no font implemented |
| 184 |  Context menu redesign (talk it through + iterate): all intera | OPEN | 55d5768 only D-pad arrows beside menu; no redesign |
| 201 |  (movement, later) first person: drawing a weapon is instant;  | OPEN | no commit |
| 213 |  ASSISTED MODE (new, queued; for less experienced players, all | OPEN | no commit |
| 220 |  WISHLIST: aim down sights in first person. | OPEN | no commit |
| 241 |  Periodic cleanup / review pass of scripts and code: no bloat, | OPEN | process item, no commit |
| 248 |  SAVES, load_diff_091522: 18 guards were 5.5-9 m from their sa | OPEN | 673d0bd only the load_diff report tool; no fix |
| 250 |  HUD font: stray pixels in "%" and a vertical line in the "A"  | OPEN | no commit on stray pixels in HUD font |
| 319 |  Backburner: **garrote then E on a body carrying a weapon**: t | OPEN | c9c6d30 moved to backburner |
| 334 |  Knife kills on IDLE guards don't reach being.sdl's instant-de | OPEN | no commit |
| 340 |  Letter streaks still there (laptop briefing text too); FontNe | OPEN | 4577dbc FontNearest did not fix (per item) |
| 341 |  Smoother transition when distant objects load in (snapshots 0 | OPEN | only research notes (6e40106) |
| 342 |  Restaurant entrance dirt and shrubs still low-res; better til | OPEN | no commit |
| 343 |  Long blue curtains with yellow text are translucent now: make | OPEN | no commit |
| 348 |  Spent casing decals live 4x longer. | OPEN | c52a081 lead only |
| 358 |  Upscaled in-game text (signs etc.) looks off. | OPEN | no commit |
| 359 |  Menu/cutscene font streaks: letters such as A have a thin ver | OPEN | 6e40106 research only; 4577dbc FontNearest did not fix |
| 360 |  Tiling: textures don't repeat seamlessly (dirt is the worst,  | OPEN | no commit |
| 361 |  Consistency: one object = one method. The street uses Real-ES | OPEN | no commit |
| 367 |  Convert ALL new HUD to native game objects (Z-objects), not o | OPEN | only menus/keys native (d64f6b5); not all HUD |
| 376 |  Shooting a guard's gun or hand/arm makes him drop the weapon; | OPEN | 4df10bb research and port plan only |
| 377 |  Knife swing: 47 can move slowly and re-aim the swing to the m | OPEN | no commit |
| 383 |  47's damage decal sometimes looks like a wood bullet-hole dec | OPEN | no commit |
| 384 |  The female guard (013, the one who shot at 47) has a pistol w | OPEN | no commit |
| 409 |  test_throw_secure_c1_4: SKIPs while [Throw] Secure ships off  | OPEN | d9307a5 test skips by design; Secure off |
| 414 |  **OWNER: Windows Defender quarantines c47gfx** (2026-12-14 15 | OPEN | f4f1f64 checks only; Defender is external |
| 427 |  test_hitman_oneliners: fails alone since every test game is m | OPEN | 3f9208d cause; no commit that reads the speech call |
| 455 |  **Voiced conversations no script plays** (easy .sdl restores, | OPEN | no commit |
| 461 |  **C1_4 basement password scene**: BasementGuard Password / No | OPEN | no commit |
| 467 |  **Unused music** Music/Romania/Mellow Fighting.sgt (death jin | OPEN | 99677b2 findings only |
| 468 |  **Flashbacks**: 9 loose flashback voice files (Boris, Hong x2 | OPEN | no commit |
| 470 |  **Leftovers to inspect (Low-Med)**: OLD_CutSequenceList_02-04 | OPEN | no commit |
| 481 |  First launch of the mod: set the resolution from the user's c | OPEN | no commit (settings window e54a49d has resolution but no desktop auto-detect confirmed) |
| 485 |  Co-op as Agent 48 / split screen (BACK BURNER; see tasks/OTHE | OPEN | back burner |
| 486 |  Research: leftovers / cut levels in any Glacier 1 game (Claud | OPEN | no commit |
| 488 |  YouTube video: track estimated water + watts, and people / hu | OPEN | no commit |
| 1595 |  BACK BURNER: zoom + pan the gun preview in the buy screen. No | OPEN | no commit |
| 2337 |  C1_4 "Change Tzun voice preset": it's his `SoundSet` property | OPEN | question to owner, no commit |
| 2364 |  Fixed holes in Find Uwa - which level / where (C4_x)? Not in  | OPEN | question, no commit |
| 2365 |  Fix guards yelling at you in Pablo's drug den - which level ( | OPEN | question, no commit |
| 2366 |  Make Bomb Illegal item / bomb remote crash - see "Balance" be | OPEN | no commit |
| 2433 |  "Lower rooftop railings for better sniping" (C1_1): possible  | OPEN | no commit |
| 2436 |  Tribe chief's crown / earrings (C4_1): he is one skinned mesh | OPEN | df31d9a findings + photo rig only |
| 2445 |  Not started yet: lower C1_1 rooftop railings; Diana explainin | OPEN | no commit |
| 2547 |  **Retro mode needs your choice**: the stock GOG install rende | OPEN | no commit |
| 2551 |  Optional: the swirl could be shrunk more / moved; try `c47_me | OPEN | no commit |
| 2673 |  "Make bomb/suit illegal": legality is decided in engine code  | OPEN | no commit |
| 2676 |  Your CONTRACTS.xlsx task "Fix crash by freezing player when p | OPEN | no commit |
| 2713 |  **C2_2 gate: show the "follow a guard through" trick (asked 2 | OPEN | no commit |
| 2867 |  Enforcers in every level? (question for you) Guard.sdl alread | OPEN | question to owner |
| 3035 |  C1_2: with the car bomb held, Q (holster) only re-highlights  | OPEN | no commit |
| 3042 |  C1_2 SA criteria: all Blue Lotus guards must be killed to pas | OPEN | no commit |
| 3054 |  EAX reverb (Hardware + EAX, Lee Hong basement): a little too  | OPEN | ea6e043 test opt-in only |
| 3072 |  Bonus jungle mission: super foggy, very short draw distance,  | OPEN | fda658e feasibility note only |
| 3073 |  (back burner) wall health cabinet pickups in a few spots of l | OPEN | no commit |
| 3092 |  Esc mid-mission: the menu is blank. | OPEN | no commit |
| 3100 |  Walking looks janky when zoomed out: 47's foot placement. | OPEN | no commit |
| 3111 |  Feature: take the AMMO out of a gun by right-clicking on it ( | OPEN | no commit |
| 3113 |  NEW MECHANIC (owner): being INVISIBLE IN SHADOWS with a built | OPEN | 865ea50 idea note only |
| 3127 |  GRAPHICS / COMBAT: blood splatter on walls (decals behind a h | OPEN | 17b8ac4 RE only |
| 3180 |  Guards run BACKWARDS (snapshots 006/007), and a squad runs wi | OPEN | not reproduced; no fix |
| 3182 |  After 47 shoots their friends, guards look at nothing for a w | OPEN | no commit |
| 3183 |  A guard running for backup does not fight when 47 stands righ | OPEN | no commit |
| 3197 |  Blood on the dangling part of 47's jungle bandana (snapshot 0 | OPEN | no commit |
| 3198 |  C5_1 operating theatre texture low-res and repeating (snapsho | OPEN | no commit |
| 3200 |  Session ended "game crashed" at 18:20:24 (uptime 30:56) right | OPEN | no commit |
| 50 |  Mercers LCD purple pixels: not visible in the compressed Wind | UNCLEAR | fd1aeb8 probe_laptop_purple: 0 purple px either way; no fix |
| 155 |  Take clothes skippable by movement again (fixed before; regre | UNCLEAR | c3bc873 (007) fixed earlier; regression not addressed; test_disguise_noskip.py exists |
| 156 |  Take clothes shortcut T no longer works. | UNCLEAR | 8e23d7e lead only (shoulder view leaves context menu empty); 47d8c47 older review fix |
| 189 |  Laptop: purple pixels bleed through the black fade at the edg | UNCLEAR | fd1aeb8 0 purple px; no fix |
| 202 |  (saves) C1_4: after a quicksave load outside the restaurant,  | UNCLEAR | e1e89b4 waiters placement cancel; no commit named for chef/waiter walkout after load |
| 291 |  CRASH in C1_4 at game time 742.9 s (crash_203236.txt): access | UNCLEAR | 5fe8604 crash findings (OptionsScreen +0x9f710); 948aadf/46e58f6 resolution crash fix is related |
| 372 |  Skew/distortion when looking straight down and then turning l | UNCLEAR | b617f91 first-person look limits (60 down); third-person pitch skew not confirmed |
| 386 |  After loading a save (many guards killed), several Uzis were  | UNCLEAR | 77f1602 Uzi duplication not reproduced (test_saves_uzis) |
| 418 |  Still failing after the 029 triage: test_body_blame (blame lo | UNCLEAR | fdcfcfa 029 triage; state per test not matched to commits |
| 428 |  Graphics tests msaa / stencil / texrep / textures_v2 failing  | UNCLEAR | no commit matched |
| 2363 |  Restored Death Sounds - which sounds (cut death screams? a le | UNCLEAR | e5a8ea3 death jingle; which sounds is unanswered |
| 2414 |  "Remove invisible walls around guard tower" (C1_4): the two C | UNCLEAR | a2c7fb9 invisible walls mapped; no removal commit for tower |
| 2918 |  **Frame rate** (note 2026-11-29: RenderOpenGL looks up wglSwa | UNCLEAR | 7efca9a, c7973a1 frame-rate related; no swap interval commit matched |
| 2933 |  **HUD messages from the plugins** (research 2026-11-29, would | UNCLEAR | 24ae3c4 deleted dead toasts; no plugin HUD message system matched |
| 3027 |  Loading a save after killing just Lei Ling crashed the game.  | UNCLEAR | no commit tied to the Lei Ling load crash |
| 3053 |  C4_3: drug lord's battle taunts should play in gameplay, not  | UNCLEAR | f375304 / e5a8ea3 dialogue; taunt in gameplay not confirmed |
| 3086 |  Brothel: talked to Madam, Lei Ling led 47 to her room, saved  | UNCLEAR | 12d2701 saves rollback; frozen patrol after load not confirmed |
| 3088 |  After a load 47 keeps trying to drop an Uzi (giveall used ear | UNCLEAR | 77f1602 not reproduced |
