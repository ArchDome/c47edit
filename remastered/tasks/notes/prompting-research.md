# Prompting and agent project-management research

Researched 2026-12-21 from the pages listed under each rule. All pages were read on that date.
Short names used below:

- PBP = Claude prompting best practices: https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices
- OP5 = Prompting Claude Opus 5: https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5
- CCBP = Claude Code best practices: https://code.claude.com/docs/en/best-practices
- HARN = Effective harnesses for long-running agents: https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents
- BEA = Building effective agents: https://www.anthropic.com/engineering/building-effective-agents
- CTX = Effective context engineering for AI agents: https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents
- MARS = How we built our multi-agent research system: https://www.anthropic.com/engineering/multi-agent-research-system
- MANUS = Context engineering lessons from building Manus: https://manus.im/blog/Context-Engineering-for-AI-Agents-Lessons-from-Building-Manus
- COG = Cognition, "Don't build multi-agents": https://cognition.com/blog/dont-build-multi-agents
- HR = Harper Reed, "My LLM codegen workflow": https://harper.blog/2025/02/16/my-llm-codegen-workflow-atm/
- ROUT = Cloud scheduled tasks (formerly routines): https://code.claude.com/docs/en/routines
- DESK = Desktop scheduled tasks: https://code.claude.com/docs/en/desktop-scheduled-tasks
- LOOP = /loop and session scheduling: https://code.claude.com/docs/en/scheduled-tasks

---

## 1. Prompting rules

1. Be specific: name the file, describe the symptom, say what "fixed" looks like. One specific prompt saves a round of corrections. (CCBP)
2. Use the "new colleague" test: if a colleague with no context would be confused by the prompt, Claude will be too. (PBP)
3. Give the reason behind a rule, not just the rule. Claude generalises from the reason. Example: "read aloud by TTS, so no ellipses" beats "NEVER use ellipses". (PBP)
4. No ALL CAPS or IMPORTANT. Current models follow plain wording. Shouting makes Claude over-apply the rule. If a line keeps being missed, the file is too long or the rule should be a hook. (CCBP)
5. Only write down what Claude cannot find by reading the repo. Test: "Could it find this by reading the code? Would it actually go and look?" If both yes, leave it out. (CCBP)
6. Keep CLAUDE.md short (memory guide: under 200 lines). Put the exact test, lint and build commands in it. Move long procedures into skills, which load only when needed. (CCBP)
7. Give every task a pass/fail check it can run itself (test, exit code, linter, screenshot diff). "Give Claude something it can run that comes back pass or fail. Once it has that, it can keep going on its own." (CCBP)
8. Ask for evidence, not claims: the command run and its output, or the screenshot. "'All tests pass' on its own tells you very little." (CCBP)
9. Say the scope you want. Claude tends to build the smallest thing that fits. Say "be ambitious" for the full version, or say "deliver what was asked, at the scope intended" for narrow jobs. (CCBP, OP5)
10. On Opus 5, do NOT add "double-check" or "add a verification step" or "use a subagent to verify". It already self-verifies; these cause over-verification and waste tokens. A runnable check is still good; extra "re-check" wording is not. (OP5)
11. Delegation brief = objective, output format, tools/sources to use, clear boundaries. Short briefs led to duplicated and misread work. (MARS)
12. Limit subagent use: "Do not delegate work you can finish yourself in a handful of tool calls, and do not use subagents to verify or double-check your own work." Hard caps: CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS, CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH. (OP5)
13. Tell the agent the context gets compacted, so it saves state to files before the window refreshes instead of stopping early. (PBP, "Managing context limits")
14. Guard against test-gaming: "Tests are there to verify correctness, not to define the solution ... If any of the tests are incorrect, please inform me rather than working around them." (PBP)
15. Never speculate about code you have not opened; read the file first. (PBP, "Minimizing hallucinations")
16. Ask for short reports that lead with the outcome. Opus 5 narrates a lot and writes long files by default; set length explicitly. (OP5)
17. After two failed corrections, start fresh with one better prompt. A third correction just adds failed attempts to re-read. (CCBP)

## 2. Project-management and routine rules for autonomous agents

1. First run is different. Use the first session to build the framework: a feature/task list, a setup script (init.sh), a progress log, a first commit. Later runs only iterate on the list. (HARN; PBP "Workflows across multiple context windows")
2. Keep state in files, in two kinds. Structured (JSON) for task status and test results. Freeform text for progress notes. Git (or dated backups) for checkpoints you can roll back. (PBP "State management best practices")
3. Fixed start-of-run ritual: check the working folder, read progress notes and the log of recent changes, read the task list, run the setup script and one basic end-to-end check BEFORE starting new work. This catches breakage left by the last run. (HARN; PBP: "Review progress.txt, tests.json, and the git logs.")
4. One task per run. "Only one feature at a time" stopped agents from trying everything at once and declaring the project done too early. (HARN)
5. A task list the agent may not rewrite. Agents may only flip a task's pass/fail status. "It is unacceptable to remove or edit tests because this could lead to missing or buggy functionality." (HARN, PBP)
6. Verify like a user before marking done. Browser/screen automation "dramatically improved performance" by catching bugs invisible in the code. For a game this means a scripted run plus screenshots, not just "it compiled". (HARN)
7. End every run clean: work that could ship, a dated progress entry, and a clear "Next:" line. (HARN; PBP example progress.txt)
8. Before anything runs unattended, answer five questions: Does it know what done looks like? Can it check its own work? What may it touch? What stops it (turn cap, spend cap)? Where does the result go, and who signs off? (CCBP "Let Claude run without you")
9. Hard stops. Give agents a max iteration/turn count, and have them pause for a human at checkpoints or blockers. (BEA; CCBP: --max-turns, --max-budget-usd)
10. Rules with zero exceptions go in hooks or deny rules, not prose. A Stop hook that exits 2 sends Claude back to work until a check passes. Keep this set small. (CCBP)
11. Ask before hard-to-reverse or shared actions (deleting, force-push, posting to others). Do local, reversible things freely. Never bypass safety checks as a shortcut. (PBP "Balancing autonomy and safety")
12. Recite the plan. Rewriting a todo list each step keeps the goal in recent attention over ~50 tool calls. Keep failed attempts visible so the agent does not repeat them. (MANUS)
13. Small steps, each tested before the next; the agent checks off a todo.md, which "is good for keeping state across sessions." (HR)
14. Prefer one agent thread for work that shares decisions. Parallel agents with different assumptions produce conflicting output. Split only truly independent work, and pass full context. (COG; MARS)
15. Subagents write big outputs to files and return a short summary plus the file path, so the coordinator stays focused. (MARS; CTX)
16. Watch the first few runs of any new routine before trusting it. Start with a small test set (~20 cases) and grow. (CCBP; MARS)

## 3. Claude Code scheduled tasks ("routines") - what they are

There are three kinds. Docs comparison table (LOOP and DESK, quoted):

| | Cloud | Desktop | /loop |
|:-|:-|:-|:-|
| Runs on | Cloud, Anthropic-managed by default | Your machine | Your machine |
| Requires machine on | No | Yes | Yes |
| Requires open session | No | No | Yes |
| Persistent across restarts | Yes | Yes | Restored on --resume, with exceptions |
| Access to local files | No (fresh clone) | Yes | Yes |
| MCP servers | Connectors configured per task | Config files and connectors | Inherits from session |
| Permission prompts | Auto mode by default | Configurable per task | Inherits from session |
| Minimum interval | 1 hour | 1 minute when Claude sets it, 1 hour in the forms | 1 minute |

Docs tip: "Use cloud tasks for work that should run reliably without your machine. Use Desktop tasks when you need access to local files and tools. Use /loop for quick polling during a session."

### Cloud scheduled tasks (the thing formerly called "routines") - ROUT
- "A cloud scheduled task, formerly a routine, is a saved Claude Code configuration: a prompt, one or more repositories, and a set of connectors, packaged once and run automatically."
- Runs "on Anthropic-managed cloud infrastructure ... so they keep working when your laptop is closed."
- Triggers: schedule, API (HTTP POST with a bearer token), GitHub events.
- Reach: "What a scheduled task can reach is determined by: the repositories you select, the environment's network access and variables, the connectors you include."
- Repos are GitHub repos: "Each repository is cloned at the start of a run. Claude creates claude/-prefixed branches for its changes." Needs GitHub access to clone.
- No local files, no local programs, no local GPU. It cannot run hitman.exe or anything on this PC. Local `claude mcp add` servers do not come along.
- Network: Default environment is "Limited" (package registries, cloud APIs, common dev domains).
- Permissions: runs start "in auto mode"; repeated blocks make it wait for a human answer.
- Minimum interval: "Expressions that run more often than once per hour are rejected."
- Limits: 100 scheduled runs per hour per account; Run now/API fires 30 per hour per task. Runs "draw down subscription usage the same way interactive sessions do." Research preview.
- Created at claude.ai/code/routines, in Desktop (Scheduled > Cloud), or CLI `/schedule` (alias `/routines`).
- Docs warning: protect main with a branch rule the task cannot bypass, and "watch the first few runs of anything new before trusting it unattended." (CCBP)

### Desktop (local) scheduled tasks - DESK
- "Local task: runs on your machine with direct access to your files and tools, but only fires while the app is open and your computer is awake."
- Each run "starts a fresh session" in the chosen local folder, "independent of any manual sessions you have open." Runs "against whatever state your working directory is in, including uncommitted changes" (Worktree option only for git folders).
- So yes: local files, local scripts, local MCP config files, and anything a shell command can start (including the game and the GPU), subject to the task's permission mode.
- Schedules: Hourly, Daily, Weekdays, Weekly, Manual, Custom cron. Forms reject faster than hourly, but "Claude isn't held to the once-per-hour limit" when you ask it in a local session (e.g. every 30 minutes).
- Jitter: "a small delay of a few minutes after the scheduled time", fixed per task.
- Sleep: "If your computer sleeps through a scheduled time, the run is skipped." On wake, "exactly one catch-up run for the most recently missed time" (within 7 days). Docs advice: put time guardrails in the prompt, because "a task scheduled for 9am might run at 11pm."
- Skips also happen if "the previous run was still in progress, or other scheduled tasks were already running."
- Permissions: per-task mode; allow rules in ~/.claude/settings.json apply. Docs: click Run now once, approve prompts with "always allow", so later runs do not stall. Tools marked requiresUserInteraction stall every run.
- Prompt lives on disk at `~/.claude/scheduled-tasks/<task-name>/SKILL.md`; edits apply on the next run. A task can change its own schedule/prompt via `update_scheduled_task` only with approval.

### /loop and session cron - LOOP
- Session-scoped. "Tasks only fire while Claude Code is running and idle." Fires between turns, never mid-response.
- `/loop 15m <prompt>` = fixed interval. `/loop <prompt>` = Claude picks 1 min to 1 hour each time. Bare `/loop` runs `.claude/loop.md` (or a built-in maintenance prompt).
- Recurring tasks expire 30 days after creation. Max 50 per session. No catch-up for missed fires.
- Docs warn: "Each run is another turn in the same session, so don't leave one going in a long conversation." (CCBP) For event-driven waiting, the Monitor tool is "often more token-efficient" than polling.

### Fit for this project
- The game, its GPU and the test harness live on this PC, and the C47 folder is not a GitHub repo. Cloud tasks cannot reach any of it. Cloud tasks suit only game-free text work on a GitHub repo.
- Desktop local tasks are the right tool for routines here (nightly test suite, morning triage, board grooming). They need the Desktop app open and the PC awake (turn on "Keep computer awake").
- /loop suits short polling inside the coordinator session (mailbox, a running test), within its 30-day life.

## 4. Anti-patterns to avoid

- Long CLAUDE.md full of architecture the agent can read for itself. Lines get lost. (CCBP)
- ALL CAPS / IMPORTANT / "think harder" / "don't be lazy, keep going". Outdated; causes over-application. Use effort level, a check, /goal or a Stop hook instead. (CCBP)
- "Double-check", "add a final verification step", "use a subagent to verify" on Opus 5: over-verification. (OP5)
- Agents marking work done with no runnable check: "looks done" is all it has. (CCBP; HARN)
- Letting agents edit or delete tests to get green. (HARN; PBP)
- Hard-coding values to pass specific test inputs. (PBP)
- Trying to do everything in one run, then declaring the whole project finished. (HARN)
- Starting new work before checking the last run left things working. (HARN)
- Spawning many subagents for simple work ("spawning 50 subagents for simple queries"), or vague one-line briefs that make agents duplicate each other. (MARS; OP5)
- Parallel agents making overlapping decisions without shared context. (COG)
- Erasing failures from the log; the agent then repeats them. (MANUS)
- Hiding "never" rules in prose instead of a deny rule or hook. (CCBP)
- A /loop left running in a long conversation (every fire re-reads the whole history). (CCBP)
- Trusting a new scheduled task unattended before watching its first runs; letting runs stall on permission prompts. (CCBP; DESK)
- Assuming a scheduled run fires on time: local tasks skip while asleep and catch up once, maybe hours late. (DESK)
- Reviewer prompts with no "skip style": a reviewer always finds something, and fixing everything adds bloat. (CCBP)
- A third correction in a failing session instead of a fresh start. (CCBP)
