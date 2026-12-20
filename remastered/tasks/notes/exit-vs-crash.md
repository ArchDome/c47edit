# Session end "game crashed" at 18:20:24 (playtest 038) - exit vs crash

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
