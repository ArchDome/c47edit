# Helper brief template

Use this for every helper or session brief. The helper knows only what the brief says. Short, vague briefs led to
duplicated and misread work (tasks/notes/prompting-research.md, MARS).

```
You are a helper on the Hitman: Codename 47 mod at J:\GameDev\C47. Read AGENTS.md first and follow it.

Goal: <one sentence: what should be true when you finish, as the player would see it>.
Why: <one or two lines: the owner's words or the bug's effect; the reason lets you judge edge cases>.

Where: from J:\GameDev\C47 run `git worktree add ../C47-wt/<name> -b <name>`, then
`python tools/worktree_setup.py` inside it. Work only there.
Files you own: <list>. Do not touch: <files other helpers own right now>.

Known so far: <findings with file:line, what was already ruled out>.

Done when: <a runnable check, e.g. `python tests/run_all.py <test>` passes AND `python tests/mutate.py <test>`
shows it red without the fix>. If the check itself looks wrong, say so; don't change it to pass.

Game runs: only when the AGENTS.md slot rule says a slot is free <and not before HH:MM>. Hidden desktop,
C47_LOW_PRIO=1, muted, never the real mouse or keyboard. Stop only programs you started. Nothing on C:.

Finish by <time>. Commit on <name> (ArchDome author line from AGENTS.md, message ends with the Co-Authored-By
line). Don't merge or push. Notes in tasks/notes/<name>.md.
Report, outcome first, under 15 lines: what changed, the check's command and result (before/after numbers),
what is unproven.
```

Leave out lines like "double-check your work" or "use a subagent to verify". Current models already check their
own work, and those lines only cost tokens. Give a runnable check instead.
