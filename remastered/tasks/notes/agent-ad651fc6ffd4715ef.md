# Laptop "no first frame" under load (2026-12-21)

## Root cause: a sync deleted the running test's private level copy
- Reproduced on the laptop with 4 `remote.py run` at once (hunt_ai, garrote_camera, lockstep, free_look): hunt_ai
  failed in 4 of 4 rounds, garrote_camera in 3 of 4; lockstep and free_look (stock levels) always passed.
- The stacks, with win32u / user32 exports named (inject._stack_fn): main thread at
  `win32u!NtUserWaitMessage < user32 ... SoftModalMessageBox` = a MODAL MESSAGE BOX. The NVIDIA thread was only its
  idle worker (`MsgWaitForMultipleObjects`), not part of a deadlock. Not the gate, SetWindowPos, WM_ACTIVATE, desktop
  heap or the driver.
- The box (read with headless.message_boxes): `ZSystem Default Output | OK | ERROR: Game Release only supports packed
  scenes` (EngineData.dll 0xff6db40 shows it when the scene zip cannot be opened). The scene file at that moment:
  `...\C4_ColombianRainForest\rrtest_06b44a6b.zip exists False` (and the C1_HongKong one for garrote_camera).
- Who deleted it: each `remote.py run` syncs the checkout first, and a sync deletes laptop files the PC doesn't have.
  The TEST install is a synced part, so the private copy one test had just made (headless.private_level /
  cached_level, `rrtest_<hex>.zip`) was deleted by the next test's sync before its game opened it: the round's
  sync lines said "1 deleted" exactly once per failed test. On the PC there is no sync, so it always passed; alone on
  the laptop there is no second sync. (The 04:06 nightly flake: any other sync of the same checkout folder during
  the run does the same.)
- Second, same-symptom hazard found on the way: private_level's sweep deleted rrtest_*.zip older than 12 h by MTIME,
  but the copies are made with shutil.copy2, which keeps the source's mtime (an old cache file or TEST level) - so a
  fresh copy could be swept by another test's private_level in the same chapter.

## Fix (tools/remote.py, tools/re/headless.py, tools/re/inject.py)
- remote.sync never deletes `remote.MADE_BY_TESTS` files (`rrtest_*.zip`, own_profile's `rr????.sav`).
- private_level sweeps by creation time (st_birthtime / st_ctime), not the copied mtime.
- `_startup` checks once a second for a message box from the game and fails at once with its text (and says if the
  level file is gone) instead of waiting out the 180 s timeout. "no first frame" also prints the scene file's state.
- inject stacks name win32u.dll / user32.dll exports too.

## Proof
- Before: 4 laptop rounds (4 tests at once, each `remote.py run` syncing first): hunt_ai failed 4/4, garrote_camera 3/4,
  all "no first frame" with the packed-scenes box and the scene file gone; two syncs per round said "1 deleted".
- After: 5 laptop rounds of the same 4 tests at once: 20/20 PASS, no "no first frame", every sync "0 deleted";
  hunt_ai 65-66 s, garrote_camera 56-59 s (before: 108-116 s / 64-75 s incl. the timeouts). No timeout raised.
- PC (4 at once): test_lockstep, test_crouch_turn, test_hunt_ai, test_garrote_camera PASS.
