# load-wake: nobody stands asleep after a load (autopilot shift 22:26, 2026-12-25)

Branch load-wake, off pt-1226-final 82975e80. Switch `load_wake = yes`. Files: tools/rr_load_wake.py, tests/test_load_wake.py, a few wiring lines.

**The fault (read in gsc.dll):** a load puts each script back into its saved state with the engine's switch (0x0fc1c55e). The switch does not touch
the wake time (+0xfb) of a sleeping script; the run loop (0x0fc16f..) skips the script until then. The engine itself only sets it to 0 at the end of an
event handler that switched (0x0fc1ca9d: +0xfb = 0, +0xff = 1). So he sleeps out whatever sleep the FRESH level had put him into. (Agent Smith: 92 s.)

**All 13 levels searched** (static, every state a fresh script reaches without an event, sleeps of 10 s and more):
| Level | Who | Fresh state | Sleep | |
|---|---|---|---|---|
| C1_3 | Blue Lotus / Red Dragon members | WaitForSignal | 10000 s | the mission's gang members would never move again; ace928 has it |
| C1_3 | chief, front / back door guard, patrol guards | WaitForStartSignal (C1_3_Guard.sdl) | 60 s | **the same fault, not only the gang members** |
| C1_4 | Agent Smith | DoNothing | 100 s | done in smith-wake |
| C3_1 | every hotel guest | StartPause | 0-120 s | **here** |
| C5_2 | the clones | RegisterMe | 100 s | **here** |
| C4_1 | the chief | Initialize | 25 s | about 15 s after a load at most; left |
| C1_1 | Blue Lotus members | InCar | 1000000 s | ended by the limo scene's own event, which plays again on a load; not checked in game |
| C1_2 | limo driver | Begin | 15 s | known, left |
RRUnarmed (1000 s) is only for a man 47 disarmed, not reached by a fresh level. Limo, jade and mission control scripts have nothing else to do.
Sleeps inside the SAVED state start again too (C3_1 Fritz in the pool: 3 minutes from the start again): harmless, left.
A simpler general cure in the plugin: after set_state write +0xfb = 0 and +0xff = 1, as the engine does. fbbc2e94 did nearly that and was left out on purpose.

**Seen on the way:** `laptop_space` has no name in c47rr_labels.py: test_features_help FAILS on pt-1226-final (the settings window would not show it).

**In game so far (12-25, own copy of pt-1226-final's test install):** today's levels FAIL as they should: C5_2: three clones back in MoveAround but asleep for 89.8 s more;
C3_1: three guests asleep 1.8 / 5.3 / 2.6 s. The guests' numbers are too kind: tests have a fixed random seed, so the first men to go are those with the shortest
pauses, on the load too. The test now saves over a minute in. A player's game draws a new pause (0-120 s) on every load.

**Before / after, the later save (23:09, one run each):**
| | without | with load_wake |
|---|---|---|
| C3_1, 11 guests on their way | asleep 1.9 to 68.0 s, 8 of 11 over 10 s: FAIL | 0.1 to 1.0 s: PASS |
| C5_2, 3 clones | 89.8 s: FAIL | 0.3 s: PASS |

**Not proven:** a real build_mod build (the scripts were put into a copy of pt-1226-final's test install); that they visibly walk (the script's wake time was judged);
clones were put into MoveAround by the test, not let out by the Professor; no full playthrough of either mission. Needs a review by somebody else.

**Review (shift 00:26, 12-26): no fault found.** A clone still in RegisterMe sends MSG_CLONEREADY again after a load (before: up to 100 s later, now at once);
the Professor's later states have no handler for it, so nothing happens. Static test and test_features_help PASS again.

**The milder ones, read one by one: nothing to build.** None of them is asleep from the fresh level; at most a timer of the saved state starts again.
| Who | Sleep | After a load |
|---|---|---|
| C2_1 Ivan, WaitForWarehouse | 10 + 10 + 110 + 30 s | his arrival is counted from the start again and the three messages come again: the player gets up to 160 s more |
| C2_1 Ivan, CompleteDeal | 60 s | waits up to a minute more for 47, ends at once when he sees him |
| C3_1 Fritz, GotoPool | 180 s | walks to the stairs, floats three minutes from the start |
| C5_1 porter, WantToCloseInnerDoor | 36 s | he is hidden during the lift's cut sequence; it would play again (only if a save is possible there; not checked) |
| C5_1 SwatBase, LostTarget | 1000 s, repeated | the entry reports the lost target to the team control again, whose next order ends the sleep (by reading) |
| C5_1 SwatActivate, SwatCutDone | 100 s | not a character: the saves do not keep this script |
Keeping Ivan's time needs a new script member, and then his members in older saves no longer fit. Not worth it.
