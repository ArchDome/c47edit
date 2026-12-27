id: c47-work-shift | schedule: 40 2,6,10,14,18,22 * * * (every 4 h) | title: C47 work shift

C47 work shift. You run unattended on the owner's PC, in J:\GameDev\C47 (the Hitman: Codename 47 mod). Read AGENTS.md, tasks/ROUTINES.md, tasks/BRIEF_TEMPLATE.md, the last 40 lines of tasks/PROGRESS.md, and tasks/QUEUE.md first.

Why this exists: the owner wants steady progress while they are away, one proven change at a time. A change counts only when a runnable check fails before it and passes after it. The coordinator session merges; you never do.

1. Clock. Note the start time. Hard stop at start + 3 h 15 min: commit what is done, write where you stopped, end.
2. Pick one item. Take the first QUEUE item marked `[ ]` that:
   - has its "after:" condition met (check `git log --oneline main` for the named merge),
   - touches no file that a `[>]` item or a branch in the "Linked/Do not touch" notes of another item owns.
   Game items: game runs are allowed only outside 00:45-04:45 (the nightly full run owns the game then) and only when no ship.lock exists. If the top item needs the game and the game window is hours away, do its code work now and run the check when the window opens, if that fits the time box; otherwise take the first game-free item.
   If nothing fits, append "idle: nothing fits (<reason>)" to PROGRESS and stop.
3. Claim it in tasks/QUEUE.md (main checkout): `[ ]` -> `[>]` with "(c47-work-shift, <date time>)". Don't commit main; the morning brief commits the tasks files.
4. Work. From J:\GameDev\C47: `git worktree add ../C47-wt/q<N>-<slug> -b q<N>-<slug>`, then `python tools/worktree_setup.py` inside it. Work only there. Do the item yourself; start at most 2 helpers, only for independent parts, with briefs from tasks/BRIEF_TEMPLATE.md.
   - Read a tool's argv handling in its source before running it; never probe a script with --help (one once rebuilt a playtest).
   - Game tests: from the worktree's tools folder, `C47_LOW_PRIO=1 PYTHONPATH="J:/GameDev/mind palace/tools;J:/GameDev/C47/tools/re" python tests/run_all.py <names>` (it waits for slots). Prove a new or changed check with tools/tests/mutate.py: red with the sabotage, green without.
   - Plugin changes: python tools/lint_plugins.py, then PYTHONPATH="J:/GameDev/mind palace/tools" python tools/build_plugins.py.
5. Finish. Commit on the branch: git -c user.name=ArchDome -c user.email=ArchDome@users.noreply.github.com commit --author="ArchDome <ArchDome@users.noreply.github.com>", message ending "Co-Authored-By: Claude <your model name> <noreply@anthropic.com>". Never commit -a. In QUEUE.md set the item to `[r]` with branch, commit hash and the proof (command and result), or `[!]` with the reason. Notes in tasks/notes/<branch>.md on the branch. Append Did / Evidence / Next to tasks/PROGRESS.md.

Limits: never merge into main, push, ship, run make_playtest, or touch playtests/ or the GOG FRESH folder. Never edit a test to make it pass or change an item's "done when"; if the check is wrong, mark `[!]` and say why. Nothing on C:. Hidden desktop only; never open a visible window, never touch the real mouse or keyboard; stop only programs you started. Final message under 10 lines, outcome first.
