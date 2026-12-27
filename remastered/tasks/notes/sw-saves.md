# sw-saves (swarm session 4, 2026-12-22): Q26, Q18, Q20, Q38

Branch sw-saves (worktree C47-wt/sw-saves). Newest first.

## Q20 + Q38: load lock (load_lock.rs)
- Q20 cause: `lk_bridge` stamps `tick() | 1`; `load_running` read `tick() - br` unsigned. GetTickCount steps every
  ~16 ms and the worker loops every ms or so, so a read in the same even tick gives -1 = 4e9 = "not bridged": the lock
  dropped for one worker pass right after saves.rs set the bridge (and LK_SINCE reset = a second "lock begun").
  Fix: signed read (`(d as i32) < 3000`). The bridge is cleared by saves.rs sv_message once SV_LOADING has taken
  over, so the signed read adds no tail. ini `[Saves] LockBridgeFix` (default 1, 0 = old read, MUTATE).
- crouch-fix's earlier attempt (6a9470d, masking the low bit) failed test_saves_input_lock 2/2 at 06:25 on 12-22.
  That was before Q12 (14:38): own_profile tests then shared one Hitman.sav, so the "second load" may have been
  another test's. Not re-tried; this fix is a different line and is checked by saves_input_lock 3/3 below.
- Q38 cause: lk_tick (worker) set LK_LOCKED = 0 and then ran resend_held + crouch_release on the worker. A crouch the
  player pressed after crouch_release's "not held" read came through menu_proc (unlocked) and was then cancelled by
  the key-up crouch_release posted. SWALLOWED was written by both threads.
  Fix: on unlock the worker posts WM_LK_MARK 0x400; lk_msg on the game thread runs resend_held + crouch_release there,
  and the release is a direct crouch_set(false) (no posted key-up), so a press still in the queue comes after it.
  SWALLOWED is now only written on the game thread (the old path stays as a fallback when no window is known).
  ini `[Saves] UnlockOnGameThread` (default 1, 0 = old path, MUTATE).
- Committed 4e93561b. mutate.py saves_lock_bridge (18:48): baseline PASS 82 s; LockBridgeFix=0 red (part 1, and part 2's
  set-up: the lock dropped); UnlockOnGameThread=0 red (part 2: Ctrl pressed during the release -> crouch cancelled).
- Regressions on the final build (Q20/Q38 + Q26, 20:01-20:26): run_all saves_input_lock 3 of 3 PASS (379 / 121 /
  123 s); run_all test_crouch (5 crouch tests) 5 of 5 PASS (892 s).
- test_saves_input_lock now reads the keys-re-sent counter after the 1.5 s walk (the resend happens when the game
  thread pumps the marker, not on the worker at the unlock).
- A first version of part 1 blocked in the export for 2 s: the worker stalls while a lockstep game is paused (some
  *_tick waits on the game thread), so it never locked. Now the worker re-sets the bridge itself each pass.
- Test: tools/tests/test_saves_lock_bridge.py (needs the Contracts crouch clips like test_crouch). Part 1:
  c47menu_lk_bridge(4) holds the real bridge 2 s x 3 and counts unlocks. Part 2: c47menu_lk_race(400) widens the gap
  between crouch_release's read and its release; the test presses Ctrl in it.

## Q26: C1_4 green waiter stuck after a load
- Owner 041 F12 001/002: AsianWaiter_Green at (2746, 100, 3860) in C1_4_Waiter.DoWork, same spot 7.6 s apart, ~78 s
  after the F9 at 12:03:47 (F5 at 12:03:44; 47 saved at (-846, 113, 1293), load_diff_120401). He moved again only after the owner talked to him
  (12:05:46 DoWork > DialogRun > DoWork).
- C1_4_Waiter.DoWork = WalkToRefLocation(random spot) + waitForNifEvent(OBS_PATHFINISHED), Sleep(2..5), again. So a
  waiter in DoWork never stands > ~5 s. y = 100 is where they stand at a spot (walking reads 112-114): he had arrived.
- Test: tools/tests/test_saves_waiters.py (no-load baseline + 3 loads, 60 s each, longest still stretch in DoWork).
  First run (47 on the street, unchanged build): PASS - no stuck waiter in 3 loads, so it does not reproduce the
  owner's case yet. Now 47 stands at the owner's save spot (-846, 113, 1293), and the tracks print path / +0x7db.
- What freezes a DoWork waiter (re-h2-walkers.md s.6): his walk cancelled (placement vfunc 0x5a0 or RemovePath(1))
  sends OBS_PATHCANCELED, which waitForNifEvent(OBS_PATHFINISHED) ignores. saves.rs revives the walks cancelled BY
  THE LOAD: pw_restore 2.5 s after it (no path: walk to the saved end, or fire the result handler) and pw_sweep at
  8 s (only characters pw_restore saw waiting). A cancel later than that, or one pw_restore skipped because he had a
  path at 2.5 s, is never revived.

- Fix: saves.rs walker_watch ([Saves] WalkerWatch=1): for 2 min after a load, every 3 s, a character of the load's
  map with a cancelled walk (+0x7db 1, no path), his script's IP (VM +0xe8) unchanged for a round, not moved 30 cm in
  two rounds, outside Dialog / CutSeq / Cutscene / Wait states, gets the result handler with result 0 (PATHFINISHED).
- Run 19:04 (47 at the owner's spot, test cancels the green waiter's walk 12-13 s into each watch, first watch
  version that required VM run mode +0xff == 4): all 3 loads the green waiter stood from the cancel to the end
  (25 s, track "DoWork -1": no path, +0x7db 1) = the owner's state reproduced; watch kicks 0 in 19 rounds, so run
  mode 4 is NOT what this wait shows. Now judged by the IP; the test prints run mode / awaited event (probe export).
  The load's own revival worked every time (pw_restore verdict 5 = handler, then he walked).
- Run 19:19 (IP-based watch): green still stood 22.6 s; probe: run mode 4, awaited event 0, no "K" (would-kick) flag;
  19 kicks went to OTHER characters. Cause: the "not a Wait state" filter searched the WHOLE state name, and
  "C1_4_Waiter.DoWork" contains "Wait" (Waiter). The same filter sat in pw_waits, so the 8 s pw_sweep never revived a
  C1_4 waiter either: a waiter whose walk was cancelled after pw_restore's 2.5 s look (or who had a path then) stayed
  frozen - a plausible path for the owner's 041 case. Fix: not_scene_state() judges the state's own name after
  "Class." (starts with Wait / has Dialog, CutSeq, Cutscene), used by both. Experimental revive modes (re-enter state,
  re-walk) tried in the session were dropped: the result handler is what pw_restore already uses successfully.
- Load 2 of that run: 47, teleported by the test to the owner's spot a second time, was at y -1339 (fell through
  the floor) and the load never finished in 240 s. The test now uses the street spot (-776, -6, -128) from
  test_saves_c1_4_staff; the owner's spot only mattered for 47's place, not the waiter's freeze.
- Result (build with not_scene_state, commit b031f56e): test_saves_waiters PASS 19:46-20:00 (green revived after the
  test's cancel: longest still 7.8 / 13.2 / 7.1 s; yellow <= 7.2 s). mutate.py saves_waiters --no-baseline --only 0
  (20:01): WalkerWatch=0 red - green stood 24.5 / 25.0 / 25.0 s after the cancel in all 3 loads.
- Not known: what cancelled the owner's waiter late (no repro of a natural late cancel in 6 loads so far). The
  watch revives the state whatever the cause, within 2 min of a load.

## Q18: C1_4 47's health after a load (playthrough_messy step 24)
- The nightly's own timeline was overwritten (soak/seed47_C1_4 is the 15:01 run, which PASSED: hp 102 saved and
  after). The pc attempt of the same nightly is in test-results/failed/test_playthrough_messy_C1_4.txt (03:47).
- That run: step 12 F5 hp 150; step 16 test damage 138 -> 125; step 21 47 killed by the test, respawn; step 23 F5
  hp 135 and step 24 F5 hp 126 with NO test damage in between; after the F9 hp 123 -> "FAIL 47 health: 123 after the
  load, saved [126, 126]". So the game was already shooting 47 when he saved (150 after the respawn -> 135 -> 126),
  the load put the alerted guards back, and they hit him again before the read 1.5 s after the load.
- The check's "under fire" (test_playthrough_messy.py c.saved_fire) is only the test's OWN forced alert
  (act_spotted / mid-combat F5 within 90 s). Natural combat after a gun kill or a respawn does not count, so a lower
  health there is reported as a game failure. This looks like a check problem, not a load bug (see below for proof).
- Probe (checkpoint.rs c47menu_ck_hp: the health the replay wrote, then 47's health watched by the worker; the
  messy test logs it after each load). Runs 20:27-20:51, messy --levels C1_4, same build as Q26:
  - run 1 PASS (FAILED CHECKS 0). Every load wrote the saved health (step 24: wrote 135, no change in 5 s).
  - run 2 FAIL at step 24: "47 health: 123 after the load, saved [102, 102] (MORE than saved)". The probe: the load
    wrote 102 (= saved); 3.7 s later the game set 99 (a hit), then 4 more changes upward in the 5 s; the test's
    read came 6.8 s late ("late read 6.8 s", busy PC) and saw 123.
  - 47's health rises on its own in play: run 1, F5 at step 12 hp 102, then at step 16 (24 s later, no load, no test
    heal) "damage 128 -> 116"; run 2, step 12 hp 117 -> step 16 "120 -> 110". So ~1 hp/s regeneration.
- Cause (as far as shown): the load writes the saved health exactly every time (10 + 10 loads probed in two runs, each = the saved value).
  Afterwards the game changes it: guards still shooting (lower, the nightly's 111 vs 147 and 03:47's 123 vs 126)
  and regeneration (higher, run 2's 123 vs 102). The check wants equality at a read taken 1.5 s - 8 s after the
  load and only excuses "lower" when the TEST forced the alert. CHECK PROBLEM, not changed (brief: "say so").
  A fair check: compare with the value the load wrote (c47menu_ck_hp(0)) - or with the probe's value at the read.
- Second pair (probe now 20 s + highest / last / first 8 changes / hero-swap, 20:56-21:22):
  - run 1 PASS; all 10 loads wrote the saved health and nothing changed it before the test's read.
  - run 2 FAIL, not the health check: step 21's disguise teleport left 47 in the void (y -1.28e6, health -18); the
    step 22 F9 from there never started (sv_err 6 = ck_start refused, RS_STATE 0) -> "NOT DONE in 240 s". A test
    teleport artefact (same as test_saves_waiters' load 2 at 19:19: 47 at y -1339 after a tc.move). Follow-up:
    should F9 from a 47 fallen out of the world load? (respawn-loads-latest-save says yes.)
  - regeneration again: step 12 F5 hp 120 -> step 16 "damage 147 -> 134" (+27 in 25 s, no load).
- Q18 status: no load-side health bug found in 4 runs / 40 probed loads. Not 2 clean passes in a row (1 check
  problem, 1 teleport artefact).
- mutate (21:30): C47_SOAK_LEVELS=C1_4 mutate.py playthrough_messy --no-baseline --sabotage const:SV_SKIP_LOADS:32
  (the replay leaves out 47's place, health, outfit, items): red; the health check itself red at step 21
  ("47 health: 150 after the load, saved [114, 114]"), with 47 spot / inventory / phantom item. So the check
  catches a load that does not write health; what it cannot tell apart is the game changing health afterwards.

## Q45: kill objectives after a load (C1_3 bot, 12-22)
- Cause: a load restarts the level, whose Init builds the objective table fresh (all NotAccomplished), and the replay's
  re-kill (checkpoint.rs lay_dead: Die native + SleepForEver) never runs being.sdl's Dead state, so the level's
  ActorDeadRef (C1_3 0x0fcf9470: SetObjective RedDragonMemberKilled / PoliceChiefKilled + dec LevelControl+0x24f) never
  sees the death. saves.rs saved only the per-scene store, never the objective table (global store) or the
  LevelControl's own fields. C1_3's ExitBox (0x0fcf9520) wants +0x24f == 0: even with the objective back, the mission
  could not end in success without the counter.
- Scan of the 13 level classes (vtable slot +0x54 ActorDeadRef, +0x24 message handler; local disassembly of the TEST
  install's HitmanDlc): fields written: C1_1 +0x1dc; C1_2 +0x1d8, +0x1d9 (bodyguards, dword); C1_3 +0x24f, +0x210, +0x220,
  +0x221, +0x232, +0x264 (+0x204 is a ref: not kept); C1_4 +0x1d8/+0x1d9 (lc_capture already); C2_2 +0x214..+0x218;
  C4_2 +0x1ec; C4_3 +0x1e0/+0x1e1; C5_1 +0x1d9; base body counter +0x14c.
- Fix (440ff33c): a save keeps the objective table (engine serializer 0x0fd23720; status text hashed, so any locale) and
  those fields plus the class's vtable, as scene entries of kinds 3 / 4 (old builds skip them; same file layout). A load,
  after the scene values: SetObjective (0x0fd07530, stdcall(name, done)) for each objective whose status differs (done,
  else not done, checked by re-reading), and the fields on the fresh LevelControl of the saved class (not the one from
  before the restart; retried every 0.5 s for 30 s). respawn.rs tracks the LevelControl by the event handler in slot
  +0x2c - C1_3's class has its own there (0x0fcf9580, calls the base directly), so saves.rs hooks that slot too. Its
  event is rare (11.6 s between two), so no age limit; a stale pointer is never written. ini [Saves] MissionState.
- Test: tools/tests/test_saves_objectives.py. 47 waits on the street at the bot's spot (2200, 14, 5330); the Red Dragon
  member leaves WaitForSignal for GoToMeeting; one real-path head hit (c47menu_badass_test 2) kills him; the objective
  flips and +0x24f goes 3 -> 2 (premise checked); F5; F9.
  - run 5 (23:07) PASS: after the load RedDragonMemberKilled done (1 objective set back), counter 2 on the fresh
    LevelControl (7 fields written), still so 15 s later.
  - mutate.py saves_objectives --no-baseline (23:15): MissionState=0 red - objective not done, objectives differ,
    counter not as saved.
  - Earlier runs failed on the test's own set-up (from 145 m the hits did nothing; a teleport next to the waiting target
    put 47 under the map), fixed in the test.
- Not done: the kill table (lGlobalKillsReftab, the laptop's kill fee) is not restored. Other levels' objectives are
  covered by the same generic code but only C1_3 is tested.

## Q46: C1_3 body 1.4 m in the air after the load (bot) - NOT reproduced on sw-saves
- Fresh kill / F5 / F9 (test_saves_objectives run 5, 23:07): the body at (4009, 10, 5350) before and after the load,
  and 15 s later, by its world matrix (vfunc 0x190); rg_restore wrote its saved pose (rg_dbg 0x101).
- The bot's own save (play-c13 .../saves/red.sav of 20:19) loaded with this branch (test_saves_objectives --from-sav,
  23:18): body at (390, 10, 4694) by group position AND world matrix from +0.1 s to +21 s (the bot read (394, 148, 4703)
  with its build at 20:20). rg_dbg 0x100 = rg_restore wrote 1 pose. (Objectives False there: that save predates Q45.)
- No body code differs between the bot's plugins (main 34bcd69d) and this branch (git log 34bcd69d..: checkpoint.rs /
  ragdoll_pose.rs only Q18/Q45 probes and objectives), and the two TEST installs' c47menu.ini are the same but for
  sw-jungle's keys. So the float depends on something in the bot's run (its harness's stepping / timing, or the state
  before its save: it read the body at y ~79 BEFORE saving, ground ~14), not on the save or this load code.
- Antigravity's lead (checkpoint.rs step 2 "far": parent-local group +8 compared with the world-space saved spot) is a
  real mismatch for a body under a non-origin parent group, but not this case (the Red Dragon member's group == world
  spot here). Left as is: no test shows it red yet (candidate: C1_4 HallRoomCorr4 under CenterRoom, test_saves_drag).
- Next if it comes back: the bot's harness reading body + rg_dbg / ck_laid right after its load; a drag test once a
  float is seen.

## Tick wrap (`GetTickCount() | 1`), audit 12-22 22:32, alongside Q20
- Same class as Q20 / Q5: a wait stamped `t | 1` on an even tick is now + 1; read again in the same 15.6 ms tick the
  unsigned now - at is 0xFFFF_FFFF and the wait is over at once.
- Does the worker really read the same tick twice? Measured on this PC (scratchpad tickrep.py, Sleep(10) +
  GetTickCount): default timer resolution 4 of 400 ticks repeat; with timeBeginPeriod(1) 122 of 400. The TEST install's
  ddraw.dll / dsound.dll / glide*.dll import timeBeginPeriod, so in game it is about 1 in 3 (not measured in game).
- Sites fixed (12): saves.rs fall-still 200 ms, curtain idle 300 ms, curtain cap LS_CAP_MS, run-again 600 ms, F-key
  confirm 3 s; checkpoint.rs load curtain CURTAIN_MS (game thread vs worker stamp), hp probe, replay cap CK_S2_CAP
  (CK_END_CAP: replay given up, living restored with no replay), repower 1.5 s, briefing 1.5 s, Options Esc 1.6 s,
  47 steady 1 s.
- Fix: saves::el(now, at, site) = signed elapsed clamped at 0 (the coordinator's Q5 pattern; a saves.rs fn, not
  lib.rs, so no clash with sw-audio). TW_NEG counts negative readings per site, export c47menu_tick_wrap(k)
  (k 12 = fix on). ini [Saves] TickWrapFix=0 = old unsigned read (MUTATE). Also fixed a misplaced comment on the
  WalkerWatch / MissionState ini lines.
- Test: tests/test_saves_tick_wrap.py (C1_4, LOADS F5/F9, C47_TW_LOADS overrides 6): per load the curtain was not cut by
  its cap (c47menu_sv_load_fails >> 16), the replay did not end on its cap (ck_end != 6); the run must have met the wrap
  (a negative reading) or it proves nothing.
- First runs (12-23 00:00-00:55): with the fix, 6 loads met the wrap only twice (47 steady, hp probe), never at the
  caps; the mutate baseline met it 0 times -> "NOT proven" (and the sabotaged run hit mutate's 900 s timeout in the
  slot queue). Why: Windows 11 ignores timer-resolution requests of a process with no visible window, so the hidden
  test game repeats a tick ~1 in 100 (a player's visible game ~1 in 3). Opting the game out of that throttling
  (SetProcessInformation PROCESS_POWER_THROTTLING_IGNORE_TIMER_RESOLUTION) did not raise it; dropped.
- So the test makes it deterministic: c47menu_tw_coarse(1) swaps the plugin clock (TICKS, all of c47menu's wall-clock
  reads, so stamps and reads share one clock) for GetTickCount stepped in 128 ms; every `| 1` stamp is then read again
  within its step. Note: other plugin files with the same pattern (subtitles.rs, hints.rs: sw-audio) also see it in
  this test.
- Q45 regressions on the build with Q45 + this fix (12-23 01:02-01:08): run_all saves_c1_4_flags PASS (the earlier
  900 s "timeout" was all slot-gate wait, run_all's "0 s queued" is wrong: for sw-tools); test_saves_all_levels
  --levels C1_2,C1_3 PASS.
- Coarse-clock baseline 1 (TICKS swap, 01:25): the fixed build's load never finished: the briefing laptop stayed up
  through 76 plugin Esc presses (negative readings: briefing 296, run-again 7). Two more sites of the same bug in
  load_lock.rs (mine), fixed with el(): R_AT ring (`tick() | 1` stamp of the plugin's own click, read on the game
  thread: read in its own tick it was "not ours" and the lock swallowed it - the restart box's OK re-clicks) = site
  12; LK_SINCE input-lock cap (the lock dropped for one tick as it began: unlock work, held keys re-sent) = site 13.
- Same pattern outside my files (for their lanes, not changed): restart.rs:284 quick-restart stats (el unsigned);
  skip_hint.rs:130 cutscene-skip press age (a press read in its own tick is forgotten); subtitles.rs / hints.rs
  (sw-audio, already on it).
- Proof (12-23, build 84d2b367): `python tests/test_saves_tick_wrap.py` PASS (6 of 6 loads; ~600 negative readings,
  replay cap 4-7 per load, input-lock cap 2-7, own click 1-2); `python tests/mutate.py saves_tick_wrap --no-baseline`
  -> TickWrapFix=0 red (verdict): "load 1 done FAIL", "load 1: replay not ended by its cap FAIL" -> "proven".
  lint_plugins clean. The curtain-cap site met no negative reading in these runs (its stamp is taken once, as the
  curtain first shows); its fix is the same one-liner, unproven by its own red.
