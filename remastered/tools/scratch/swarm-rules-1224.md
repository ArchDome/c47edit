# Swarm rules, night of 2026-12-24 (read after AGENTS.md)

- Your brief names your worktree W. The branch is already checked out there. EVERY command and file edit uses W's full
  path (`cd W && ...` in each shell call, `W/...` in each file tool call). The shell may start in the main checkout
  J:/GameDev/C47: that one is read-only for you, never edit, commit or build there. Before each commit check that
  `git -C W rev-parse --show-toplevel` is W. Do not create more worktrees and do not start agents of your own.
- First: `cd W && python tools/worktree_setup.py` (links inputs, builds plugins + test install; run it in the background).
- W/mod/handmade and W/Hitman Codename 47 GOG FRESH are links into the main checkout: never delete or change anything in them.
- Game runs: `cd W && C47_LOW_PRIO=1 python tools/tests/run_all.py <names>`, or a scratch script through tools/re/headless.py.
  One run at a time for you. About eight helpers share 4 game slots, so waiting in the slot queue is normal: run long ones
  in the background and read or write code meanwhile. Hidden desktop, muted, never the real mouse or keyboard. Never the full suite.
- Never kill a process by name, only a pid you started. Never pass --help to project scripts. Never write in playtests/.
  Never open tasks/Levels.xlsx or tasks/CONTRACTS.xlsx. Never upload or download anything. Nothing paid.
- Never loosen a check just to pass. A stale check is updated with the reason in a comment. A plugin fix needs its test
  shown red without the fix and green with it.
- Files owned by others tonight: c47menu saves*.rs (saves), jump.rs + native_keys.rs + keys_page.rs (keys), death.rs +
  playtest.rs (death), first_person.rs (fp), hints.rs (nobody: the fix is commit a46100e9 on branch a3-wine-saves),
  rr_cut_chats.py (sound), weapon / minigun code (minigun), weapons_sink + guard scripts (world). Keep edits to lib.rs,
  window.rs and build_mod.py tiny.
- Known already: a crash at address 0x29 after a save or load is the hints.rs bug (`git cherry-pick a46100e9` if it blocks
  you). Eleven tests that pressed PageDown three times for the silenced pistol fail on main because of the syringe row; the
  fixed files are on branch linux-lanes (29767678).
- Commit on W's branch: `git -c user.name=ArchDome -c user.email=ArchDome@users.noreply.github.com commit`, message ending with
  the line `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`. Never `commit -a` (leave mod/assets/dsoal/c47load.dll
  out). Never merge into main, never push. Don't edit QUEUE.md, FIXES.md, PROGRESS.md; put notes in the file your brief names.
- Stop at about 05:30 local time even if unfinished: commit what is sound, write the next step in your notes.
- Report, outcome first, under 15 lines: branch + commit, cause and change per item, test commands with results before and
  after, what is unproven.

## Added 12:50: RUN_ALONE tests in work runs
RUN_ALONE tests take all four slots, so with this many helpers one game played while 25 waited. For work runs:
`git cherry-pick <commit>` "headless: C47_ALONE=0 ..." from swarm-next (or merge swarm-next), then run with `C47_ALONE=0`:
a RUN_ALONE test then takes one slot. A pass counts. If it fails, run it once more without the variable before you
believe the failure. Never use it for a timing or frame-time measurement.
