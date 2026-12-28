# saves_hotel_marks: no frame for 240 s after F9 in C3_1 (night 2026-12-28)

Read only: logs and code, nothing played. Build: C47-wt/next e05db291. Line numbers are that commit's unless said otherwise.

**Verdict: the cause is not decided.** The run left no stack, no game log and no load number.
Best guess: a memory search of ours on the game thread during the level load, as in the C1_4 freeze of 12-26 (about 50 %).
The test tool holding the game's threads: very unlikely (under 5 %).

## What the evidence shows
- `tools/test-results/n1228/live_results_20261228.txt:649-661`: FAIL after 449 s, on the PC. The trace is load() (test_saves_hotel_marks.py:57)
  > wait_load (test_saves_all_levels.py:112) > run (test_checkpoint.py:95) > step (headless.py:1323).
- So F9 had been pressed, 0.3 s had been run, and the test was in its wait for the load. The process was alive: a game that is gone gives
  GameGone instead (headless.py:1324).
- 449 s less 240 s = about 209 s of normal running before it. The whole test took 414 s on 12-27 (history.jsonl:661), with seven loads.
  So it was one of the earlier loads. Which one is not known.
- The live file keeps only the last 12 output lines (run_all.py:256). They are all trace, so the lines above are lost, and the caller with them
  (one of the six loads, or the one after the dentist).
- The full output is not on disk: `failed/` has no file for this test. The run was stopped before its end.
- No stack, dump or crash file was found. headless.step() takes no stack when it times out. Only the "no first frame" path does (headless.py:1603-1607).
- The game's log lines were not printed, so the phase (scripts compiling, laptop, replay) is unknown.
- Later the same night, same build: saves_stairs_lead hotel PASS (05:22, PC), load_wake C3_1 PASS (05:27, laptop), saves_hotel_doors PASS (05:28, PC).
  So it does not happen on every C3_1 run.

## Earlier stands of the same kind
| When | Where | What was found |
|---|---|---|
| 12-26 | F9 in C1_4, Linux 5 of 6, laptop 1 of 3, PC 0 of 2 | Same trace. Stacks taken: `C47-wt/pt-1227-round2/tools/test-results/rep_old/deep_c14_hang_0.txt` and `_3.txt`. The game thread sat in IsBadReadPtr, called from c47menu's object walk (coin.rs fly_look), while the level was still loading. Cure 09334905 / 84458578: 8 of 8 on Linux afterwards |
| 12-28 05:54 | C2_1, 47 drowned (join-9d-sus-a3 g11b/28_ww_walks.log:202) | no stack |
| 12-28 06:09 | C1_3, 47 shot dead (same folder, 29_doors.log:105) | no stack |
| 12-26 | laptop runs bf11 (boat-free.md:92) | three games at once on the laptop; void |
| 12-02 | menu-hang-uzis.md:13 | one run, not explained |

- The coin cure IS in e05db291 (checked by ancestry), so that exact walk is not the cause here.
- Its commit text says: "any other game-thread walk during a load can do the same; those are not changed here."

## Code that could loop or wait (by reading; none shown to be at work here)
1. **Object walks on the game thread while no 47 exists.** hero() keeps its answer only when it finds a living 47 (restart.rs:31-41). During a load each
   call walks the whole object table (menu.rs:107-128, up to 0x40000 slots, with IsBadReadPtr). co_frame calls it before it looks at "loading"
   (coin.rs:127-129), and overlay.rs:219 calls co_frame. The reserve cure hero-none 48932b6c (a 200 ms "no 47" memory) is in neither next nor join-11d.
2. **A Rust panic is an endless loop:** `panic(_) -> ! { loop {} }` (lib.rs:329). An index out of range on the game thread would look exactly like this:
   process alive, no frame, no message. On the worker thread it would not stop the frames by itself.
3. **The door search** (saves.rs doors_scan, 2995-3040) reads all private memory on the game thread, at a save and after the replay. C3_1 has 241 doors.
   Its loops are bounded, so it can be slow but not endless by reading.
4. **The engine's own load**, or an engine message box. No evidence for or against.
- The loading curtain is probably not involved: the test loads the bare plugin, no c47menu.ini lies beside it, and LoadScreen is 0 by default in this build.

## Is it the test tool? (the clue in g11e/s1_shot_b_menu.log:44-47)
Those lines are a remote call waiting on a lock held by a thread the tool had suspended. The tool sees that after 2 s, resumes the threads, and the call ends.

Against:
- That wait is inside Remote._run (inject.py:65-97). Its own limit is 60 s and its error is "remote call timed out". Ours is step()'s error. step() makes no
  remote call, and _run resumes the threads in a `finally` before it returns.
- It is common and harmless: in the worktrees' .log/.txt results, "game threads resumed" 368 times and "the call finished" 368 times. 66 of the 233 files with
  such a line also have a PASS line. s1_shot_b_menu.log itself went on for 10 s of game after it.
- The two freezes after a death: 29_doors.log has no STALL line. 28_ww_walks.log has one (28-31), in an earlier game (C1_1), and that call finished; none in the C2_1 game that froze. Both show 47 dead first (health 0 at line 162;
  -68 at line 76), then more frames, then the stop.

Not excluded:
- For the hotel run a STALL line would have been cut off with the rest of the output, so its absence there proves nothing.
- wait_load swallows a remote call's TimeoutError (test_saves_all_levels.py:129). The late call may still be running while the next one overwrites the shared
  code block (inject.py:66). That could harm the game. It needs a 60 s call first, and nothing shows one.

The two freezes after a death need not have the hotel's cause: there 47 was dead and no F9 had been pressed in the lines read.
The respawn hang cured by 090c93a8 is another thing: there the game still drew frames.

## Does join-11d (1d9f5c83) contain a cure?
- None that can be named, as the cause is unknown. hero() is unchanged there (restart.rs:31-41), the panic loop is still there (its lib.rs:364-365), and
  hero-none is not in it.
- saves.rs, checkpoint.rs and restart.rs changed a lot between the two, so a PASS on 11d would not say what it was.
- Its step() takes no stack on a timeout either (its headless.py:1339). Another stand there would teach as little as this one.

## What the next run must record
Run it alone on the PC, on 11d, with the whole output to a file. At the timeout, inside step() and BEFORE the exception is raised (the test's `finally` closes the game):
1. `g.remote.thread_stacks()` four times, 0.7 s apart: the same place each time = a loop or a wait; changing = slow work.
2. The game thread's EIP and the deep stack words as module+offset, with the c47menu.asi and its map kept for the lookup.
3. CPU time of each thread at the first and last sample: busy (loop) or not (wait).
4. The last 60 game log lines, collected over every take_log(), and which load it was (1 to 6, or the dentist's).
5. `headless.message_boxes(g.pid, g.desk)`, and all STALL lines.
6. By memory reads only: SV_LOADING, CK_PHASE, RS_STATE and the scan counters (menu.rs SCAN_N, SCAN_BY). No plugin call: it may hang as well.

`C47-wt/pt-1227-round2/tools/scratch/c14_hang.py` does 1, 2 and 4 already, but for test_saves_c1_4; it needs this test in place of that one.

How to read it:
- IsBadReadPtr under c47menu = cause 1; take hero-none and the walk named by the stack.
- A fixed address in c47menu.asi that jumps to itself = cause 2.
- Only engine modules = cause 4.
- The remote thread, or a game thread with a suspend count above 0 = the tool after all.

Two PASSes do not close it: the rate is unknown (1 stand in 2 recorded nights).
