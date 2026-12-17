# Shared game lock (A2, 2026-12-12)

Several sessions (Coordinator, A2, the settings-launcher session, ship runs) start test games on this PC. Two
games at once spoil menu / timing tests on both sides (menu_overlap 2026-12-12).

## The lock: headless.py `_Slots`
- Every `headless.Game` takes machine-wide places before it starts the game: named mutexes
  `Local\C47HeadlessPlace0..3` plus a gate mutex `Local\C47HeadlessGate2`. Every process, worktree and session on
  this Windows logon shares them.
- A normal test takes 1 place, so up to 4 such games run together. A test whose main module says `RUN_ALONE = True`
  (menus, laptop, mouse, wall-clock timing) takes all 4, so it runs alone. A waiting RUN_ALONE test holds the gate,
  so new 1-place tests cannot starve it.
- Crash-safe: a dead holder's mutex is handed to the next waiter ("abandoned"), so a killed or crashed test cannot
  leave the lock held. No stale-PID check is needed.
- The owner's own game (playtests/NNN, a normal install, Setup.exe's Play) does not go through headless, so it
  never holds or blocks a place.
- A ship holds `tools/test-results/ship.lock` in the main checkout; every headless game waits for it
  (`C47_IGNORE_SHIP_LOCK=1` skips).

## Change 2026-12-12: no "run anyway"
A waiter used to give up after 600 s (`C47_SLOT_WAIT`) and run BESIDE the holder. Now it waits until its places are
free and prints `headless: still waiting for ...` every minute. `C47_SLOT_WAIT=N` still caps the wait (remote.py
sets 60 for laptop jobs). A test that waits longer than its runner's timeout now shows up as a timeout, not as a
polluted result.

## What it does NOT cover
- Games started outside headless: Setup.exe Play, visible manual runs, other tools that start hitman.exe directly.
  Those take no place; start them only when no test runs (or accept the risk).
- Wall-clock-sensitive work in the same process as a game (e.g. two Game objects in one test take places in the
  same process: a RUN_ALONE process's second game does not wait for itself).

## For sessions
- Headless tests need no extra gate script: the places do it. Per-session gates (e.g. A2's J:/tmp/a2_wait_all.sh,
  "no hitman.exe for 20 s") are only a courtesy for non-headless games. They hold nothing, so two of them can pass
  in the same window.
- Mark a test `RUN_ALONE = True` if it uses the menu cursor, screenshots of menus, or wall-clock timing.
- Verified 2026-12-12: a no-game holder of all 4 places for 75 s; a second RUN_ALONE waiter printed "still
  waiting" at 60 s and got all 4 places at 72 s (before the change it would have run at 600 s). With
  `C47_SLOT_WAIT=5` it ran anyway after 5 s as before. test_death_reload PASS (normal 1-place path, no wait).
