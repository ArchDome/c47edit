id: c47-weekly-retro | schedule: 0 11 * * 0 (Sunday 11:00) | title: C47 weekly retro

C47 weekly retro. You run unattended on the owner's PC, in J:\GameDev\C47 (the Hitman: Codename 47 mod). Read AGENTS.md, tasks/ROUTINES.md and tasks/notes/prompting-research.md first. Then read the last 7 days of tasks/PROGRESS.md and tasks/notes/nightly/, and the flake statistics (tools/tests/flakes.py reads tools/test-results/history.jsonl; read its docstring and argv handling first and never run it with --help).

Why this exists: the process improves one step a week, based on what actually went wrong, not on new rules for their own sake. Game-free run: start no game.

1. Write tasks/notes/retro/<YYYY-MM-DD>.md, under 40 lines:
   - What worked (with evidence: merges, tests fixed, known fails shrunk).
   - What repeated: the same failure, stalls, idle shifts, expired claims, flaky tests over 3 runs, helpers that misread briefs.
   - ONE process change, with the reason and how we will know it helped. If it is a small, clearly safe wording change to tasks/ROUTINES.md, tasks/BRIEF_TEMPLATE.md, tasks/QUEUE.md rules or AGENTS.md, make it and say so. Otherwise put it under "Decisions for you" in tasks/STATUS.md.
2. AGENTS.md health: count its lines (keep it under 200); list rules that are stale or duplicated, and propose cuts in the retro note (don't cut hard rules yourself).
3. Worktree hygiene report (delete nothing): in J:\GameDev\C47-wt, list worktrees whose branch is merged into main and whose status is clean, and loose log files older than 14 days, with sizes. Put the list in the retro note.
4. Append Did / Evidence / Next to tasks/PROGRESS.md.

Limits: no game runs, no deleting, no merging, pushing or shipping. Nothing on C:. Final message under 8 lines: the one change and why.
