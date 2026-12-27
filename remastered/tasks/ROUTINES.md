# Routines (scheduled Claude runs on this PC)

Set up 2026-12-22 from the research in tasks/notes/prompting-research.md. These are Desktop **local** scheduled
tasks: each run is a fresh Claude Code session in `J:\GameDev\C47` with the PC's files, tools and game. Cloud
routines can't be used here: they run on Anthropic's servers on a GitHub clone, with no game and no local files.
Local tasks only fire while the Claude desktop app is open and the PC is awake. A missed run gets one catch-up
when the PC wakes, which can be hours late, so every prompt checks the clock first.

The prompts live in `~/.claude/scheduled-tasks/<id>/SKILL.md` (the app's copy). This file is the readable copy.
Keep both the same when you change one.

## The state the routines share
| File | What | Who writes |
|---|---|---|
| `tasks/QUEUE.md` | ready work, top = next, with a runnable "done when" | coordinator / morning brief add; shifts claim and finish |
| `tasks/PROGRESS.md` | append-only log: Did / Evidence / Next | every run |
| `tasks/STATUS.md` | the owner's 5-line status + decisions needed | morning brief |
| `tools/test-results/nightly_YYYYMMDD.txt` | full test run | nightly-qa |
| `tasks/notes/nightly/YYYYMMDD.md` | the run compared with the baseline, plus the Qwen first look | nightly-qa |
| board (tasks/board, live artifact) | the owner's view | coordinator / morning brief |

## Why it is shaped like this (from the research)
- One task per run, a fixed start ritual and a clean end with a "Next:" line. Agents that try everything at once
  declare the project done too early.
- State lives in files, because every run starts with no memory.
- Every task has a check the agent can run itself, and the report gives the command and its result. "Looks done"
  is not done.
- Agents may only change a task's status, never its check, and never edit a test to make it pass.
- Hard stops: a time box per run and a clock check. Escalate to the owner through STATUS.md rather than guess.
- Watch the first runs of any new routine before trusting it.

## The routines
| id | when | what | game? |
|---|---|---|---|
| c47-nightly-qa | daily 01:15 | full test run if none has run today; compare with the baseline; Qwen first look; write the review | yes |
| c47-work-shift | 02:40, 06:40, 10:40, 14:40, 18:40, 22:40 | take the top QUEUE item that fits, do it in a worktree, prove it, commit, log | when slots free |
| c47-morning-brief | daily 08:20 | read the night's results, branches and queue; write STATUS.md; update the board; refill the queue | no |
| c47-weekly-retro | Sunday 11:00 | one process improvement from the week's log; worktree hygiene report | no |

Created 2026-12-22 00:35 with the owner's OK.
The app adds a fixed delay to each one: nightly 01:18, shifts at
about :44, morning brief 08:28, retro Sunday 11:07. They were saved WITHOUT a permission mode, so runs start in
the default mode and may stop to ask. Fix: in the app, edit each task and set Auto mode, or click "Run now" once
and answer "always allow" (approvals are stored on the task).

Merging into main stays with the coordinator session. There is no merge routine yet. Add one only after the shifts
have produced a week of clean branches.

2026-12-22 ~02:00 (owner): all four routines run on model claude-opus-5-5, effort high; the owner sets Auto mode on them in the app.

## Brief template for helpers
See tasks/BRIEF_TEMPLATE.md. The coordinator and the routines use it whenever they start a helper.
