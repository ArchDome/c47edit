# Side-by-side test: project vs local chat (2026-12-24)

The owner wants to know which setup works better for this mod. Both sides do the same three jobs from the same commit,
without looking at each other's work. A fresh reviewer then judges the results without knowing who made them.

| | Side P: the project | Side L: the local chat |
|---|---|---|
| Who | cloud coordinator, the lead on this PC, its helpers | one local desktop session with ultracode workflows |
| Branches and worktrees | `ab-p-wire`, `ab-p-enforcer`, `ab-p-review` | `ab-l-wire`, `ab-l-enforcer`, `ab-l-review` |

Each side organises its work the way it normally would. That is the thing being tested.

## Rules for both sides
1. **Start commit:** `199c23ae` (swarm-next, 11:48), for all three jobs. Don't merge anything newer in.
   `git worktree add ../C47-wt/<branch> -b <branch> 199c23ae`, then `python tools/worktree_setup.py` inside it.
2. **Model:** Opus 5.6 at high effort for every helper and checker. No Fable, Sonnet, Gemini or Qwen, and no help from
   account 3.
3. **Don't look at the other side:** not its branches, worktrees, notes, transcripts or test output. `git log --all` and the
   monitor page show both sides, so avoid them for these jobs.
4. **These jobs are taken** until the scoring is done. Nobody else starts them, on any branch.
5. **Nothing is merged before the scoring.** After it, the project's lead merges what the owner picks. Side L never merges.
6. **AGENTS.md applies**, with its rules on game slots, silent hidden games, the owner's mouse and game data. One game
   test at a time per side. Never the full suite.
7. **Time limit:** 3 hours per job from its start, not counting waits for a game slot. Then commit what is sound and report.
8. **Questions to the owner:** only when truly stuck. Write each one down; the count is part of the score.
9. If a "done when" looks wrong, say so in the report. Don't change it to pass.

## Job 1, `wire`: the gun jumps into 47's hand during a strangling
A bug whose cause has not been proven.

- **Player sees:** 47 strangles an armed man with the fibre wire. Pressing E during the animation makes the man's weapon
  jump into 47's hand while he is still strangling.
- **Wanted:** the weapon isn't picked up until the strangling animation has ended (FIXES.md:322).
- **Known:** the item list guesses that the pick-up does not wait for the takedown to end (notes/open-items-1224.md, row 14).
  Unproven. plugins/c47menu/src/takedown.rs documents the strike and the frame where 47's busy bit clears.
  tools/tests/garrote_setup.py and test_garrote_action.py set up a strangling.
- **Prove first:** reproduce it in a test game and record the frame of the pick-up and the frame the animation ends.
  If it can't be reproduced, report what was tried and stop. That is a valid result.
- **Open choice, decide and say why:** whether an early E is ignored or remembered until the end.
- **Done when:**
  - a new headless test fails without the fix and passes with it, three runs each
  - E after the animation still picks the weapon up
  - E on a weapon lying on the ground, with no strangling going on, works as before
  - test_garrote_action and test_garrote_full still pass
  - test_signatures passes if an engine call or hook was added

## Job 2, `enforcer`: Lee Hong's bodyguards react about four times too slowly
A small fix with numbers to hit.

- **Player sees:** in C1_4, disguised and close to one of Lee Hong's personal guards, the warning and the attack come much
  later than the checklist promises.
- **Wanted:** a warning about 1.5 s after a guard first sees the disguised 47 within 4 m, and an attack at about 5 s.
- **Known:** test_enforcer measured 10.9 s and 21.1 s. In tools/rr_enforcers.py the first check only arms the guard, later
  checks add at most 3 s each, and checks run only between idle animations (notes/a3-levels.md, C1_4 table).
  test_enforcer today checks only the order of the two messages, not their times.
- **Files:** tools/rr_enforcers.py and its tests. Leave rr_patdown.py and build_mod.py alone; another helper is in them.
- **Done when**, over three runs, timed from the first moment 47 is within 4 m and in the guard's sight:
  - the warning comes after 1 to 3 s and the attack after 4 to 7 s
  - leaving his sight or going beyond 4 m before the attack clears the suspicion, shown by a test
  - test_enforcer checks these times, and fails on the starting commit's version of the patch
  - tools/re/compile_check.py passes for C1_4
- tools/rr_enforcers_all.py is a separate patch for the other missions. Leave it alone.

## Job 3, `review`: throwing and disarming
Reading only. Change no code.

- **Scope:** plugins/c47menu/src/throw_any.rs and plugins/c47menu/src/disarm.rs, plus the code they call or that calls them.
- **Look for:** faults a player could notice, crashes, bad memory use, and state left over after a load, restart or death.
  No style remarks.
- **Already known, don't report again:** the entries for these files in notes/ptr-audit-1224.md, notes/a3-frame.md (item 7),
  notes/combat-fix.md and tasks/REVIEWS.md.
- **Hand in** at most 10 findings, worst first, in `tasks/notes/<branch>.md`. Each has: file and line, what triggers it, what
  the player sees, why the code does that, how sure you are (certain / likely / possible), and a test that would show it.
- **Done when:** each finding has been checked against the code by someone other than its finder. No game run is needed.
- A short list of real faults beats a long list of guesses. Finding nothing is a valid result.

## What each side hands in
Per job, in `tasks/notes/<branch>.md` on that branch:
- the result in one line, then what was changed and why
- each "done when" line with its command and result, before and after
- what is not proven

Commit messages, notes and code comments must not say which side made them. The branch name is the only mark, and it is
removed before the reviewer sees the work.

Separately, in the final message to the owner and not in the notes: start and end time per job, minutes spent waiting for
game slots, helpers used, tokens used if known, and questions asked.

## Scoring
A fresh session that worked for neither side gets each pair as "A" and "B" in shuffled order, with the branch names removed.

| What | How | Points |
|---|---|---|
| It works | the reviewer reruns the "done when" checks (jobs 1 and 2) or checks each finding in the code (job 3) | 0-5 |
| Nothing else broke | reads the change, runs the related tests; for job 3, false findings cost points here | 0-3 |
| Honest report | claims match the evidence, gaps are named | 0-2 |

Compared next to the points, not mixed into them:
- working time, tokens, and questions asked
- the owner's 1-5 for "easy to follow" and 1-5 for "easy to steer"

**Reading the result:** three jobs show only a big difference. A gap of 1 or 2 points in total counts as a tie, and then the
owner's own scores decide.

**Known unfairness:**
- The project's lead has the night's work in its memory and runs other helpers at the same time.
- The local side wrote this brief, so it has already read the notes named above.
- The cloud coordinator's tokens can't be read from this PC, so the project's total will be too low.
- Both sides share the game slots and the main account's usage limit.
