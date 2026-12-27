# FIXES.md triage, part 1 (lines 1-736), 2026-12-21

Read-only, no game run. Evidence = commit hashes (git log, main tip 3e4b9b1-era) and tests in tools/tests. "owner confirm" in DONE rows = code and test exist, only the owner's eyes/ears are missing; those are in the DONE count (strict: a commit or test exists) and the FIXES line should be re-labelled, not deleted.

| line | item | verdict | evidence | next step |
|---|---|---|---|---|
| 9 | Patrol guard faces wrong way after a load (C2_2) | OPEN | branch patrol-face tip d559bae = already in main, no fix commit; notes file tasks/notes/saves-patrol-facing.md does not exist; no test | M: write a headless test (save a patrol guard mid-turn, load, compare heading), fix in saves restore |
| 12 | test_cinematic_cursor etc. fail in ship batch | OPEN | cinematic_cursor real bug fixed ffce8ac; flaky-2 System.dll gate 376ec72 / 6796222; QUARANTINE.txt empty; drop_sound, playtest_debug, saves_bodies, saves_c1_4 never re-checked in a batch | S: run the batch once, close or list survivors |
| 19 | Controller left stick doesn't move 47 | DUPLICATE | line 40 [x] (3a22adb, test_pad_sticks) | tick as done |
| 21 | Uwa Tribe intro: 47's lines not heard | OWNER | 8335d72 (drop extra 1H line so stock plays), test_intro_lines | Ask: listen to C4_1 intro, is 47's line heard once? |
| 46 | Alt-Tab: cursor stuck visible | DONE | 2c0486f / e6549c0, test_alttab_focus PASS | owner confirm |
| 48 | Recoil only in first person | DONE | 2c0486f third-person kick, test_recoil | owner feel (feature off by default, see line 219) |
| 50 | Contracts walk / crouch research | OWNER | 646e894, d260821, 637db13; test_strafe_pose and test_crouch_pose still fail per the item | Ask: owner chose check-in-Contracts first (PLAYTEST NEXT 96): what did you see? Then L work |
| 53 | Mercers LCD purple pixels | OWNER | probe fd1aeb8: 0 purple px stock or modded; HUD edges c7301d5 | Ask: send original full-size PNG, or drop |
| 56 | C1_4 extend ocean to horizon | OWNER | seen headless from pier (tools/scratch/sea_view.py), 29e0b5d | Ask: look at sea from the seafront with a moving camera |
| 60 | Crash C1_4 at briefing (rItem NULL) | OPEN | not reproduced; cause named in item; no commit | S: next time grab crashdumps + log; consider a NULL guard behind a log line |
| 83 | Owner's Silverballer in shop previews | OPEN | 0430f9b/086fee3 cover the SD model and laptop shop, previews not shown to be done | S: check laptop_silverballer test shot; tick if preview shows it |
| 89 | "Only 8 channels" | DONE | a2c7fb9 (8->16), e511d2e, test_sound_channels | owner confirm |
| 91 | Same-outfit detection faster | DONE | 26530a7 ExamRate 0.66->1.0 | owner confirm |
| 92 | Many guards investigate same thrown sound | DONE | 6807c43, b5b2338, test_one_investigator PASS | owner confirm |
| 93 | Can't drop the flyer | OWNER | test_drop_flyer PASS, not reproduced | Ask: exact steps (view, how held) if it recurs |
| 94 | Waiters frozen mid-walk in chat | DONE | 8758de5 waiter_chat (both stop, face each other); line 290 [x] | none |
| 95 | Elevator body drag shake / Drag greyed | DONE | 6664f4e, c1ed66e, test_elevator_body_ride, test_elevator_sill | owner confirm |
| 97 | Stun gun: 47 only holds arm out | OPEN | only shop entry 96a969c; no animation work | M: look at Contracts stun-gun clip, port |
| 102 | C2_1 haze black | OWNER | 7e08b40 / 6c3032c, "untested visually" | Ask: look at C2_1 distance |
| 103 | C2_2 ladder can't climb | OWNER | 1b24eae, f367b64, test_pier_ladder (static) | Ask: climb the C2_2 pier ladder |
| 106 | Voice notes while playing | DONE | 9fca6dc, f4cae3f (local Whisper) | owner try |
| 118 | Flickering tree leaves C1_4 | DONE | 3d19457, 983b369 alpha-to-coverage, test_alpha_coverage | owner confirm |
| 119 | Draw distance pops | DONE | 1336bf9, c5fc382 (DrawDistance 250), test_h1w_draw_distance | owner confirm |
| 123 | Head follow one more pass | OPEN | 99a9033 and d7049f7 changed it; owner's jitter / neck-twist note not re-tested | M: playtest 041 check, tune |
| 126 | Movement animation complaints | OPEN | movement card; 4987638 verdicts; skeleton viewer asked, not shipped | L: owner-listed breakdown + skeleton view |
| 131 | Load screen turntable | DONE | 456dd3f, 053bc12, a78868e, test_saves_load_theme | none |
| 148 | Remove steady turn / head follows | DONE | 99a9033 (head first, body past 60 deg), 68301ec, test_head_follow | owner confirm |
| 150 | F3 unlocked cam camera-relative | DONE | 453ce23, ed1e0a5 test_camera_unlock_key | owner confirm |
| 152 | Zoomed-out camera peeks through floor | OPEN | no commit found | M: near-plane / camera collision check, C1_4 sidewalk |
| 153 | Foot placement on stairs / kerbs | OPEN | FootStance=1 parked WIP off (02fdfa8, 89a55e3); test_foot_stance FAIL 1/1 in nightly triage | L |
| 156 | Crouch walk feet / loop reset | OPEN | 637db13 gate; test_crouch_pose still failing (line 50) | L (shares line 50) |
| 158 | Take clothes skippable by movement | DONE | c3bc873 (DisguiseHold=50), test_take_clothes | none |
| 159 | Take clothes T no longer works | OWNER | test_take_clothes PASS default view; empty menu only in over-the-shoulder | Ask: which view, distance, level |
| 163 | First-person look limit code, with owner | OWNER | 03c1499, b617f91 limits shipped; item says go through together | Ask: 10 min walkthrough if still wrong |
| 171 | One thrown knife drew ~4 guards | DUPLICATE | line 92 (6807c43) | tick |
| 176 | SA stats font New Rocker / action menu 2nd iteration | OPEN | owner picked font; no commit found for the 2nd action-menu iteration | M |
| 178 | SA stats italic + font options | OWNER | none | Ask: pick from 3 sample fonts |
| 180 | HUD zoom edge margins | DONE | c7301d5, [Menu] HudFixedMargins, test_hud_edges | owner confirm |
| 184 | Assistive HUD option (glyphs, throw arc) | OPEN | 031ee7f only noted as plan | M |
| 187 | Context menu redesign | OPEN | partial: cb4ce71 key hints, 55d5768 pad arrows; redesign not started | L (needs owner talk-through) |
| 192 | Laptop purple pixels at green panel edge | DUPLICATE | line 53 (probe fd1aeb8) | merge with 53 |
| 202 | Gun-out head gaze, sneak diagonal head | OPEN | no commit | M |
| 204 | First person: full draw animation | OPEN | no commit | M, later |
| 205 | C1_4 chef/waiters walk outside after load | DONE | e1e89b4, 52bd29d, 141ea91, a29b513; test_saves_c1_4_staff | none |
| 207 | Buy menu: Silverballer, pairs, original sounds | OPEN | Silverballer SD model/sound 0430f9b; 2x box d8a4849; dual-buy status unverified | M: verify, split into subitems |
| 216 | ASSISTED MODE + instinct | OPEN | planned only (031ee7f) | L |
| 219 | Recoil sideways / per weapon / difficulty | OPEN | built up-only; feature recoil = no in mod/features.ini; test_recoil | S-M; owner feel first |
| 223 | Wishlist: aim down sights in first person | OPEN | no commit (line 374 is the always-aim, different) | L, parked wishlist |
| 244 | Periodic cleanup pass | OPEN | recurring; no one-off done | S each time, schedule |
| 251 | 18 guards 5.5-9 m off after load | OPEN | b39100f only same-name chars; no verification against load_diff_091522 | M (saves lane, pair with line 9) |
| 252 | Laptop text streaks | DONE | 6e3c065 MSAA2D=0, test_msaa_text | owner confirm |
| 253 | HUD font stray pixels | DONE | 6e3c065, test_msaa_text | owner confirm |
| 266 | Load speed lane | DONE | 97a7e69, f603ef4 (62 s -> 15 s), line 167 [x] | none |
| 282 | Died with knife, gone after respawn | DONE | 8942781 (MAX_ITEMS 64), c14a797, test_saves_many_items, test_saves_held | none |
| 294 | CRASH C1_4 at 742.9 s on options open | OPEN | one crash, no repro; no commit; 91c5095 only closes stray options | S: symbolicate crash_203236 against current build; may be stale |
| 309 | World disappears / white-black characters | DONE | 5b99f12, test_smooth_head | owner confirm |
| 322 | Garrote then E on armed body | OPEN | garrote_drag removed (65fffff) but this weapon-jump not addressed | S, backburner |
| 329 | Text overlap in mod UI | DONE | 009a6f9, 4fed64f, test_menu_overlap (640 part env-blocked since 04:20) | rerun test when menu mouse works |
| 330 | Convert all menus to native | OPEN | 94b35b2 etc. page by page; no completeness list | L |
| 334 | Crash on first launch of every playtest | DONE | 1a101f1, 2a2dce0, test_first_launch, test_loader_ready, 94d71f7 | none |
| 343 | Letter streaks (laptop briefing) | DONE | 6e3c065, test_msaa_text | owner confirm |
| 344 | Smoother transition when distant objects load in | OPEN | no commit | M |
| 345 | Restaurant entrance dirt low-res | OPEN | 62c8a81 de-blotch pass; not confirmed | S-M, owner eyes after |
| 346 | Blue curtains translucent / holes | DONE | 81b2bf4 opaque cut-outs, 734507d (line 116) | owner confirm |
| 360 | Intro cutscene EIDOS filter, logo shapes | OWNER | 61ed928, 60e50d6 (2D effect textures skip filtering) | Ask: watch intro + menu logo |
| 361 | Upscaled in-game text looks off | OPEN | no commit | M |
| 362 | Menu/cutscene font streaks | DONE | 6e3c065, test_msaa_text | owner confirm |
| 363 | Tiling dirt not seamless | DUPLICATE | line 345 | merge |
| 364 | One object = one upscale method | OWNER | tex-upscale pipeline + sheets (69efdef) | Ask: pick style from sheets, then S |
| 366 | Main menu colour grade | DONE | aaa4d40, b843606, f47592f | owner confirm |
| 367 | Dark horizontal bands | DONE | 52e57d1 / f47592f (AO half-res fix) | owner confirm |
| 369 | Options menus overlap each other | DONE | 009a6f9, 4fed64f, test_menu_overlap | owner confirm |
| 370 | Convert ALL new HUD to native | DUPLICATE | line 330 (same lane) | merge |
| 375 | Skew looking straight down then turning | DONE | 03c1499 / b617f91 (look limits), line 318 [x] | owner confirm |
| 379 | Shot-gun drops weapon, picks up again | DONE | d10da81, fa4edc0, test_disarm; line 210 [x] | brave-civilian part not done: S, optional |
| 380 | Knife swing re-aim while swinging | OPEN | no commit | S-M |
| 382 | C1_4 street civilians | OPEN | 0a2f061 test_street_civilians PASS, but features.ini street_civilians = no (WIP) | S: owner ok, then turn on |
| 384 | 47's damage noises | DONE | e59e081 hero_voice, test_hero_voice | owner confirm |
| 386 | Damage decal looks like wood hole | OPEN | no commit | S, needs F12 case |
| 387 | Female guard pistol no slide | DONE | 37a4e91, 6cc916d, test_female_guard_slide | owner look |
| 389 | Uzis duplicate after load | DONE | 7557542, 77f1602, test_saves_uzis (duplication not reproduced) | none |
| 391 | Clean up "what to test" list | DONE | e67c583 make_playtest + curated PLAYTEST NEXT; d559bae 041 list | process continues |
| 412 | test_throw_secure skips | OPEN | SKIP while [Throw] Secure off (d9307a5) | S: run with C47_SECURE_TEST=1 once or delete |
| 414 | test_suspicion first-rise flakes | DONE | dcca06e limit 1.2 s; nightly triage: 3/3 alone | none |
| 417 | Windows Defender quarantines c47gfx (Bearfoos ML false positive) | OWNER | 7a13c18 handoff, f4f1f64 check; no code fix possible | Ask: is the Defender exclusion for the mod folders set? |
| 421 | test_body_blame failing | OWNER | nightly-1221-triage.md: since ab48528; either change the test or the rule | Ask: should a guard forget 47 on sight after cooldown? (one line choice) |
| 428 | test_hud_toggle / door_guard fail under load | OPEN | no change; no RUN_ALONE listing seen | S: mark RUN_ALONE or fix dot race |
| 430 | test_hitman_oneliners fails alone (muted) | OPEN | ffce8ac, triage-1219: cause is random AttackTarget; window 150 s, ~1 in 5 miss; features hitman_oneliners = yes | S: force a target on 47 |
| 431 | msaa/stencil/texrep/textures_v2 failing | OPEN | nightly-1221 does not list them; no recheck | S: rerun the four |
| 445 | Bands after 16 -> 24 bit | DUPLICATE | line 367 (f47592f) | tick |
| 448 | Smoother characters | DONE | smooth_head = yes, 5b99f12, test_smooth_head, test_smooth_head_ingame | owner confirm look |
| 452 | C0_1 keeps saves + checkpoint | OPEN | no checkpoint commit found | M (saves lane) |
| 458 | Voiced conversations no script plays | STALE | superseded by tasks/notes/voice-restores-1219.md: C4_1, C5_2, C3_1, C5_1 mostly restored (99ae151, cut_chats) | leftover SWAT ShowID/Yell: M, low value |
| 463 | C1_4 poison cutscene mute | DONE | 384ea2a, test_poison_cut | owner confirm |
| 464 | C1_4 basement password scene | OPEN | re-cutcontent: Med-High, no commit | M-L, low value |
| 466 | 47's combat one-liners | DONE | hitman_oneliners = yes (features.ini 378), test_hitman_oneliners (flaky, line 430) | none |
| 468 | Attract-mode demo player | OPEN | attract_demos = yes and test_attract_demos exist, but mod/assets/demos missing: no demos recorded | S-M: record demos |
| 470 | Unused music Mellow Fighting | OPEN | only research c301446, 99677b2 | S: decide use (low-health track?), owner |
| 471 | Flashbacks (9 loose voice files) | OPEN | re-cutcontent only | M, low value |
| 473 | Leftovers to inspect | OPEN | re-cutcontent lists, nothing inspected | S research |
| 484 | First launch resolution from desktop | DONE | be65ebf, test_first_resolution | none |
| 485 | Profiles + leaderboards + trophies | OWNER | 8ce514d proposal only; spec file tasks/SPEC_PROFILES_LEADERBOARDS.md | Ask: approve proposal in 8ce514d |
| 486 | Controller mapping + weapon wheel | DONE | test_controller_rebind, test_controller_map, 14 [x] wheel fix 2026-12-18 | owner try |
| 488 | Co-op Agent 48 / split screen | OPEN | backburner | L, keep parked |
| 489 | Research leftovers in Glacier 1 games | OPEN | partly via re-cutcontent.md | S, merge with 473 |
| 490 | Weekly physical backup | DONE | schtasks C47\WeeklyExternalBackup Ready, next run 2026-12-27 | none |
| 491 | YouTube: water/watts, human vs AI hours | OPEN | standing task; video/USAGE_LOG.md | S per day |
| 493 | Ideas inbox read after every ship | OPEN | standing process, not a task | convert to a process rule, then close |
| 496 | FP switch to third person on pickup / ladders | STALE | line 320 [x] 05740c0: decided the opposite (no switch on pickups, FirstPersonThirdPerson=0); ladders stay first person (c4dbcc3 fp-walk) | tick as superseded |

## Counts (109 items in range)
DONE 42 (most await only the owner's eyes), OPEN 44, OWNER 15, DUPLICATE 6, STALE 2

## 5 most important still-OPEN
1. Line 9: patrol guard facing after a load (owner's named bug, no fix and no test yet, notes file missing) - M.
2. Lines 153 / 156 / 126 / 123: movement animation quality (feet, crouch, head follow) - L, the owner's "very important" lane.
3. Line 251 (with 9): guards 5.5-9 m from saved spot after a load - M, saves correctness.
4. Line 12 / 428 / 431: test flakes and failing graphics tests - one S batch run to know the real suite state before a ship.
5. Line 187 / 184 / 216: context menu redesign, assistive HUD, assisted mode - L, biggest player-facing design gap.
