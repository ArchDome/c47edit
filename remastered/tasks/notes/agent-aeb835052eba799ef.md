# test_crouch_turn regression + test_lockstep flake after the System.dll gate (2026-12-21)

## 1. test_crouch_turn: crouch turns played the stock Turn_90_* (cause: harness, not a plugin bug)
- Not c47turn and not the spawn fix: with Ctrl held, 47's slots were right (RR_Crouch_Ambient / RR_Crouch_Turn90_*,
  sneak bit set). The test posts WM_ACTIVATEAPP(1) + WM_ACTIVATE(1) before every mouse turn, and the FIRST WM_ACTIVATE
  made c47menu release the crouch (crouch_set(false): slots back to Sneak_Ambient / Turn_90_*, c47menu_crouch 0x101,
  no CROUCH_ON bit). Later WM_ACTIVATEs did nothing.
- Message trace (temporary ring in c47menu menu_proc, reverted): `6:1 1c:1 86:0 6:1 ... 7:0 8:<hwnd> ... 7:<hwnd>` =
  the window's first activation: WM_ACTIVATEAPP 1, WM_ACTIVATE 1, WM_SETFOCUS, a WM_KILLFOCUS (focus to a helper
  window) and WM_SETFOCUS back. window.rs releases the crouch on WM_KILLFOCUS.
- Why only since 6796222: the gate also has system.dll's window imports wrapped (CreateWindowEx / ShowWindow / SetFocus
  no-activate) BEFORE its window exists, so the window was never activated at creation. Before the gate the wrappers
  came a few frames late and the window had been activated already; with the pre-gate headless.py (47340e5) swapped
  in, the same WM_ACTIVATE released nothing.
- Real game: not affected. Its window is activated when it opens, before any level is played; the passing
  WM_KILLFOCUS happens then. (Alt-tabbing back while holding Ctrl releases the crouch, as designed.)
- Fix (tools/re/headless.py): gated games get one WM_ACTIVATE(1) at frame 1 (lockstep, before the 65 start-up frames,
  so still frame-exact) or when the window appears (free-running), like the real game. No plugin or test change.

## 2. test_lockstep "game exited during startup" (cause: thread race in headless.py, older than the gate)
- Reproduced on the PC: ~1 run in 2 (2-6 of 8), also with the pre-gate headless.py (3 of 4) and on fresh desktops.
  Exit code 0xc0000142 (DLL init failed); the dead game's last DLL loads were the app-compat shim's user32 / gdi32 /
  imm32, never Globals.dll. Two games started 2 s apart: 6/6 pass; creating the module globals first: 4/4 pass.
- Cause: test_lockstep starts its two games from two threads. test_desktop() (lazy, no lock) returned None to the
  second thread (checked: 2 threads through it at once -> [None, 508], 3 of 3), so that game was started WITHOUT the
  hidden desktop, on the Python process's own one: from an agent's shell it died with 0xc0000142; from the owner's own
  terminal it would have opened on the owner's screen. A second race: _Slots._handles() let a thread see _slots set
  but _gate still None and wait on a NULL handle for ever ("still waiting for the slot gate ... another session's game
  holds it" with nothing running - seen 3 times today).
- Fix: test_desktop(), _Slots._handles() and the kill-on-close job are created under one lock (_INIT_LOCK); a hidden
  desktop that can't be opened raises instead of falling back. Also: "game exited during startup" now names the exit
  code; "no first frame" prints every game thread's stack (inject.Remote.thread_stacks); a gated lockstep game waits
  for frame 1 only once the gate is open.

## Proof (worktree)
- test_crouch_turn 6/6 PASS (3 after the activation fix, 3 after all fixes; crouch 72 deg, RR_Crouch_Turn90_* only).
- test_lockstep: PC 6/6 PASS after the lock fix (before: 2/6, 1/4, ...); laptop `remote.py run` 5/5 alone, and 3/3
  inside 4-test load rounds (with hunt_ai, garrote_camera, free_look).
- test_crouch_pose 3/3; test_walk_feet, test_strafe_pose, test_head_follow, test_sprint_modifier PASS.

## Open
- test_hunt_ai on the LAPTOP under load: "no first frame" in most 4-test load rounds (every one of the last 3) (pass on the PC; it was laptop-flaky
  before the gate too, 04:06 run). Stacks: main thread in user32 -> win32u with window-proc callbacks, an NVIDIA GL
  driver thread (nvoglv32) in a user32 call into win32u - looks like a cross-thread message wait during GL start-up.
  Not fixed here. test_garrote_camera hit it in 3 rounds too.
