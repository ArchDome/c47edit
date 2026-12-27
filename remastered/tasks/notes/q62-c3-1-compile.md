# Q62: C3_1 compile_check MISSING 1 (c47-work-shift, 2026-12-23 14:50-15:10)

## Result
The missing script is **Scripts\C3_BudapestHotel\Bartender.sdl**, broken by `cut_chats` (rr_cut_chats.py, 99ae1519,
2026-12-19). Its RRBarPoll() passed a native call straight into another native call's arguments:
`Com.SetSceneFloat("RR_SpeechUntil", System.GetTime() + fRRT + 4.0);`. The game's script compiler rejects that, so
from 12-19 on the C3_1 barman had **no AI at all** and the restored greeting never played. Fix: read the time into a
local first (`float fRRNow = System.GetTime();`). The dormant C5_1 SWAT Walkie patch (TARGETS has no C5_1) had the same
pattern; it was changed the same way. That part is NOT proven: it is off and was never run.

## Evidence (all in this worktree, plugins/build from main bba1b1c2)
- Before: `python re/compile_check.py C3_BudapestHotel/C3_1.zip --jobs 1` -> "scripts 20, precompiled 1, compiled at
  load 18 -> MISSING 1", rc 1.
- Which script: a scratch script (outside the repo) booted C3_1 and listed the compiler's PSCR block after load
  (gsc.GSC.precompile_block): 19 entries, only Bartender.sdl missing.
- Swapping only Bartender.sdl inside this worktree's TEST C3_1.zip (scratch q62_swap.py, then restored):
  stock source 20/20 in the map; built (cut_chats) 19/20; without RRBarPoll's body 20/20; body cut after statement 10
  (`Dialog.SetActorB(0)` / print) 20/20; cut after 13 (ShowText + SetSceneFloat + sleep) 19/20; the declaration
  order (`int iRRMe` mid-body) and the three guard ifs are not the cause (each removed separately: still 19/20).
  Fixed rr_cut_chats.patch_bar(stock): 20/20.
- After (build_mod rebuilt): `python re/compile_check.py C3_BudapestHotel/C3_1.zip --jobs 1` -> "compiled at load 19
  -> OK", "all OK", rc 0.

## Red herring
`compile_check --errors` prints "Tried to access nonexistent NIF method: HelpPoints" (Neutral.sdl line 189) for
Bartender. That message is from gsc.py's recompile harness, whose fake resolver fails EVERY Neutral-based script: the
stock Bartender and HotelGuest (which compiles fine at load) give the same error there. Don't trust --errors for
Neutral scripts. The bartender's level variables (HelpPoints 3748, SafePoints 3611) match the hotel guests'.

## test_cut_chats is now stale (not changed here: needs a decision)
`run_all.py cut_chats` -> FAIL after the fix: "C3_BudapestHotel: no unexpected RRSAY at level start" sees
`RRSAY .../2H` at 3.0 s. The test copy widens the greeting range to 100000, and its default mode expects silence,
because its 12-19 FINDING said "the host script never runs (area-gated)". The real reason it never ran was this
compile failure. With CUT_EXPECT=1 the barman greets once (2H at 3.07 s, then RRBarPoll keeps returning, no script
errors, game alive), but the check still fails: 1B is printed at about 0 s, before the test's capture_log starts, so
`said` holds only 2H. Proposed follow-up (coordinator): make the live C3_1 check expect both lines by default and start
the capture before the first frame (or read the session log); then a mutate entry with the old nested call should go red.
Also: compile_check C3_1 was CUT by the quick-ship budget in last_run (only the full runs reach it).
