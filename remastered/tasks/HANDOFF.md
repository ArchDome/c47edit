# Coordinator handoff 2026-12-15 ~02:00 (owner /goal: keep working until 2026-12-15 20:00; build 030 today)

Overnight regression (regress_1214b.log): 316/332, 16 flaky; 12 new non-WIP failures sent to A2 (mailbox 23:59).
Suspicion lane (owner priority 1), all tested headless: step 2 range gates (e513aa4), step 3 Contracts disguise
(07202ff, test_suspicion_disguise), step 4 BM hearing numbers (ffd1245), step 6a seen beside a body = instant
(d2aa1dc), every-mission smoke (4f5a198). Playtest preset: suspicion + noise_stance ON for 030 (a805ebd); items
45-48 in PLAYTEST NEXT. Left: step 5 trespass ladder on every level (big script job), 6b local search.
Meta progression: phase 1 progress.ini SA/BA write-once (8053c98, behind profiles=off). Phase 0 (profiles on)
needs the owner's OK: the first pick MOVES the old saves into that profile; test_profiles_menu not written.
mod/assets/plugins/c47menu.asi = current main build (TEST install not rebuilt since fa4edc0).

# Coordinator handoff 2026-12-14 evening (owner /goal: keep working until 2026-12-15 20:00)

Done on main: triage of the 24 known failures (16bcd94 d311470 0e45337 05b0102 fdcfcfa); 2 s frame hitch from save
thumbnails fixed + menu::ok bad-page cache (2eb5cdc); some guards never fired at 47 - rr_disarm's iRRDisarmed was
not initialized (fa4edc0, bisected over playtest levels 005-028). TEST install rebuilt after fa4edc0.
BLOCKER for the owner: Windows Defender quarantines every c47gfx copy since 12-14 15:09 (Trojan:Win32/Bearfoos.A!ml,
ML false positive) - all graphics tests fail until it is restored + excluded. Regression log
tools/test-results/regress_1214.log (4 slots: ~50 flaky timeouts under load, passed alone).
PLAYTEST NEXT items 40-42 are queued for 030. Music still muted in playtests (remind owner).

# Coordinator handoff 2026-12-12 evening (owner /goal: keep working until 2026-12-13 12:00; wishlist + own goals)

Done tonight on main (all tested headless): banana cheat (c6a5461; "go bananas"; feature banana_cheat, preset on;
build step in patch_level 30e1b96), Q holsters with no item-bar flash (1a824f7, HolsterDirect), item menu rows for
every weapon (daf41e6/69e0fee: C1_3 kitchen knife no longer vanishes; inventory_rows on), first-person recoil
(c6befd1, feature recoil, preset on), pause menu "Save / Load" row (5fc3014), rrtest_ sweep in headless (970ec9d),
~80 stale FIXES items ticked with evidence. PLAYTEST NEXT items 32-39 list what needs the owner's eyes.
Open questions for the owner: which weapon the 12/12 SA unlocks; the exact T take-clothes case (passes headless);
the "pew" recording for the banana; recoil amount. Not done: test_install_cli (needs a packaged exe: next ship).
Full TEST build is current (build_mod rc 0 after the rows fix). Music still muted in playtests (remind owner).

# Coordinator handoff 2026-12-02 13:55 (usage 92%, window resets 15:40 local)

Goal: playtest 007 ready by 21:00 tonight (ship must start by ~18:00).

Done: ship-speed merged to main (0dec8f1). rating fix 129b7cc on main. ship_007d was killed (no result).

Resume, in order (after the usage window resets):
1. Fix tests/test_controller_menus.py (fails 3/3 on main: "Options: B -> back to the main menu False"). Bisect plugins/c47menu/src changes since 12-02 06:00 (input.rs options.rs pad_game.rs keys.rs window.rs). Also make test_leehong_voice pass in worktrees.
2. Check J:\GameDev\C47-wt\ship-speed\tools\test-results\bench.log (slot benchmark); keep C47_SLOTS=4 unless 6/8 flake rate matches.
3. Merge branches (each: merge, build_plugins, compile check): re-weapons (lean b42dd6d, ladder, firemode, drop_spot, sd sounds), controller (cf9b515+48be5a2+5dcf9b5; lean cherry-picked from re-weapons), nonlethal (1eb429c), rating (1d3c71f), graphics (98fe11c...), ui-3, re-cutcontent (c301446), re-objectives notes. Skip any whose tests fail; features are default-off.
4. python tools/ship.py "Playtest 007 ..." (first run seeds pass records, ~40 min), then tools/installer/test_install_cli.py, then make_playtest.py new.
5. PLAYTEST NEXT.txt is updated for the 007 features; add controller (mapping in tasks/notes/re-controller.md), lean, syringe, training tips, graphics options.
6. Owner inbox items still open: see IDEAS INBOX.txt (sort into FIXES.md); owner review of controller map pending.

7. Bisect controller_menus with the method in the ship-speed message: git worktree add --detach <commit>, cargo build --release in plugins/c47menu, swap c47menu.asi, run the test alone. Candidates: 31b9273, 661bc0b, 0f9a0d8, 0ed7ba0, 10c30ec, 21f64a3 (likeliest), 129b7cc. Wait for the slot benchmark (bench.log) to end first. A fresh Sonnet session owning the slots is suggested.

8. Lean (owner, 12-02): Hitman 2 has an implementation that stops shooting through walls from a lean. After the usage refill, investigate how H2 does it (decompile/ReVa read of H2 lean + weapon fire path; Claude sessions only) and port the idea to the lean feature (re-weapons, stage 2: gun not through walls; see tasks/notes/re-lean.md).

9. Slot benchmark done: use C47_SLOTS=6 for ships (parallel batch 24% faster, 0/38 flaky; 8 slots 1/38 flaky); keep C47_GATES off (gated timing tests were slower: 758 s vs 315 s). The machine is free for the controller_menus bisect.

## Update 2026-12-02 20:30 (account 1 at 87%, window resets 20:50; reminder cron fires 20:52)
- Main has all branches merged (latest nonlethal e3477d0 at 8ef11ad). Ship 007f result: only test_saves_members + test_syringe real-failed; both now explained/fixed (saves-members 44c1984 merged; syringe test fixed in nonlethal, merged). noise_stance does nothing live (stub 0xfdfd93f never called): feature stays OFF; breakpoint plan in tasks/notes/noise.md.
- Open, owners: re-weapons session = lean test (no lean in first person), fp_third_person ladder hang, saves_items stall (suspect drop_spot.rs 766bfc1 or ladder a757bc0); A2 = options_pages mod page unreachable (+ options_pages/controller_rebind hang 'game did not finish 4 frames' seen by nonlethal session) and saves_alert/members/items; re-cutcontent fixes 3235191 merged, retest pending (A2).
- NEXT: after those land, merge them, run `C47_SLOTS=6 python ship.py "Playtest 007 ..."` (skip-unchanged will reuse passes), then installer/test_install_cli.py, then make_playtest.py new. Features that fail in game must stay default OFF for 007. Update PLAYTEST NEXT.txt (controller map, lean, syringe is off, training tips, noise off).

## Update 2026-12-03 00:35 (account 1 at 84%, window resets 01:50 local; reminder cron 01:54)
GOAL: playtest 008 by 20:00 on 12-03 (fix batch from owner feedback, tasks/FIXES.md 'Owner feedback after playtest 007' + 'Ideas inbox sorted 2026-12-03'). Playtest 007 is built (ac4cf8b installer fixes; installer test still flags DeathJingle + Hitman.ini restore).
Branch tips (not yet in main unless noted): fp-jitter 4580b2d (jitter + cinematic cursor + F12 look field), ui-4 ~148b173 (alt-tab, map key mitigation, ...), rating 8c0ee4b+ (target test, live stats), re-cutcontent f375304 (5 dialogue fixes), nonlethal f58e81e (crouch-walk fix), re-weapons (knife f0b4afe, lean, saves_items etc.), graphics 8fc3923+, saves (working), re-objectives (saves-engine research notes tasks/notes/re-saves-engine.md pending).
Account 2 (COMMS in J:\GameDev\claude account 2\COMMS): doing a2-integrate (merge all tips, build end to end), QA batch, 3 missing tests; owner policy: use ~80% of each window, ration Fable.
ship-speed session is ON HOLD by the owner (quick-playtest presets job waits for the owner's go in that session).
Steps: when A2's integration trial lands, merge a2-integrate into main, run `C47_SLOTS=6 python tools/ship.py ...`, then make_playtest.py (or quick path), update tasks/PLAYTEST NEXT.txt, notes for 008.
git commits here need GIT_COMMITTER_NAME/EMAIL env (ArchDome noreply) in this shell.

## Update 2026-12-03 21:55 (read ROADMAP.md + MANAGEMENT_PLAN.md first)
- Project runs ONE LANE at a time: current lane = SAVE SYSTEM (saves session owns it; design tasks/notes/saves-design-v2.md in the saves worktree J:\GameDev\C47-wt\saves; items 1.2 bodies (cannot reproduce 'gone': used the owner's C1_4 log), 1.3 walkers (14/21 fixed, uncommitted), 1.4 items (jade/poison), 1.5 health after death restart, 1.6 curtain on by default, 1.7 matrix, 1.8 C1_4 whole-sequence test with the walkthrough driver (branch walkthrough, re-objectives + A2)). Next lane: UI (menu style, blank Esc, health HUD auto-hide, alt-tab/borderless window).
- Parked sessions (notes committed on their branches): fp-walk (first-person jitter bisect: owner runs 165 fps), audio-009 (sleeping + Derringer sounds), fixes-009 resumed ONLY for alt-tab + borderless window (focus log), tex-upscale (v2 texture pack built; compare sheets in source-art/textures/compare; owner to judge).
- Owner pending: play playtest 010 (graphics max, start in C1_1) and report; finish two cut sentences (suspicion 'too easy to...', ammo-from-gun right click); F5-during-dialogue choice; disable scheduled task C47-A2-MailboxCheck in an ADMIN PowerShell (it flashes a console and steals focus); looks at texture sheets; windowed vs fullscreen: playtests use Resolution 1600x1200 (fullscreen-style).
- A2 (account 2, COMMS in J:\GameDev\claude account 2\COMMS): idle since ~18:45; needs an owner nudge: read MAILBOX.md and keep a Monitor on it; queue = save lane QA only.
- Merge state: main has everything merged except branches fixes-009, audio-009, fp-walk, tex-upscale, walkthrough, a2-poison, saves (uncommitted work in worktree). git commits in this shell: git -c user.name=ArchDome -c user.email=ArchDome@users.noreply.github.com commit ...
- My context was at 88%: compaction is due: everything above is the state.

## Update 2026-12-04 ~15:30 (coordinator now on Opus; owner away until ~1pm-2pm 12-05)
- GOAL until 2pm 12-05: research other Hitman games (headless runs + screenshots, documented in tasks/notes/re-*.md), keep the save lane going.
- Research sessions (start them in J:\GameDev\C47 so ReVa from .mcp.json loads; sessions started in J:\GameDev get no ReVa): h2-ragdoll-verify (worktree C47-wt/h2-ragdoll: H2 ragdoll = Jakobsen constrained particle system, SavePositions/LoadPositions; in-game save/load proof; port plan + prototype SavesRagdollPose=0), re-contracts (C47-wt/re-contracts: 47 animation port, syringe tests), re-bloodmoney-ai (C47-wt/re-bm-ai: guard AI, suspicion numbers). Game copies: J:\GameDev\H2-test, HC-test, HBM-test (originals untouched).
- Saves lane (saves-lane-2 session, worktree C47-wt/saves): main has everything through f830c4b. Matrix: all levels pass except C0_1 (known stall) and C4_3 (F5 ignored after intro). Next: owner repros (health after death restart, Uzi retry, C1_4 Madam/patrol guard late check). LimoDriver: a save at ~18 s still strands him.
- Notes merged: re-h2-saves.md (no ReVa), re-h2-bodies.md (WRONG verdict 'no ragdoll': H2's ConstrainedParticleSystem is the ragdoll; being corrected by h2-ragdoll-verify).
- A2 silent since 01:20 (needs the owner to wake it). Reset cron: next 17:52 (each run re-creates the next).

## Update 2026-12-04 evening (all research sessions idle at ~80-83% usage; wake them at the reset)
Main 0321129 has: H2 ragdoll proof + C47 prototype SavesRagdollPose=0 (face64a), Contracts notes (animations, syringe, disguise) + walk port contracts_walk=no + hc_repl driver, BM AI notes + bm_repl driver, Steam review analysis (tasks/notes/steam-reviews.md), saves repro checks 8a6d935.
Wake list after the reset (briefs: stop 92%/95%):
- re-contracts (local_65e1927e...): DirectInput hook (scripted input only, never pass the real devices through), then live disguise walk-past + syringe sedate/wait with screenshots (HC_GAME=J:\GameDev\HC-test2; mutex 'Hitboy' rename in hc_repl).
- re-bloodmoney-ai (local_bca01fb3...): render fix on the hidden desktop (TestCooperativeLevel / S_PRESENT_OCCLUDED), then live checks (disguise trust near same-outfit guard, armed range gate, light), settle whether same-outfit guards see through from proximity alone.
- saves lane 2 (local_14385358...): 5 idle C1_4 walkers (blocked on a path event before and after the save), C4_3 F5 ignored after intro, limo ~18 s edge.
- h2-ragdoll-verify: done; open: knife/poison deaths no ragdoll, dragged bodies untested; owner playtest before default on.
Owner items: post-grad plan files in J:\GameDev\post-grad (import into Notion; Notion connector is read-only here); roadmap grid https://claude.ai/artifact/SisQ84GXop4zRfBL1G3Wcb (republish after gates).

## Update 2026-12-04 ~21:00 (account at ~85%; reset 22:50)
- Main dbd4c1f: walker restart after a load (saved path end + WalkToAbsolute, 2.5 s after the load; cause = our placement vfunc 0x5a0 cancels the walk, see re-h2-walkers.md s.6). C1_4: Waiter_Yellow 3/3, herbalist 2/3, Waiter_Green 2/3. NEXT (saves lane): store path ends in the save file (new block like Extra/RG) so they survive a game restart; diagnose the misses; RestaurantGuards (patrol pauses).
- Also on main: ragdoll-pose prototype passes all harness cases (SavesRagdollPose=0; needs owner playtest); C1_4 item race fixed (ck_items_trim); C4_3 explained (no save window, 47 dies).
- Research done: H2 saves/ragdoll/walkers; Contracts animations/syringe/disguise (+ input hook); BM AI/blood (live). Unstarted owner cards: 'RE Contracts round 2' and 'RE Blood Money round 2' (add BM's sedative syringe).
- A2 silent since 16:29 (tasks at 17:58, 19:40 unanswered).
- 21:30: walker fix finished (main 029f600): restart uses the FRESH level's path end read before the placement; nothing in the save file needed; test_saves_c1_4 PASS incl. walker late check. Remaining save lane: C0_1 stall, C1_2 limo save at ~18 s, re-run C4_1 motion test on this build, owner playtest.
