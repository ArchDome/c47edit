# Work queue (what the next run picks up)

The short list of ready work, top = next. The backlog with every detail stays in tasks/FIXES.md; the owner's
view is the board (tasks/board). Scheduled work shifts (tasks/ROUTINES.md) and helpers take items from here.

## Rules
- Take the top item whose "needs game" fits: game items only when the AGENTS.md slot rule says a slot is free.
- Claim before starting: change `[ ]` to `[>]` and add `(who, date time)`. One item per run.
- Finish: `[r]` + branch + commit hash + the proof (command and its result). Only the coordinator or the merge
  gate turns `[r]` into `[x]` after merging. Blocked: `[!]` + the reason, then take the next item.
- Never delete an item or rewrite its "done when" to make it pass. If the check itself is wrong, say so under the
  item and mark it `[!]`. Reason: the check is what the owner trusts; changing it hides the problem.
- The coordinator (or the morning brief) adds items, in this format, with a runnable "done when".

## Items

- [x] Q58 (12-24: branch worktree-agent-a09da4093eab24686, in swarm-next) | needs game: yes | files: tools/tests/test_saves_input_lock.py, test_saves_f9_early.py, test_saves_tick_wrap.py (read first), plugins/c47menu/src/saves.rs | NEW in the 12-23 04:30 full run (ship 042) | (morning brief 12-23)
  Three saves tests fail, each again when re-run alone. input_lock: "W held through the load: walks at once", "no menu
  open after the load", "F5 after: Quicksaved". f9_early: "laptop: 'Can't load yet'". tick_wrap: "load 5 done". All
  passed before; suspect the saves-menu merge bfd89b7c (F5 = a new save each time, load from the main menu: the F5 text
  and the load path changed) or the sw-saves / Q55 merges. Log: tools/test-results/last_run.txt.
  Done when: run_all.py saves_input_lock saves_f9_early saves_tick_wrap all PASS, the cause is written in the item, and
  no check was loosened (if a check is stale after the owner's F5 change, say so here and mark [!]).

- [x] Q59 (12-24: e21467d9) | needs game: yes | files: tools/tests/test_lr_modkeys.py, test_messages.py, test_menu_overlap.py (read first); c47menu jump.rs, native_keys.rs, keys_page.rs | NEW in the 12-23 04:30 full run | (morning brief 12-23)
  Three failures that fit the jump-key merge 27d7e6f0 (owner 12-23: jump on Left Alt, fast forward to the middle
  button). lr_modkeys: "L Alt bullet time" False (L Alt is now jump by the owner's wish). messages: the fast-forward
  message band stays empty (12 px). menu_overlap: keys page row 19 label runs into its value at 640x480 and 2560x1440
  (the new Jump row?). The owner asked for the key move, so a test that still presses Left Alt is stale: update it to
  the new binds the way Q54c did; a real overlap on the keys page is a plugin fix.
  Done when: run_all.py lr_modkeys messages menu_overlap all PASS, and each fix says whether it was the test or the plugin.

- [x] Q60 (12-24: baff3435) | needs game: yes | files: tools/tests/test_take_menu_lock.py (read first), c47menu take-clothes entry, c47turn | FAILS again in the 12-23 04:30 run after Q14 (c38c5662) | (morning brief 12-23)
  Same symptom as Q14: menu entry '', after the pick nothing is held, 47 moved 216 cm after 1 s, outfit Hero -> Hero.
  The camera alignment from Q14 ran (12.6 -> 0.9 deg) and it still fails, so Q14's cause was not the whole story.
  Done when: run_all.py take_menu_lock PASS 2 of 2 and mutate.py take_menu_lock still red.

- [x] Q61 (12-24: 20ff850e) | needs game: yes | files: tools/tests/test_sound_channels.py (read first), the 16-channel Hitman.cfg change | NEW in the 12-23 04:30 run | (morning brief 12-23)
  Static part passes (Hitman.cfg 8 -> 16 channels, installer round trip fine); the in-game part reads "NumBuffers 16,
  the engine's settings block []" - the engine's sound settings were not found. Find out whether the test's read broke
  (an address / module change) or the engine really does not take 16.
  Done when: run_all.py sound_channels PASS, or the cause written with evidence and the item marked [!].

- [r] Q62 | needs game: yes | (c47-work-shift, 12-23 14:50) | branch q62-c3-1-compile a7bbb4dd (tools/rr_cut_chats.py + notes) | files: tools/re/compile_check.py (read first), C3_1 level scripts (tools/rr_*.py that touch C3_1) | NEW in the 12-23 04:30 run | (morning brief 12-23)
  compile_check C3_BudapestHotel/C3_1.zip: scripts 20, precompiled 1, compiled at load 18 -> MISSING 1. A C3_1 script
  no longer compiles at load. Find which script and which merge changed it (git log on the rr_* tools that write C3_1).
  Done when: python tools/re/compile_check.py C3_BudapestHotel/C3_1.zip --jobs 1 reports no MISSING.
  RESULT (c47-work-shift 15:10): Bartender.sdl, broken by cut_chats (99ae1519, 12-19): RRBarPoll passed System.GetTime()
  straight into Com.SetSceneFloat(..); the script compiler rejects a nested native call, so the C3_1 barman had NO AI
  since 12-19. Fix: time into a local first (same fix in the dormant C5_1 SWAT patch, unproven). Proof: before
  compile_check C3_1 -> "compiled at load 18 -> MISSING 1" rc 1; after -> "compiled at load 19 -> OK", rc 0. In-game
  swaps of Bartender.sdl only: stock 20/20, cut_chats 19/20, fixed 20/20. --errors' "HelpPoints" line is a gsc.py
  harness artefact (fails HotelGuest too). FOLLOW-UP: run_all cut_chats now FAILS: its default mode expects silence
  ("host never runs", which was this bug); the live barman says 2H at 3 s and 1B lands before capture_log. Test not
  changed here: coordinator decides (notes: tasks/notes/q62-c3-1-compile.md on the branch).

- [x] Q63 (12-24: golden exists) | needs game: no | files: tools/test-results/goldens/PC47/m60_model/ (new golden) | NEW in the 12-23 04:30 run | (morning brief 12-23)
  test_m60_model fails only on "NO GOLDEN" for m60_model/side_by_side (Q35's new M60 model). Look at the picture
  (tools/test-results/, the test's output), compare with the owner's M60 notes (Q35), then run the test once with --bless.
  Done when: run_all.py m60_model PASS, and the item says what the picture showed.

- [r] Q64 | needs game: no | (c47-work-shift, 12-23 10:50) | branch q64-untrack-c47load 3c504388 (+ notes fa504900) | files: .gitignore, tools/worktree_setup.py, tools/build_plugins.py (c47load.dll output path) | from Q10's hygiene report (12-23) | (morning brief 12-23)
  mod/assets/dsoal/c47load.dll is tracked in git AND rebuilt by every worktree setup, so nearly every worktree (and
  main right now) reads dirty; 55 merged worktrees look "changed" only because of it. Untrack it (and build to an
  ignored path if the build needs it), without changing what build_mod.py ships.
  Done when: in a fresh worktree, python tools/worktree_setup.py then git status --short shows no c47load.dll line,
  and python tools/build_mod.py still puts c47load.dll in build/ (checked by listing the file).
  RESULT (c47-work-shift 11:20): c47load.dll gitignored + git rm --cached; package_nexus stops if it is missing.
  Before: fresh worktree at e21467d9, worktree_setup.py then git status --short -> " M mod/assets/dsoal/c47load.dll".
  After: fresh detached worktree at 3c504388, same -> no lines. build_mod.py never copied c47load.dll (the done-when
  is off there): package_nexus.py puts it in build/nexus/.../data/assets/dsoal/c47load.dll - rc 0, 7168 bytes,
  identical to the built one; with the DLL moved away rc 1 "missing (run tools/build_plugins.py)".
  MERGE: main has the file modified locally -> git checkout -- mod/assets/dsoal/c47load.dll, merge, then
  python tools/build_plugins.py (the merge deletes the working copy). Notes: tasks/notes/q64-untrack-c47load.md.

- [>] Q19 | needs game: yes (after 11:00 on 12-22) | (old coordinator session, 12-22 07:20) | files: tools/re/walklib.py, tools/re/play_c1_3.py, tools/re/walks/C1_3.ini (branch play-c13)
  C1_3 bot: the drag to the sewer was seen (try25, 6.5 m in 50 s, guard alarm at 3:02). Give the drag the same witness
  check as the gun and a shorter route to the sewer; then sewer, frisk, wire, amulet drop, escape car.
  Notes: tasks/notes/playthrough-c1_3.md (play-c13). The owner asked to see the bot play C1_3.
  Done when: a recorded run reaches the next unrun step (sewer) unseen, video in tools/test-results/playthrough/.

- [x] Q38 | needs game: yes | files: plugins/c47menu/src/load_lock.rs, checkpoint.rs (read first) | ANTIGRAVITY J7 (12-22, tasks/REVIEWS.md "2026-12-22 concurrency" on branch antigravity 5ffca3a) | (swarm sw-saves, 12-22 18:20) | MERGED with sw-saves (brief 12-23: branch in main; test_saves_lock_bridge, mutate red - tasks/notes/sw-saves.md)
  Two load-lock bugs from a code review: (1) lk_bridge `tick | 1` even-tick wrap + SWALLOWED written from two threads
  without atomics; (2) LK_LOCKED=0 is cleared before resend_held / crouch_release, so a crouch pressed in that gap is
  cancelled by the synthetic WM_KEYUP. Risks: OURS_DOWN refcount race, REAL_GAKS / GAKS_DEPTH, ck_abort() vs WM_CK 2
  past CK_STEP1 (1837415). Goes with Q20 (swarm session 4, saves). Done when: each bug has a test that fails first.
- [x] Q39 | needs game: no first | files: tools/tests/run_all.py | ANTIGRAVITY J4 (tasks/notes/ship-test-step-antigravity.md, b0d1aea) | (swarm sw-tools, 12-22 18:20) | merged 0e2f921e 12-22 (sw-tools; test_run_order; a real budgeted ship unproven)
  Quick-ship test step: keep 180 s of the budget for solo retries (retry deadline = budget + 300 s), retry laptop
  failures first (history: 79.5% of laptop failures pass alone on the PC), order by risk + least recently run +
  duration instead of A-Z (test_t* .. test_w* were always cut). Its proposed diff is in the note. Swarm session 10.
- [x] Q40 | needs game: yes | files: c47gfx startlog.rs | ANTIGRAVITY J1 review (12-22) | (swarm sw-gfx, 12-22 18:20) | merged b3906c31 12-22 (sw-gfx; test_exit_record)
  Log ExitProcess (and its caller) in the start-up record, to explain the 041 launch at 12:24:38 that vanished at 9 s
  after "game window in front" with no fault event.
- [x] Q37 | needs game: yes (UNMUTED) | files: hear-bark lines (installer: "Sounds/Speech: 3 hear-bark lines added"), c47menu alert / noise / suspicion barks, tools/rr_weapon_sounds.py (read first) | OWNER 041 (13:10) | (swarm sw-audio, 12-22 18:20) | merged 4a1d9efa 12-22 (sw-audio; stock data: C1_2 gang arbiters' BCSound = C5's Swat_Com2; test_no_swat_c1_2 mutate proven)
  C1_2: in combat you can sometimes hear SWAT radio chatter (C1_2 has no SWAT). Candidates: the suspicion hearing
  barks (030) borrowing SWAT voice lines for any guard; weapon_sounds copying a sound set with SWAT lines from a clean
  mission into C1_2; hitman_oneliners / guard combat barks picking the wrong voice set. Find which line plays (the
  session log's 'dialogue' rows, or log every speech start in a C1_2 fight). Done when: no SWAT line can play in C1_2
  (a test lists every speech line a C1_2 fight can start).
- [x] Q36 | needs game: yes (UNMUTED, hidden desktop) | files: tools/rr_extra_sounds.py apply_hero, c47menu hit / sound code | OWNER 041 (13:05) | (swarm sw-audio, 12-22 18:20) | merged 4a1d9efa 12-22 (sw-audio; test_pain_voice all 13 levels, mutate red; volume 41-44 vs guards 50-65: owner asked)
  "I'm not hearing any pain grunts from 47" (played C1_4, C2_2, C4_1; got hit many times, session log 'hit' rows).
  hero_voice = yes (47's Hitman_Pain set added to C1_1 C1_4 C2_1 C4_3 C5_1; the other levels have it stock), but
  test_hero_voice only checks the data, never that the sound plays. Check: (1) the 041 install's levels (installer
  re-zips every level for the Contracts port) still have the "Hitman" set with Hitman_Pain; (2) in an unmuted
  headless game, shoot 47 and catch the PlaySound "*Pain*" call / the channel that starts; (3) Hitman.cfg sound
  settings carried from 040 (written by a stray run at 00:34, see Q29). Done when: a test fails when no pain sound
  starts on a hit, and passes in every mission level.
- [x] Q34 | needs game: yes | files: plugins/c47menu/src/firemode.rs, overlay.rs (inventory / weapon box text) | OWNER 041 (12:15, explained 12:50) | (swarm sw-firemode, 12-22 18:20) | merged a436416d 12-22 (sw-firemode; test_fire_mode_label mutate proven)
  The fire-mode label ("(auto)" / "(semi-auto)", drawn above the weapon box) is a separate white HUD element: the owner
  doesn't like it. Wanted (as in the old FIXES note): the mode is part of the weapon's own text, next to the weapon name
  in the inventory / weapon box (e.g. "UZI (auto)"). Remove the separate label. Done when: a picture test shows the mode
  inside the weapon name text for an auto-capable gun, nothing extra on screen, and X still toggles it.
- [x] Q35 | needs game: yes | files: new tools/rr_m60_model.py (pattern: tools/rr_new_pistols.py, the 3-part hi-res Hardballer) | OWNER 041 (12:50) | (swarm sw-m60, 12-22 18:20) | merged 6c172038 12-22 (sw-m60: test_m60_model mutate red; back / ground / C4 pick-ups not seen in game yet)
  Hi-res M60 in the game: the shop menus have a high-resolution M60, but it is stored as several separate pieces.
  Arrange the pieces into the full gun (as the shop shows it), save it as ONE object, and use it in place of the
  low-res in-game M60 (in hand, on the back / ground, pick-ups). Done when: a golden picture of the in-hand M60 next to
  the shop's model, the pieces lined up (no gaps or offsets), and no change to its stats or hold pose.
- [x] Q24 | needs game: yes | files: plugins/c47menu/src/throw*.rs, c47turn (read first) | PLAYTEST 041 (owner 12:07)
  CAUSE (12-22 13:00): not a code bug. 041 was made with preset none (make_playtest's old default); 040 ran
  playtest023, which turns on throw_any, knives, disarm, suspicion, LiveTimer, slow-mo meter, Armory... 041's
  c47menu.ini had [Throw] Enabled=0. Fixed: playtest023 applied to 041; make_playtest now keeps the last playtest's
  preset (last_preset, test_make_playtest_preset).
  "I'm not able to throw weapons anymore, or anything" (C2_2, after F5/F9 at 12:07:21-22). Likely combat-fix 2f3f81f
  (stale throw events dropped after a load / hold-G let go on focus loss). The session log has no G key rows near it.
  Reproduce: C2_2, F5, F9, then G with a knife and with a gun. Done when: throwing works after a load + a test for it.
- [x] Q25 | needs game: yes | files: plugins/c47menu/src/rating.rs, suspicion.rs (read first) | PLAYTEST 041 (12:05)
  C1_4 after a load: no suspicion HUD and no mission timer. Same area as Q21 (ai-fix 46fb19e: rt_level_frame,
  sus_hero dead-47 rescan). Do Q21 and Q25 together.
  CAUSE (12-22 13:00): the same missing preset as Q24 (suspicion and LiveTimer are playtest023 switches). Q21 stays open.
- [x] Q26 | needs game: yes | files: plugins/c47menu/src/saves.rs (patrol re-entry, 7318659) | PLAYTEST 041 (12:05) | (swarm sw-saves, 12-22 18:20) | MERGED with sw-saves (brief 12-23: test_saves_waiters PASS, stuck waiter not reproduced; owner eyes-on in 042)
  C1_4 after loading a save: the green waiter is stuck on his path, the yellow one walks (F12 snapshots 001-002).
- [x] Q27 | needs game: yes | files: (crash) HitmanDlc.dlc+0x9f710, c47menu dog / alert code | PLAYTEST 041 (12:14) | (swarm sw-crash-c22, 12-22 18:20) | merged 46232bc8 12-22 (sw-crash-c22: GeomGuard teardown guard, test_c2_2_dog_death mutate proven; root cause still open: Q44); cache fix 0c001628
  Crash 0xc0000005 at HitmanDlc.dlc+0x9f710 in C2_2, gt 409.9: Doberman2 AttackHitman > BiteHitman, PatrolE
  sPatrol > AttackTarget, 47 health 28. Deep recursive stack (+0xab10d/+0x1ec0d8). crash_121419.txt in the 041 Feedback.
- [x] Q28 | needs game: yes | files: plugins/c47gfx (start-up patching), c47load | PLAYTEST 041 (12:14, 12:24)
  FIXED (merged 12-22 ~15:00, branch q28-startup-race 953d0a8 + aecccfe): event 1000 = c47gfx.asi+0x9cd2 write fault in
  memcpy while patching; plugins re-protected pages another plugin was writing. common/vprot.rs safe_vp + write_code.
  test_vp_race PASS, mutate proven (C47_RAW_VP=1 = game dies); 16 + 35 regression tests; Antigravity review clean.
  The 12:24 vanish (no fault event) is Q40.
  The game would not start right after a crash: startup_121428 stops at "hitmandlc.dlc loader ready, patching";
  startup_122438 stops at "game window in front" (hitman.exe gone at 9 s). The next launch worked both times.
  test_first_launch has failed 1 of 2 launches as "flaky" (nightly 12-22, ship 041): treat it as this real bug.
- [x] Q29 | needs game: no | files: tools/make_playtest.py (kept Hitman.cfg), installer defaults | PLAYTEST 041 (12:00) | (swarm sw-tools, 12-22 18:20) | merged 0e2f921e 12-22 (sw-tools; MusicVol 0 -> 90, --check on a copy, headless refuses playtests/; the cause above was wrong: 040's MusicVol=0 was the owner's 12-19 quit)
  Likely cause (Antigravity audit 12-22 15:32, REVIEWS.md): `make_playtest.py new ... --check` runs re/smoke.py
  (sound=False) with C47_GAME=<the playtest folder>, so a muted check writes MusicVol=0 (and startup_*.txt in Feedback/)
  into the owner's playtest; line ~202 also copies Hitman.cfg as is. Fix: run --check on a copy or restore Hitman.cfg
  and Feedback/ after it; never ship MusicVol=0. Done when: a game-free test shows --check leaves Hitman.cfg unchanged.
  Music at 0% on start: 041 kept 040's Hitman.cfg, which had MusicVol=0. That file was written 12-22 00:34, when
  something launched playtest 040 (startup_003259.txt) - probably a muted test run on the owner's playtest folder.
  Owner: music should be 90% on start. Fix: find who ran 040 at 00:32 and stop it; installer/new playtest default
  MusicVol=90; never carry a MusicVol=0 over.
- [x] Q30 | needs game: yes | files: plugins/c47menu/src/turntable.rs, tt_format.rs | PLAYTEST 041 (12:07) | (swarm sw-gfx, 12-22 18:20) | merged b3906c31 12-22 (sw-gfx; test_turntable_zfight)
  Load-screen Silverballer turntable: shimmer and z-fighting (gfx-fix changed the turntable per GL context).
- [x] Q31 | needs game: no | files: binoculars marker (owner decision) | PLAYTEST 041 (12:08, snapshot 003) | (swarm sw-firemode, 12-22 18:20) | merged a436416d 12-22 (BinoDistance default 0)
  Binoculars: the "M" marker is misplaced. Owner: low priority, disable the feature.
- [x] Q32 | needs game: yes | files: suspicion / spotting ranges in C4_1 | PLAYTEST 041 (12:19, snapshots 006-007) | (swarm sw-jungle, 12-22 18:20) | merged 30eacf1d 12-22 (sw-jungle; JungleFarCm 2000 = owner's number to tune; 11 s Dist3Meters freeze not reproduced)
  Jungle detection ranges too long; a guard behind a tree root does nothing at all.
- [ ] Q33 | ideas (owner, 041): stairs a bit janky; some strafe / crouch slide; smoother LOD fade-in at distance
  (C2_2, snapshots 004-005); lasting bullet wounds. Not for now - IDEAS list.
- [x] Q21 | needs game: yes | files: plugins/c47menu/src/rating.rs, suspicion.rs, slowmo.rs, badass.rs (read first) | (swarm sw-rating, 12-22 18:20) | MERGED 12-22 23:35 (6a27fcf1; test-only fix, laptop frames vs real ms proposal open)
  test_rating_level_tag: one of C3_1 / C4_1 / C5_1 shows 0 slow-mo frames 8 s after the laptop (a different level each
  run). Main b2f497b: 6 of 7 attempts failed; ai-fix tip 6f2193a: failed; its parent 3e3c4e1 (C47-wt/ctl-3e3c, built):
  3 runs pass, 2 of them only on the solo retry. So it was flaky before and ai-fix (46fb19e: rt_level_frame, sus_hero
  dead-47 rescan, objective reset per copy) made it much worse. sm_frame counts only while badass PLAYING (mission UI
  frames, no laptop / pause / load). Find what keeps PLAYING false; first check whether the test's single Esc lands
  after the laptop already went down (pause menu up = 0 frames: use the laptop_off pattern of test_saves_f9_early).
  Done when: 5 of 5 runs pass on main and mutate.py rating_level_tag still goes red. Delete C47-wt/ctl-3e3c after.
- [x] Q22 | needs game: yes | files: tools/tests/test_graphics_menu.py, test_graphics_resolution.py, test_first_resolution.py, test_dpi_aware.py | (swarm sw-tools, 12-22 18:20) | merged 0e2f921e 12-22 (sw-tools; SKIP with no wide display, test_wide_display_skip)
  The owner's 2560x1440 main monitor dropped out of Windows overnight (DisplayPort sleep?): from ~05:00 only DISPLAY2
  (1080x1920 portrait) was seen and graphics_menu failed "all sizes incl. widescreen". At 11:00 both screens were back.
  Make these tests independent of which monitors are awake (or SKIP with a clear reason when no wide display is
  attached) - never a FAIL that depends on the owner's monitor sleeping. Left out of 041 for this reason.
- [x] Q23 | needs game: no first | files: tools/build_mod.py, tools/anm_crouch_port.py (read first) | (swarm sw-tools, 12-22 18:20) | merged 0e2f921e 12-22 (sw-tools; build_mod adds the own clips; installer OWN_CLIPS=False)
  Since 013463c the installer's crouch step adds C47's own clips (RR_Mir_UB_Reload_Gun, RR_Mir_Ub_Reload_Gun02,
  RR_SideStep_Left/Right, RR_Walk_Right_Shift) to every mission level even with no Contracts; build_mod's release and
  TEST levels don't have them (C1_1 Pack.ANM 4097959 vs installed 4143207). So headless tests never see the shifted
  walk-right or the mirrored reloads unless they port them themselves. Decide: build_mod adds the own clips too (then
  test_install_cli's own_clips_level special case, d21a6d7, can go), or document why not.
- [x] Q20 | needs game: yes | files: plugins/c47menu/src/load_lock.rs, saves.rs (bridge) | (swarm sw-saves, 12-22 18:20) | MERGED with sw-saves (brief 12-23: LockBridgeFix, mutate red; but saves_input_lock FAILS again in the 12-23 04:30 run -> Q58)
  From crouch-fix: lk_bridge stamps tick|1, so a reader in the same even tick sees now-br = -1 and treats the lock as
  not bridged: the input lock can drop for a moment right after saves.rs sets the bridge. crouch-fix's fix made
  test_saves_input_lock fail 2/2 for an unknown reason, so it was left out.
  Done when: a test shows the drop (red), the fix makes it green, and saves_input_lock still passes 3/3.

- [x] Q18 | needs game: yes | files: tools/tests/test_playthrough_messy.py (read-only first), plugins/c47menu/src/saves.rs (saves-fail helper owns it now) | (swarm sw-saves, 12-22 18:20) | MERGED with sw-saves (brief 12-23: no load-side health bug in 40 loads; messy C1_4 passed in the 12-23 04:30 full run)
  NEW in nightly 12-22: playthrough_messy --levels C1_4 FAIL: step 24, 47's health 111 after the load, saved [147, 147]
  (baseline 12-21 C1_4 PASS). Saves changes since then: aa5aec0 same-name spots, 9a90fea replay waits, 7318659 patrol
  resume. Reproduce with the same seed (tools/test-results/soak/), find what lowers health during/after the load.
  Done when: cause written with evidence; a fix makes C1_4 PASS on 2 runs and mutate.py shows the check red.

- [x] Q12 | needs game: yes | files: tools/tests/test_pause_difficulty.py, plugins/c47menu/src/pause_diff.rs (read first) | (c47-work-shift, 12-22 06:46) | branch q12-pause-difficulty 2ce4b50 (tools/re/headless.py) | merged 475da0a 12-22; pause_difficulty passes on main
  Cause: harness, not plugin. Since 376ec72 (System.dll gate) HitmanDlc.dlc maps inside headless' frame-1 wait, so the own_profile
  name patch (Hitman.sav -> rrXXXX.sav) was never applied: all 130 own_profile tests used the shared Hitman.sav. Fix applies pending
  patches in that wait; start-up raises if one is still missing. Proof: before run_all pause_difficulty FAIL (file hash 38133 x3);
  after run_all pause_difficulty "1 of 1 passed"; mutate.py pause_difficulty -> proven (baseline PASS, both sabotages red).
  Re-run Q13 keys_page and Q18 playthrough_messy (own_profile users) after the merge. Notes: tasks/notes/q12-pause-difficulty.md.
  NEW in nightly 12-22 (baseline 12-21 PASS): "click: profile written" FAIL. Coordinator run alone 04:15: the plugin
  reads the new difficulty back (0->1->2->0) and counts 3 profile writes, but the profile file's hash never changes
  (1630 all three clicks). The test only gained a MUTATE line since the baseline (fef5019). Find why the file is
  not written (deferred write on c47menu's real-time worker vs lockstep advance? a different path?).
  Done when: the cause is written in tasks/notes/<branch>.md with evidence; a real plugin bug gets a fix + test PASS +
  mutate.py red; a test bug gets a fix that still goes red under mutate.py. Never loosen the check.

- [x] Q13 | needs game: yes | files: tools/tests/test_keys_page.py, plugins/c47menu/src/keys_page.rs (read first) | (c47-work-shift, 12-22 10:50) | branch q13-keys-page dc20813 (test only) | merged f1e4a90 12-22; keys_page passes on main
  Fix: the test clicks Camera distance at its drawn rect from c47menu_op_rows (row 3 of 31 drawn y 130.9-144.5; the old
  fixed-pitch click y 146 hit row 4). Proof: before run_all.py keys_page FAIL (rebind on the page); after "1 of 1 passed"
  x2, rebind: capture armed 14, Camera distance now J, ini CameraDistanceKey=74; mutate.py keys_page -> proven
  (baseline PASS, OptionsRows=0 red by verdict). Notes: tasks/notes/q13-keys-page.md.
  NEW in nightly 12-22: "rebind on the page" FAIL. Run alone 04:12: capture armed 15, after J the row and the ini
  still say G (CameraDistanceKey=71, the test's starting key). The test only gained a MUTATE line (fef5019). The test
  puts RR mappings in Hitman.cfg (cfg_keys) - check whether a rebind now has to go through Hitman.cfg (native_keys.rs,
  041 item 166) or the J press never reaches the capture. Same done-when as Q12.
  CAUSE (menus-fix helper, 07:05): a test bug. Since d80ed59 added the Performance readout row, 31 rows make each row
  13.6 px tall; the test clicks y 146 (written for 16 px rows) and hits row 4 (Switch shoulder). Fix: click the row
  rectangles from c47menu_op_rows, as test_native_keys_clear does. So the 041 'known issue' line is wrong: remove it.

- [x] Q14 | needs game: yes | files: tools/tests/test_take_menu_lock.py (c47menu take-clothes entry, c47turn) | (swarm sw-rating, 12-22 18:20) | MERGED 12-22 23:35 (6a27fcf1; test set-up: align camera)
  NEW in nightly 12-22: menu entry '' and after the pick nothing is held (47 moved 214 cm after 1 s, outfit Hero ->
  Hero). Test unchanged except a MUTATE line (5b8fba3). Suspect a plugin change since 12-21 01:00 (movement merges
  637db13 / SneakLegs, saves). Same done-when as Q12.

- [x] Q15 | needs game: yes | files: tools/tests/test_soft_shadows.py | (swarm sw-gfx, 12-22 18:20) | merged b3906c31 12-22 (sw-gfx; part A measured an off-screen texture)
  NEW in nightly 12-22: part B contact vs plain AO brightness x0.9719, brighter pixels 0.015 % -> FAIL (failed on the
  laptop and alone on the PC). 5b8fba3 moved its temp plugin folder from C: temp into test-results and added
  SOFT/CONTACT switches: check that change first (plugin_call key / ini next to the copy). Same done-when as Q12.

- [x] Q16 | needs game: yes | files: tools/tests/test_walk_feet.py (c47turn read-only) | (swarm sw-movement, 12-22 18:20) | merged 12-22 (sw-movement 36d1560c; --only crouch_d red with CrouchKeepClip=0, full-run mutate entry not reliable: documented)
  NEW in nightly 12-22: FAIL. Coordinator run alone 04:10 (tools/test-results/triage_walk_feet_1222.txt): only crouch_d
  (crouch-walk right) fails: planted toe slide median 0.27 (limit 0.2), 95 % 0.53, only 56 stance frames (other crouch
  phases 458-765). No c47turn change after 637db13 (crouch kneel: clip leg wins over foot IK, 12-21 21:46): likely that
  merge. Player-visible: 041 item 181. Overlaps the crouch-fix helper. Gates from e9dd110 / 637db13 (12-21 21:46). Same done-when as Q12;
  limits stay as they are.

- [x] Q17 | needs game: yes | files: tools/tests/test_ingame_graphics.py | (coordinator; run_all PASS, no LEAK; mutate.py proven)
  FAIL(log) in nightly 12-22: the test changes Hitman.cfg (ShadowDetail 2 -> 0) through the in-game graphics menu and
  leaves it; run_all's guard put it back. Make the test restore the cfg itself (as test_options_menus does, 1ec0ef5).
  Done when: run_all.py ingame_graphics PASS with no LEAK line, and mutate.py still red.

- [ ] Q1 | needs game: yes | files: tools/tests (audit batches 9-13 tests) | (coordinator, 12-22 00:30) | (claim expired 12-23)
  Prove the audit batches 9-13 sabotages with tools/tests/mutate.py, one test at a time, RUN_ALONE tests alone.
  Done when: each "ready" row in tasks/notes/audit-batch9..13.md is marked proven (red with sabotage, green without)
  or has a written reason. Notes: clean-install STOCK tests need the GOG FRESH link (main checkout).
  Also (batches 6-8, merged b29b0df): re-prove perf_overlay (PC), native_version_text, native_subtitles; run
  playthrough_messy on the PC; find a better sabotage for lean_wall_shot. Before each laptop proof: remote.py forget mutate.py.

- [x] Q2 | needs game: yes | files: plugins/c47menu/src/saves.rs, checkpoint.rs | (merged 1a75a4b 12-22 ~07:30; coordinator helper saves-fail, 12-22 00:25; also takes bughunt finding 2)
  Saves bug hunt findings 1 and 3 (tasks/notes/bughunt-saves.md in C47-wt/swarm-notes): a failed load still
  restores NPCs/doors/items over the mission start; the loading curtain has no time limit (soft-lock).
  Done when: a test forces the replay to give up and sees "load failed" and no half restore; a test stalls step 2
  and sees the curtain drop with a message within its limit; both mutate-proven.

- [x] Q3 | needs game: yes | files: tools/tests/test_quick_items.py, plugins/c47menu (quick items) | (c47-work-shift, 12-22 02:50) | branch q3-quick-items 0504eae (notes only, no code change)
  test_quick_items fails in the nightly: a quick key opens no item menu (ValueError on empty rows). Find the cause.
  Done when: test_quick_items passes in the full run, or the cause is written down and it is a real plugin bug with a fix.
  Proof: already fixed by 1ec0ef5 (test Hitman.cfg leak from test_options_menus + spare key vs RRBinoculars; not a plugin bug).
  history.jsonl: full run 20261221-040654 FAIL (min() empty) -> full run 20261222-040439 (partial false) test_quick_items PASS.
  Q4 real_loader also PASS in that run (same cause).

- [x] Q4 | needs game: yes | files: tools/tests/test_real_loader.py, plugins/c47load | PASS in nightly 12-22 (cause: 1ec0ef5 cfg leak, see Q3)
  test_real_loader fails in the nightly; the only kept log (12-03) shows the ASI loader loading no plugins.
  Done when: passes in the full run, or the cause is written down.

- [x] Q5 | needs game: no | files: tools/tests/test_load_theme.py, test_saves_item_menu.py | (c47-work-shift, 12-22 14:50) | branch q5-judging-checks c5e0993 (+ c47menu loadscreen.rs, lib.rs) | merged dde2933 12-22; saves_load_theme, saves_item_menu, first_launch 3 of 3 on main
  Done: item_menu gives 47 the piano wire before the first save and compares each load with the SAVED menu (MUTATE const
  SV_SKIP=128). load_theme runs with sound=True and judges the DirectSound mute (the OpenAL listener gain reaches none of
  the game's sounds, dsmute.rs); new ini [Menu] LoadScreenMute (default 1) is its sabotage. Found + fixed a player bug:
  the load theme's fade-out cut off dead about every second load (tick|1 wrap in loadscreen.rs' stream thread).
  Proof: mutate.py saves_load_theme -> proven (baseline PASS; LoadScreen=0 and LoadScreenMute=0 red by verdict);
  mutate.py saves_item_menu -> proven (baseline PASS; feature_off saves and SV_SKIP=128 red by verdict); fade 3 of 5
  attempts failed before the fix (one read -1 ms), 4 of 4 PASS after (2000-2015 ms). Notes: tasks/notes/q5-judging-checks.md.
  Two checks that cannot fail (audit batch 10): load_theme's 3 sound checks pass via the no-device branch; item_menu
  compares the load with the fresh level. Make them judge (start with sound=True; compare with the pre-save menu).
  Done when: mutate.py shows each red with its sabotage and green without.

- [r] Q6 | needs game: no | files: test_sa_circle.py, test_profiles.py, test_respawns.py, test_rating_stats.py | (c47-work-shift, 12-22 18:48) | branch q6-stock-switches 4cb696f (+ c47menu respawn.rs, lib.rs one line)
  Done: stale --stock runs removed (sa_circle, profiles, respawns; rating_stats' docstring). New c47menu ini [Menu]
  EngineRespawnOff (default 1) skips only respawn.rs' 0 / 0 write: test_respawns' MUTATE (was LaptopKeys=0, set-up only).
  test_profiles makes the profile folder before seeding it (Enabled=0 crashed with FileNotFoundError, now ends in its verdict).
  Proof: mutate.py respawns / sa_circle / profiles / rating_stats -> each "proven" (baseline PASS, sabotage red by verdict).
  sa_circle's step 2 (no auto-hide) has no sabotage: that code is gone. Notes: tasks/notes/q6-stock-switches.md.
  Stale `--stock` switches that copy main's plugin (which now has the feature), and rating_stats' documented
  `--stock` that does not exist. Replace with module switches mutate.py can reach.
  Done when: each has a MUTATE entry that goes red, proven.

- [r] Q7 | needs game: yes | files: plugins/c47menu/src/menu.rs | (c47-work-shift, 12-22 22:58) | branch q7-menu-pointer 851038ff (code 2c19b2e4; + lib.rs 1 line, frame_pacing.py, new test_menu_pointer_scan)
  Done: after one full miss pointer() uses the ZWindows roots' MousePointer handle (+0xd2, HitmanDlc 0xfd45550) and a
  time-sliced table sweep (whole table per ~300 ms, spread over frames); [Menu] PointerSweep=0 = old scan (sabotage).
  Proof: run_all.py menu_pointer_scan PASS (pc, 233 s); mutate.py menu_pointer_scan --no-baseline -> red (verdict) under
  PointerSweep=0. frame_pacing.py C1_2: old path 82 full scans / 26 s, new 0 full scans (1637 sweep slices), 0 hitches
  stand/walk/turn, max frame 7.6 ms. NOT RUN: menu regression tests (menu_keys pause_difficulty laptop_keys
  bino_distance): no exclusive slot before the 00:45 cut-off - run them before merging. Follow-up found: input.rs
  menu_up_worker full-scans every 100 ms on the worker thread with no pad connected (notes/q7-menu-pointer.md).
  Performance: menu.rs pointer() scans the object table every 300 ms while no menu is up (PLAN_1224 §3).
  Done when: frame_pacing on PC shows the 300 ms spike gone; menu tests still pass.

- [ ] Q8 | needs game: yes | files: plugins/c47menu/src/saves.rs (thumbnail)
  Performance: the save thumbnail grab every 2 s gives one late frame (C1_2 hitch every 2.00 s).
  Done when: frame_pacing shows no 2.00 s period; saves thumbnail tests pass. After: patrol-face merged.

- [x] Q9 | needs game: no | files: tasks/notes, docs | (owner-decisions a9d0235, merged 97ccc6e)
  Owner decisions list for Thursday: one page, plain English, each question with the options and a recommendation
  (test_npc_collision default, street civilians, guard forgetting, bomb/suit legality, voice, HeadFollow,
  enforcers, scipy on laptop, sneak by difficulty, fog_grade specks, foot_stance stop, wide sea, plus the
  "Owner decisions needed" section of FIXES.md).
  Done when: tasks/notes/owner-decisions-1224.md exists and each line has options + recommendation.

- [r] Q10 | needs game: no | files: C47-wt (report only) | (c47-work-shift, 12-23 02:50) | branch q10-worktree-hygiene 9528592e (new tools/worktree_hygiene.py, read only)
  Done: tasks/notes/worktree-hygiene.md (on the branch): 32 merged + clean (20.1 GB); 75 merged with changes, 55 of them
  only the rebuilt c47load.dll / plugins (~66 GB); 31 not merged; 98 non-worktree folders in C47-wt (864 MB); 519 logs
  older than 14 days (1.9 MB). Proof: worktree_hygiene.py --check FAIL (no report) before, PASS (32 of 32 listed with a
  size) after; dropping one row from the report -> FAIL (missing 1). Notes: tasks/notes/q10-worktree-hygiene.md.
  Worktree hygiene: list worktrees whose branch is merged into main and clean, and log files older than 14 days in
  C47-wt. Report only, delete nothing. Done when: tasks/notes/worktree-hygiene.md lists them with sizes.

- [x] Q11 | needs game: no | files: tools/scheduled_backup.py, tools/ship.py | (ship-lock 8a3bdef, merged 6c3d30e; test_ship_lock 16/16, mutate proven)
  Antigravity review (REVIEWS.md line ~313): scheduled_backup checks ship.lock only at start, so backup_to_fork can
  race a ship that starts meanwhile; ship.py overwrites ship.lock without checking who holds it. Re-check the lock
  before backup_to_fork; make ship.py refuse when a live lock exists (stale = holder pid gone).
  Done when: a small game-free test creates a live lock and shows both scripts refuse, and a stale lock is taken over.

- [x] Q41 | needs game: yes | files: tools/re/headless.py (patch_memory, _apply_patches) | Antigravity review of Q12 | (swarm sw-tools, 12-22 18:20) | merged 0e2f921e 12-22 (sw-tools; patches at LOAD_DLL, test_own_profile)
  (a) patch_memory restores the old protection from outside the process while plugins patch the same module at
  start-up (Q28's race, cross-process); leaving 0x40 on data pages avoids it. (b) the 20 ms poll can still miss the
  first Hitman.sav read; the non-lockstep start-up path never raises on unapplied patches. Done when: own_profile is
  applied before HitmanDlc runs (or proven), and both start-up paths raise on unapplied patches.
  (c) headless.mutate_plugins decides 'shared' from its OWN checkout's mod/ and build/: a C47_WALK_ASI pointing at
  another checkout's mod/assets/plugins counts as private and gets an ini written in place (left c47turn.ini in
  play-c13, 12-22). Treat any .../mod/assets/plugins or .../build/ folder as shared.
- [x] Q42 | needs game: yes | files: plugins/c47turn/src/lib.rs (turn-in-place / sidestep clips, sneak slot fix-ups CROUCH_FIXED / swap_slot) | from the C1_3 bot (Q19), 12-22 17:05 | (swarm q42-sneak-nan, 12-22 18:20) | merged c6154880 12-22 (cause: StayDown copied the whole sneak idle slot over Std_Pose; test_sneak_stop, mutate proven)
  47's position turns NaN when sneak (Space) is pressed right after a standing turn. Deterministic. Health and the hero
  pointer stay; x/z go NaN on the 3rd frame (frames 1-2 jump 30 then 50 cm in 1/30 s), y stays. A player can hit it.
  Repro (play-c13 f1630ab, plugins from main 025f549): in J:\GameDev\C47-wt\play-c13\tools,
  PYTHONPATH="J:/GameDev/mind palace/tools;J:/GameDev/C47-wt/play-c13/tools/re" C47_LOW_PRIO=1 C47_WALK_TRACE=1 C47_WALK_DOOR_SNEAK=1
  python re/play_c1_3.py --until red --no-video --tag <name>  -> fails ~91 s game time at (2084, 14, 5362), yaw 173.
  Trace: tools/test-results/playthrough/C1_3_2026-12-22_1705_frames_novideo.log (and C1_3_*_q42_repro.log, 102 s).
  C47_WALK_DOOR_SNEAK=1 is needed since the bot sneaks only at real doors now (play-c13, 12-22).
  Prime suspect (Antigravity 12-22 17:32, REVIEWS.md): head_fix (c47turn lib.rs ~334-347). With SteadyHead=0 (default
  since 020) a sneak press sets sneaking even with ContractsSneak=0; line ~343 sees h != c.std and copies all 0xa4
  bytes of STD_SAVE (idle slot, zeroed step / root-motion data) over the turn slot that is playing (SLOT_TURN[k]),
  then ~344 writes RR_Sneak_Turn90_* into +0. Check first: the repro with [Turn] SteadyHead=1.
  RESULT 12-22 17:59: SteadyHead=1 is still NaN on frame 3 (after a 56 cm jump; log C1_3_2026-12-22_1759_q42_steady1.log),
  so head_fix's STD_SAVE copy alone is not the cause. Look at what a sneak press changes in the first 2 frames.
  Ruled out: [Move] ContractsSneak=0 (identical frames). With c47turn off the run takes another path and never reaches
  the state, so c47turn is likely, not proven. Suspects: an interrupted turn-in-place / sidestep clip (jitter starts
  before Space), or the sneak slot fix-ups on a sneak press mid-turn.
  Done when: a headless test (C1_3 or a smaller level) turns 47 on the spot, presses Space, and shows a finite
  position; red with the cause put back (MUTATE); no regressions in the crouch / sneak / turn tests.
- [x] Q43 | needs game: yes | files: plugins/c47turn (FreeLook, run start after a held turn) | from q42-sneak-nan (12-22 19:20) | (sw-movement, 12-22 21:45) | MERGED 12-23 00:40 (crouch_turn re-run pending)
  FreeLook while running turns 47 +-20-30 deg a frame (zig-zag 40-60 cm), and the first run frame after a long held turn
  jumped 124 cm. Details: tasks/notes/q42-sneak-nan.md. Done when: a test measures per-frame yaw / step while running
  with FreeLook and after a held turn, red before the fix (mutate proof). Goes with swarm session 8 (sw-movement).
- [x] Q44 (12-24: a3-q44: counters added, cause open until a playtest log shows it) | needs game: yes (playtest log) | files: plugins/c47menu/src/geom_guard.rs (read), the code that frees a geom's +0x50 block | from Q27 (12-22) | (sw-crash-c22, q44-geom-root, 23:40) | (claim expired 12-23; q44-geom-root merged 01:35 with its notes; waits for the 042 log line "dropped a stale extension link")
  GeomGuard stops the teardown crash but not its cause: some geom's extension block (+0x50) is freed and reused while
  the geom lives (041 C2_2 after a dog kill, 018 C1_4 exit to menu). The guard logs "teardown: dropped a stale
  extension link of geom <name>" in the session log: read the next playtests' logs for it, then find who frees it.
- [x] Q45 | needs game: yes | files: plugins/c47menu/src/saves.rs (objectives) | from the C1_3 bot (12-22 19:54) | (swarm sw-saves, after its 4) | MERGED with sw-saves (brief 12-23: [Saves] MissionState, test_saves_objectives, mutate red)
  C1_3 save right after the Red Dragon kill, then F9: the target is dead (w.dead True) but objective
  RedDragonMemberKilled reads False at +0..28 s (accomplished at save time). A player may be unable to finish the
  mission. Check other "killed" objectives too. Repro: play-c13 24127be5 tools/scratch/c1_3_obj_after_load.py (reads only;
  loads play-c13/tools/re/headless_runs/play_c13/saves/red.sav), log tools/test-results/playthrough/
  C1_3_2026-12-22_1954_obj_after_load.log. Caveat: saved with plugins from main 025f549, loaded with main 34bcd69d:
  first check a save made and loaded with one build. Done when: a test saves after a kill objective, loads, and checks
  the objective; red without the fix (mutate proof).
- [x] Q46 | needs game: yes | files: plugins/c47menu/src/saves.rs (bodies) | from the C1_3 bot (12-22 19:54) | (swarm sw-saves, after its 4) | MERGED with sw-saves (brief 12-23: NOT reproduced outside the bot; reopen if a floating body is seen)
  Same load: the Red Dragon body lay on the street at (398, 10, 4704); after F9 it is at (394, 148, 4703), ~1.4 m in
  the air, still there 28 s later; dragging it then lifts it to y 145 and it slips. Same repro and caveat as Q45.
  Done when: a test saves with a body on the ground, loads, and checks its height (and a drag), red without the fix.
  12-22 20:20 (bot): BOTH reproduce with one build saving and loading (play-c13 0e07c3a7 plugins = main 34bcd69d):
  objective False +0..28 s; body back at (387, 149, 4693), live before the save y ~79, ground ~14. Save: J:\GameDev\C47-wt\
  play-c13\tools\re\headless_runs\play_c13\saves\red.sav (20:19).
## Owner, playtest 041 evening (12-22 20:40-21:00, C2_2; F12 008-013)
- [x] Q47 | needs game: yes | files: plugins/c47menu/src/meter.rs (arrows), suspicion.rs | (sw-jungle, 12-22 21:05) | MERGED 12-22 23:35 (7df3cfb9)
  "The detection arrows aren't quite pointing exactly at the person ... close but usually a little off. Make sure it's
  pointing to the character relative to the screen position." Cause seen: meter.rs aims by sus_bearing(hero, pos) = the
  angle from 47's FACING, not the camera's view. Aim from the camera (project the watcher; off screen: the screen
  direction). Also: "Once detection happens, these arrows should go away too, unless it's a new person that hasn't
  spotted 47 yet." Done when: a test with the camera turned away from 47's facing shows the arrow's angle within a few
  degrees of the watcher's projected screen direction; a fully-alerted watcher has no arrow, a new one does; mutate red.
- [x] Q48 (12-24: cb9fbe00; sewers in walls-water-1224) | needs game: yes | files: water / weapons_sink level data (rr_*), test_weapons_sink.py | (sw-m60, 12-22 21:05) | (claim expired 12-23; sw-m60 merged 12-22 18:43, nothing on Q48 since)
  "The gun still floats on the water." (C2_2 evening session; FIXES 3059 PARTLY: weapons_sink covers one C2_2 spot.)
  Find where a dropped / thrown gun still floats (every water tile of C2_1 / C2_2 / C2_3?), fix, test over several spots.
- [x] Q49 | needs game: yes (UNMUTED) | files: C2_2 gate guards' warning speech + subtitles | (sw-audio, 12-22 21:05) | MERGED 12-23 00:50
  "Sometimes in C2_2 the guards at the gates that tell 47 to leave have their dialogue silent and the subtitles don't
  even pop up." Find when the warning line is skipped (state, distance, another line playing, the mod's barks / suspicion
  replacing it). Done when: a test walks 47 to each gate N times and the line + subtitle start every time.
- [>] Q50 | needs game: yes | files: plugins/c47menu/src/death.rs, rating / laptop screen code | (gameover, 12-22 21:05)
  Game over screen. Owner: after the death cutscene (waited out OR skipped) go to the laptop "mission failed" screen. Same
  in C2_2 when the nuke triggers: the cutscene plays but gameplay continues a few seconds; after the cutscene go straight
  to the laptop game-over screen. The failure text on that screen must appear faster. Remove the mod's white "mission
  failed" text from the death HUD. On the laptop screen, native-looking buttons near the bottom: "Load save" and
  "Restart mission".
- [x] Q51 | needs game: yes | files: plugins/c47menu/src/saves.rs | (saves-menu, after sw-saves merges) | MERGED bfd89b7c (brief 12-23; saves tests f9_early / input_lock / tick_wrap fail after it -> Q58)
  "Making a quick save should not overwrite the last one. You should be able to keep making quick saves and a new save
  game is created." (Changes the 12-22 one-slot quicksave design: F5 = a new save every time; F9 = load the newest.)
- [x] Q52 | needs game: yes | files: c47menu main menu + saves.rs | (saves-menu) | MERGED bfd89b7c (brief 12-23)
  "Let's also start working on being able to load saves from the main menu too."
- [x] Q53 | needs game: yes | files: plugins/c47menu/src/playtest.rs (snapshot), overlay.rs ov_swap | (sw-gfx, 12-22 21:05) | MERGED 12-22 23:35 (44ae72b3; [Menu] SnapshotHud=1; CRT not in snapshots)
  "My screenshots aren't capturing any of the new HUD." pt_swap grabs the frame FIRST in ov_swap (a clean game frame,
  by design), before the mod's HUD (meter, arrows, SA circle, ...) is drawn. Owner wants what they see: grab after the
  overlays (before pt_draw's own toast). Done when: a snapshot test shows the meter / arrows pixels in the PNG.
Owner decisions 12-22 21:00: 47's pain grunt volume is fine (leave it). Playtest 042: see PROGRESS.

- [x] Q54 | needs game: yes | files: plugins/c47menu/src/native_keys.rs, keys_page.rs, mod/setup/Hitman.cfg | (keybinds, card 12-22 21:20) | MERGED 12-22 23:35 (a6e5555f; open: installer keeps a GOG Hitman.cfg = IOI original keys)
  Owner: "lets make sure the new native keybinds page gets rid of old controls. Such as binoculars being bound to 5
  currently. Lets also make it so the two binds presets say WASD (recommended) - which will be my current keybinds! And
  then IOI original will replace numpad." IOI original = the game's own shipped WSAD defaults (W run, S forward, A/D
  turn). WASD (recommended) = the owner's current binds (playtest 041 Hitman.cfg) and the new-install default.
- [x] Q54b | needs game: no | files: tools/installer/c47rr_install.py, test_install_cli.py | (keybinds, q54b-installer-keys, 12-22 23:50) | MERGED 12-23 00:25 (keys-only 7/7)
  Owner 12-22: "make WASD the default on new installs too". An untouched stock <Controls> set -> WASD (recommended), backed
  up like NumBuffers; a customised set is left alone. Done when: test_install_cli covers stock / custom / uninstall / reinstall.

- [>] Q56 | needs game: yes (UNMUTED) | files: c47menu audio / footstep code, mod/assets/dsoal/alsoft.ini, build_mod | (sw-audio, 12-23 01:10)
  Owner 12-23: "make sure the audio tuning is very fair ... footsteps are heard and are accurate"; "great headphone
  experiments"; later "tune EAX ... for the cool sewer reverb" (reminder - owner picks when). Done when: footstep audibility
  audit (guards' vs 47's, distance/direction), a Headphones (HRTF) option, notes with before/after.

- [x] Q55 | needs game: yes | files: c47menu subtitles.rs, hints.rs (sw-audio); saves.rs, checkpoint.rs (sw-saves); takedown.rs, restart.rs, skip_hint.rs, pad_game.rs + minor sites (sw-rating, q55-wrap-sites, 23:35; Antigravity sweep 23:30); menu.rs PTR_MISS_AT -> with Q7 | Antigravity audit 12-22 22:32 | MERGED (q55-wrap-sites + a349d9c6 a3-wrap; brief 12-23)
  The Q5 / Q20 `now | 1` unsigned wrap in 4 more modules: after at = now|1 on an even GetTickCount step, the next ~10 ms
  poll in the same 15.6 ms step reads elapsed 0xFFFFFFFF. subtitles.rs SUB_SINCE / LINE_AT (sub_hide ~10 ms after a
  subtitle shows: maybe Q49), saves.rs SV_LS_AT (curtain dropped at once) / SV_LS_IDLE / SV_RUN_SINCE / FALL_STILL_AT,
  checkpoint.rs CK_RS2_SINCE / CK_BRIEF_AT / CK_OPT_AT (double Esc mid-load) / CK_RUN_SINCE, hints.rs KH_AT. Fix inline:
  (now.wrapping_sub(at) as i32).max(0) as u32. Details: tasks/REVIEWS.md (antigravity branch).

- [>] Q57 | needs game: yes | files: tools/rr_swat.py (new), build_mod.py wiring, tools/tests/test_c5_swat*.py | (c5-swat, 12-23)
  C5_1 hospital (owner 12-23): A) fair SWAT search - no reads of 47's true position while unseen (last known spot,
  sweep, distractions pull members); B) ID checks by disguise (orderly / Kovacs / patient / SWAT outfit), restored
  ShowID / Walkie lines behind switches. Notes: tasks/notes/c5-swat.md.
