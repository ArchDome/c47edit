# a3-sound: J26, playtest 042 sound (menu theme in a mission; the roar at F12) + PlaytestDebug grab hitches

Status 2026-12-23 (WIP commit before the owner's PC restart). Built (build_plugins OK), lint_plugins clean. NOT yet run.

- (a) session log "music" events: loadscreen.rs ls_show / ls_hide (load theme on / off), playtest.rs mus_mood = a hook on
  the music player's mood call ([sysi+0x38f5]+0x1c, vtable slot 0x104; mood 5 = Main2, the menu theme), installed by the
  worker once Sound.dll's player exists (never in headless runs: no Sound.dll). test_signatures.py: Sound.dll vtable
  0x0ff50bfc + 0x104, 1 stack arg (3 vtables share the function).
- (b) F12 snapshot: the game thread copies the frame + builds the JSON, a one-shot thread writes PNG / JSON (SNAP_BUSY:
  one at a time). ini_lines reads the whole c47menu.ini (was the first 6144 bytes = comments only); JSON buffer 192 KB.
- Coordinator follow-up: the periodic 2 s grab (glReadPixels on the game thread) now reads into a pixel pack buffer
  (wglGetProcAddress glGenBuffers ...), maps it 2 frames later, a one-shot thread converts BGRA -> RGB into FRAME, then
  unmap; pb_settle before an F12. No PBO entry points: the old sync grab. Export c47menu_pt_grabs.
- Test: tools/tests/test_snapshot_stall.py (real time, 2560x1440, frame_clock: 12 s frame spikes, PBO grabs >= 4, F12
  gap, JSON ini lines > 200). Next after the restart: run it, then the red run
  `--asi J:/GameDev/C47-wt/a3-keysrow/mod/assets/plugins/c47menu.asi` (main's snapshot code), report the numbers.
  Also run test_signatures.py and test_playtest_debug.py (touched code).
- Not here: the Alt+letter beep (the jump session owns window.rs).

## Proof (2026-12-23, after the review fixes 6e507774)
Review (antigravity via the coordinator): thread handles closed (spawn()), pb_settle waits with Sleep(1) <= 100 ms and
retries the F12 next frame if the copy still runs, SNAP_BUSY cleared when API is missing, the test removes only its own
Feedback files (Feedback held 001-004 from other runs: rmtree would have taken them).
test_snapshot_stall, C1_2 real time 2560x1440, PlaytestDebug=1:
| build | 12 s frames | median / p99 / max ms | spikes | PBO grabs | F12 longest gap | JSON ini lines | verdict |
|---|---|---|---|---|---|---|---|
| new (6e507774) | 2001 | 6.06 / 6.7 / 7.2 | 0 | 6 | 11.1 ms | 617 | PASS |
| old (main's c47menu) | 1989 | 6.06 / 6.7 / 11.5 | 0 | - | 73.4 ms | 0 | FAIL |
| new, PlaytestDebug=0 (mutate) | 2003 | 6.05 / 6.7 / 12.5 | 0 | 0 | 14.0 ms | 0 (no files) | FAIL |
mutate.py test_snapshot_stall: baseline PASS, PlaytestDebug=0 red (verdict). The direct sabotaged run shows
"MUTATE applied: ...snapshot_stall_plugin\c47menu.ini [Menu] PlaytestDebug=0 (was 1)" and "the game runs with:
PlaytestDebug=0". test_signatures PASS (0 mismatches), test_playtest_debug PASS.
Honest limit: on this PC the old periodic grab did not spike either (max 11.5 ms vs 7.2 ms): the test proves the grab
went through the PBO and the max frame dropped, not that 042's 219 hitches are gone.
