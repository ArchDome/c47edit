# Owner decisions for Thursday 2026-12-24

One page of open questions only you can answer. Answer each with its number and a letter, e.g. "7b".
"Rec" is what Claude would do and why. "Src" is where the question came from. FIXES line numbers are as of
main c5c871f (they shift when FIXES.md is edited; the text after the number finds the item).
Already decided, so not asked here: HeadFollow (on since playtest 020), garrote drag (removed),
patrol check-in (removed), npc_collision on (you OK'd it 12-19), one save system.

## Top 5 (answer these first)
- **Q1 Off switches:** 48 features have a switch. Answering Q1-Q9 settles all of them in one sitting.
- **Q37 Windows Defender:** it deletes c47gfx. That breaks about 20 graphics tests, and players may hit it too.
- **Q14 Bomb and suit legality:** a gameplay rule. The C4_1 work waits on it.
- **Q23 Sneak by difficulty:** the next step of the movement lane.
- **Q8 Street civilians:** finish them or remove them. Either way the known-fail list gets shorter.

## Off switches (features.ini; full table in tasks/notes/offswitch-audit.md)
1. Keep these 12 ON by default: new_silverballers, dual_pistols, armory, recoil, knives, throw_any, elevator_body_ride, elevator_knife_exit, suspicion, noise_stance, char_light, texture_filter_all? a) yes b) name the ones to change. Rec: a. All are finished, tested and already in your playtest preset. Src: offswitch-audit.md "Groups".
2. Keep these 9 as player options, OFF by default: silverballer (classic vs Silverballer), enforcers_all, cheats, banana_cheat, weapon_wheel, lean, detection_tuning, playtest_debug, hd_textures? a) yes b) name changes. Rec: a. Each one is a real player choice, or needs files the player has to supply. Src: offswitch-audit.md "Groups".
3. Remove these 5 (code, switch, tests): bake_pistol_slides, derringer_python_shot, furniture_physics, smooth_head_2, squid_head? a) remove all b) keep some. Rec: a. Each is replaced by something newer, too realistic for the look, or a video joke. Src: offswitch-audit.md "Groups"; REVIEW_PLAN.md "Pruning list" (each removal needs your OK).
4. Suspicion extras as one set (alert_levels, notoriety, witness_reports, door_notice, profiles)? a) play one level with the suspicion preset, then keep all or drop all b) keep all now c) drop all now. Rec: a. They depend on each other, and you have never played them in the main preset. Src: offswitch-audit.md family 1.
5. Syringe and the unplayed extras (syringe, sleep_sounds, second_wind, midair_trophy)? a) turn them on in the next playtest preset, then keep or remove each b) keep syringe + sleep_sounds as an option, remove the other two c) remove all. Rec: a. Syringe alone is 40 files and 3 tests, so a removal should come after one look. Src: offswitch-audit.md family 2.
6. The never-heard ones (fight_music, hitman_pain_voice, eax_tuning, talk_anims)? a) one 15-minute listening session with all four on, then keep or remove b) remove all. Rec: a. All are built; only your ears can judge them. Src: offswitch-audit.md family 3.
7. Look and overlap: furniture_break, smooth_limbs, stencil_shadows, coin? a) keep furniture_break as an option and remove the other three b) try all four once c) remove all. Rec: a. Smooth limbs and stencil shadows push towards realism, and throw_any already covers the coin. Src: offswitch-audit.md family 5.
8. Street civilians in C1_4 (4 pedestrians; the jumping on blocked paths was fixed in 0a2f0613)? a) turn them on b) remove them. Rec: a. They make the street feel alive, and test_street_civilians passes. Src: features.ini street_civilians; PLAN_1224.md section 2; FIXES.md:382.
9. Takedown animations from Contracts (clips converted, installer step not done)? a) finish after the movement lane closes b) remove now. Rec: a. They fit "like the originals", and the Contracts-clip install path already works for walking. Src: offswitch-audit.md family 4 (contracts_walk is decided on the movement card instead).

## AI and guards
10. Enforcers in every level (a guard in your disguise's outfit sees through it within 4 m)? a) all same-outfit guards everywhere b) only officers, per a level list c) keep it as an off-by-default option d) remove. Rec: c. It makes C2, C4 and C5 much harder, so players should choose it. Src: FIXES.md:2874; features.ini enforcers_all.
11. Guard forgetting: since 12-21 an idle guard forgets you once his cooldown runs out, even if he sees you. A guard who is fighting you keeps you. Is that the rule you want? a) yes b) no guard forgets while he sees you c) every guard forgets after the cooldown. Rec: a. The guard you are fighting stays on you, and the log spam stays fixed. Src: FIXES.md:421; tasks/notes/nightly-1221-triage.md "body_blame: owner decision"; commit 049ef37.
12. NPC collision is on since playtest 039. Next step? a) keep it, and fix the gun muzzle poking through faces b) keep it as it is c) turn it off. Rec: a. Guards in pillars was your main complaint, and the muzzle bug is the known leftover. Src: FIXES.md:3184.
13. Only one guard answers a death scream (the others glance). Too forgiving? a) keep one b) two guards come for a scream c) everyone in range, like stock. Rec: a for now, and judge in 041. You asked for one investigator per sound. Src: board card dec-investigator; FIXES.md:92.
14. Bomb and suit legality: which suit in C4_1 should be illegal, and should a bomb in hand make guards hostile like a gun? a) the bomb counts as a weapon; name the suit b) the bomb only c) neither. Rec: a. A visible bomb that guards ignore breaks the stealth rules. Src: FIXES.md:2676 (and 2369).
15. C5_1 in your own suit: the suspicion bar should no longer rise there. Check in 041? a) fixed b) still rises (send an F12 snapshot). Rec: check it. The test can't prove the fix. Src: FIXES.md:3192.

## Saves
16. After a load, should a guard who had his gun drawn have it back in his hand? a) yes, for alerted guards b) no, holstered is fine. Rec: a. A load in the middle of a fight should not calm guards down; saves already keep alert state. Src: board card dec-guardgun.
17. The big "full save system" item: close it and keep two small leftovers (guard script values, saved timers)? a) yes b) keep it open as one item. Rec: a. Steps 1-5 are done and tested; the leftovers are small and separate. Src: fixes-triage-2.md line 1072.

## Movement and camera
18. Crouch walk: should 47's knee hover, as in the Contracts clip, or plant on the floor? a) Contracts (one shin on the floor) b) plant. Rec: a. Every Contracts crouch GIF keeps one shin down, and the step 2 fix already does that. Src: board card dec-kneel; walk-compare.md 4c.
19. Foot placement on stairs (FootStance, parked since 12-09, its test fails)? a) remove the switch and test, keep the notes, reopen later as new work b) put a session on it now c) leave it parked. Rec: a. The engine moves the feet itself, and "off, maybe later" is against our rule against keeping dead switches. Src: PLAN_1224/QUEUE Q9 "foot_stance stop"; movement-020.md section 2.
20. Contracts walk check: what did you see when you looked in Contracts? a) answer on the movement card instead b) list the differences now. Rec: a. The card shows Contracts and the mod side by side, with numbers. Src: FIXES.md:50.
21. First-person look limits: a 10-minute walkthrough together, or fine now? a) fine b) walkthrough. Rec: a, unless it still bothers you in 041. Src: FIXES.md:163.
22. Turning jitter: still jittery in 041? Which key or level makes 47 stand up out of a crouch? a) fine b) still wrong (key + level). Rec: check it. The crouch-turn test passes here. Src: FIXES.md:2358.
23. Sneak by difficulty: Professional = stock C47's slow sneak, other levels = Contracts sneak? a) yes b) Contracts sneak everywhere c) stock sneak everywhere. Rec: a, after the pace fix. It gives Professional a real cost and keeps Contracts' look for most players. Src: board card sneak-by-difficulty; PLAN_1224.md "Owner decides later".

## Graphics
24. Blood on 47's bandana tail: a) no wound decals on the bandana only b) fewer wound decals on 47 overall c) leave it. Rec: a. It is the smallest change, and hits still show on his body. Src: FIXES.md:3204; board card dec-bandana.
25. C5_1 operating theatre walls (32 px today): use the sharper 512 px version? a) yes, after a before/after picture b) keep. Rec: a. They are the blurriest walls in the level, and the tiling stays the same. Src: FIXES.md:3205; board card dec-theatre.
26. Upscaled textures: one method per object. Which style? a) the v2 pack's method everywhere b) Lanczos + sharpen c) pick per material from the sample sheets. Rec: a. Most of the game uses it already, and one method removes the seams. Glance at the sheets first. Src: FIXES.md:364.
27. Red specks in jungle leaves at 100% / 200% colour grade: a) bug, fix the C4 colour table b) fine as it is. Rec: a. No other grade shows them, so it looks like a table error. Src: QUEUE Q9 "fog_grade specks"; test-audit-antigravity.md (test_fog_grade note).
28. SA stats font: pick one of three italic samples. a) New Rocker italic b) one of the other two. Rec: a. You picked New Rocker for the first version. Src: FIXES.md:178 (and 176).
29. Mercers LCD purple pixels: a) send the full-size PNG b) drop the item. Rec: b. A probe found 0 purple pixels, stock and modded. Src: FIXES.md:53 (and 192).

## Check in playtest 041 (a = fine, close it; b = still wrong, say where or press F12)
30. C4_1 Uwa Tribe intro: do you hear 47's line once? Rec: listen once. The intro test passes. Src: FIXES.md:21.
31. C1_4 sea: from the seafront with a moving camera, does it reach the horizon and look wide enough? Rec: check it. So far it has only been seen headless from the pier. Src: FIXES.md:56; fixes-triage-3.md line 2421; QUEUE Q9 "wide sea".
32. C2_1 haze in the distance: black, or fine now? Rec: check it. It is fixed but was never looked at. Src: FIXES.md:102.
33. C2_2 pier ladder: can you climb it? Rec: check it. Only a static test covers it. Src: FIXES.md:103.
34. Intro cutscene and menu logo: is the EIDOS wavy filter back, is the logo sharp, and is the swirl size fine? Rec: watch both once. Src: FIXES.md:360, 2554.
35. C1_4 garden: does Lee Hong still vanish at a distance, and where exactly? Rec: tell us the spot, or close it. Src: FIXES.md:2341.
36. Dual pistols: do both guns visibly reload, also when interrupted and in first person? Rec: check it. Those cases are untested. Src: FIXES.md:3199.

## Hardware and setup
37. Windows Defender quarantines c47gfx (false positive, Bearfoos ML). a) add a Defender exclusion for J:\GameDev\C47 and report the false positive to Microsoft b) exclusion only. Rec: a. Players will hit it too, and a report is the only fix outside our code. Src: FIXES.md:417; HANDOFF.md BLOCKER.
38. scipy on the laptop (4 tests run on the PC only because of it): a) OK to pip-install scipy on the laptop (about 40 MB, from PyPI) b) keep those tests PC-only. Rec: a. It frees PC game slots for ships; the no-downloads rule needs your OK. Src: PLAN_1224.md Log 12-21 "scipy on laptop?"; test-audit-antigravity.md (PC-only tests).
39. Main monitor (DISPLAY1) showed as not attached on 12-21. Is a single 100 % display your normal setup now? a) yes b) no, reattach it. Rec: tell us. Menu scale is now measured per game, so tests cope either way. Src: PLAN_1224.md Log 12-21.

## Tests and process
40. test_npc_collision passes without loading any plugin, so it judges nothing. Make it test the real plugin by default? a) yes (so it actually checks the real plugin) b) keep it as is. Rec: a. The feature ships on, so its test should be able to fail. Src: QUEUE Q9 "test_npc_collision default"; test-audit-antigravity.md npc_collision row.
41. Bugs nobody can reproduce: flyer won't drop, bomb remote crash, car bomb Q only re-highlights, blank Esc menu mid-mission, guards running backwards. a) close any you don't see in 041 b) keep all open until you send an F12. Rec: a. Each is old, unreproduced, and an F12 can reopen it in seconds. Src: FIXES.md:93, 2679, 3042, 3099, 3187.
42. Take clothes with T: it works in the default view. a) close it b) it still fails: say which view, distance and level. Rec: a, unless it fails in 041. Src: FIXES.md:159.
43. Native key list: keep the separate "All mod keys" page now that every mod key is in the game's own list? a) remove the page b) keep both. Rec: a. One place to rebind keys is leaner. Src: FIXES.md "ALL MOD KEYS NATIVE" (Open for owner); board card dec-qc041.
44. Uninstall: should the mod's key lines be removed from Hitman.cfg? a) yes b) leave them. Rec: a. Uninstall should give back the stock files. Src: FIXES.md "ALL MOD KEYS NATIVE" (Open for owner).
45. Showcase 041 page: give your Looks good / Needs work verdicts? a) yes, in one sitting b) skip it, the playtest is enough. Rec: a. Each verdict closes a feature card. Src: board card dec-qc041; tools/test-results/showcase_041/index.html.
46. Profiles, leaderboards and trophies proposal (8ce514d): a) approve b) change it c) park it until Q4 is settled. Rec: c. Profiles is in the suspicion-extras set, and our rule is to finish open work before starting new features. Src: FIXES.md:485.
47. Mission economy (pay rebalance, cleaner fee, final-stretch shop): a) design it now b) park it. Rec: b. Stats and ratings work; new design waits until the review closes. Src: fixes-triage-4.md line 2707.

## Audio, voice and text
48. C1_4 Tzun's voice: which character's voice should replace his? a) name one b) keep his and drop the item. Rec: b, unless you have one in mind. Src: FIXES.md:2340.
49. 47's 30-second opening monologue ("IntroSpeak") (cut content): where should it play? a) new game, before C0_1 b) before C1_1 c) main menu idle d) nowhere. Rec: a. It is an opening monologue. Src: tasks/notes/cutcontent-owner-checklist.md section 2; voice-restores-1219.md.
50. EAX reverb (Lee Hong basement too strong and high): a) listen once with eax_tuning on and name rooms that still sound wrong b) leave stock. Rec: a, in the same session as Q6. Src: FIXES.md:3061.
51. Unclear old notes: "restored death sounds", "fixed holes in Find Uwa", "guards yelling in Pablo's drug den". a) say which level and moment for each b) close them. Rec: b. Drug den taunts were added in f375304; reopen any you still see. Src: FIXES.md:2366, 2367, 2368.
52. "Take ammo out of a gun by right-click" (your note was cut off): a) you meant Hitman 2's unload b) something else (say what) c) drop it. Rec: c, unless you want it, since it is a new feature. Src: FIXES.md:3118.
53. SA unlock at 12/12: which weapon? a) gold Silverballer b) another (name it). Rec: a. It is the classic reward and fits the Silverballer shop items. Src: FIXES.md:3142.
54. Cut voice lines marked "RESOURCE DEPRECATED" (C4_2 jaguar, C1_4 Lei, basement password, C3_1 dentist, C5_2 clones, C5_1 doctor, SWAT): a) listen and keep the good ones b) skip them. Rec: b. Value is low next to the movement and AI lanes. Src: cutcontent-owner-checklist.md section 2.
55. Training tip texts: read the (?) lines in tasks/notes/training-tips.md. a) OK as written b) edit them. Rec: a 5-minute read. These lines are about the pad, the laptop I key and the saves wording. Src: cutcontent-owner-checklist.md section 2.
