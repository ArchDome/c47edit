# q12-pause-difficulty (c47-work-shift, 2026-12-22 06:44)

## Q12: test_pause_difficulty "click: profile written" FAIL. Cause: a harness bug, not the plugin

**Cause.** headless.py's `own_profile=True` private profile never took effect after 376ec72 (12-21 10:52, the
System.dll gate). That patch rewrites the "Hitman.sav" name string in HitmanDlc.dlc (0x0fee7370, used directly by the
profile loader 0x0fd24f.. and the writer 0x0fd24ce0, decompile lines ~80699/80748) to `rrXXXX.sav`. The patch sits in
`Game.patches` and the start-up poll applies it "when the module maps". Since the gate, the engine starts right after
system.dll is patched; the poll then goes into the lockstep "wait for frame 1" loop and returns from there.
HitmanDlc.dlc maps during engine init, inside that inner loop, so the outer poll never sees it and the patch stays
in `g.patches`.

**Effect.** Every own_profile game (130 tests use it) has read and written the SHARED Hitman.sav of its test install
since 12-21 10:52. Parallel menu games can race on it again (the reason own_profile exists), and tests write their
settings into the shared profile. test_pause_difficulty reads the private file, so it saw no change: the plugin's
read-back (through the game's loader = Hitman.sav) followed each click.

**Evidence.**
- Before (06:51 run, `run_all.py pause_difficulty`): read-back 2 -> 0 -> 1 -> 2, profile writes 1, 2, 3, file hash
  38133 all three times -> "click: profile written FAIL". After the run only `Hitman.sav` in the test install had a
  new mtime (06:51:02); the private rr copy was untouched.
- Probe (scratch, `headless.Game(None, lock=True, own_profile=True)`): after start-up `g.patches` still held
  `('hitmandlc.dlc', 0x227370, b'rra6d9.sav')` and memory at 0x0fee7370 read `Hitman.sav`.

**Fix (tools/re/headless.py).** `_apply_patches(mods)` (the old two lines, now a method), also called every 20 ms
inside the frame-1 wait and once after it; if any patch is still unapplied at frame 1, start-up raises
("memory patches not applied by frame 1") instead of running a test without what it asked for.
Same probe after the fix: `g.patches` empty, memory reads `rrf7e3.sav`.

**After.** `run_all.py pause_difficulty` -> "1 of 1 passed in 344 s" (PC, alone). `tests/mutate.py pause_difficulty`
-> baseline PASS 477 s; PauseDifficulty=0 red (verdict), PauseSaves=0 red (verdict): "proven".

**Not changed:** the test and its check; pause_diff.rs / respawn.rs (the plugin was right).

**Open / for the coordinator.** Results of own_profile tests between 12-21 10:52 and this merge ran on the shared
Hitman.sav; flakes in menu / profile tests in that window (nightly 12-22) may come from it. Of the other new nightly
failures, test_keys_page (Q13, rebinds keys) and test_playthrough_messy (Q18) use own_profile: worth a re-run after
this merge before digging.
