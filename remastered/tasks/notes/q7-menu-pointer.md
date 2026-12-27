# Q7 menu pointer: no full scans with no menu up (c47-work-shift, 2026-12-22 22:45)

## Problem
c47menu `pointer()` (menu.rs) is asked "is a menu up?" by ~20 features, several times a frame. While no MousePointer was
shown (every mission) it re-scanned the whole object table (0x40000 slots, 30-60K live objects, one cache miss each)
every 300 ms: one late frame each time (tasks/notes/perf-c4-1.md, PLAN_1224 §3).

## Found
- HitmanDlc 0xfd45550 (the ZWindows root's cursor clamp; root vtable 0xfeb86e8): `mov ecx,[edi+0xd2]; call 0xfd44710`,
  then calls that object's vtable +0x168 / +0x14c (size / move): the root keeps its MousePointer's HANDLE at +0xd2.
- 0xfd44710 = handle -> object: `h >> 18 == serials[h & 0x3ffff]` ([sysmem+9]) then objects[h & 0x3ffff] ([sysmem+0xd]).
  A freed + reused slot fails the serial check, unlike a raw cached pointer (pointer_fresh's comment: a freed
  MousePointer can still pass the vtable + name check).
- ZWindows destructor 0xfd445d0 clears the named ref "rWindows" (sysinterface +0x59 registry) - not used here.

## Change (menu.rs, lib.rs one line)
After one full miss, pointer() no longer scans the table:
1. `root_pointer`: for each ZWindows root handle seen (up to 4), resolve it, resolve its +0xd2, take it if it is a
   shown MousePointer under a root. Stale roots are dropped.
2. `sweep_slice`: a time-sliced sweep of the table, once per GetTickCount step, as many slots as the elapsed time is
   worth (whole table per SWEEP_MS = 300 ms, at least 1/64 a slice). It notes the roots it passes and returns a shown
   pointer when it meets one. So a menu under a brand-new root is still found within ~300 ms, as before, but the cost
   is spread over the frames.
- The 300 ms gate's `now - miss` is now judged as i32 (the `now | 1` wrap, Q5 / Q55): it read 0xFFFFFFFF and scanned
  again at once.
- `[Menu] PointerSweep` (default 1; 0 = the old full scan every 300 ms): the test's sabotage.
- Exports for tests / frame_pacing: `c47menu_ptr_scans` (full scans bits 0-15, sweep slices 16-27, root hits 28-31),
  `c47menu_ptr_cache` (last pointer handed out).
- frame_pacing.py prints "menu pointer: N full object-table scans, M sweep slices in S s".

## Not changed
- `pointer_fresh` (arrow / Enter key presses) still does a full scan. With arrows bound as movement keys that is one
  scan per key-down and repeat in a mission (MenuKeys routes arrows to nav_step first). Follow-up: let pointer_fresh
  trust root_pointer's handle check.
- **Follow-up (bigger than Q7):** input.rs `menu_up_worker` does its own full `pointer_scan` every 100 ms on the
  WORKER thread whenever no menu is up. PAD_ON is set by pad_init whenever [Controller] Enabled (default 1) and MenuKeys
  are on - no pad needs to be connected (pad_tick runs `menu_up_worker` after pad_read returns None too). So every
  player runs 10 full table walks a second off the game thread (cache / memory traffic, and a walk racing the game
  thread's frees; for_objects' page cache assumes the game thread). Not touched here (input.rs is outside Q7's
  files). Fix idea: in menu_up_worker, try `root_pointer` (handle checks, no shared cache writes) before the scan, and
  skip the scan entirely while pad_read has no pad (PAD_DBG bit 4 clear) and no fake pad is on.

## Evidence (2026-12-23, PC)
- `python tests/run_all.py menu_pointer_scan` -> PASS (232.7 s, pc).
- `C47_TEST_TIMEOUT=3000 python tests/mutate.py menu_pointer_scan --no-baseline` -> red (verdict) under
  `ini c47menu [Menu] PointerSweep=0` ("mission: full scans <= 2" and "closed: full scans <= 2" FAIL), mutation.json
  2026-12-23 00:04. (The first full mutate run timed out its baseline at 900 s while queued for an exclusive slot.)
- `python re/frame_pacing.py C1_2 -Menu:PointerSweep=0` (old path): 82 full object-table scans in 26 s; stand max
  114 ms / 7 hitches (start-up), walk 1 hitch, turn 0.
  `python re/frame_pacing.py C1_2` (new): 0 full scans, 1637 sweep slices in 26 s; 0 hitches in stand / walk / turn,
  max frame 7.6 / 6.9 / 7.1 ms, 1% low 141 / 151 / 148 fps (was 32 / 133 / 147).
  The 300 ms spike itself did not show as late frames on this PC in the old run either (as perf-c4-1.md's second pass
  found): the scan count is the measure that moves.
- Two earlier test runs failed on the test itself: a level started straight away (Game("C1_2")) has no pause menu, and
  the first Esc in the mission is sometimes not taken. Fixed in the test (menu route, wait + second Esc); full scans
  were 0 in both.
- NOT run yet: the menu regression tests the item names ("menu tests still pass"). Queued
  `run_all.py menu_keys pause_difficulty laptop_keys bino_distance` at 00:09; none got an exclusive slot before the
  00:45 game cut-off (nightly window), so it was stopped. Partial cover: test_menu_pointer_scan itself reaches the
  mission through the main menu and level list by arrow keys + Enter (MenuKeys -> pointer_fresh), and passed.
  Run those four before merging.
