# Q58 save / load tests, test_saves_load_theme, two saves.rs audit items, Q8 (2026-12-24)

## Q58
- **test_saves_input_lock**: plugin bug, fixed (load_lock.rs). Keys pressed during a load could still wait in the
  window's queue when the worker thread unlocked; the game then got them (F9 = a second load; main's 12-23 08:04 log:
  "F9 quickloads started: 2 (0 while locked)"). Now messages are swallowed until the unlock's own marker message comes
  through, 5 s at most. ini `[Saves] UnlockSwallowQueue=0` = as before. Regression: test_saves_lock_bridge part 3.
  The 04:30 log's "W walks" / "no menu" / "Quicksaved" failures fit a queued Esc the same way (inferred, not traced).
- **test_saves_tick_wrap**: plugin bug, fixed (laptop.rs `laptop_up`, `map_up`). The frame stamp can be newer than the
  time read before it; unsigned, that age was 4e9 ms = "no laptop", and Esc was not turned into the power button.
  Main's 12-23 22:41 log: load 2 stuck at the briefing through 77 presses. Now compared signed.
- **test_saves_f9_early**: nothing to fix, 6dfd4a91 (already in the base) did it. Passes.

## test_saves_load_theme
Two separate causes, neither is a stale check:
1. "the level's loading art" + "the red bar" (main 12-24 02:07): the TEST's screenshots were black, the curtain was not
   shown to be wrong. headless.py `_install_glcap` gave up when RenderOpenGL.dll was mapped but opengl32.dll not yet
   (busy PC); every shot() of that game was then PrintWindow's black picture. Fixed in tools/re/headless.py: the wrapper
   always goes in, glReadPixels is looked up at the first shot. Forced race: see the results table.
   That main's run hit this race is inferred: same black picture at window size, its log prints nothing about it.
2. The game gone during the load ("read failed ... error 299": main 02:05, mine 02:44): fits the hints.rs stack write
   (a3-wine-saves.md). a46100e9 is cherry-picked here. No crash address was recorded, so not proven to be that bug.
- Linux "curtain up during the load": no log found on this PC, not looked into further.

## Audit items (saves.rs)
- `guard_state`: length checked before the copy, also in the .Dialog -> .DialogEnd branch (same overflow, not in the
  audit). New test_saves_guard_state, through the export c47menu_sv_guard_state.
- `doors_scan` (and door_restore through it) skips the scanning thread's own stack. No test shows a difference: a copy
  of a door on the stack was never seen, the change is a precaution.

## Found on the way: the game dies after a load, keyhole.rs (not in my brief)
test_saves_c1_4 died in its second load on this branch. CRASHLOG: HitmanDlc +0xa575a, later +0xa1fb8, called from
keyhole.rs `geom_world` in `door_ahead` (matched by disassembly). `doors_scan` finds doors by walking the heap, where the
freed doors of the level before the load still look like doors; their geometry's parents are gone and the engine call
through them crashes. Fix: only doors whose geometry is a live engine object, and the list is dropped during a load.
ini `[Keyhole] LiveDoors=0` = as before. The first attempt (only dropping the list) still crashed.
Runs: see the table. The base build passed its run, with the same keyhole code: whether the crash comes and goes there
too, or something on this branch brings it out, is NOT settled.

## Q8 (save thumbnail every 2 s)
Not measured, nothing changed: no time left, and the PC was full of other test games all night (frame pacing numbers
would mean little). Next step: on a quiet PC `python tools/re/frame_pacing.py C1_2`, then the same with
`-Saves:ThumbEveryMs=60000`. Only if hitches still sit 2.00 s apart: the PBO grab of playtest.rs `pb_step` in `shoot_start`.

## Results (Windows PC, 12-24, headless; "old" = base a6725e7b's code for that part)
| test | without the fix | with it |
|---|---|---|
| test_saves_input_lock | main's log 12-23 FAIL | PASS 2 of 2 (before the keyhole fix) |
| test_saves_f9_early | - | PASS 2 of 2 (before the keyhole fix) |
| test_saves_tick_wrap | main's log 12-23 FAIL | PASS 2 of 2 (one on the final build, 6 of 6 loads done) |
| test_saves_lock_bridge | UnlockSwallowQueue=0: FAIL, only "the queued F5 is swallowed" | PASS 1 of 1 |
| test_saves_guard_state | old length checks: hangs at the first long name, FAIL | PASS (laptop) |
| forced start-up race, one shot | picture all black | picture normal |
| test_saves_load_theme | main FAIL; here died once (error 299) before the hints fix | PASS 3 of 3 (1 before the hints fix, 2 after) |
| test_saves_c1_4 | base build PASS 1 of 1; this branch without the live-door filter FAIL 3 of 3 (crash log seen for 2; the run_all one's text was not kept; the last already dropped the list) | PASS 2 of 2 |
| test_keyhole | - | PASS 16/16 |
| test_laptop_remember | base PASS | PASS direct; FAILED once in run_all (16 s, text not kept, cause unknown) |
| test_signatures | - | PASS (before the keyhole fix) |

Not run: tick_wrap with only laptop.rs reverted (so its cause is from reading the code), test_saves_doors, saves_patrol_dir,
saves_quicksave_after_load, saves_main_menu_load, c1_4_flags / _staff, mutate of LiveDoors=0. saves.rs `doors_scan` walks
the heap the same way as keyhole's did; whether it can pick up freed doors was not checked.

## Next step
1. `run_all.py saves_input_lock saves_f9_early saves_tick_wrap saves_load_theme saves_doors saves_patrol_dir saves_c1_4
   saves_main_menu_load laptop_remember keyhole` on the merged build.
2. test_saves_c1_4 a few more times, and on main: does the base die there too?
3. Q8 as above.
