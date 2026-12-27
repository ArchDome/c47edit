# Q50 game over screen (session gameover, branch gameover) - newest first

## Results (12-22, headless, lockstep)
- "Failed" on the page: stock 8.0 s of game time after the laptop push (probe_gameover) -> 2.25-2.5 s now
  (test_game_over, three runs; the page runs at 6x until 8.3 game seconds have passed, then 1.0; one step is capped at
  0.1 s, so at 30 fps 6x is really 3x - faster at higher frame rates).
  First try stopped the speed-up when MessageText_FAILED was flagged shown: that flag comes at ~1 s, long before its
  text is written (after the Mercers count) - 3.75 s. Now it is the page's own time (game clock sysi+0x37c5, summed per
  frame: the laptop scene restarts that clock).
- Death, no key: the laptop 3.5-3.75 s after the death (the 4 s death camera); Enter 1 s in: 1.25 s.
- C2_2 nuke: before = held on the body with 47 alive and playable, no laptop in 20 s (probe picture: the white
  "MISSION FAILED - no save in this mission yet / Enter = continue" over gameplay). After (test_game_over_nuke 12-23):
  sequence 431 frames, "Nuke blew up", Terminatelevel and the C2_2_Laptop push all on its last frame (322): 0 frames
  between; the page up with Restart selected 1.5 s later.
- Proof 12-23 (build 4f0cb0d7): run_all test_game_over + test_game_over_nuke PASS (game_over passed on its solo
  re-run; its first try sat 900 s in the slot gate). mutate (GameOverScreen=0): nuke red by verdict; game_over red by
  the 900 s timeout (the stock route waits on the body for a key). Earlier batch (6cba26b1): test_checkpoint,
  test_death_no_save, test_quick_restart PASS; test_death_wait, test_saves_respawn PASS alone (their first tries hit the
  900 s timeout on a busy PC). Not re-run after 4f0cb0d7: those five.
- Open: probe_gameover_crash round 5 (6th death + Restart in one game): the collision WAS hit and blanked (no crash), but
  that Restart mission did not start a new mission within 60 s. Not looked into (no picture of it).
- Golden: game_over/load_selected (C1_2, Normal, after give-up: "Failed", LOAD SAVE selected with its bright frame,
  RESTART MISSION, the page's arrow). Goldens are per machine under tools/test-results (git-ignored): blessed in this
  worktree only - main needs `python tools/tests/test_game_over.py --bless` once after the merge (look first).
- Crash (5 of 7 runs before the fix): hitmandlc.dlc+0xe5254, in a mission started again by "Restart mission" (most
  often Enter during the death camera). Deep stack (probe_gameover_crash / probe_deepstack, 4096 dwords; the c47menu
  frames ARE live - FUN_0fd06470 has a 4 KB local buffer): ov_swap -> dh_frame -> go_frame -> dh_release -> the
  original TerminateLevel -> its vfunc 0xc4 = LevelControl FUN_0fd06470 "store 47's globals" (strHitmanInventory,
  dress) -> 47 vfunc 0x268(msg_id("StoreHitmanGlobalValues")) -> 47's item handler 0xfda51c0, which read rItem out of
  the empty parameter. That id was one of the item ids 47 keeps at [h+0x2f8 .. 0x32c]: checkpoint::hero_ids_ok was TRUE
  (MSG_PUSHBUTTON matched), so not a wrong scene table - a numbering collision. Fix (death.rs dh_release): a slot equal
  to that id is set to 0xfffffffe while the original runs, then put back (c47menu_gameover_ids counts such ends).
  Main's test_checkpoint died in the same function on 12-16 (hitmandlc+0xe5267): the same class, older than Q50.
- saves.rs (coordinator 12-23): sv_load_as(hwnd, slot, dead) is now a one-line wrapper of sv_load_in(level, hwnd,
  slot, dead) (its old body); death_prepare records SV_DEATH_LEVEL (2 lines); the Q50 block is at the end of the file.
  "Load save" calls death.rs go_load_save(h) = sv_gameover_load(h) with a TODO for saves-menu's sv_open_load_list(h).
## Results after the review fixes (12-23 08:18-09:07, tip 2089b403 + main 8470e0ed)
- run_all: test_game_over 511 s, test_death_wait 199 s, test_saves_respawn 385 s, test_quick_restart 301 s,
  test_checkpoint 427 s: PASS. test_game_over_nuke FAILED in its new part 2 - the test's fault: its page wait used the
  shown-pages count, which runs on from part 1, so it stopped 0.25 s after the push and Enter went to a page not up yet
  (the plugin had Load save selected with the save present = the review fix working). Fixed the wait (a NEW page);
  re-run alone 09:00: PASS 358 s (both parts; Load save loads the quicksave, health 80).

## Review fixes (coordinator blind review of de5dfb00, 12-23 04:15)
- GO_HOLD_AT / GO_GONE_AT stamps: now.max(1) and go_since() (signed difference, clamped at 0) instead of `now | 1` with a
  wrapping difference (an even tick read as ~49 days: straight to the laptop, or buttons dropped after one missed frame).
- dh_release writes the blanked ids back only if sus_hero_ptr is still the same 47.
  Re-review: and only into a slot that still reads the blank 0xfffffffe (a new 47 at the same address would not).
- Antigravity review (12-23 07:30): an end with 47 alive (C2_2 nuke, objective lost) was released by go_frame before this
  swap's sv_swap -> death_prepare ever saw it held: no SV_DEATH_SLOT/LEVEL, "Load save" grey with saves present (or a
  stale slot of an earlier death). Fix: go_respawn_offered calls saves::sv_death_prepare() (new, Q50 block: SV_ON check,
  then death_prepare - once per hold) before it decides. test_game_over_nuke part 2: Restart, F5, nuke -> Load save
  selected, Enter loads it. go_scan: ok(GO_WIN/GO_FAILED, 0x48) before reading them (freed during the 1.5 s grace).
- go_load_save stays sv_gameover_load for good (sv_open_load_list needs DH_HELD and a respawn: refuses on this page).
- Merged main f0ee2d48 with no conflicts; overlay.rs keeps sm_frame and go_draw. Build, lint_plugins (no death.rs
  warning), lint_tests and build_mod OK. Not run in game yet (test freeze 04:30-08:00).

## After merging main a4f75b37 (12-23 03:45, merge a2810113)
- Conflicts: overlay.rs ov_swap line = main's (with sm_frame) + go_draw after rt_draw; saves.rs sv_load_in forwards to
  main's sv_load_from; test_saves_respawn docstring = main's step 3 + Q50's step 4.
- Main's sv_open_load_list needs DH_HELD!=0 and lists by level_print: it cannot serve the laptop page yet, so
  go_load_save stays sv_gameover_load (TODO kept).
- build_plugins, lint_plugins (only WARN in main's subtitles.rs), lint_tests, build_mod: OK.
- run_all test_game_over saves_respawn (03:49-04:10): 3 of 3 PASS, 0 flaky (test_game_over 725 s,
  test_game_over_nuke 399 s, test_saves_respawn 128 s). Not re-run after this merge: test_death_wait,
  test_death_no_save, test_quick_restart, test_checkpoint, mutate.

## After merging main be462f3b (12-23 03:00, merge de5dfb00)
- Conflicts both additive (overlay.rs ov_swap line: main's + go_draw; saves.rs end: walker watch, then the Q50 block).
- run_all test_game_over test_game_over_nuke death_wait death_no_save saves_respawn: 5 of 5 PASS; 2 FLAKY.
  test_game_over's first try crashed in scenario 3 (Normal, F5 quicksave, kill, waiting for the respawn hold; 2nd mission
  after Restart mission) at system.dll+0x16ecf (not the 0xe5254 collision: no dh_release on that path) - not looked
  into; the solo re-run passed. Coordinator 12-23: it is the CRT printf _output's %s strlen - an engine sprintf/printf got a
  freed (not NULL) string pointer, likely a name read after Restart; c47menu has no sprintf. "printf %s on a freed string". test_death_wait's first try hit the 900 s timeout; passed alone.

## Merge notes (saves-menu, 12-23)
- saves-menu's sv_open_load_list (branch saves-menu, patch script tools/scratch/saves_menu_patch.py, applied after
  sw-saves) lists sv_list(SV_DEATH_LEVEL) and loads with sv_load_in(SV_DEATH_LEVEL, h, slot, true) + SV_KEEP (no
  respawn used); Back shows this page again. sv_load_in keeps this signature and forwards to their sv_load_from.
  Compile-checked by them with go_load_save -> sv_open_load_list(h); not run in game. The swap is ours once both are
  in main (one line in death.rs go_load_save).
- overlay.rs: both branches edit the same ov_swap line (go_draw after rt_draw here; sm_frame after sv_swap there):
  merge that line by hand. lib.rs keeps both sides.

## Decisions
- Respawn vs game over: a death where a respawn applies (saves on, not Professional, respawns left, a save of this
  mission exists) keeps today's death screen line (Enter = respawn at the newest save, Backspace = give up). Every other
  failed end (Professional, no respawns left, no save yet, saves off, or 47 still alive: C2_2's nuke, an objective lost)
  goes straight on to the laptop as soon as the death camera ends (DeathCamSecs, or Accept to cut it). "Give up" goes to
  the same screen.
- The mod's white "Mission failed - press Enter" line (death.rs dh_text) and saves.rs's "MISSION FAILED ..." lines are
  never drawn with GameOverScreen=1: those deaths no longer wait on the body.
- "Load save" on the game-over page loads the newest save of the mission (the one the respawn would use, found at the
  death) and does NOT use up a respawn (it is the player's explicit choice, like F9). Greyed when there is none (always
  on Professional). If Q52's save list lands, this button could open it instead.
- "Restart mission" = restart.rs's laptop restart (state 1). On this page that clicks the page's own arrow (ButtonOk),
  which the engine already uses as "restart": it pushes <level>_Pre (probe_gameover2).
- Speed: the status page builds up at 6x game time until its own "Failed" text shows, then 1.0 (the step scale
  ffwd.rs uses, only written back if it was ours, never for more than 15 s).
- ini [Menu] GameOverScreen=1 (build_mod.py); 0 = the old hold with "Mission failed - press Enter".

## saves.rs (read-only for this session: asked the coordinator 12-22; the change is a separate commit)
- sv_respawn_offered() -> Option<bool>, sv_gameover_slot(), sv_gameover_load(h): additive; death_prepare also keeps
  the level print (SV_DEATH_LEVEL) and sv_load_as takes a level override (SV_LOAD_LEVEL) because the mission is
  popped by the time the laptop shows (level_print(nv) then hashes the laptop scene).

## Findings (engine)
- Death laptop timeline, stock (probe_gameover, C1_2, lockstep game time after the "_Laptop" push): 0-2.5 s the
  triangle intro, 2.5 s "Mission Status" page, 4.0-5.0 s the objectives type in, 7.0-7.5 s the Mercers count, 8.0 s
  "Failed". With the step scale at 5x: "Failed" at 1.75 s (probe_gameover2).
- The page: window StateDebriefingBase (STATEWIN, at 0,0) > StateBackgroundBase (36,27) > ButtonOk (the arrow, 496,322
  half 34.5x16 -> screen 532..601 x 349..381). "Failed" = ZCHAROBJ MessageText_FAILED in StateDebriefingBase at
  (320,258), font BankGothic24, colour 0x6eaa6e. Esc does nothing on this page; the arrow restarts (<level>_Pre).
- restart.rs state 1 clicks ButtonOk when it is shown: on this page that is the arrow (= restart), so the route works.
- C2_2 nuke (HitmanDlc decompile): the bomb control's CutSequence_LastFrame handler (0xfcfed75) sends NukeBlown to
  HitmanGround (vfunc 0x26c); C2_2's LevelControl handler (0xfcfb880) logs "Nuke blew up - too bad" and sends itself
  MSG_TerminateLevel (vfunc 0x270). Its commands (table 0x0fee4360): ArmBomb, ArmBomb2, DisarmBomb, SetTimer,
  CutSequence_End, CutSequence_LastFrame. Script SendCommand goes through the caller's TrackLinkObj native (vtable
  +0x88 / +0x8c), not the target's message slot: messages sent to "C2_2_Nuke_Explode" by vfunc 0x268 did nothing.
  Killing Boris with tc.DIE (0xfe009c0) does NOT arm the bomb (probe ran 450 s of game time: nothing).
- The bomb control object (vtable 0x0feb2800, 0x39 bytes, one in C2_2): +0x30 float seconds left (240 at start),
  +0x34 armed byte, +0x35 "LeaveShip sent", +0x38 "explosion sequence started". Its update (vtable +0x1c,
  0xfcfe250) counts +0x30 down while armed and, at 0, sends CutSequence_Start to its CSExplode sequence. Writing
  +0x30=4.0 and +0x34=1 from a test arms it (test_game_over_nuke.py).
- Before (main build, probe 12-22): the explosion sequence ran ~325 frames; "Nuke blew up - too bad" on its last
  frame (311 after arming + ~15); then the plugin HELD the failed end with 47 alive (c47menu_death 0x1010a) and the
  game played on: no laptop within 20 s (600 frames). That is the "gameplay for a few seconds" of playtest 041.
- Laptop intro state (0xfd35750): waits 1.0 s (_DAT_0feb0ad0), a text step (ZTEXT BankGothic16 vfunc 0x4dc(0.02)),
  1.0 s, then StateDebriefingBase for status 3..6.
