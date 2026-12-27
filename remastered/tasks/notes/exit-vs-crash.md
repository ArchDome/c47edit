# Session end "game crashed" at 18:20:24 (playtest 038) - exit vs crash

## 2026-12-21: "CRASHLOG: game died ... kernel32.dll+0x1ca9e" on a WM_CLOSE exit - not a crash (test_exit_vs_crash FAIL(log))
- kernel32.dll+0x1ca9e is INSIDE IsBadReadPtr (export at +0x1ca70, SysWOW64): the probe raises an access violation and
  catches it itself. The stack refs were c47menu `menu::ok`, called from the object-name scans (`first_person::dd_is_cam`,
  `hud_edges::name_is`, `rating::load_level`; `playtest::scan` in the nightly build) on objects whose +0x34 is not a pointer.
- Measured (scratch diag, C1_4 lockstep, 2.5 s then WM_CLOSE, own crash catcher with first_chance + exit code recorded):
  c47menu: 470-480 access violations during play, ALL first-chance and all in IsBadReadPtr, 0 exceptions after WM_CLOSE,
  0 second-chance, no Feedback/crash_*.txt, exit code 1. Stock (no plugins), c47gfx, c47hud, c47turn alone, and all four:
  same exit code 1 (the engine's WM_CLOSE exit code), 0 second-chance, 0 after WM_CLOSE. So no plugin crashes on exit.
- Why it said "died": headless `_crash_report` took the LAST fatal-code exception of the whole run (handled or not) for
  the cause of death whenever the process was gone; watch.catch_crash did not record first_chance / the exit code although
  its docstring promised both. The forced-kill run printed the same line (TerminateProcess runs no code at all).
- Fixes: watch.catch_crash records `first_chance`, `t` and `exit_code`; `headless.crash_verdict(events)` = a crash is an
  unhandled (second-chance) fatal exception, an NTSTATUS exit code, or a fatal exception the game caught in its last 2 s
  outside kernel32's IsBad*Ptr probes; `_crash_report` prints "game died" only for those. Real crash still caught
  (scratch: a game thread calling 0x10 -> "game died - exception c0000005 at 00000010, unhandled (second chance)").
  c47menu `menu::ok` asks VirtualQuery before IsBadReadPtr for a page it has not seen readable (GOOD_PG, 4096 slots):
  480 -> 0 access violations in the same run (each one was an exception dispatch, a crawl under a debugger).
- test_exit_vs_crash: blanket LOG_OK removed; the normal exit runs under the test's own catcher and FAILS by verdict
  ("normal exit did not crash") on a crash, a new crash_*.txt or a missing exit event. MUTATE: no_plugin c47menu,
  const CLOSE_HOW="crash" (a game thread calls 0x10 before WM_CLOSE).


**Finding: a normal exit, misread. Not a crash.** (Evidence: playtests/_feedback_archive/038 .../Feedback.)
- No `crash_<time>.txt`, no `{"e":"crash"}` line. The plugin's unhandled-exception filter writes both on a real crash; neither exists.
- The session log ends cleanly: Options -> Pop scene -> Intro.zip, last line 18:20:23 "Execute Pop Scene", up 00:30:55 (the
  engine's quit path: it pops the scene stack and exits).
- focus_log.txt ends at 18:17:19 with no WM_CLOSE / WM_DESTROY: the menu's Quit calls ExitProcess itself, no window message.
  The companion only knew "normal quit" from WM_CLOSE/WM_DESTROY, so hitman.exe vanishing without one -> "game crashed (uptime 30:56)"
  (companion.py `_judge_exit`).
- Caveat: with no exit marker in the old build this is an inference (no crash evidence + log ends at the engine's quit path), not a
  recorded fact. The new marker makes the next one certain.

**Fix**
- c47menu `DllMainCRTStartup`: DLL_PROCESS_DETACH with lpReserved != 0 (process exit, only on ExitProcess) calls
  `playtest::pt_exit()` -> session log line `{"e":"exit","d":"clean exit (ExitProcess)"}`. Crashes (TerminateProcess after the
  unhandled exception) and killed processes never run detach.
- tools/playtest_companion/exitkind.py `exit_kind(feedback, gone_at)`: "clean" (exit line within 15 s), "crash" (crash file within
  60 s / crash event within 15 s), else "vanished" (the companion still says "crashed", as before). companion.py uses it, and shows
  the exit line as a "Game closed (normal quit, game uptime ...)" row.

**Test** tools/tests/test_exit_vs_crash.py (headless, hidden desktop, muted): WM_CLOSE (same ExitProcess path as menu Quit / Alt+F4)
-> game exits by itself, one exit line, kind clean; TerminateProcess -> no exit line, kind vanished. PASS 2 of 2. The menu's Quit
itself was not driven (no console command ends the process); it shares the ExitProcess path.
