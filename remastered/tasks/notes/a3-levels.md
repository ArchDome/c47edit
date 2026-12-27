# a3-levels: do the C1 / C2 level patches do what the owner asked? (2026-12-24, read-only review)

Scope: Hong Kong (C1_1..C1_4) and Rotterdam (C2_1, C2_2). Each owner request (tasks/FIXES.md, the playtest
checklists, tasks/QUEUE.md owner items and the notes they point to) was compared with what the `tools/rr_*.py` patch
and its `tools/build_mod.py` wiring actually do. This is about **meaning**, not broken references (another helper
checks those). No code changed; nothing was run in the game. The only checks run were two read-only scripts that read
the clean level zips. They are in tools/test-results/a3-levels/, which git ignores.

FIXES.md line numbers are as of this branch (5e5e1d9c). They move when FIXES.md is edited, so each row also quotes a few words.
"certain" = the code says so; "likely" = the code reads that way but a game run should confirm; "unsure" = a judgement call
or needs the owner.

## Summary of the main findings
1. **C1_2 Silent Assassin: the limo driver is a rating target, but the owner says he is not one** (tools/rating_targets.py:26). Likely.
2. **C1_2 bomb-placing cut scene: the owner asked for it to be skippable. It is still not skippable.** f375304 only hid the
   "Esc to skip" prompt. FIXES:3059 is marked done. Likely.
3. **C2_1 haze "make it black": no patch changes anything for a default install.** fog_colours writes C2_1's stock value
   (0,0,0), and c47gfx's hazeblack only works with DepthHaze=1, which is off by default. FIXES:102 is marked done. Likely.
4. **C1_4 Agent Smith: guards stop shooting at him once he reaches the front steps.** The owner asked for "shoot on sight"
   along the whole escape. After that point, the guards near him may also keep re-entering the empty shoot state. Likely.
5. **C1_4 enforcers are about 4x slower than promised.** The checklist says a hint after ~1.5 s and an attack after ~5 s;
   the test measured 10.9 s and 21.1 s. Likely.
6. **C1_4 "bathroom guard lets a bodyguard disguise through": no patch.** The restaurant-side brothel door guards
   (C1_4_HallRoomFlyerGuard) are untouched. Likely.
7. **C2_1/C2_2 dogs:** the owner asked for 47's "Easy there" when a dog notices him. The patch plays a line only
   when a dog bites, half of the time. Likely.
8. **C2_1 Ivan: the "!!" typo fix adds a new way to fail the mission** (he sees a body, then drives off, so no tracker).
   That goes beyond restoring the cut lines and has no owner OK on record. Unsure, so ask the owner.

## C1_1 (Hong Kong: Kowloon Triad Gang War)
| request (FIXES line / date) | what the patch does (file:line) | differs how | sure? | suggested fix |
|---|---|---|---|---|
| Cut content: 47's mission-start line (FIXES:460-462 list, 12-02; features.ini intro_lines) | rr_intro_lines.py:18: C1_1 only, Pedestrian.sdl hosts 1H 2 s in | The C1_1 part matches. But features.ini:162-163 and build_mod.py:678 still say "C1_1 / C4_1", and the docstring (rr_intro_lines.py:1,9) still names a C4_1 host. C4_1 was removed on 12-17 (FIXES:25-26) because its stock script already plays the line. | certain (text only) | Change the features.ini / build_mod / docstring text to "C1_1" (the installer shows the ini text to players) |
| 47 grunts when hit (QUEUE Q36, owner 041) | rr_extra_sounds.py:211-277 apply_hero copies C1_2's whole "Hitman" sound set and links 47 to it | It also brings Body_Drag / Clothes_1/2 / Hitman_Die. Those were silent in this level before, so this is more than "pain", but it matches the other levels' stock. | certain | Nothing to fix (say so in the changelog) |
| Lower rooftop railings (FIXES:2436) | none | Waiting for the owner's rooftop | - | Owner answer |

## C1_2 (Hong Kong: Ambush at the Wang Fou Restaurant)
| request | what the patch does | differs how | sure? | suggested fix |
|---|---|---|---|---|
| "C1_2 SA criteria: all Blue Lotus guards must be killed ..., the trick is sedating the limo driver (not a target)" (FIXES:3049, playtest 007) | tools/rating_targets.py:26 `"C1_2": ["BlueLotus", "LimoDriver"]`: killing the driver is a target kill and never costs SA. The docstring (:11) also says "(and the limo driver)". | The owner calls the driver "not a target" and sedation the way to keep SA. With him in the table, killing him is free and the "trick" is unnecessary. | likely | Drop "LimoDriver" from C1_2's list, or ask the owner whether killing the driver may cost SA |
| "bomb-placing cutscene not skippable; can 47 be detected during it?" (FIXES:3059, marked done f375304) | No level patch. plugins/c47menu/src/skip_hint.rs:111 only stops the "Esc to skip" prompt in must-finish sequences (C1_2 PlaceBomb / CarArrival). rr_skip_cutscene.py only changes C1_4 lists. | The cut scene is still not skippable, and "detected during it?" has no answer. "Done" is only true for the prompt. | likely | Ask the owner whether skipping is wanted. If yes, give rr_skip_cutscene a C1_2 PlaceBomb entry (MustFinish 0) and a test that the car bomb still goes off. Leave the FIXES item open until then. |
| Detonator clips into 47's leg (same line) | rr_detonator_grip.py:10-13, 66-79: turns the model to lie along the grip, wired at build_mod.py:355 | Matches. The docstring says "not seen in game yet". | unsure (unseen) | One screenshot in the next playtest |
| SWAT radio in a C1_2 fight (QUEUE Q37, owner 041) | rr_extra_sounds.py:302-311 sets BCSound 0 on non-C5 arbiters whose sound is a SWAT / walkie wave | Matches. Note: the switch `no_swat_radio` is not in mod/features.ini, so it is always on and the installer cannot list it (on() defaults to True). | certain (minor) | Add `no_swat_radio = yes` with a comment, or say in build_mod that it is deliberately always on |
| Car bomb: Q only re-highlights the bomb (FIXES:3042) | none (plugin side) | open | - | - |

## C1_3 (Hong Kong: Massacre at Cheung Chau Club)
| request | what the patch does | differs how | sure? | suggested fix |
|---|---|---|---|---|
| Kitchen knife disappears on holster (FIXES:3126) | rr_inventory_rows.py (every level): every weapon gets an item-menu row | Matches | certain | - |
| Toilet key droppable (FIXES:2390, [?]) | none needed (it already drops) | Waiting for the owner | - | - |
No other C1_3-only patch. The C1_3 patdown is only the donor for C1_4's (rr_patdown.py). Patdown proposal 5 for the C1_3 front door (FIXES:731) was never asked for.

## C1_4 (Hong Kong: The Lee Hong Assassination)
| request | what the patch does | differs how | sure? | suggested fix |
|---|---|---|---|---|
| Agent Smith escape: "Guards who see him shoot on sight, the last one mutters 'not again!'" (FIXES:1224-1226, playtest 004), then "the 'damn you' line ... as soon as he runs out of the main entrance" (FIXES:3058, playtest 007) | rr_smith_escape.py:50-52 sets RR_SmithOut on the front steps. rr_trespass.py:177 ends the shooting loop once RR_SmithOut != 0 | The 007 change moved the curse earlier, as asked, but also **ended all shooting** at the front steps. On the street (the last ~60 m) no guard shoots at him any more. The owner asked only to move the line. | likely | Keep RR_SmithOut for the curse only; shoot while RR_SmithRef is set and he is within 25 m |
| (same) | rr_trespass.py:98-116 RRSmithNear handler: re-enters RRShootSmith whenever `!bRRSmithShooting` | After RR_SmithOut, a guard near Smith (20 m, line of sight) re-enters RRShootSmith up to 4 times a second. The loop is skipped each time, but StopPath / DrawWeapon / GoToGuardPoint still run, so he twitches with his gun out. | likely (static read) | Also require `Com.GetSceneInt("RR_SmithOut") == 0` in the handler, or keep bRRSmithShooting set until Smith is gone |
| Enforcers: "HUD hint after ~1.5 s, then they attack (~5 s)" (FIXES:1994-1999; PLAYTEST CHECKLIST.txt:331-333 tells the owner the same) | rr_enforcers.py:48-64: the first check only arms (bRRNear), then adds the time since the last check, at most 3 s a check, and checks only at the top of each idle animation round | The numbers count sparse checks, not seconds. The test measured a hint at 10.9 s and "spotted" at 21.1 s (FIXES:1999), so the owner is told 1.5 s / 5 s but gets roughly 11 s / 21 s. | likely | Count wall time from the first sighting (start the clock at arming), or poll more often; else change the checklist text |
| Kitchen back-exit doors never locked (FIXES:3112, playtest 009) | rr_kitchen_doors.py:13-15: Lei's ProtectDoor sends no ProtectStart | Behaviour matches "never locked". But the docstring (:4-7) and features.ini:119 say the doors were locked "while the goodbye cut sequence plays". In the clean C1_4_Lei.sdl they are locked from her StartingPoint (level start) until her ladder cut scene ends. So the patch opens the backyard from the start, which is what the owner asked, but the text misleads. Her separate `refDoorOutside` (backyard door, ForceLock 1 at start, 0 in DialogInRoom) is not touched. | certain (text); unsure (which doors the owner meant) | Fix the text. Ask the owner whether the backyard door (refDoorOutside) counts as a "kitchen back exit" |
| Tzun walks inside a pillar at dinner (FIXES:1696-1707, playtest 003) | rr_dinner_paths.py:47-49, 63: three waypoints, each "within 1 m or 40 s" | Matches. The docstring (:37-38) says "two points ... or after 40 s", but there are 3 legs with 40 s each, so a blocked path can delay dinner by up to 2 min, not 40 s. | certain (text) | Fix the docstring, or one 40 s budget for all legs |
| Door guards' "leave immediately" gets teeth (FIXES:1812-1823) | rr_door_guard.py STATE: final warning at the door or after 6 s, attack 5 s later, back in within 120 s = attack | Matches the numbers asked | certain | - |
| Tzun warnings (FIXES:2243-2257) | mod/assets/scripts/C1_4_Zun.sdl: 4 m / 7 s suspicion, 2 s info, 3 m at dinner unless waiter, 3rd warning attacks | Matches | certain | - |
| Poison cut sequence plays mute (FIXES:463) | build_mod.py:514 (Tzun part) and :674 (the guard who speaks also needs guard_small_talk + BIG_SCRIPTS). rr_poison_cut.py:16-21: an idle guard plays Lee's and Tzun's lines, not positional | Works as designed, but only when some guard runs an idle/patrol poll during the scene. With guard_small_talk off, or no idle guard (alarm), Tzun raises the flag and nobody speaks. features.ini:141 names only tzun_warnings as a need. | unsure | Mention guard_small_talk / script_size_limit in the features.ini comment, or let Tzun's own script ask the engine for any idle guard |
| Bodyguard disguise needs no invitation at the brothel (FIXES:528-529, "levels-2", playtest 006) | rr_patdown.py: only the street-door pimp (C1_4_Pimp.sdl) waves a disguise through | The owner's "bathroom guard (by the restrooms sign)" is a restaurant-side brothel door guard. Those are C1_4_HallRoomFlyerGuard (AsianBodyguardLobby1 / Corridor1); FIXES:706-707 says "not changed". The clean script only checks the invitation. | likely | Give HallRoomFlyerGuard.WarnHitman the same HeroDressedUp check as the pimp (BodyGuard / RedDragon outfit -> DialogFriendly path), plus a test |
| Brothel patdown, owner's design: "takes every gun and melee weapon, the fibre wire is never found" (FIXES:676-679) | rr_patdown.py:40 also takes SuitcaseSniper | Slightly more than asked (the sniper case). Sensible, but not in the design. | certain (minor) | Mention it in the checklist, or ask |
| Sea reaches the horizon (FIXES:56, playtest 031) | rr_wide_sea.py: 3 open edges +400 m, UVs re-projected | Matches. Only seen headless from the pier (FIXES:3220). | unsure (unseen) | Owner check from the seafront |
| Tzun's golden Deagle (FIXES:3081) | features.ini tzun_golden_deagle = yes | Matches the request. FIXES:3081 still says "(default off)", which is stale. | certain (text) | Coordinator: refresh the FIXES note |
| Water / invisible walls: "keep the play area limited" (FIXES:1243-1246) | rr_water_walls.py:34-45 removes the seafront NoWalk_01-21 except 13/19/20 | 47 can now walk into the sea, but he drowns (c47menu Drown). "Limited" holds only while Drown=1. | unsure | Keep Drown on whenever water_walls is on (installer dependency) |
Waiting for the owner, not patch problems: Tzun voice preset (FIXES:2340), the garden spot where Lee Hong vanishes (2341), street civilians (382, switch off, WIP), basement password scene (464).

## C2_1 (Rotterdam: Plutonium Runs Loose)
| request | what the patch does | differs how | sure? | suggested fix |
|---|---|---|---|---|
| "Distant haze fades to grey/white but far objects are black: make this level's haze black" (FIXES:102, playtest 030; also FIXES:42) | rr_fog_colour.py:33 COLOURS {"C2_1": (0,0,0)}, which is the stock value (its own docstring :17-21), so apply() returns "" and changes nothing. c47gfx hazeblack (post.rs:114, 876) acts only with DepthHaze=1; build_mod.py:1296 ships DepthHaze=0 | For a default install no patch changes what the owner saw. The grey/white still has no known cause; the docstring suspects "*_OverrideBackCol" cut-scene cameras. Marked [~] done. | likely | Keep it open: owner check (owner-decisions-1224 Q32). If still grey, find where the grey comes from (cut-scene cameras / the widescreen fix's fog) before calling it done |
| Ivan's cut lines (FIXES:460, cut content) | rr_ivan.py:4-10: lines 2-5 restored. Line 5 also makes Ivan wait up to 30 s for the money case when 47 has none | The 30 s wait changes the deal's timing; stock took the level's case at once. Small. | certain | Mention it in the checklist |
| (none asked) | rr_ivan.py:11-15, 72-73, switch ivan_body_reaction (on): fixes the "!!" typo, so Ivan sees a dead Dutch gang member, calls the deal off and drives away (mission failed) | A **new fail condition** the shipped game never had. Not asked for in FIXES; only "restore lines" was. | unsure | Ask the owner. Until then consider ivan_body_reaction = no, or a HUD hint before he leaves |
| 47's lines to the dogs: "restore 47's cut reactions to the dogs ('Easy there') when a dog notices him" (FIXES:2728-2729, 11-30) | rr_dog_lines.py:5-7, 21-28: in GuardDog.sdl after OnBiteHitman (the dog lunges), 50 % chance, at most once every 20-40 s level-wide | The owner asked for "notices", the patch uses "bites", which is later. Half the bites are silent. | likely | Hook the dog's first sight of 47 (its spot / chase state) instead of the bite, keep the rate limit |
| Strip joint door patdown (FIXES:724, proposal 2) | none | Proposal only, never asked for | - | - |

## C2_2 (Rotterdam: Traditions of the Trade)
| request | what the patch does | differs how | sure? | suggested fix |
|---|---|---|---|---|
| Gate guards' "leave" line silent (QUEUE Q49, owner 041) | rr_gate_lines.py:117-127 (wired build_mod.py:550) + C2_2 Enemy.sdl added to rr_free_speech.TARGETS | Mostly matches. But (a) it changes DenyAccess for **every** C2_2 enemy, not only gate guards: the clean script's `rPiggyBacks` branch is the gate guard, the other branch (lines 2/4) is any guard keeping 47 out. (b) The 4 s gap uses one level-wide clock, RR_GateLineAt, so a warning at one gate silences a different gate for 4 s. The docstring says "his partner at the same gate". (c) `gate_lines` is not in mod/features.ini (always on). | unsure (minor) | Key the gap by gate (the guard's GuardPoint or rPiggyBacks pair). Add the switch to features.ini. Say in the docstring that non-gate guards are freed too. |
| "A ladder 47 can't climb" (FIXES:103, playtest 030) | rr_pier_ladder.py: copies T1Guide_Stairs_01 +9600 z | Checked read-only on the clean C2_2: PierPlatform6_00/_01 and Ladder6_00/_01 have identical rotations and differ only by +9600 z, so the copied guide sits the same 90 units in front of the second ladder. The data is right; the climb has never been seen (FIXES:3223). | certain (data) / unsure (in game) | Owner climbs it in the next playtest |
| 47 walks on water (FIXES:101) and "items and bodies stop at the water surface ... lower it so they fall through **and splash**" (FIXES:3066, playtest 007) | rr_water_walls.py:128-136 open_floor (wired build_mod.py:390): Background 0 on the harbour sheets; clear_water (:112) BlockSight 0 | Falling through matches; the **splash** the owner asked for is not built (features.ini:308 says so). FIXES:3066 is marked "done 1b24eae". | certain | Leave FIXES:3066 half-open ("no splash yet", tasks/notes/water-splash-eax.md) |
| Show the "follow a guard through the gate" trick (FIXES:2720, back burner) | none | Back burner, not started | - | - |
| Patrolling guard faces backwards after a load (FIXES:9) | plugin (saves.rs), not a level patch | - | - | - |

## Wiring in tools/build_mod.py (all levels above)
- Order of the C1_4 script patches is consistent: each one reads the previous one's output (`read` = swap first). Tzun:
  tzun_warnings (505) -> dinner_paths (511) -> poison_cut (514) -> free speech (563) -> poison guards (674).
  Lei: kitchen_doors (524) -> skip_lei (530). No two patches undo each other: each anchor is still there after the earlier patches.
- C2_2 Enemy.sdl: gate_lines (550) runs before free speech (559). Its new text keeps `switchState(DialogRun)`, so free
  speech still finds its anchor.
- Switches with no line in mod/features.ini (always on, invisible to the installer): `gate_lines`, `no_swat_radio`. Both
  defaults match what the owner asked.
- Hidden dependencies the ini does not name: poison_cut_voice also needs guard_small_talk + script_size_limit (build_mod.py:674);
  door_guard_teeth needs guard_escort (named, fine).
- Defaults vs requests: no switch defaults to the opposite of an owner request in C1/C2. Off on purpose: street_civilians
  (WIP), enforcers_all (owner question open), furniture_break / furniture_physics (experimental).

## Requests with no patch at all
- C1_2: make the bomb-placing cut scene skippable / say whether 47 can be seen during it (FIXES:3059; marked done).
- C1_4: bodyguard disguise gets through the restaurant-side brothel doors (the "bathroom guard", FIXES:528-529).
- C1_4: invisible walls round the guard towers (FIXES:2417, open; needs a ragdoll test).
- C2_1: the haze for a default install (FIXES:102; the patch is a no-op, see above).
- C2_2: splash when items / bodies fall in (FIXES:3066; marked done).
- C2_2: teach the gate trick (FIXES:2720, back burner).
- C1_1: Diana explaining the rules (FIXES:2448, "not started"); lower rooftop railings (2436, waiting for the owner).
- Cut content listed but not restored (owner decision 54 pending): C1_4 Lei/KilledMadame, Bartender/Brothel1, basement
  password scene.

## Not checked / needs a game run later
- Smith street behaviour after the front steps: tools/tests/test_smith_escape.py (watch for guards re-entering
  RRShootSmith after "RRSMITH out").
- Enforcer timing from first sight: tools/tests/test_enforcer.py (it prints the hint / spotted times).
- Detonator grip in hand, pier ladder climb, wide sea from the seafront: owner eyes in a playtest.
