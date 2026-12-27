# crouch-fix (2026-12-22)

Fixes for the code-review findings in swarm-notes tasks/notes/bughunt-c47turn.md #1-#3 and bughunt-menus.md #5.
Each finding was checked against the source first, and all four are real as described.

## Done
1. **Space sneak keeps the crouch speed after a Ctrl crouch** (bughunt-c47turn #1, the main one).
   c47turn lib.rs `crouch_slots`: on release it restored the saved stock slot only when the stock handle came back.
   With c47menu CrouchSlotData=0 (shipped), crouch.rs puts back only the handle (RR_Sneak_Forward). swap_slot then saw
   that handle already in the slot and returned early, so the sneak slot kept the crouch clip's +0x1c / +0x24 /
   +0x28 data. Now: always copy the saved stock slot back, then `swap_slot(hero, 7 + k, h)` when a non-stock clip is
   in the slot (full swap, SneakPace included). The test switch `[Move] CrouchReleaseSwap` (missing = 1; 0 = the old
   release) is there only for tests/mutate.py.
2. **CROUCH_FIXED not reset on a new set-up** (bughunt-c47turn #2): zeroed in `clips()` when the set-up is re-read,
   with crouch_legs' phase (`crouch_legs::reset()`).
3. **c47menu crouch.rs cached the crouch handles by 47's address only** (bughunt-c47turn #3): now also keyed on the
   set-up (hero +0x1f61, c47turn's SLOT_KEY). The lookup runs again, and crouch_stale() and the release's slot writes
   both check the key. crouch_set(true) now drops a CROUCH_ON left over from another 47 / set-up instead of refusing
   the press.
4. **Crouch stuck on after a load** (bughunt-menus #5): load_lock.rs swallows the key-up of a key whose auto-repeat
   was swallowed during the lock, so crouch_set(false) never ran. CROUCH_ON stayed 1, and so did the crouch clips in
   the slots: 47 stayed crouched with Ctrl up, and noise / suspicion / spotting read him as crouched. On unlock,
   `crouch_release()` now posts the crouch key's key-up when hold-crouch is still on and the key is not held
   (SWALLOWED cleared for it), so the game thread releases as for any key-up. Test export `c47menu_lk_bridge`
   (lock / unlock without a load; 2 / 3 = sabotage off / on).
5. **Found, NOT fixed: load_lock bridge off-by-one.** `lk_bridge` stamps `tick | 1`, and `load_running()` computes
   `tick() - br`. Read back within the same (even) tick, that is -1, so the result is "not bridged" and the lock can drop
   for a moment right after saves.rs sets the bridge. test_crouch part 5 saw two unlocks in one bridged lock. I tried
   masking the low bit in load_running (commit 6a9470d). With that, test_saves_input_lock FAILED 2 of 2 runs ("no second
   load": an F9 got in during a brief unlock, 2 quickloads). With the line reverted it PASSED 1 of 1 (1 load, unlocked
   5.8 s). I don't know why, so the product line is back as on main. Only the test export stamps its own bridge 2 ms
   back. This needs a separate look by whoever owns saves / load_lock.

## Proof (test_crouch parts 4 + 5, C1_2 with the Contracts clips, both plugins with the shipped inis)
Part 4, sneak-forward slot 0x2711 (Space sneak -> Ctrl crouch -> release -> sneak):
- fixed:   before Ctrl RR_Sneak_Forward +0x1c 4.2717 / 25 frames / rm z -131.8; after: identical.
  Sneak 165.3 cm/s before, 162.1 after (-1.9 %).
- CrouchReleaseSwap=0 (old code path): after release RR_Sneak_Forward +0x1c 1.2719 / 46 frames / rm z -68.8 (the
  crouch clip's data). Sneak 165.3 -> 55.9 cm/s (-66.2 %). FAIL.
Part 5, lock with Ctrl held, 3 repeats + key-up swallowed (4 messages), one lock begun:
- fixed:   unlocked -> crouch 0 (Sneak_Forward back), 1 release posted; the next Ctrl press crouches.
- C47_LK_CROUCH_OFF=1: unlocked -> crouch still 1, RR_Crouch_Forward still in the slot. FAIL.
mutate.py test_crouch: both entries red (verdict). Results are in test-results/mutation.json of the worktree.

## Open
- #2 and #3 have no test of their own (it needs a restart / reload with the crouch clips ported where the set-up
  reuses 47's address and handles). Done by reading the code only.
- #4 is tested with a bridged lock and no real load. A real F9 with Ctrl held through the load is not run.
- test_walk_feet crouch_d fails on this branch with the same numbers as main's nightly (median 0.27 / p95 0.53, 56
  stance frames). It comes before this branch (the 637db13 kneel merge is in its base); this branch does not change it.
