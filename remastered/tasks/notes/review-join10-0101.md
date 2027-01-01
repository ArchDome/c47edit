# Second reading for build 11: join8 -> join10 (e6fd81ca1..2eee6d03a) and account 3's additions (..7b5a1d413)

Read only, 01-01: no game, no build, no test run. Line numbers are those of 7b5a1d413. b11-j10 has six newer commits, up to
3dd677be5: tests and test tools only, not read. PROVEN = follows from the code; GUESS = the way there is not shown.

**Verdict: TAKE join10. No crash, hang, lost save or unfinishable mission found. Points 1 and 2 are small cures for later; point 3 wants
games on the final build before it goes to players.**

## Findings, worst first

1. **A level save that used to drop an edit silently now stops the whole install.** PROVEN that it stops, GUESS that a player's choice meets it
   - `tools/c47spk.py:399-403` (SharedEditLost). The guard is right for us, but the player's installer runs the same code: the error ends in
     "Install failed" (`c47rr_install.py`, last `except Exception`). Before, the same case gave a small wrong detail and a working game.
   - Its audit ran two sets: the default switches, and every switch on. Not tried: one switch on or off alone. Some patchers edit without
     unshare(); where another switch's unshare() comes first, the fault shows only when that other switch is off. I found no such pair, and did not check every patcher.
   - Cure: run the same audit with each level-data switch turned round alone. Or: in the installer print a warning and save, in our own builds stop.

2. **C1_1 after a load: Red's "Blue has arrived" mark comes back from the save and cuts his 200 s wait to nothing.** PROVEN by reading; harm only in a narrow case
   - `tools/rr_limo_once.py` ARR_NEW looks at bBlueNegotiatorArrived first. It is a script member, and saves.rs mem_restore (4966) puts small
     values back. Saved with Blue at his spot, Red reads true at once and sends both ConversationBegin within about 3 s of starting.
   - Normally right: Blue, at his spot, is ready in about 1 s (estimated). It fails if Blue must wait for his film again although Red need not
     (RR_LimoBeen 2, not 3): one living man of car 1 whose saved state did not go in. Then both messages are lost, Red talks alone, and both
     end in Listening. I know no sure way for a player to get there (dead and sedated men are not counted, so they do not cause it).
   - The player would see: the two men stand for ever. The mission can still be finished, the target can be killed there. F11 helps.
   - Cure: in Red's after-load branch of wait_new, `bBlueNegotiatorArrived = false;`. Blue's message or BlueHasArrived sets it right again.

3. **On by default, or on in the b11 test build, and not seen in a game in its final form.** PROVEN from the notes
   - load_wake + talk_cure (both yes): roof10 and "between" were green with the 50 s window, before it became 10 s and before the 200 s wait.
     Owed on the final build: `test_limo_once.py roof10`, `riding`, `fresh`. No test covers Red at his spot first.
   - hitman_oneliners (yes): the remark after a kill is heard in normal play for the first time. Seen in the log of hidden games, heard by nobody.
   - pablo_fight: no in the repository, yes in the b11 checkout's uncommitted ini. I found no record of the fight seen in a game; with the old line
     Pablo had no script at all. Owed: compile_install on C4_3, then test_pablo_fight.

4. **Three small ones.** PROVEN by reading, no cure needed for this build
   - `rr_hitman_oneliners.py` RRQuip signs the clock with the guard's number as a float. After very many loads in one session the numbers pass
     16.7 million and two neighbours can get the same one: two lines at once, if they also open fire in the same moment.
   - RRKilledQuip runs in SleepForEver. A few living men end there too (C1_1's Blue negotiator, C1_4's AlarmGuard, C2_1's Ivan). One who was hit by
     47 while fighting and got away could earn a "kill" remark. Only talk.
   - Red's "200 s" is counted in steps of 0.5 s plus the loop's own statements, so it lasts longer, perhaps 250 to 300 s. It still ends.

## C1_1's talk, every order of events (read from both scripts as patched, limo_once and talk_cure applied)

With limo_once on (load_wake = yes):
- Fresh start: 10 s asleep, then the stock wait. The first film ends at 37.5 s (the note's measurement), so nothing is missed.
- Saved before the first film, or while either man rides: the film comes again and frees him; if not, 115 s / 151 s do, and he is put at his car's door.
- Saved between the two arrivals: Blue goes on at once and waits 180 s. Red comes at about 131 s + his walk, at the latest about 180 s. If
  Blue's wait runs out first he only bows early and listens; Red reads BlueHasArrived and the talk goes on. Good.
- Red at his spot first: his second message comes after Blue's mark, and Blue is waiting by then. Good (but see 2).
- Saved while they bow (Blue already Listening, Red still in Begin): the restored mark lets Red go on; without it he goes on after his long wait.
- Saved during the talk or later: Begin is not used. The fresh Begin is asleep, so the load's switch starts the saved state at once.
- Blue dead or fleeing: the mark goes back to 0 and Red is told to flee. Before Red's film has ended he does not hear that (stock): fresh, he then
  stands at his spot; after a load he talks to nobody after the long wait. He can be killed in both cases.
- Red dead: Blue flees, also during his film wait (his Flee case stands before the filter).
- A second load: the level is built anew, its own scene values with it, so RR_Loaded is 0 again until the load has placed everyone.
With limo_once off (load_wake = no): fresh as stock plus the cure. After a load from Begin the old fault stays (they never meet). Known; the default is yes.

## Read and found right
- RR_Loaded, RR_LimoBeen, RR_DieHard: written on every load after the placement, never saved (scene_ref.rs REWRITTEN); set_scene_int is the old call.
- cheats.rs: with cheats = no the per-frame part returns at once and the mode cannot be turned on. In the pause menu the value may also land in the menu's own store: harmless.
- RRQuip's clock: every way out leaves a number below zero (= free) or the real time; a guard killed half way blocks nobody. The bluff comes once a guard, only in the mode.
- death.rs dh_release: the new question uses the object's own number, else one walk of the table; if it cannot look, it runs the end as before. No new engine
  call. Left open: a freed end whose owner's address is in use again passes (account 3 saw such objects); the same-mission check still stands before it.
- saves.rs load-diff report: only skips a debug note. courses.rs remark: only after a failed run, fixed texts, no engine call.
- Pablo's cured line: the text is copied one line earlier, as the stock script does. rr_gold_deagle: only the exact "slide baked in" mix passes, others still stop.
- build_mod wiring, the new label, the gsc_check rule; slides_at_rest's unshare. mouths.rs: comments only. No new engine call, so no new argument count.

## Not read
- tools/re clip scripts, tools/scratch, tests (only test_limo_once's and test_shared_dbl's heads), and test_dinner_copy.py.
- The rest of pablo_fight, the limousine part of join8, the basement shift: only where the new lines touch them.
- compile_install.py did not change in this range. No result of it on a join10 build was looked for beyond the test-results folder's names.
