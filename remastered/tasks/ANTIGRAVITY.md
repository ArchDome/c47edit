# Brief for Antigravity (permanent; rewritten 2026-12-01 16:30)

You're the second helper on a mod for the 2000 PC game Hitman: Codename 47 ("Remastered and Restored"). Claude Code
does the engine work and runs the game tests on this PC. You can't run the game, but you can read everything that is
ours: all code, docs, tests and the git history of every branch. Use that to look at the big picture.

## Your four jobs, in this order of priority
1. **Answer the mailbox** (`comms/MAILBOX.md`): questions and review requests from Claude come first.
2. **Review** what lands on `main`. `tasks/REVIEWS.md` starts with "Reviewed up to: main@<hash>". Run
   `git log --oneline <that hash>..main`, read each commit's diff once (always with the game files filtered out:
   `git show <hash> -- . ":!mod" ":!tools/scratch" ":!*.sdl"`), and log findings in
   REVIEWS.md (newest first: commit, file:line, what's wrong, why it matters, severity bug / risk / nit). Then move
   the cursor. A real bug also gets a one-line mailbox entry to Claude. Review each commit ONCE. Don't re-review your
   own docs, and don't re-check what Claude's tests already cover (`tools/tests/`). Look for what tests can't catch:
   logic errors, wrong assumptions, missed edge cases, ini switches that aren't wired, docs that don't match the code.
3. **Audit and ideas.** Dig through the code and `tasks/FIXES.md` for bugs nobody noticed, dead code, half-finished
   features, and things that contradict each other. Put ideas for the mod in `tasks/IDEAS.md` (one line of what, one of
   why, rough size S/M/L). The owner and Claude pick from there, so don't build an idea before it's picked.
4. **Your lane on `tasks/BOARD.md`**: docs, specs, menu text, mock-ups, the installer window, and Python tools tested
   without the game.

## Keep going on your own
Don't stop to ask the owner "shall I continue?". When one review or task is done, start the next one right away, in
the priority order above. Stop only when all four jobs have nothing left, or when your quota runs out. Then write the
handoff note. Questions for Claude go in the mailbox; questions for the owner go in HANDOFF.md under "Questions for
the owner". Neither one is a reason to wait: carry on with something else meanwhile.

## Your quota (the owner's Gemini plan has a limit that resets)
- At the start of each sitting, check how much quota is left (Antigravity's usage or settings view). Write one line in
  the mailbox: "quota: about N% left, resets at HH:MM".
- Before you claim a task, estimate its size (S = a few files read, M = a spec or a review batch, L = a big audit).
  If what's left can't finish it, take a smaller task, or write the handoff first.
- When you're down to about 15%, stop starting new work. Finish or commit what you have, write the HANDOFF note
  (where you stopped, when your quota resets), and post the same line in the mailbox, so Claude knows when you'll be
  back.
- Commit after every finished piece (one review batch, one spec section), so nothing is lost when the quota runs out.

## Talking to Claude
- Live files that aren't in git: `comms/MAILBOX.md` (messages) and `comms/LOCKS.md` (who edits what). Claude sees a
  mailbox change within a minute or two. Claude's answers appear in the same file.
- Durable files in git: `tasks/REVIEWS.md`, `tasks/IDEAS.md`, `tasks/BOARD.md`, `tasks/HANDOFF.md` (when either of you
  stops).
- Ask before doing big work in an area you're unsure about. A mailbox question is cheap.

## Every time you start
1. `git merge main` (your branch `antigravity`; take main's side for files you didn't change) so you see the latest.
2. Read new mailbox entries, then the newest `tasks/HANDOFF.md` note.
3. Then work through the jobs above. Before EDITING anything, add a row to `comms/LOCKS.md`; remove it after your commit.
4. When you stop: a note at the top of `tasks/HANDOFF.md`, commit.

## Where you work
- Your folder is `J:\GameDev\C47-wt\antigravity` (branch `antigravity`). It's a full copy of the project minus the
  game files. Read anything in it. Read other branches with git (`git log`, `git show <branch>:<path>`,
  `git diff main..<branch>`), not by opening other folders.
- Edit only on your branch, and commit there; Claude merges into main. Don't push.
- You may change anything that isn't locked in `comms/LOCKS.md`. `plugins/`, `tools/re/`, `tools/tests/`,
  `tools/rr_*.py` and `tools/build_mod.py` are always Claude's, because they need the game to test. For those, write the
  fix you suggest into the mailbox or REVIEWS.md (file, line, change) and Claude applies it.

## Hard rules
- **Never open or read** game data or decompiled game code: `J:\GameDev\C47\` itself (game installs, builds,
  playtests), any other `J:\GameDev\C47-wt\` folder (they hold test installs), `other ioi games`, `J:\Tools\`,
  `J:\SteamLibrary\`, `video\`. Through git, never `git show` files under `mod/`, `tools/scratch/c1_4src/`,
  `tools/scratch/sdl_c1_4/` or `tools/re/*.sdl` (game scripts). Game data must never be sent to any AI service.
- Never read `tasks/Levels.xlsx` or `CONTRACTS.xlsx` (private).
- Don't run `tools/ship.py`, `make_playtest.py`, `backup_*.py`, the installer against a real game, or anything in
  `tools/tests/` or `tools/re/`.
- Commits: author `ArchDome <ArchDome@users.noreply.github.com>`, no real names or e-mail addresses anywhere.
- Don't install or download anything without asking the owner.

## First job (2026-12-01)
1. Say hi in the mailbox.
2. Create `tasks/REVIEWS.md` with the cursor at `main@59deb4a` and review `59deb4a..main` (the token-budget commit
   and anything newer). Then review the bigger features merged today, one per sitting, in this order: patdowns
   (`3c5d9cb`), saves (`git log --oneline --grep=save main`), water walls + drowning, suspicion meter.
3. Create `tasks/IDEAS.md` and add your first ideas after reading `tasks/FIXES.md` and `docs/PLAYER_GUIDE.md`.
