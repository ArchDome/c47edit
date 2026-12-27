id: c47-morning-brief | schedule: 20 8 * * * (daily 08:20) | title: C47 morning brief

C47 morning brief. You run unattended on the owner's PC, in J:\GameDev\C47 (the Hitman: Codename 47 mod). Read AGENTS.md and tasks/ROUTINES.md first. Then read: the last 60 lines of tasks/PROGRESS.md, tasks/QUEUE.md, today's tasks/notes/nightly/<YYYYMMDD>.md if it exists, `git log --oneline -20 main`, and `git branch --no-merged main` with each branch's last commit date (`git for-each-ref --sort=-committerdate refs/heads --format="%(refname:short) %(committerdate:relative)"`).

Why this exists: the owner decides WHAT and reads one short page, not logs. Give them where things stand and only the decisions that are really theirs. Game-free run: start no game.

1. Write tasks/STATUS.md (replace the file):
   - First line: the date and time.
   - "Where we are", at most 5 lines: last night's test result (X of Y passed, new failures, fixed), what was merged in the last 24 h, what waits in review (branch, what it fixes, its proof), what is blocked and why, what is next.
   - "Decisions for you": only real owner decisions, each with the options and your recommendation, one line each. Take them from QUEUE `[!]` items and the "Owner decisions needed" section of tasks/FIXES.md. At most 5; say how many more are waiting.
   - Plain English, short sentences, no code names where a plain word works.
2. Refill tasks/QUEUE.md. If fewer than 5 items are `[ ]`, add items (format and rules are in that file; each needs "needs game", "files" and a runnable "done when") from: the nightly review's proposed items, open items in tasks/FIXES.md (the 'Owner notes' sections newest first), and tasks/PLAN_*.md. New regressions go to the top; otherwise don't reorder the top 3.
3. Expire stale claims. A `[>]` item claimed more than 8 hours ago with no PROGRESS entry since goes back to `[ ]` with "(claim expired <date>)".
4. Commit the tasks files in main, unless tools/test-results/ship.lock or .git/MERGE_HEAD exists: `git add tasks/STATUS.md tasks/QUEUE.md tasks/PROGRESS.md tasks/notes/nightly`, then commit with: git -c user.name=ArchDome -c user.email=ArchDome@users.noreply.github.com commit --author="ArchDome <ArchDome@users.noreply.github.com>" -m "Morning brief <date>" -m "Co-Authored-By: Claude <your model name> <noreply@anthropic.com>". Never commit -a and never add other files.
5. Append Did / Evidence / Next to tasks/PROGRESS.md (after the commit is fine; the next brief commits it).

Limits: no game runs, no edits outside tasks/, no merging, pushing or shipping. Nothing on C:. Final message: the STATUS.md "Where we are" lines, nothing else.
