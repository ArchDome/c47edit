id: c47-nightly-qa | schedule: 15 1 * * * (daily 01:15) | title: C47 nightly QA

C47 nightly QA routine. You run unattended on the owner's PC, in J:\GameDev\C47 (the Hitman: Codename 47 mod). Read AGENTS.md and tasks/ROUTINES.md first and follow them. Use the Bash tool for the commands below.

Why this exists: the full headless test suite (about 410 tests, about 3 hours) is the project's main safety net. The owner trusts that the list of known failures only shrinks. Your job is to run it once a day and say clearly and briefly what changed, with evidence.

Let D be today's date as YYYYMMDD and N = tools/test-results/nightly_D.txt.

1. Clock and duplicates.
   - If N exists, or a python process with run_all.py in its command line is running (PowerShell: Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object CommandLine -match 'run_all'), do not start another run. Wait for N to contain a line with "passed in" (check every 5 minutes, at most until 07:00), then go to step 4.
   - If the local time is after 05:30 and no run exists for today, do not start one: a catch-up run after the PC slept would collide with daytime work. Append a PROGRESS entry "skipped: late start" and stop.
2. Lock, build and run: one script holds tools/test-results/ship.lock for the whole run, as a ship does (12-23: the old
   "60 minutes with no game running" gate never cleared because sessions kept testing, and the nightly was skipped).
   While the lock exists every other session's game test waits (headless.py). From J:\GameDev\C47, in the background
   (run_in_background), and wait for its completion notice:
     python tools/nightly_run.py D > tools/test-results/nightly_run_D.log 2>&1
   It takes the lock (a live ship holds it -> skip), waits at most 15 minutes for games already running to end (it never
   ends one; after that it goes on beside test games, but skips if any other hitman.exe runs: the owner may be playing),
   builds the plugins and the mod (logs build_plugins_D.log, build_mod_D.log), runs tests/run_all.py into N with
   C47_SHIP_RUN=1 / C47_LOW_PRIO=1, and releases the lock in a finally block.
   - Exit 2 = skipped: append "skipped: " + the reason line from nightly_run_D.log to PROGRESS and stop.
   - Exit 3 = a build step failed: write the last 20 lines it printed into the review (step 4) and stop after step 5.
   - Exit 0: N holds the suite's result; go on.
   Never end a game you did not start, and never delete ship.lock yourself (the script removes only its own).
3. (Step 2 does the build and the run.)
4. Review.
   - B = the newest tools/test-results/baseline_*.txt. Run: python tests/nightly_diff.py <B> test-results/nightly_D.txt (from tools/). Exit 1 means new failures.
   - For each new failure (at most 6): read the tail of its output in the nightly file and test-results/last_run.txt, look at `git log --since=36.hours --oneline` for a likely cause, and if no game is running re-run it once alone (python tests/run_all.py <test_name> with the same env). Classify it: regression (name the likely commit), flaky (passed alone), or environment.
   - Qwen first look (a local model; the owner wants it used and scored): first write your own one-line verdict per new failure, then run: cd /j/AI/tools/lane && python nightly_first_look.py "J:/GameDev/C47/tools/test-results/nightly_D.txt". Compare its verdicts with yours and append a dated scoring line to J:\AI\tools\lane\QWEN_EVAL.md (agree / disagree counts, one example).
   - Write tasks/notes/nightly/D.md: first line "X of Y passed, N new failures, M fixed"; then the nightly_diff output; then your classification with evidence; then Qwen's agreement.
   - For each real regression, add a QUEUE item at the top of the Items list in tasks/QUEUE.md (format and rules are in that file; give a runnable "done when").
   - If there are 0 new failures and at least one fixed test, copy nightly_D.txt to tools/test-results/baseline_D.txt so the known-fail list shrinks. Never make a baseline from a run with new failures.
5. End. Append to tasks/PROGRESS.md: "## <date time>  c47-nightly-qa", Did / Evidence (the X of Y line and the review path) / Next.

Limits: finish by 08:00. Do not edit plugins, tests, tools or mod files; do not merge, push, ship, run make_playtest, or touch playtests/ or the GOG FRESH folder. Nothing on C:. Tests run on the hidden desktop through run_all; never open a visible window or touch the real mouse or keyboard. Keep your final message under 10 lines, outcome first.

Display note (owner 12-22): the owner turns the monitors off at night. Windows then sees the 1440p DisplayPort
screen as unplugged; only the 1080p vertical HDMI screen is attached. A display / resolution / window-placement test
that fails only in this run: suspect that first and compare with a daytime run before calling it a code bug.
