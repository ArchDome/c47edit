# startup-death-1224: "OSError: read failed at 1d10d0 (VirtualQueryEx failed; read error 299)" while a test waits for its game

Branch `startup-death-1224`. Question: does the game die at start by itself (players would meet it), or does the harness do it?

## Short answer (state 16:25)
- **Proven: c47turn could crash the game at its start.** It patched HitmanDlc with "VirtualProtect ok, then a plain
  write". When the page's protection is put back in between, the write faults and the game closes ~3 s after its
  start with no message. Seen 6 times in 82 menu starts through the install's real ASI loader between 12:13 and 12:56
  (c47turn.asi +0x5ee0 hero vtable slot, +0x7f8c, +0x8cd9 x3, +0x7337 code sites; captured once: write to
  HitmanDlc+0x131342, page protection 0x20 = execute-read again). `test_slot_write_race` makes it certain with a
  breakpoint on VirtualProtect: old c47turn dies at the same +0x5ee0 (red), the new one gets its hooks in (green).
- **Fix:** every patch write of c47turn, c47menu's 7 raw slot writes, c47gfx's 4, and the shared `write_code` (all
  other patches of c47gfx / c47menu) go through vprot.rs `write_nofault`: VirtualProtect, WriteProcessMemory (the
  kernel copies; an error instead of a fault), read back, retry up to ~50 ms. c47hud and c47load patch no code.
- **NOT proven by counting.** After the fix 0 of 121 starts died - but the OLD plugins, run in turn with the new ones
  in one slot at 16:10 (same load), also had 0 of 60 (new 0 of 60), and old c47turn with new c47gfx / c47menu 0 of 45.
  So the deaths of 12:13-12:56 needed something that was there then and not at 16:00. Not known what: PC load
  (a thread switched out between the two calls) is the first guess; a busy-PC run is planned.
- **Not known: who puts the protection back.** Our plugins never do (safe_vp). Candidates: h1w.asi (third party,
  imports VirtualProtect, patches HitmanDlc), the loader (HitmanDlc is rebased in these starts).
- **Proven:** the bare read error is how the harness reported ANY game that ended under it (memory torn down before
  the handle signals; 299 on Windows, 5 under Wine). Now `GameGone` with exit code, life time, crash catcher verdict,
  the end of the start-up record.
- **The 09:27 death (test_saves_load_theme) was NOT that crash** but the game's own quit: exit(1) from System.dll's
  main loop 13.7 s after the start, 11 s after its first frame, never reaching the lockstep clock. Cause not found, not
  reproduced (0 in 370 PC starts of that shape today). Ruled out by experiment: a WM_CLOSE gives the same exit line
  (record now says "WM_CLOSE posted" + "quit asked 1"); a crash on the game thread in the lockstep stub is NOT caught by
  the engine (exit code 0xc0000005, tools/scratch/main_thread_crash.py). The record's new "quit facts" line and the
  harness's "handled fatal exception" line will say which it was the next time.
- **triage-plugins' dead game (test_death_music, 12:37):** a mid-test death in `step()` after Restart mission, F5 and
  the test's kill - not a start-up death. Run without the crash catcher and with no Feedback folder, so nothing says
  how it ended. Rerun with C47_CRASHLOG=1 on a harness with GameGone: the text names module + offset or the exit line.

## The cases (collected 12-24 11:30)
Sources: every `tools/test-results` under `.claude/worktrees/*`, the main checkout and `C47-wt/*` (history.jsonl, failed/*.txt,
run logs), 47 files with the error. Most are NOT start-up deaths: the traceback ends in `step()` in the middle of a test (the
hints.rs crash at 0x29 after a save or load and other known crashes, laptop, PC and Linux alike). test_syringe_sleep and
test_saves_all_levels C2_2 on the Linux lanes (error 5) are of that kind: mid-test, in `press` / `wait_load`.
Deaths inside `_startup`:
| When | Test | Machine | Which start | Notes |
|---|---|---|---|---|
| 12-14 23:12 | test_rast | PC | 2nd game | read failed in _patch_render |
| 12-21 18:09 | test_screen_sway | PC | 1st, after 364 s in the slot queue | exit code 0xc0000005 (a real crash; before the Q28 fix) |
| 12-22 03:56 | test_rebased_hooks | PC | 2nd game | |
| 12-22 06:01 | test_options_pages (mutate) | PC | 1st, after 541 s in the queue | |
| 12-24 05:27 | test_graphics_resolution | laptop | 3rd game (run_d) | passed alone on the PC |
| 12-24 ~08:21 | test_graphics_restart | PC (rerun of a laptop FAIL) | a later game | no record kept |
| 12-24 09:27 | test_saves_load_theme | PC | 1st, after 176 s in the queue | **record kept: the game's own exit(1)** |
All of the 12-24 ones had c47gfx loaded and came after ac0248ec (04:36, fullscreen size fix); the three tests had passed in
every full run before 12-24. That is a hint, not proof: three cases.
Windows event log (Application Error, hitman.exe, last 4 days, read only): 6 entries, none on 12-24 and none for a test game
since 12-21 03:08. Expected: under run_all every test game has the crash catcher attached as a debugger, so Windows files
no event; and a quit with exit(1) is no fault at all. No crash report files for these.

## What the start path can do to end the process (read: headless.py, inject.py, watch.py, c47gfx lib/focus/startlog, System.dll)
- System.dll's main loop 0xffad1f0 runs a frame only while (a) its message pump 0xffb0b50 returns 1 (0 = GetMessage gave
  WM_QUIT), (b) "engine reload" sysinterface+0x3bca is 0 (console command `reloadengine`), (c) "quit asked" +6 is 0 (Quit()
  0xffb0bf0 = vtable +0x10; engine restart 0xffadf10 = +0x80). Else vtable +0x1c = 0xffadff0: ChangeDisplaySettings(0, 0); exit(1).
- WM_QUIT comes from the window procedure 0xffb0e20: WM_DESTROY posts it (0xffb0ebe) unless fixed step (+0x38f1) is on; and
  from the console command `exit`. WM_DESTROY needs DestroyWindow on the game's own thread: DefWindowProc after a WM_CLOSE,
  or the engine's own renderer switch 0xffad510 (which drains the queue afterwards).
- No plugin of ours posts WM_CLOSE / WM_QUIT or calls ExitProcess (grep; c47gfx posts key-ups only). The harness posts
  WM_CLOSE only in close(). `tools/c47test.py kill()` ends EVERY hitman.exe on the PC (old tool, used by c47menu.py and
  re/measure_size.py only): it would show as exit code 0 with no ExitProcess line, so it is not this case, but it breaks
  the "never by name" rule and should go.
- Double close of a Game object could kill a later game through a reused handle value (close() ends with CloseHandle and
  alive() reads a dead handle as "alive"). Not this case either (exit code would be 0). Not changed.

## Changed (branch startup-death-1224)
1. `tools/re/headless.py`: `GameGone` (see above); no retry anywhere; names a fatal exception the game handled itself
   however long before the end.
2. `plugins/c47gfx` startlog.rs + focus.rs (record only): "WM_CLOSE posted", "DestroyWindow ... from <callers>",
   "PostQuitMessage ... from", "WM_QUIT taken from the queue", and at ExitProcess "quit facts: quit asked N, engine
   reload N, pump left by WM_QUIT N, fixed step N, focus count N, main loop exceptions N, game window ...".
   (A hook on Quit() itself was tried and dropped: System.dll's window procedure sets the flag without calling it.)
3. `plugins/common/vprot.rs`: `write_nofault`, `write_slot`; `write_code` uses it. c47turn (11 writes), c47menu
   (cursor_aim, items, load_lock, overlay x2, shop_rows x2), c47gfx (focus gate_slot, glcount, post x2).
   Not converted: c47gfx trace.rs (dev aid, env C47GFX_TRACE), c47menu playtest.rs (another helper's file, 5 raw sites).
   WriteProcessMemory refuses a READ-ONLY data page (it only writes through execute protections), so the writer needs
   its own VirtualProtect to stick once in 50 tries; if it never does, the hook is left out - no crash.
4. Tests: `test_startup_death.py` PASS; `test_slot_write_race.py` FAIL with the old c47turn
   (`--asi tools/test-results/startup_death/old/c47turn_old.asi`), PASS with the new.
   Older tests on the changed writers, all PASS: test_vp_race, test_shop_rows_static, test_perf_overlay, test_focus,
   test_post_fx (more in the list below when run).
5. Scratch: `startup_loop.py` (counting loop + fault capture), `startup_pairs.py` (old against new in turn, optional
   busy PC), `startup_before_after.py`, `main_thread_crash.py`.

## Counts (PC, one slot held; shape = test_saves_load_theme's start: real ASI loader, sound, own profile)
| when | plugins | starts | dead |
|---|---|---|---|
| 12:13 | all old | 12 | 1 (c47turn +0x5ee0) |
| 12:52 | all old | 45 | 4 (c47turn +0x7f8c, +0x8cd9 x2, +0x7337) |
| 12:58 | all old | 25 | 1 (c47turn +0x8cd9) |
| 13:05 | new c47turn only | 31 | 0 |
| 15:50 | all new | 90 | 0 |
| 16:00 | old c47turn, new c47gfx + c47menu | 45 | 0 |
| 16:10 | old and new in turn | 60 + 60 | 0 + 0 |
Linux lanes (Wine, old): 54 + 22 starts, 0 dead (three loops hung instead: game at 0 % CPU; not looked into).

## Open
1. Why 12:13-12:56 and not 16:00: paired run on a busy PC (`startup_pairs.py N old new 12`).
2. Who puts the protection back: `startup_loop.py`'s capture now lists every module with its folder.
3. The exit(1) death; `tools/c47test.py kill()` ends every hitman.exe by name (old tool): should go.

## Who puts the protection back (17:05): the Windows loader, while it finishes loading the rebased HitmanDlc
`python tools/scratch/who_reprotects.py build/release/scripts nt` (one real-loader start, old plugins; a breakpoint on
ntdll's NtProtectVirtualMemory, so every protection change made inside the game):
- 2.697 s after the start: HitmanDlc pages 1-1ef and 1f0-21e -> read/write (0x4), nothing but system modules on the
  stack = the loader, applying the relocations (the module was at 0x12010000, not its preferred 0x0fcc0000);
- 2.699 s: the same pages back -> 0x20 (code) and 0x2 (read-only data, the hero vtable page 0x20a is in it);
- 2.700 s: c47turn's first VirtualProtect on page 0x131, 2.707 s its vtable slots on page 0x20a.
The plugins' workers wait for "HitmanDlc is relocated" by one data slot (plugins/common/reloc.rs), polled every 1 ms.
That slot turns good inside the 2 ms the loader holds the pages writable, so a worker that wakes then asks for write
access (granted), and the loader's own "back to 0x20 / 0x2" lands before the worker's plain write: access violation in
the plugin, the game closes ~3 s after the start. That is the crash of 12:13-12:58 (page protection 0x20 in the
capture, HitmanDlc rebased), and it needs the real loader plus a rebased HitmanDlc: players have both.
Not the widescreen fix: `who_reprotects.py` (kernel32 VirtualProtect) shows h1w.asi taking write access away only on
pages 21, 24, 26, 2c, 90.
Still a guess: why the timing fell into that window at midday and not at 16:00 (PC load).
Follow-up worth doing (not done, needs its own test): reloc.rs should also wait until a HitmanDlc code page is
executable again (VirtualQuery: not 0x4) - the loader is then through. Today's fix makes the write survive the
loader's re-protect; it does not cover a patch written before the loader has relocated that page (the loader would
then add the base difference to our bytes). No case of that seen.

## Checks on the changed writers (16:30-16:57, one game at a time)
PASS: test_vp_race, test_shop_rows_static, test_perf_overlay, test_focus, test_post_fx, test_crouch_turn,
test_head_follow, test_steady_turn, test_ragdoll_slowmo.
FAIL test_foot_stance: quarantined, red on main too (tools/tests/QUARANTINE.txt).
ERROR test_decals_long: its level builder (place_near_post.py, called by test_lure.build) failed before any game
started; not looked into, not a plugin matter as far as seen.
Not run: test_exit_record (stopped by me in the queue when the third-death job came), the busy-PC paired run.
