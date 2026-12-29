# Rules for a helper of the main chat (12-28)
Read J:/GameDev/C47/AGENTS.md first. Then:
- Own worktree and branch from join-11e's build commit: `git -C J:/GameDev/C47 worktree add J:/GameDev/C47-wt/<name> -b <name> f88823d93`. Work only there. Notes of the main checkout (J:/GameDev/C47/tasks/notes, SUSPICION.md, DESIGN.md) may be read, not changed.
- Start NO game and no build_mod run: Account 3 has the game places. Reading the level data of the clean install, static tests, unit tests and `cargo check -j1` are fine (wait while another cargo / rustc runs). Touched static tests at most 2 at a time; test_script_parse_static alone and only with 8 GB free, it is a must after any change of level scripts or build_mod.patch_level.
- PATH: $HOME/AppData/Local/Python/bin and $HOME/.cargo/bin first. Never the WindowsApps python, never `--help` on project scripts, never run a script you have not read.
- Logs and outputs of checks go into your worktree's tools/test-results, never tools/scratch (that folder is backed up publicly, and logs hold personal paths).
- Every new behaviour has its own switch: in build_mod's FEATURES style plus the ini key, default OFF, and a line in the playtest024 preset proposed in your report (not added). A feature is not finished without: a unit or static test that is red without it, and one game test script written and ready (Account 3 runs it), plus a clip script if it is something to look at.
- GSC scripts: no native / game call inside another call's arguments; no functions after a state; `if` in constructors always with braces. Otherwise the whole script is dropped silently.
- disarm.rs and throw_any.rs: not one line, also not in a repo-wide replace.
- Tracked files: no personal names (write "the owner"), no C:/Users path, nothing copied from other games. Game pictures and sounds never into git. SUSPICION.md and AGENTS.md are the owner's.
- Commit by file name (never -a; leave mod/assets/dsoal/c47load.dll): `git -c user.name=ArchDome -c user.email=ArchDome@users.noreply.github.com commit`, last line `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`. No merge, no push. Never kill processes by name. No deleting outside your worktree.
- test_plugin_units has one red row that is always red here: "a shipped .c47tt checked".
- No shortcuts: say what is proven, what is only read, what is guessed. Report in at most 20 lines, plain words: branch head, what works, what the game test must show and its exact command, open choices for the owner, what you are unsure of. A note in tasks/notes/<name>.md.

- NEVER `cmd //c "start ..."` or `start` in a .cmd file: Git Bash breaks the quotes and Windows puts an error window ("cannot find \\\\") on the owner's screen (12-28 17:24). Low priority = `nice -n 19 <program>`; long jobs = nowin.py.

- End ONLY a program you started, by the pid noted at its start ($!), after a look at its command line; never a pid picked from a list by name (12-28 17:47: a helper ended the live helper page that way). Never end owner_guard, owner_first, quiet_tests, other_game, a2mail, usage_watch, server.py.
- Every wait loop has an end and a voice (12-29: three silent waits cost the night 50 + 18 minutes): say every 5 minutes what it waits for with the number read (e.g. "free RAM 12.5, need 8"), give up with a clear line after a set time, and test the condition ONCE by hand before leaving it alone. Git Bash has no MemAvailable: read memory through python / PowerShell. Never a bare `wait`: wait for noted pids. Note the pid of every background loop you start.
