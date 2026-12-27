# startup-1224: "Unable to switch to fullscreen" at the first start (playtests 030, 041?, 042)

## Cause found (from the code, reproduced in a test game): our own HUD plugin, a race of a few milliseconds
- RenderOpenGL's window setup (0xfb9b8d0) writes the real size to sysinterface +0x19 / +0x1d, copies it to +0x21 / +0x25
  (0xfb9ba29), then AdjustWindowRectEx, 2 x SetWindowLong, MoveWindow, GetClientRect, and then reads +0x1d / +0x19 AGAIN (0xfb9bbb9) for
  the device's size (vfunc 0xa8 = 0xfb971e0 -> device +0x83 / +0x87). That is the size given to ChangeDisplaySettings
  (0xfb728e0 -> 0xfb720b0; the DEVMODE block is device +0x976).
- c47hud's thread looks every Sleep(1) and, as soon as +0x19 / +0x1d equal the copy, replaces them by its HUD layout size
  (2560x1440 -> 853x480). If it looks while the window is being moved, Windows is asked for 853x480: no such mode.
- Retrying the same size can never help, which is why ae63c174 (12 x 250 ms) didn't cure it. The next start is just luckier:
  nothing "first" about it. Of 42 start-up records kept, 3 stop before HitmanDlc loads (030 19:31:05, 030 19:34:02, 041 12:24:38; the
  041 one was gone after 9 s = two rounds of retries + the box), plus 042's 12:19, which left no record.
- Unproven: that the owner's four failures were this one. No record says which size was asked for. The next one will.

## Why 042 left no record
c47menu makes the Feedback folder after the renderer is up; startlog.rs switched itself off at its first line because the folder
wasn't there yet. So the very first start of each new playtest was never recorded, and that is the one that failed.

## Changed
- focus.rs `real_size` (called from g_cds, on the engine's thread, after both reads): the size asked for and the device's size are set
  to the real one (+0x21 / +0x25). c47hud's layout size stays as it wants it. Also covers DisplayMode=1.
- focus.rs `log_switch`: every switch in Feedback\startup_*.txt: "display mode 2560x1440 32 bpp 165 Hz: code 0 after 2 retries, first
  code -1; the game asked for 853x480 (HUD layout size), put right". After a failure a second line: the desktop's mode and whether Windows
  lists the size. Codes: 0 ok, -1 failed, -2 no such mode.
- focus.rs `early` (one line in c47gfx lib.rs): the gate goes in before the plugin reads any file.
- startlog.rs: makes the Feedback folder itself when c47menu.ini next to it has PlaytestDebug=1.
- `[Window] FullscreenFallback` (c47gfx.ini, build_mod.py writes 0 = OFF): 1 = when the last retry fails, this run starts borderless
  (borderless.rs `start_for_this_run`). Waits for the owner's answer (ready-jobs question 1).

## Test: tools/tests/test_fullscreen_start.py
The entry of ChangeDisplaySettingsA in the game's own copy of user32 is a scripted fake; ChangeDisplaySettingsW / ExA / ExW and
SetDisplayConfig are trip wires. The engine is held until they are in. (Patching the entry instead of the import: c47gfx keeps whatever the
import holds, so a fake written there could come too late or overwrite the gate.) The game is in its fullscreen path because
System.dll's ini word "Window" is renamed in memory, so the harness's line is not read.
New build (12-24, this PC): PASS, all four cases (a: -1, -1, then 0 = main menu, exclusive; b-on: borderless after 12 retries; b-off: the
engine's box as before, 26 calls; c: c47hud's race with a slow MoveWindow, 853x480 put right to 1280x720, main menu). Trip wires 0 in every run.
Old build: c FAILS with the owner's exact message, Windows was asked for 853x480 26 times and the game ended after 7.6 s.
Old build, a / b-on / b-off (run 12-24 05:39, c47gfx + c47hud from e4ed37d6): all three red. a and b-off fail on the log checks only (that build writes
no "display mode" line; it does retry and reach the menu in a); b-on also shows the engine's message box, 26 calls. Trip wires 0, desktop mode unchanged.
Existing tests, new build: `run_all.py borderless_clip alttab_focus alttab_menu focus_grab focus_hold no_focus graphics_resolution graphics_restart startlog
exit_record run_background`: 11 of 11 PASS. graphics_resolution failed once on the laptop (OSError: read failed at 1d10d0), then passed alone on this PC.

## Next step
1. `python tools/tests/mutate.py fullscreen_start` (sabotages declared: C47GFX_SIZEFIX=0 -> c red, FullscreenFallback=0 -> b-on red). Not run yet.
2. Job 8 (theatre walls): pictures made, see bandana-theatre-1219.md. Off until the owner has looked (`sharp_theatre_walls = yes` in mod/features.ini turns it on).

## Not done / for later
- c47hud itself still writes during the setup. Harmless for the mode now. Its lib.rs is not mine tonight; a clean extra step would be
  "don't write before hitmandlc.dlc is loaded".
- RenderD3D doesn't go through this gate; not looked at.
- h1w.asi (widescreen fix) patches the same setup function from its own thread (0xfb9b913, four separate writes). If it ever came
  late the game would start at Hitman.ini's size (1600x1200). Not seen; the record line would show it.
