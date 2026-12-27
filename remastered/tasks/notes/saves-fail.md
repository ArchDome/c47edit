# saves-fail: failed / stalled loads end cleanly; a quicksave after a load keeps the load's map (2026-12-22)

Branch `saves-fail` (from main f417e2a). Code review of the saves (tasks/notes/bughunt-saves.md in swarm-notes),
findings 1-3. Files: plugins/c47menu/src/saves.rs, checkpoint.rs; tests test_saves_load_fail.py,
test_saves_quicksave_after_load.py.

## Findings confirmed in the source (line numbers of main f417e2a)
1. saves.rs:1167 sv_tick SV_LOADING 2 -> 3 on CK_PHASE == 0 only. Every give-up of the replay also stores 0:
   checkpoint.rs:817 (phase 2, 120 s), :1306 (menu route timeout), :1326 (screen does not react), :1143 (!ck.valid),
   :771 (no NAV). So a give-up ran sv_place_living (living, states, doors, world items, scene values) over the fresh
   mission start. Confirmed.
2. sv_save_now writes SV_CAP_TLO (saves.rs:451) and SV_HEAD.nl (:461); pw_restore (:2802-2803), pw_sweep (:2855-2856)
   and c47menu_sv_pw_why (:2766) read them as the load's map 2.5 s / ~10.5 s after the load. Also the items check
   (WM_SV 10, +1.5 s, retried 8 x 1 s) read SV_CK + SV_TAIL.spare[5], which the save rewrites too. Confirmed.
   load_diff_report (+8 s) also reads the new save - debug output only, left as is.
3. Curtain hides only when SV_LOADING, CK_PHASE, RS_STATE, SV_PEND are all 0 (saves.rs:1138-1144), no cap.
   Step 2's deferral (checkpoint.rs:1197-1200) re-arms phase 3 every 500 ms with no count. Phase 3 stored 4 after
   posting WM_CK 2, unconditionally (:894-898): a step-1 deferral (game thread, CK_PHASE 2) between the worker's read
   and that store left phase 4 with CK_STEP1 0 - nothing ends it. Also found: phase 2 posted WM_CK 1 BEFORE storing 3,
   the same race the other way. SV_LOADING 2's 240 s timeout set SV_ERR 7 but left CK_PHASE (and so the curtain) as it
   was, with no message. Confirmed.
   Also seen (not in the brief, fixed because it is the same class): a load's later-step timers (SV_PW_AT, SV_PW2_AT,
   SV_ITEMS_AT, SV_PK_AT, SV_DIFF_AT) survived into the NEXT load; after a failed next load they would run on the fresh
   level with the old load's (freed) character pointers. Now cleared when a load starts.
- The SV_SKIP comment (saves.rs:582-584) said bit 32 skips "47 place + kills + items": it skips only 47's place,
  health, outfit and items; the re-kill loop always runs. Fixed.

## What changed
- checkpoint.rs: CK_END (0 running, 1 step 2 done, 2-8 why it gave up; export c47menu_ck_end). All give-ups go through
  ck_give_up(why). Step-2 time cap CK_S2_CAP from the last WM_CK 1 post ([Saves] ReplayCapMs, default 30000, 0 = off),
  checked in ck_tick for phases 3 / 4. Phase stores now come before the posts (3 before WM_CK 1; CAS 3 -> 4 before
  WM_CK 2); the game thread's deferrals use CAS (step 1: 3|4 -> 2, step 2: 4 -> 3) so a give-up's 0 is never undone;
  WM_CK 1/2 arriving after a give-up do nothing. ck_abort() for saves.rs's budget. Test switches SV_SKIP 512 (step 2
  put off for ever) and 1024 (the replay gives up in phase 2).
- saves.rs: SV_LOADING 2 restores only on CK_END 1 ([Saves] LoadDoneCheck, default 1); otherwise SV_ERR = 10 | end << 8,
  "That save could not be loaded" for 5 s (say_long), curtain down 300 ms later. The 240 s budget now also ends the
  replay (ck_abort) and says so; SV_LOADING 4's timeout and WM_SV 2's 60 deferrals say so too. Curtain hard cap
  LS_CAP_MS (270 s) as a last net. c47menu_sv_load_fails. The load keeps its own map PW_TLO / PW_NL (+ SV_LOAD_HELD, and
  CK for the items check) - [Saves] LoadOwnMap, default 1. c47menu_sv_pw_map (entry -> character; 0x100 + i = what
  pw_restore took).
- New ini keys are read with default 1 / 30000 when missing; build_mod.py was not touched (not my file) - the
  coordinator may add `LoadDoneCheck=1`, `ReplayCapMs=30000`, `LoadOwnMap=1` lines to [Saves].

## Tests / results (2026-12-22, 04:30-, worktree build; commits 1837415, f8370b1)
- `python tests/test_saves_load_fail.py` (C2_2): PASS. Give-up (SV_SKIP 1024): failed 7.1 s after F9, ck_end 8,
  sv_err 0x80a, msg 9, loads done 0 -> 0, states 0 -> 0, curtain down 0.23 s after the failure, F5 saved. Stall
  (SV_SKIP 512): first deferral 9.3 s after F9, failed 29.4 s into the stall (cap 30 s), ck_end 6, sv_err 0x60a,
  no restore, curtain down 0.23 s after, F5 saved. Then F9 with nothing forced: the load finished.
- `python tests/mutate.py test_saves_load_fail --no-baseline`: proven. LoadDoneCheck=0 -> red (verdict, 492 s; the
  last FAIL lines shown were part 2's "no restore" / curtain / end - part 1's lines are cut by mutate's 4-line detail);
  ReplayCapMs=0 -> red (290 s: curtain still up, replay not idle, no cap end). Rerun of LoadDoneCheck=0 alone with the
  full output (C47_MUTATE env, 06:35): part 1 "the load RESTORED (loads done 0 -> 1)", 74 exact states restored over
  the fresh mission after the forced give-up; part 2 the same after the stall's cap (74 -> 148) - finding 1 as described.
- `python tests/test_saves_quicksave_after_load.py` (C2_2): PASS. Load: 74 entries, 19 path ends read. Entry 0 killed
  0.2 s after the load was seen done, quicksave 0.5 s after; pw_restore (had 19, walks 0, handlers 0, skipped 19) took
  the load's own character for 74 of 74 entries; 26 walkers judged at +10 s, 3 turned > 135 deg (limit 35 %).
  First version FAILED its own timing check (it read the map before the kill: 28 s of plugin calls) - fixed in f8370b1.
- `python tests/mutate.py test_saves_quicksave_after_load --no-baseline`: proven. LoadOwnMap=0 -> red (734 s, at
  "pw_restore took the load's own character for every entry").
- Reruns (python tests/<name>.py, this branch's build), all PASS: test_saves_patrol_dir (05:40), test_saves_c5_1_load
  (05:48), test_saves_c1_4 (05:56), test_loadscreen (06:02), test_saves_input_lock (06:17).
- Q18 (playthrough_messy C1_4 step 24, 47 has 111 health after the load, save 147): this branch does not change how
  47's health is restored (step 1 still writes ck.hp / ck.ar); not looked into.
- Honest limits: in C2_2 pw_restore makes no walks (the patrols have paths) - the walk check ("heads to his own end")
  had nothing to judge, and the +10 s walker directions are about the same with and without the fix (the patrols'
  route turns make that check loose). The mapping check is the one that proves finding 2. A level where pw_restore
  really walks someone (C1_4's waiters / chef) would show the visible harm; not run.
- Not proven by a test: the 240 s budget's ck_abort, the LS_CAP_MS curtain cap, the CAS ordering (a microsecond race),
  the post-load timers cleared at a load's start, the items check reading CK / SV_LOAD_HELD (same switch as the map,
  but no check looks at 47's items after a quicksave).
- For the coordinator: build_mod.py [Saves] could get `LoadDoneCheck=1`, `ReplayCapMs=30000`, `LoadOwnMap=1` lines
  (the code defaults are the same; not added - not my file).
