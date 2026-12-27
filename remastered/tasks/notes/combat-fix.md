# combat-fix (branch combat-fix, from main 3e3c4e1) - fixes from the static bug hunt (tasks/notes/bughunt-combat.md
on swarm-notes)

Newest first.

## 2026-12-22 night: verified against the code, fixed, tested
Each finding checked in the code before fixing.

1. **Syringe uses refilled on every load / respawn (sedative.rs). Real.** saves.rs extra_restore (sv_place_living)
   calls c47menu_sedate_restore(null), which called refill_if_new_mission; the restarted level has a new CUI, so the
   uses went back to [Syringe] Uses on every load. Fix (saves.rs untouched): restore(null) means "a load continues
   this mission", so it takes the new CUI as this mission's WITHOUT a refill (the pending hit / RR_SedHit flag are
   still cleared). A fresh start (no load restore) still refills at the next use. [Syringe] KeepOnLoad=0 = the old
   refill. Uses left after a load = uses left at the time of the load (not at the save: the save file has no field for
   it; the saves branch could add SD_LEFT to its Extra record if "uses at the save" is wanted).
   Test: test_syringe_sleep_saves new check "the load keeps the syringe uses left" (1 of 2 at the save, 1 after).
2. **Pending throw events fired at once after the clock went back (throw_any.rs hit_frame / die_check / retry_frame,
   knives.rs check_kill). Real.** `now < at && now + 5 > at` returned only while waiting; `now + 5 <= at` (a load
   restarted game time) fell through and fired. All four now go through throw_any::stale_or_wait: clock back >5 s =
   drop (dbg[66] counts), as noise_frame / coin.rs / knives' landing already did. The alive helpers (throw_any
   alive_char, knives alive_char + check_kill, disarm alive, secure_gun alive) now call ok() before reading the vtable.
   [Throw] DropStale=0 = the old firing (read even with [Throw] off: knives uses it). Residual: a load into the first
   ~5 s of game time can still deliver a pending event (the same 5 s tolerance noise_frame uses).
   Test: test_throw_hits case "load" (in the default cases): a knife thrown at the guard, the pending events moved 30 s
   later right after the release (test export c47menu_throw_test_rewind = the clock going back) -> dropped, no
   kill / limb / item hit, no noise, he lives.
3. **Hold-G pose stuck after focus loss (throw_any.rs). Real.** TA_DOWN_AT was cleared only by the G key-up. Fix:
   window.rs's focus-lost line (WM_KILLFOCUS / WM_ACTIVATEAPP 0) calls throw_any::ta_focus_lost: the hold and a
   pending raise are dropped (no throw). dbg[67] counts. [Throw] FocusReset=0 = the old behaviour.
   Test: test_throw_g case E (G down 1 s, WM_KILLFOCUS, then no held-pose replays and nothing thrown).
4. **disarm.rs record table full overwrote slot 0. Real** (needs 9 living disarmed guards). The slot is found before
   the drop now; none free = no drop (the caller tells him T_NONE, he keeps his gun), c47menu_disarm[20] counts.
   No game test (9 disarmed guards at once is not practical); covered by reading.

Results (2026-12-22, worktree build, hidden desktop, C47_LOW_PRIO=1):
- test_syringe_sleep_saves: PASS 9/9 ("uses left: at the save 1, after the load 1"); with C47_MUTATE [Syringe]
  KeepOnLoad=0: FAIL ("at the save 1, after the load 2").
- test_throw_hits (arm, leg, chest, load): PASS 20/20 (load: "dropped as stale +1; knife kills +0 ... noises +0;
  guard dead False"); --case=load with [Throw] DropStale=0: FAIL ("dropped as stale +0; knife kills +1 ... noises +1;
  guard dead True").
- test_throw_g (E first, then A-C): PASS 15/15 (E: "pose replays +14; let go +1; next 1.5 s: pose replays +0");
  with [Throw] FocusReset=0: FAIL ("let go +0; next 1.5 s: pose replays +45"). One earlier baseline had A without a
  raise right after E (not reproduced in 3 later runs; the focus loss now also sets TA_PRIME = 0 on the game thread).

Left as notes (not confirmed beyond doubt in code): #4 secure_gun 96-wrapper cap, #5 [FILL] x dual_buy scans,
#6 dual_buy state on address reuse, #7 knives Visible=1 kill credit, #8 worker-thread scans, #9 DieMs never waited,
trophy_air Midair Grab. hunt.rs alive() has the same vtable-before-ok() order (not in this branch's scope).
