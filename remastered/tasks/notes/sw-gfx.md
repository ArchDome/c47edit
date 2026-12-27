# sw-gfx (swarm helper, 12-22 18:20): Q30, Q15, Q40

Newest first. Branch sw-gfx (worktree C47-wt/sw-gfx).

## Q53 F12 snapshots show the mod's HUD (branch q53-hud-snapshot from main fcd510d4)
- Cause: overlay.rs ov_swap called pt_swap first, and pt_swap grabbed the back buffer before any overlay drew
  ("the frame is the game's alone", by design). Owner 041: snapshots lack the meter / arrows / SA circle.
- Change: pt_swap keeps the polling + the menu test; the grab + F12 snapshot moved to pt_grab, called after every
  overlay (ov_text included) and before pt_draw (its toast / debug overlay / debug menu stay out). Not in it: the
  perf overlay (po_draw) and c47gfx's CRT (crt_frame, after the overlays) - both come later in the hook.
  Menu / laptop: unchanged (no periodic grab while a menu is up; the last menu-free frame <= 8 s old, else a fresh grab).
  Curtain (load screen / checkpoint): no periodic grab under it (the last game frame stays for a menu), an F12 then
  saves the curtain as shown. [Menu] SnapshotHud=0 brings back the old clean-frame grab (also mutate's sabotage);
  default 1, read in pt_init (no build_mod template change). Test export c47menu_pt_hud.
- Test: tools/tests/test_snapshot_hud.py (C1_2 menu route as test_hud_bars, suspicion bar forced by
  c47menu_sus_preview, F12 by c47menu_pt_snap; compares the bar's rectangle in the PNG with window shots with and
  without the bar). First run: |ON-OFF| 71.7, |SNAP-ON| 0.2, |SNAP-OFF| 71.7, whole frame 0.6 -> PASS.
  mutate try 1: SnapshotHud=0 red on "the snapshot has the bar"; the baseline timed out at mutate's 900 s waiting for a
  game slot (840 s in the gate) -> re-run: proven (baseline PASS 121 s; SnapshotHud=0 red, 106 s, on "the snapshot
  has the bar"). test_playtest_debug after its fix: PASS 2 of 2 (snapshot 3 brightness 53.98, frame age 2.0 / 2.2 s).
- test_playtest_debug "menu flagged, the clean (undimmed) frame kept" FAILED once (brightness 39.3, frame age 93 ms).
  Not Q53: the same check failed 12-18 08:41 with the old grab order (38.95, 47 ms; test-results/failed). Race in the
  test: it set the "menu up" flag 1.5 s AFTER Esc (headless has no menu pointer), and a 2-s periodic grab in that gap
  kept the engine's dimmed pause menu. Fixed in the test: the flag goes up with Esc (as the pointer would). Limit unchanged.
  test_playtest_level_label: PASS.
- Q40 review item (coordinator, Antigravity): startlog.rs ret_addr read v-7 .. v-1 with only "inside a module, 0x1000
  past its base" checked - inside the image, but a no-access section would fault. readable() (VirtualQuery region by
  region: committed, readable, no guard) now runs first. Commit 2c5b1d37; test_exit_record PASS after it.

## Q15 test_soft_shadows (nightly 12-22 FAIL)
- The failing check was part A, not part B. Nightly log (tools/test-results/failed/test_soft_shadows.txt): part B
  "x0.9719, brighter 0.016 %" is inside its limits (<= 0.997, < 0.5 %); part A said "mean |diff| 0.00" (limit > 0.03).
- 5b8fba3 is not the cause: `plug` is only a plugin_call key (start_early loads the install's c47gfx through the ASI
  loader), so the temp folder and its c47gfx.ini were never read, before or after.
- Cause: part A's check never measured the softening. The word "compass" softens Compass_01 / Compass_01a, and no
  compass is on screen in that C1_4 shot. The 12-22 10:11 PC run (plain.png / soft.png) differs by 0.042 spread over the
  whole frame, with LESS change in the HUD corners (0.012-0.032) than elsewhere (0.043) = run-to-run noise. The laptop
  gave two identical pictures (0.00) -> FAIL. It "passed" before only while the two runs happened to differ.
- Fix (test only, plugin untouched): soften HealthTitle_01 (the "HEALTH" label, top left in every C1_4 shot) and
  judge the top-left HUD box (15 % x 15 %) against the rest of the frame: box mean |diff| > 0.3 and > 3x the rest.
- Evidence, 12-22 evening, PC, `C47_LOW_PRIO=1 python tools/tests/test_soft_shadows.py` 3 of 3 PASS:
  HUD box / rest = 0.764 / 0.031, 0.771 / 0.041, 0.749 / 0.000 (softened line ['HealthTitle_01'] every run);
  part B x0.9719, brighter 0.006 / 0.016 / 0.015 %. So the box moves ~0.75 against noise <= 0.04 (limits 0.3, 3x).
  `cd tools && python tests/mutate.py soft_shadows`: proven - baseline PASS 164 s, const SOFT=False red (verdict,
  710 s), const CONTACT=0 red (verdict, 900 s). mutate's log shows only the verdict, not which part went red.

## Q40 ExitProcess in the start-up record
- 041 12:24:38 launch (startup_122438.txt) ends at "172 game window in front"; hitmandlc never loaded. focus_log.txt:
  the owner pressed Alt+F4 at 12:24:12 (WM_SYSKEYDOWN F4 -> WM_SYSCOMMAND SC_CLOSE -> WM_CLOSE), 26 s before. An
  old process still shutting down plus the game's own "already running" check is a candidate; the new line will say.
- startlog.rs: kernel32!ExitProcess (Win10/11 SysWOW64 prologue `55 8b ec 6a ff`, then push/push/call
  [RtlExitUserProcess]) and TerminateProcess (`8b ff 55 8b ec`) get a 5-byte jmp (only over those known prologues)
  while the record is on. The hook writes "<ms> ExitProcess code 0x.. from <module>+0x.. < .." (first return address
  above the hook = the caller, then up to 3 more found by a stack scan: values inside a module after a call opcode),
  then tail-calls ntdll!RtlExitUserProcess / kernelbase!TerminateProcess. TerminateProcess is logged only for this
  process. DLL_PROCESS_DETACH at a process exit adds "process exit (DLL detach)". env C47GFX_STARTLOG_DIR (tests),
  C47GFX_EXITHOOK=0 (sabotage). Exports c47gfx_exit_hooks, c47gfx_test_exit.
- tests/test_exit_record.py: PASS (exit code 42; "ExitProcess code 0x0000002a from c47gfx.asi+0x16e5c <
  KERNEL32.DLL+0x15d49 < ntdll.dll+..."); mutate.py exit_record: proven (C47GFX_EXITHOOK=0 red). Commit f859960.
- Not done: no real "vanish" reproduced; the line is only proven for a deliberate ExitProcess.

## Q30 load-screen turntable shimmer / z-fight
- The draw is NOT the cause: scratch probe (headless C1_2, curtain up with [Saves] Enabled=0 so saves.rs does not drop
  it after 300 ms idle, 30 in-game shots at 640x480) - every drawn frame equals its .c47tt frame sampled like GL LINEAR,
  mean error 0.03-0.08 levels. gfx-fix's per-context texture works (one name, mark ok, no stale / clobber).
- The fight is baked into the frames. Found by rendering the same frame at two camera distances (ortho camera: the
  picture is identical except where two surfaces have the same depth): 130 pixels over 13 frames flip, all along the
  top of the slide. Same count with Gun and the sight hidden -> inside "Silverballer Slide.glb" itself: same-facing
  coplanar faces lying on each other (also the grip medallion's emblem on its base, in Silverballer.glb's Gun).
- Also seen, not the cause: Silverballer.glb's Gun still carries fragments of its own old slide (visible with the
  Slide hidden); they sit inside the real slide; no depth fight from them measured.
- Fix: blender_turntable.py --dedupe lifts the smaller face of each overlapping same-facing pair 0.02 units (deleting
  them opened holes in the slide front and lost the medallion emblem; back-to-back pairs are left alone). Re-rendered
  Silverballer.c47tt (120 frames 256, same recipe + --dedupe). Fights 130 -> 0.
- tests/test_turntable_zfight.py (game-free, needs Blender + the main checkout's source-art, else SKIP): PASS;
  mutate.py: proven (DEDUPE=False -> 130 fights, shipped file differs 954 px). Commit fd2dab2.
- Not fixed / open: the general frame-to-frame change of fine texture (leather grain, serrations) at 3 deg per frame is
  unchanged (~650 px/frame, same before and after); supersampling the render (1024 -> 256) makes it larger, so it is
  real detail moving, not aliasing. If the owner still sees "shimmer": more frames (smaller step) or a softer grip.
- Follow-up candidate: the in-game Silverballer (c47edit import of the same glbs) may have the same coplanar faces.
