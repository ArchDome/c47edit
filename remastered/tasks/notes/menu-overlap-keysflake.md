# menu_overlap "screen did not open": open handoff (2026-12-12)

RESOLVED 2026-12-12 (merge a1d1576): a test-timing issue, not a player bug. c47menu finds the screen on the wall clock
(250 ms scan + 300 ms pointer miss gate); lockstep runs game time much faster than real time, so the test checked
before the plugin's next scan (a screenshot at the failed check showed the stock screen up; detection followed on the
next real-time scan). Fix: tools/tests/gfx_common.wait_opt() waits up to 2 s real time; used in 8 tests.
The suspects below were ruled out.

Old status: cause narrowed, not fixed. A2's diagnostic test change is on branch a2-keysflake 816db89 (not merged).
Logs: J:/tmp/rc/keys/run_1..6.log, shot J:/tmp/rc/keys/menu_overlap_2560x1440_keys_try0.png

## What is known
- The click lands and the stock screen (graphics / sound / keys) is open, but c47menu_options() reports screen 0.
  The Item keys panel is missing in the shot, so a player can hit this too (a missing mod panel on Options screens).
- Screen 0 persists across retries while OP_FRAMES keeps counting (run_1: graphics 0x44 -> 0x74 -> 0x94;
  2560x1440 keys failed 4 tries). So it is not "detection a few frames late": op_tick's scan misses for seconds.
- It is not the stale-OP_SLIDER early return in op_tick (options.rs:477): that would keep the OLD screen number, not 0.

## Suspects in options.rs op_tick (line ~471), in order
1. pointer(nv) returns None (line 486): the 300 ms miss gate in menu.rs pointer() plus op_tick's 250 ms period, or a
   cached MousePointer from the previous screen. Cheap test: call menu::pointer_fresh(nv) there (as nav_step does).
2. The anchor slider (SliderMouseSpeed / SliderResolution / SliderNrBuffers) is not SHOWN yet, or for_objects does
   not reach the new screen's tree.
3. OP_NEXT timing (GetTickCount wrap check at line 484).

## Next steps
Log from op_tick which branch returns, fix there, then run menu_overlap x6 before/after, counting the "try N" lines.
