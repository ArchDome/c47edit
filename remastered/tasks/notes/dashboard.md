# Local dashboard (2026-12-02, owner inbox)

`python tools/dashboard/serve.py` then open <http://127.0.0.1:8047/> (`--port N`, `--root DIR` to point at another checkout; default = the main
checkout, found through the git common dir, so it works from any worktree). One static page (`tools/dashboard/index.html`) + a stdlib-only
server (`tools/dashboard/serve.py`). Test: `python tools/tests/test_dashboard.py` (static, 1 s).

Shows, refreshed every 5 s:
- **Ship / tests**: `tools/test-results/status.json` (written by `ship.py` and `tests/run_all.py` of the ship-speed branch via `shipstatus.py`): step
  and result, steps done, tests done / total (+ skipped), slots in use / slots, pass / flaky / fail, last result, running tests, and a
  `failures` list if the file has one. Before that branch is merged there is no file: the card says so.
- **Ship lock and log**: `tools/test-results/ship.lock` (pid + age; `scheduled_backup.py` skips while it exists) and the last 25 lines of the newest
  `*.log` in `tools/test-results`.
- **Worktrees**: the main checkout and every checkout in `J:\GameDev\C47-wt` with its branch (read from its HEAD file), last commit hash, time and subject.
- **Latest playtest**: the newest folder of `playtests/`.
- **Usage log**: the tail of `video/USAGE_LOG.md` when it exists.

## Cost: negligible
- The server binds 127.0.0.1 only, makes no outgoing connection, writes nothing, and serves only the page and `/api/state` (everything else is 404);
  all file text reaches the page through `textContent` (no HTML injection from logs).
- One refresh = reading `status.json` (a few hundred bytes), the tail (16 KB at most) of one log and of the usage log, two `os.listdir` calls and
  `os.path.getmtime` calls: about 1 ms. The git part (one `git log -1` per worktree, 22 of them now: about 0.6 s of CPU in total) is cached for 30 s,
  so it runs at most twice a minute however many pages are open; the branch name comes from the HEAD file, no process.
- The page stops polling while its browser tab is hidden (visibilitychange), so a forgotten tab costs nothing. No game, test, build or ship
  is started or touched; the status file is only read (the writer replaces it atomically, so a read never sees half a file).
- Memory: a few MB of Python; single-threaded `HTTPServer`.
