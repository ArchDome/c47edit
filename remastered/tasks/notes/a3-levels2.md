# a3-levels2: do the C3 / C4 / C5 level patches do what the owner asked? (2026-12-24, read-only review)

Same review as tasks/notes/a3-levels.md (C1 / C2), for the rest of the game. Each owner request (tasks/FIXES.md,
tasks/QUEUE.md owner items, PLAYTEST NEXT.txt and the notes they point to) was compared with what the `tools/rr_*.py`
patch and its `tools/build_mod.py` wiring actually do. This is about **meaning**, not broken references. No code
changed. Nothing ran in the game. The only checks were two small read-only scripts that read the clean level zips and
Setup/locale.zip (tools/test-results/a3-levels2/zgrep.py, loc.py; git ignores that folder).

**Level ids.** The brief said C3 = jungle and C4 = Budapest. The data says otherwise, and this note follows the data:
- C3_BudapestHotel: C3_1 (Traditions of the Trade, the hotel and bath house).
- C4_ColombianRainForest: C4_1 (Find the U'wa Tribe), C4_2 (The Jungle God), C4_3 (Say Hello to My Little Friend).
- C5_Sanitarium: C5_1 (The Setup, the hospital), C5_2 (Meet Your Brother).

Line numbers are as of this branch (swarm-next 1de3c24a). FIXES.md lines move when it is edited, so rows also quote a
few words. "certain" = the code says so; "likely" = the code reads that way, but a game run should confirm;
"unsure" = a judgement call, or it needs the owner.

## Summary of the main findings
1. **C5_1 SWAT dispatcher radio (`swat_walkie`) is on by default but has never run.** rr_cut_chats.py:83-85 says it
   is "OFF until seen live", and test_cut_chats skips C5_1. But build_mod.py:545-549 applies `patch_swat` anyway
   whenever `swat_walkie = yes` (features.ini:134). The patch adds ~20 s of sleeps to SwatActivate.sdl right after the
   raid's go code. Certain (wiring), likely (risk).
2. **C4_1 "jungle detection ranges too long" (Q32): for a default install, nothing changes.** The 20 m cap
   (JungleFarCm) lives in c47menu's meter, which needs Suspicion=1. features.ini:332 ships `suspicion = no`. The owner's
   playtests use the suspicion preset, so the owner sees the fix but a player with default settings does not. Likely.
3. **Jungle fog "should be green" (FIXES:42): for a default install, nothing changes.** rr_fog_colour keeps the jungle's
   stock near-black olive. The green comes from c47gfx fog_follow (post.rs:947), but only while the colour grade is on,
   and the default c47gfx.ini has ColorGrade=0 / Preset=0 (build_mod.py:1285, 1295). The owner's white fog was never
   reproduced. Likely.
4. **C5_2 rating: does not follow the owner's own rule** ("clones are not targets, count as witnesses if they see you
   and are left alive, killing one does not cost SA", SPEC_DIFFICULTY_AND_PROGRESSION.md:506). `IGNORE_KILLS = ["C5_2"]`
   (rating_targets.py:23) makes **every** death in C5_2 a target kill, the staff guards included. Clones extend
   ArmedPerson, not Guard (Clone.sdl:4), so rr_stats never counts them as witnesses. Likely; ask the owner.
5. **C4_1 pair_death also covers the U'wa pairs, which adds a new way to turn the village hostile.** The owner's
   complaint was about soldiers. Now a U'wa whose eating partner is killed walks to the body, and then (stock
   OnEndExamineBody) holds it against 47 even if 47 was never seen. Unsure; ask the owner.
6. **Out-of-date text:** cut_chats and the SWAT radio, the jungle radio "C4_1 only", pair_death "soldiers only",
   swat_yell's hidden dependency, and intro_lines "C4_1". See the last section.

## C3_1 (Budapest: Traditions of the Trade)
| request (source) | what the patch does (file:line) | differs how | sure? | suggested fix |
|---|---|---|---|---|
| Cut content: the casino barman's lines (FIXES:460 list; PLAYTEST NEXT 170 tells the owner "What's your poison?" / "Arsenic, but Scotch will do.") | rr_cut_chats.py:21-50, 85: Bartender.sdl Idle polls, 47 within 3.5 m, once; wired by `cut_chats` (build_mod.py:686) | Matches. The Q62 compile fault (the barman had no AI from 12-19) is fixed in a7bbb4dd, and test_cut_chats checks the live barman (b1a84c76). | certain | - |
| Cut content: dentist sauna chats (FIXES:460) | rr_dialog_variants.py:3-5, 13-19: Dentist/1, /2 or /3 at random | Matches. Sets 4 and 8 are "RESOURCE DEPRECATED!" in locale and are left out, as owner decision 54 recommends. | certain | - |
| Cut content: TerroristGuard/4 "And stay out!" (FIXES:460) | rr_small_lines.py:9-10, 26: OneLiner at the top of GuardDoorAgain (after the towel trick) | Matches; that state runs only after the "cleaner" leaves Wulff's room. | certain | - |
| Guard warnings in the world, not a cut scene (free_speech_guards, features.ini:402-404) | rr_free_speech.py:31 TerroristGuard01.sdl | The ini says "story dialogs unchanged", but this script's DialogRun also carries the towel trick (TerroristGuard/2 "Clean towels for Mr. Wulff!", /3). That exchange is now in-world as well. It plays fine in-world, but the text is wrong. | unsure (text) | Say "and the towel-trick exchange" in the ini text, or ask the owner if the trick should keep its camera |
| Rating target (rating_targets.py:30 "Frantz Fuchs") | matches the objective "Eliminate Frantz Fuchs" (locale) and the scene bool `bFrantz Fuchs` (re-objectives.md) | - | certain | - |
No other C3_1 owner request has a level patch. The hotel save doors (hotel-doors-1224.md) are plugin work, not reviewed here.

## C4_1 (Colombia: Find the U'wa Tribe)
| request | what the patch does | differs how | sure? | suggested fix |
|---|---|---|---|---|
| Owner, playtest 034: "when 47 is wearing his jungle suit, it's actually hostile on sight" | rr_jungle_hostile.py:24-46: in C4_1_ColumbianGuard ValidateAttack, 47 in "Jungle" = target (not when already engaged); U'wa untouched; build_mod.py:616-621 | Matches, and it copies the rule C4_2 / C4_3 already have. | certain | - |
| CONTRACTS / Levels "Make suit illegal (C4_1)" (FIXES:2676-2678; owner-decisions Q14 still asks "which suit?") | same patch | The 034 words above probably answer "which suit" (the jungle suit). Q14 still waits on it. | unsure | Coordinator: ask the owner to confirm and close the suit half of Q14 (the bomb half stays open) |
| Q32 (owner 041): "Jungle detection ranges too long" | c47menu spotting.rs / suspicion.rs: [Spotting] JungleLevels=C4_1, JungleFarCm=2000 (build_mod.py:2004-2007) | Works only with Suspicion=1 ([Spotting] comment, build_mod.py:1962). features.ini:332 `suspicion = no`, so a default install keeps the stock engine's 30-35 m instant sight. Also C4_1 only: C4_2 / C4_3 are jungle too. | likely | Either say "with the suspicion meter" in the player text, or give the stock sight a jungle cap (Guard.sdl SetVisRange in C4_x) when suspicion is off. Ask whether C4_2 / C4_3 want it too. |
| Q32: "a guard behind a tree root does nothing at all" | rr_close_hunt.py:22-38: SlowApproachAiming's failed walk -> direct run to the last seen spot; under hunt_ai, C4_1 only (build_mod.py:626-629) | Matches the case that was reproduced. The playtest's exact variant (he kept sight in Dist3Meters for 11 s) was not reproduced and is not fixed (sw-jungle.md "Open"). It has no switch of its own and no line in features.ini. | likely | Keep the Dist3Meters case open. Mention the close hunt under hunt_ai in features.ini. |
| Owner 038: "I just shot their friends and they're looking at nothing" | rr_pair_death.py: ColumbianPairedGuard survivor -> Alert.ApproachDeadBody; build_mod.py:634-637 | Matches for soldiers. It also patches C4_1_IndianPairedGuard (docstring :15-18): the U'wa listener now finds his dead partner and, stock, turns on 47 even unseen. That is a new consequence the owner did not ask for, in a level whose story needs the U'wa friendly (the idol). features.ini:438-439 mentions soldiers only. | unsure | Ask the owner. Until then, take the U'wa part out or give it its own switch. |
| Owner 038: "right up next to them they don't even try and fight me" | rr_dodge.py:17-19, 24-36: the pointer dodge only from 6 m and at most every 6-9 s; C4_1's Guard.sdl | Matches. The dodge is stock in every level's Guard.sdl. The owner only played C4_1. | unsure (scope) | Ask whether every level should get it (one-line LEVELS change + the test) |
| Owner 12-17: jungle radio, "some patrols should stay out and about" | rr_jungle_radio.py:3-9, 40 + radio.rs: report, Commit=2, Reserve=1 | Matches. It covers C4_1, C4_2 and C4_3 (jungle-radio.md "C4_2 and C4_3"). features.ini:444 still says "C4_1:". | certain (text) | Change the ini text to "C4:" |
| Cut content: soldiers' banter Guard/1-4 and Spanish curses Guard/5 (FIXES:458) | rr_guard_chat.py (C4_1), rr_guard_curses.py:12 (C4_1-C4_3, outfits whose name contains "Columbian") | Matches. The curse has never been heard in a fight; the test is static plus a quiet compile run (test_guard_curses.py:3-6). Whether the C4_2 / C4_3 soldiers' outfit names contain "Columbian" was not checked: if they don't, those levels never curse. | unsure | One live check per level (log RRSAY .../Guard/5/ in a C4_2 / C4_3 fight) |
| Uwa Tribe intro: "47's usual lines are not heard" (FIXES:21-31) | No patch, on purpose: the stock C4_1_IntroSequence plays 1H at 11.6 s; rr_intro_lines.py:15-18 removed C4_1 | That's fine, but the owner heard nothing in 030/031 even then (maybe the full-screen cut scene swallows it). Owner question 30 is still open. features.ini:161-162 and build_mod.py:678 still say "C1_1 / C4_1" (also in a3-levels.md). | certain (text) | Fix the text; keep FIXES:21 open until the owner listens |
| Water: "river = water in general (C4_1)" (FIXES:1243-1270) | rr_water_walls.py:16-17, 44: the river tiles' ColiBox_01 / NoDraw_DeathBox_01 moved 10 km down in C4_1-C4_3 | Matches. 47 walks in, falls through the floorless river and dies only through c47menu Drown=1. The owner also said "47 mustn't ... fall out of the world": that holds only while Drown is on. | unsure | Make the installer keep Drown on whenever water_walls is on (same note as C1_4) |
Waiting for the owner, not patch faults: the chief's crown / earrings (FIXES:2439), "fixed holes in Find Uwa" (2367),
blood on the bandana (3204, plugin), "tribesmen vs officers / suit map marker" in the wish list (2450-2451, unclear).

## C4_2 (Colombia: The Jungle God)
| request | what the patch does | differs how | sure? | suggested fix |
|---|---|---|---|---|
| Jungle radio, curses, river walls, jungle fog | same patches as C4_1 (LEVELS lists C4_2) | See C4_1. No C4_2-only patch. | - | - |
| Cut content: Jaguar/1 (47 to the panther, FIXES:461) | none | Locale marks it "RESOURCE DEPRECATED"; owner decision 54 recommends skipping it. | certain | Owner answer |
| No kill objective (rating_targets.py:17) | every kill costs SA | The only objective is "Escape through hidden passage" (locale), so that matches. Whether killing the jaguar costs SA was not checked. | unsure | One look at the jaguar's death in the rating log |

## C4_3 (Colombia: Say Hello to My Little Friend)
| request | what the patch does | differs how | sure? | suggested fix |
|---|---|---|---|---|
| "drug lord's battle taunts should play in gameplay, not a cutscene" (FIXES:3060, done f375304) | build_mod.py:570-575: rr_free_speech.transform on DrugLord.sdl (Mocking's three DialogRun calls); HitmanEnter's opening line keeps its Dialog.Enter | Matches, and it matches features.ini:405-407. | certain | - |
| "Fix guards yelling at you in Pablo's drug den" (FIXES:2368) | MansionGuard / TowerGuard warnings in the world (rr_free_speech.py:33) | Not known which yelling the owner meant. Decision 51 suggests closing it. | unsure | Owner answer |
| Broken fence shortcut (FIXES:2222) | c47_fence.apply after the scripts (build_mod.py:715-717) | Matches (the owner's own mesh). | certain | - |
| 47 grunts when hit (Q36) | rr_extra_sounds.apply_hero adds the Hitman set (build_mod.py:478) | Matches. The owner asked whether the grunts are loud enough (41-44 vs guards 50-65, QUEUE Q36). | certain | Owner answer on volume |
| Rating: "Drug_Lord" (rating_targets.py:31) | objective "Eliminate Drug Lord"; DrugLord.sdl sends DrugLordKilled | Matches. "Blow up secret lab" is not a kill. | certain | - |

## C5_1 (Sanitarium: The Setup)
| request | what the patch does | differs how | sure? | suggested fix |
|---|---|---|---|---|
| Owner 040: after "Dr. Kovacs' office is upstairs" the last line "is cut off almost at once" (FIXES:3201; the item calls it "47's last line") | rr_portier_line.py:7-14, 28-47: the stock wait loop was the wrong way round; now 3G and 4G sleep their own length | Matches. The line is the orderly's, not 47's (locale 4G "Go across the operating theater..."), so the FIXES wording is off. Side effect: the stock loop meant to stop early if 47 walked > 4 m away; now the orderly finishes the line even if 47 has walked off. | certain | Coordinator: say "the orderly's" in FIXES:3201 |
| Q57 A (owner 12-23): fair SWAT search, "no reads of 47's true position while unseen (last known spot, sweep, distractions pull members)" | rr_swat.py:18-31: per-squad last known spot, search 6 s after losing him, then back to the sweep; coin -> 1 man, impact -> 2 | Matches every point. Proven: heard / contact / stale / spotted and the coin (c5-swat.md). Not proven: the bullet-impact case (c5-swat.md "Not covered yet"). | certain (code); impact unsure | A test for the impact spot (as test_lure) |
| Q57 B: ID checks by disguise (orderly / Kovacs / patient / SWAT outfit), "restored ShowID / Walkie lines behind switches" | rr_swat_ids.py (read only, owned elsewhere): ShowID 1S-4S, HUD line, 3 s still check; only with swat_fair_search (build_mod.py:542) | Matches. 6 of 6 test cases pass. Not covered: the SWAT-outfit case (kind 4), a patient among patients (RR_Blend), the cooldowns, Kovacs' body actually seen (the test uses a shortcut). | likely | Those four in the next test round |
| Walkie lines "behind switches" (same Q57 item; FIXES:459) | build_mod.py:545-549: `swat_walkie` -> rr_cut_chats.patch_swat on SwatActivate.sdl (rr_cut_chats.py:73-81), **on by default** (features.ini:133-134) | rr_cut_chats.py:83-85 still says the C5_1 radio is "OFF until seen live", and test_cut_chats.py:29 skips it. The three lines and ~20 s of sleeps run in SwatActivator's WaitForActivation right after the go code (clean SwatActivate.sdl:36-39). During those 20 s the "hot fix" re-send of SwatGoCode in SwatCutDone (:51-57) is not listening. The patch has never run in a game, and the Q62-style fix in it is unproven (q62-c3-1-compile.md). Also: Walkie/1S describes "a black suit" whatever 47 is wearing. | certain (wiring); likely (risk) | Set `swat_walkie = no` until a test reaches the raid (test_c5_swat_search already gets there) and logs the three RRSAY lines. Or move the lines into a small state of their own so SwatActivator reaches SwatCutDone at once. |
| Cut content: CIA agent after the antidote (FIXES:460) | rr_small_lines.py:11-12, 27-29: OneLiner "Ouch! Uhhh, that's much better!", then waits 4.5 s before the thank-you dialog | Matches. | certain | - |
| Rating target "Scientist_Assistant" (rating_targets.py:32) | the ProfAss.sdl character | The object name was never read in a live game (docstring :15-16). If it is wrong, killing Kovacs costs SA. | unsure | One live read of the name (re-objectives.md) |
Plugin-side, not reviewed: own suit and the suspicion bar (FIXES:3192), the elevator door exploit (98), the theatre walls
(3205, `sharp_theatre_walls` off until the owner looks at the pictures).

## C5_2 (Sanitarium: Meet Your Brother)
| request | what the patch does | differs how | sure? | suggested fix |
|---|---|---|---|---|
| Cut content: the Professor's orders to the clones (FIXES:459 "C5_2 Clone/1-7") | rr_clone_orders.py:3-8: Clone/4-7 for the first four clones, in-world | Matches. Clone/1-3 are mostly "RESOURCE DEPRECATED" (locale) and are left out, as decision 54 recommends. | certain | - |
| Cut content: Professor/5-8 (FIXES:459 "partial") | rr_dialog_variants.py:6-9, 21-27: one of 5 / 6 / 7 / 8 1P | Matches. Their 2H replies are deprecated and the stock FinalBattle plays no reply (Scientist.sdl:409), so nothing dangles. | certain | - |
| Owner 12-01 rating rule for C5_2 (SPEC_DIFFICULTY_AND_PROGRESSION.md:506) | rating_targets.py:20-23 IGNORE_KILLS = C5_2: every death = target kill | (a) The staff guards (Personel01 extends RestrictedGuard) are free to kill too. (b) Clones are never witnesses: they are ArmedPerson, and rr_stats counts witnesses in Guard.sdl. The owner wanted clones left alive who saw 47 to count. (c) Ort-Meyer is not named as the target (re-objectives.md). | likely | Ask the owner. To follow the rule: count clone kills as "other", staff kills as guards, and a clone left alive that saw 47 as a witness (needs a Clone.sdl hook) |

## Wiring in tools/build_mod.py (these levels)
- **Level data first** (one pass, then one save, :379-414): water_walls (C4 river boxes, :379), water_splash's
  clear_water (C4 river surfaces BlockSight 0, :394), fog_colours (no jungle entry: the stock colour stays, :398),
  no_swat_radio (skips C5 on purpose: rr_extra_sounds.py:304). After the save: hero_voice (C4_3, C5_1, :478) and the
  jungle radio's sounds (C4_x, only with hunt_ai, :486-492).
- **Scripts**, in this order (each reads the previous one's output through `read`):
  - C5_1: portier_line (536) -> swat_fair_search (539) -> swat_id_checks (542, only inside fair search) ->
    swat_walkie (545, on its own) -> the shared guard patches -> small_lines CIAAgent (682). cut_chats (686) does
    nothing in C5_1 (TARGETS has only C3_1).
  - C4_1 Guard.sdl: small talk (576) -> noise lure (588) -> coin / hear bark / secure (592) -> recognise (612) -> hunt_ai
    (622) -> close_hunt (626) -> jungle_radio (630) -> dodge (638) -> body_blame (642) -> stats (646) -> sleep (650) ->
    guard_curses (666) -> guard_chat (670) -> hitman_oneliners (698) -> disarm last (705). jungle_suit_hostile (616)
    edits C4_1_ColumbianGuard.sdl, and pair_death (634) edits the two paired-guard scripts (after free speech's edit of
    C4_1_IndianPairedGuard at 559). close_hunt needs rr_hunt_ai's RRHuntGo and returns None without it
    (rr_close_hunt.py:42), so it is quietly skipped if hunt_ai's text changes. guards-1224.md ran both tests on a full
    build.
  - C3_1: free speech TerroristGuard01 (559) -> dialog_variants FritzFuchs (658) -> small_lines TerroristGuard01 (682; its
    anchor `state GuardDoorAgain() {` is not touched by free speech) -> cut_chats Bartender (686).
  - C5_2: dialog_variants then clone_orders, both on Scientist.sdl (658, 662), in the order the comment says.
  - C4_3: free speech Mansion / Tower guards (559) -> drug lord taunts (570) -> the guard patches -> recompile ->
    fence_shortcut on the saved zip (715).
- No two patches here undo each other, as far as the anchors show.
- **Hidden dependencies the ini does not name:** swat_yell works only with swat_id_checks AND swat_fair_search
  (build_mod.py:542-544; features.ini:131-132 says nothing). pair_death and dodge_cooldown need script_size_limit
  (BIG_SCRIPTS, :634, :638; features.ini:438-443 does not say so). The close hunt has no switch (on with hunt_ai in
  C4_1). The jungle sight cap needs `suspicion`, and the green jungle fog needs the colour grade on in c47gfx.
- Defaults against requests: `swat_walkie = yes` while its own module says off (finding 1). Every other default here
  matches what was asked.

## Requests with no patch (or none that reaches a default install)
- C4_1: the jungle sight range for players without the suspicion meter (finding 2). The Dist3Meters "keeps sight, no
  firing line" hang (sw-jungle.md, open).
- C4_x: green fog with the default graphics settings (finding 3); the owner's white fog was never reproduced.
- C4_1: the intro line the owner did not hear (FIXES:21; stock plays it, the owner should listen).
- C4_1: chief's crown / earrings (2439); "holes in Find Uwa" (2367); "bomb illegal" (2676).
- C4_3: "guards yelling in Pablo's drug den" (2368, unclear).
- C5_2: the owner's rating rule for clones (finding 4).
- Deprecated cut lines (Jaguar/1, Dentist/4 + /8, Clone/1-3, Doctor/1-2): owner decision 54.

## Out-of-date wording (docstrings / features.ini / notes)
- features.ini:168-169 (`cut_chats`) says it also plays "the SWAT dispatcher's three radio lines". It does not: that
  is `swat_walkie`. build_mod.py:686's comment says the same.
- rr_cut_chats.py:7-10 describes the C5_1 radio as part of cut_chats, and :83-85 says it is off. build_mod.py:545 turns
  it on through another switch. One of the two must change (finding 1).
- features.ini:444 "C4_1: the soldiers talk on the radio": it is all three C4 levels.
- features.ini:438-439 `pair_death` names soldiers only. The U'wa pairs are patched too.
- features.ini:161-162, build_mod.py:678, rr_intro_lines.py:1, 9 still name C4_1 as an intro_lines host (removed 12-17).
- features.ini:131-132 `swat_yell` does not say it needs swat_id_checks + swat_fair_search.
- features.ini:402-403 "story dialogs unchanged": C3_1's towel-trick exchange goes in-world too (unsure whether that
  counts as story).
- tasks/FIXES.md:3201 (coordinator's file): "47's last line" is the orderly's line (C5_1/Dialog/Guard/Information/4G).
- tasks/PLAYTEST NEXT.txt:64 (#233, in the 043 draft): "the new SWAT search is OFF in 042". features.ini has it on
  again since 83542c55, so the 043 list should say it is back.
- owner-decisions-1224.md Q14 ("which suit in C4_1?") may already be answered by the owner's 034 words (jungle suit).

## Not checked / needs a game run later
- swat_walkie in game: test_c5_swat_search reaches the raid. Add a check for the three RRSAY Walkie lines, and for the
  SWAT still appearing on time.
- The C4_2 / C4_3 soldiers' outfit names (do the curses ever fire there?): one fight per level, grep RRSAY .../Guard/5/.
- The C5_1 target's object name (Scientist_Assistant) and the C5_2 rating: one live read each.
- The U'wa pair_death outcome (does the village turn on 47?): tools/tests/test_pair_death.py's U'wa case, watched for
  60 s after the body is examined.
- Fog colour and the jungle sight range with **default** settings (suspicion off, grade off): one C4_1 look.
- Everything with sound (curses, banter, radio, walkie, barman) has only been seen as RRSAY log lines, never heard.
