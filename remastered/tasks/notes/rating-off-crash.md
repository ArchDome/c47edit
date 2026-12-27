# Rating=0: the game dies at `c47menu_rating_end_test` (branch rating-off, 2026-12-21)

Seen by the mutation run of `tools/tests/test_badass_rating.py` (`MUTATE = [("ini", "c47menu", "Menu", "Rating", "0")]`,
badass_rating row of tasks/notes/test-audit-antigravity.md): the end-of-mission step killed the game.

## Cause (test-only)
`c47menu_rating_end_test` (rating.rs) -> `dh_fake_success_end` (death.rs) builds a FAKE LevelControl (a zeroed static
array: state "done" at +0x144, vtable 0) and passes it to the TerminateLevel hook `dh_terminate`. The fake is only safe
when the hook HOLDS it (rating screen up): then nothing calls the engine, and the later release sees it is not a live
object and drops it.

With [Menu] Rating=0, `rt_screen_begin()` returns false at once (`RT_ON == 0`), the end is "successful" (not failed),
so nothing holds it and `dh_terminate` falls through to `orig(this)` - the engine's real TerminateLevel (0x0fd07030) on
the fake object: it reads the zero vtable / missing members -> access violation -> the game dies.
The same happened for any other no-hold case: RatingScreen=0, a NoRating level (the training), 47 not found, and
WaitAfterDeath=0 (hook not installed: `DH_ORIG == 0`, a call to address 0).

## Player impact
None. A player's mission end goes through the real engine call with the engine's own, live LevelControl; with Rating=0
the hook just runs the original (stock behaviour: straight to the mission status). Nothing Rating=0 skips is read at
the end: `rt_screen_begin` (profiles / notoriety / armory mission-done) is gated by RT_ON, `rt_draw` returns early,
`rt_showing()` stays false so the "Mission failed" text and the hold work as before. Only the test export builds a fake
object, so only the test could crash.

## Fix
death.rs `dh_terminate`: the fake LevelControl (now a module static, `fake_lc()`) is never passed to the original, and
neither is anything when the hook was never installed (`DH_ORIG == 0`). A real LevelControl can never have the fake's
address, so Rating=1 (and every real end) behaves exactly as before; with the screen on the fake is held exactly as
before. With Rating=0 the test export is now a no-op that returns the fake's address; `c47menu_rating_title` then reads
the empty snapshot (title 0, Badass 0) -> the test's "end screen: Badass Assassin" row FAILs by verdict, game alive.

## What needs a game run
- `python tools\tests\mutate.py badass_rating` (worktree's own install): baseline PASS; the Rating=0 run must be red
  (verdict, not crash): in its log "end test: LevelControl 0x..., title 0 ..." (no "the game died" line) and the row
  `alive  ok`.
- Plain `python tools\tests\test_badass_rating.py`: PASS (Rating=1 unchanged).
No new test check was added: the test's existing `alive` row already says whether the game survived the end step,
and under the mutation it is the line that tells "red by verdict" from "red by crash".
