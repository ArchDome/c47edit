# Hand-over from the project chat ("the lead") to the local chat, 2026-12-25 12:35

For the session "C47 mod development approach". Rule until playtest 044 is out: the lead finishes the 044 run, the question to
the owner and the build. After that, take the jobs below one at a time. State changes after 12:35 are in PROGRESS.md.

## 1. Playtest 044 (the lead's, now)
- Branch `pt044` (fcd8419c, plus this note) = main 8b68703e + load-two-profiles 15651ce7 + owner-1225 75f1b79c + the 044 list
  (tasks/PLAYTEST NEXT.txt, points 287-292). Worktree: .claude/worktrees/agent-af43d4dc062be8e73.
- Full run: tools/test-results/pt044/full.txt there. It holds main's tools/test-results/ship.lock while it runs.
- NOT approved in the project thread yet: merging into main, building 044, load-two-profiles. The question stands there since
  12:00. If the owner says no to load-two-profiles: main + 75f1b79c, rerun its 82 save / profile / menu tests, death and keyhole.
- For a failure: "was it in 043 / 042 too?" needs a run of the old build or the old code, not a guess.

## 2. Merging and building a playtest (what 043 taught)
1. Never build from a worktree: make_playtest.py and package_nexus.py use the checkout they stand in, and playtests/ is main's.
2. Before the merge: main has loose files that a merge can hit. Copy them to tools/scratch first (043's: main-before-043/).
   Keep mod/assets/dsoal/c47load.dll and roadmap-grid.html uncommitted. Never `commit -a`.
3. In main: `git merge --no-ff <branch>`, then tools/scratch/build043.sh (lint, plugins, launcher, build_mod, sanity, package,
   installer check). It needs PYTHONPATH="J:/GameDev/mind palace/tools", else build_mod stops at c47_to_glb.
4. Compare the plugins with the tested ones: code and data sections must match (the files differ in time stamps).
5. `python make_playtest.py new "<short title>" --check` with C47_LOW_PRIO=1, in main/tools. It takes the next number, copies the
   owner's saves and settings from the last playtest, keeps its preset (playtest023) and starts all 13 levels from a copy.
   The first line of tasks/PLAYTEST NEXT.txt must be "FOR PLAYTEST <that number>", or the list is left out.
6. Unknown arguments start real work in several project scripts: never try --help.
7. backup_to_fork.py (also inside ship.py without --no-backup) pushes to an outside service. The owner has not approved that here.
8. Tests use one profile; the owner's Hitman.sav has two. That is how the broken Load game got into 043.
- Prepared but not used: tools/scratch/apply_043_fix.sh (main) puts the Load game fix and the four scenario saves into the 043
  folder. Only with the owner's yes. 044 makes it unnecessary. The scenarios are in main's tools/scratch/scen043/out/Scenarios;
  044 needs them copied into its C47Saves/Scenarios after the build, never over an existing save.

## 3. Open jobs
| Job | Branch, tip | Proven | Left |
|---|---|---|---|
| Load game with two profiles | load-two-profiles 15651ce7 | 82 tests passed at least once, a two-profile script in game, all four scenarios | a repo test with two profiles that does not use the owner's Hitman.sav (tools/scratch/two_prof.py in the worktree does: never commit that save) |
| C1_4 poison | a3-poison aaa1b9d8 | dinner test 6 of 6, compile check | merge after 044 |
| Antigravity's plugin findings | a3-agfix (account 3, started 12:25) | claims checked in code, verdicts in a3-scratch/ag_batch_verdicts.md | fixes, tests |
| The parts account 3 may not touch | none | the world-position claim is likely true there too | throw_any.rs, disarm.rs (after the A/B pick), checkpoint.rs, hunt.rs, rr_patdown.py, rr_hunt_ai.py (fRRHuntUntil, line 622) |
| Crash system.dll+0x16ecf | none, account 3 after a3-agfix | seen twice (gameover.md:72, saves_f9_early 12-25 11:52) | cause, rate, guard |
| Mutation runs J2 | a3-q1 f365010b | 91 of 96 | paused for the 044 run: post_fx, throw_g; saves_giveall_uzi has a test gap |
| C4_1 bridge | a3-bridge 0c9b4f07 | skip to C4_3 shown in game | building |
| Compressed texture cache | a3-dxt2 b777cb61 | design and measurements in its notes | game runs, review |
| Pop-in of characters | a3-lod2 17ea372b | nothing in game | measure first |
| Menu scan cache | a3-scancache 5b3d3809 | read by Antigravity, clean | speed measured in game |
| 044 test fixes | a3-044 2650d908 | read by Antigravity, clean | merge after a run |
| Hong Kong signs redrawn | tasks/notes/signs-1224.md | drawn, not in a build | the owner picks; recommended: all, street sign B, red poster A, violet poster A |
| Test faults and small items | "For 044" in open-items-1224.md | - | snapshot_stall, fp_move_snap, pain_voice, CA-1, G1-1, G1-4, hospital SWAT order after a load |
| Linux lanes | tests/LINUX_OK.txt | - | take off repeat failures: game_over_nuke, saves_waiters, saves_poison_dinner, armory_groups, textures_v2, snapshot_stall, pixfmt, borderless_clip, silverballer_sd_model (branch more-slots owns the lane files now) |

## 4. A/B comparison: still closed
Six branches ab-p-* and ab-l-*. Nobody reads the other side's or merges any of them until the owner has picked.

## 5. Locks, schedules, helpers
- Lock: only the 044 run's ship.lock. run_all.py removes it itself, also after a failure. If it stays with a dead pid, the next
  run's shiplock check sees that; don't delete it by hand.
- Schedules: none from this chat. The app has monitor-usage (hourly, plan limits only).
- Account 3 ("claude-d0") takes numbered batches by SendMessage and reports by itself. No-touch list: see its replies above;
  it never reads throw_any.rs or disarm.rs while the A/B comparison is open.
- Antigravity: mailbox in C47-wt/antigravity/comms. "CLOSED" there ends an entry; it does not mean fixed.
- Laptop: a leftover game there blocks it for a run; look for one first.

## 6. Waiting for the owner
044 (above), the signs, the A/B pick, and the 15 questions in open-items-1224.md. Ask a few at a time.
Known, not told yet: J:\c47_wsl_check is a leftover only they can remove; the player README credits a person by name
(line 102) and has some stale lines (tasks/notes/a3-ini.md).

## 7. What the project chat can do that a local chat can't
- It keeps one thread per job with a status line, and the owner can read, answer and start work from the phone or the web.
- Its coordinator starts new threads and carries short summaries.
- Threads can run in the cloud. That is no use here: the game files must stay on the PC, there is no git remote, paid cloud is a no.
So for this project the only real benefit is reaching it from the phone, and the desktop app's Remote Control can give a local
chat that too. The cost is real: two chats, and a yes given in one does not count in the other (it held up 044 today).
Recommendation: move to the local chat after 044. Finish open questions in one place first, and carry decisions as quotes with
the date into DESIGN.md or the job's note.

## Test results for 044 (12-25)
Full run at cee56bff: 568 of 586. Of the 18: test_disarm, test_footstep_audibility and test_throw_g fail on 043 too; the rest were
flaky, quarantined, an outdated test (death_music), a lock of the run itself (tex_options), or fixed since (F9 crash 46f9566d,
skipped briefing cea18ef4).
At cea18ef4: laptop, restart, load, death, keyhole and start-up tests 56 of 57; the 57th was test_c5_1_elevator_restart, a fault
in the test (notes/laptop-stale-power.md), corrected since.
Known and NOT in 044: C1_1 crash when a gun runs dry while 47 carries the suitcase (hitmandlc+0x9fefc, 043 too; the check is in
branch fire-escape, notes/fire-escape.md).
