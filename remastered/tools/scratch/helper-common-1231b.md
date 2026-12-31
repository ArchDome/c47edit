# Shared rules for the helpers of the 12-31 16:26 shift (unattended; nobody answers questions)
Read first: AGENTS.md, tasks/DESIGN.md (skim), tools/scratch/build-wave-1225.md in the main checkout J:/GameDev/C47. They bind you.
- Your worktree is ready (installed and built, its plugins are b9-prep's). Do not run worktree_setup or build_mod unless your job cannot go on without it; then only with 4 GB free and
  no other build running.
- One game at a time, hidden and muted, C47_LOW_PRIO=1 C47_ALONE=0 C47_STEP_TIMEOUT=240. Start commands only through
  pythonw.exe of the Python in AppData/Local/Python/bin (first in PATH) J:/GameDev/C47/tools/scratch/nowin.py --log <file> --cwd <dir> -- <script.py args | queue.sh>  (no command windows).
- At most 4 test games on this PC over all sessions: with 4 hitman.exe running, wait. Account 3 tests in C47-wt/a3-keysrow: never touch its files or games. No game while a hitman.exe runs from
  playtests/. FactoryGameSteam-Win64-Shipping running = at most one test game over all sessions: wait.
- Stop only programs you started, by process id. Never edit the main checkout, playtests/, GOG FRESH. No uploads, no downloads, nothing on C:. A refused action: do not work around it, note it.
- Short commands, independent quick checks side by side, probes of about a minute; output to files, print verdicts or the last 40 lines. Do not overload the PC.
- Commit named files only, author and committer ArchDome <ArchDome@users.noreply.github.com>, never mod/assets/dsoal/c47load.dll; message ends with "Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>".
  In files write "the owner", never a name or a user path.
- Clips: 10 to 40 s, 1280x720, looked at by you on a contact sheet: the feature SEEN, whole figures, nothing in front. Walking and fights at game speed (real=True is only for pages / menus / the wheel;
  tasks/notes/film-speed.md). The script ends with SHOWN / NOT SHOWN judged from real numbers, and clip_check. A mod fault: write it down with evidence, do not patch it.
- Never loosen a check to get a PASS. Not proven = say so.
- End by 19:15 at the latest. Stuck 45 minutes on one route: write down what you tried, deliver the next smaller useful piece.
- Final report at most 20 lines: branch tip, evidence lines, clip path and length, what the frames show, not proven, faults.
- Start games ONLY through nowin.py as above: it waits while a build holds the lock. `python J:/GameDev/C47-wt/long-sleep/tools/test-results/a3pc.py --build-held` with exit 1 = a build waits: start nothing.
  If a playtest 046 is being built or played: no games, do reading and writing instead.
- Memory is short (about 6 GB free): one compile over all helpers at a time, cargo with -j2, look at free memory first; under 4 GB wait.
- In commits and files no path with a user folder in it (the online backup refuses itself otherwise).
