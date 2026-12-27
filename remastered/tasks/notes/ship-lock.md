# ship-lock (Q11: ship / scheduled backup lock race)

## 2026-12-22 - done on branch ship-lock (see git log for the hash)
Finding fixed: Antigravity review of `2b71824` (tasks/REVIEWS.md ~line 313): scheduled_backup.py checked ship.lock only
at start, so backup_to_fork could race a ship that started during backup_local; ship.py overwrote ship.lock blindly.

What changed
- New `tools/shiplock.py`: `acquire` (O_CREAT|O_EXCL), `release` (only if the file holds our pid), `state` /
  `live_pid`, `wait_free`, `pid_alive`. Stale = holder pid gone: Windows OpenProcess(QUERY_LIMITED) +
  GetExitCodeProcess + GetProcessTimes, by pid only (no tasklist, so no console flash under pythonw either).
  A pid whose process was created after the lock's mtime counts as reused = stale. A just-created lock with no pid
  text yet counts as live for 10 s. Stale takeover runs under `<lock>.takeover` so two takers can't delete each
  other's fresh lock.
- Lock file text is still just the pid (start time = file mtime): tools/dashboard/serve.py shows the text as "pid",
  headless.py / levelmap.py only test existence - all unchanged and compatible with an old-format lock.
- `ship.py main()`: acquire ship.lock or exit "another ship is running (pid N)"; then wait (max 30 min, poll 5 s)
  while `test-results/backup.lock` is live; release in finally. Rest of ship.py untouched.
- `scheduled_backup.py`: acquire backup.lock (skip if another backup holds it), check ship.lock before EACH step
  (log "skipped backup_to_fork.py: ship.py is running" when a ship started during backup_local), release in finally.
  Subprocess call moved into `run_cmd()` so the test can stub it. Old `alive()` (tasklist) removed.
- Protocol: each side takes its own lock before looking at the other's, so one always sees the other.

Evidence
- `python tools/tests/test_ship_lock.py`: 16/16 ok, ~1.5 s, no real ship/backup (ship.run and run_cmd stubbed,
  locks in tools/test-results/ship_lock_test_<pid>/, removed after).
- `python tools/tests/mutate.py ship_lock`: baseline PASS; env C47_SHIPLOCK_SABOTAGE=alive red (7/16);
  =release red (8/16) -> "proven".
- By hand: `pid_alive` made to always return False in shiplock.py -> 9 checks FAIL, exit 1; restored -> 16/16.
- lint_tests, lint_plugins, py_compile pass.

Unproven / open
- Not run for real (ship.py / scheduled_backup.py are never run by helpers): first real proof is the next
  coordinator ship + the next 2-hourly C47\Backup run (log line in tools/test-results/scheduled_backup.log).
- Not tested on the old code (its scheduled_backup has no stub point, so running the test there would really back up).
- Follow-up (not mine): headless.py and levelmap.py treat any existing ship.lock as a running ship, even a stale
  one left by a crashed ship; they could use `shiplock.live_pid`.
- Merge note: a ship already running when this lands holds an old-format lock, which the new code reads fine.
