# fixes-009 (paused 2026-12-03, owner: one lane at a time)
Stopped before any game run: ship.lock held all headless runs.
- Bug 4 (kitchen doors): DONE in code, untested. tools/rr_kitchen_doors.py (Lei's ProtectDoor -> no-op; stock locks refDoor1..3
  during CutSeq_Ladder), wired in build_mod.py, features.ini `kitchen_doors_open = yes`. TODO: door test (tools/scratch/door_probe.py
  reads lock flag at +0x1d; also check the level data does not lock them at start; check after poison dinner).
- Bug 1 (Esc blank): tools/tests/test_esc_menu.py written, never run. No cause found yet.
- Bug 2 (Q after pickup): tools/tests/test_holster_after_pickup.py written, never run. Hypothesis: items.rs qi_tick reads `held`
  from the bar y (+0xd4) but the click takes the selection object's +0x50, which after a pickup is the grabbed item.
- Bug 3 (health HUD auto-hide): nothing found; hud_hide.rs only moves boxes off screen; suspect a box left off screen after pause/load.

## ALT-TAB (resumed alone, 2026-12-03 evening) - findings so far
- The headless harness cannot reproduce it: it stubs the render DLL's SetForegroundWindow/SetFocus/SetCapture/ClipCursor/SetCursorPos
  imports and sets C47GFX_ASSUME_FOCUS=1, so c47gfx's focus gates (plugins/c47gfx/src/focus.rs) never run in tests; ui-4's test
  only posted WM_ACTIVATE messages. A real test needs a launched hitman.exe (own mutex name) on the real desktop.
- Suspect (unverified): quick alt-tab (< FocusGraceMs 1500): focus_hold.rs drops BOTH deactivation and activation (game never
  knew) but c47gfx's watcher (switched_away) already did ClipCursor(NULL) + key/button releases; nothing re-applies the clip on
  return, while the engine's clip flag stays on. Also c47gfx gates (ClipCursor/SetFocus/SetCursorPos) are blocked whenever
  in_front() is false at the moment the engine's WM_ACTIVATE handler runs. Fix idea: on return to front, c47gfx re-applies
  ClipCursor(client rect) when the engine believes it is clipped; or focus_hold must deliver the deactivation/activation pair
  whenever c47gfx released the clip.
- tools/scratch/alttab_real.py = the real-desktop probe (windowed / --fullscreen). NOT run: the permission classifier denied
  running it (it sends Alt+Tab and steals foreground on the owner's live desktop while hitman.exe processes are running).

## ALT-TAB lane, part 2 (focus diagnostics + borderless + clip re-apply), 2026-12-03 night
- Focus diagnostics: c47menu playtest.rs `pt_focus` (called from window.rs menu_proc): Feedback\focus_log.txt, one line per
  WM_ACTIVATE/ACTIVATEAPP/KILLFOCUS/SETFOCUS/NCACTIVATE/DISPLAYCHANGE/SIZE/WINDOWPOSCHANGED/CAPTURECHANGED/SYSCOMMAND/SYSKEY*
  plus the first key / mouse move / click after an activation; fields: fg_is_game, focus, capture, cursor shown/HIDDEN + handle,
  clip rect, window rect/style/exstyle, renderer_clip_flag (device+299 = RenderOpenGL's clip flag), menu_pointer, laptop,
  mouse_msgs_since_activation, clicks, cui_frames. Only with PlaytestDebug=1. test_focus_log.py PASS.
- Clip re-apply (the leading alt-tab suspect, fixes it at the root if it is the cause): c47gfx focus.rs now remembers that the engine
  wants ClipCursor (g_cc) and, when the watcher sees the game back in front, re-applies ClipCursor(client rect in screen coords).
- Borderless: c47gfx borderless.rs, c47gfx.ini [Window] DisplayMode=1 (0 default). ChangeDisplaySettingsA(mode) answered success without
  switching; the watcher centres the popup window on its monitor, drops topmost, and a black backdrop window (own thread) fills the
  monitor behind when the window is smaller. Engine cursor/clip maths use ClientToScreen so they follow the moved window.
  Options > Graphics (Post FX & camera page) row "Display mode (restart)": Fullscreen / Borderless window.
  Not verified on a real display: owner does ONE manual alt-tab test (borderless on, and the focus_log from stock mode).
- test_borderless_clip.py PASS (geometry rule, DisplayMode read, clip re-applied after forced away/back).
