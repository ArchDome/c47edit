# q10-worktree-hygiene (c47-work-shift, 2026-12-23 02:47)

Newest first.

## Done
- New `tools/worktree_hygiene.py` (read only: deletes, moves, prunes nothing). Writes
  `tasks/notes/worktree-hygiene.md`; `--check` exits 1 unless the report lists every worktree that is merged into main
  and clean right now, each with a size, plus the old-logs section. No arguments other than `--check`.
- Report at 02:5x on 12-23: 138 registered worktrees (main not counted). Merged + clean 32 (20.1 GB). Merged with local
  changes 75 (~83 GB), of them 55 (~66 GB) only the rebuilt `mod/assets/dsoal/c47load.dll` / `mod/assets/plugins/`.
  Not merged 31 (~22 GB). 98 folders in C47-wt are not worktrees (864 MB; mostly `a2-*` empties and `_*scratch`).
  519 *.log files in C47-wt older than 14 days, only 1.9 MB in all (not worth the bother).
- Sizes skip junctions (worktree_setup links GOG FRESH, mod/handmade, the audio tool into every worktree).

## Findings worth a decision (owner / coordinator)
- Disk: ~86 GB sits in merged worktrees whose only difference from git is build output. That is the cleanup that matters;
  old logs do not.
- `mod/assets/dsoal/c47load.dll` is tracked AND rebuilt by every worktree's setup, so nearly every worktree reads as
  dirty. Untracking it (or building it to an ignored path) would make "clean" mean clean again.
- Several "merged" worktrees are live sessions with uncommitted work (keyhole, c5-swat, sw-jungle, head-pitch,
  sw-rating): the report marks last commits under 24 h as "may be in use". Removing by "merged" alone would lose work.

## Proof
- Before: `python tools/worktree_hygiene.py --check` -> "FAIL: no report", exit 1.
- After: write, then `--check` -> "merged+clean now: 32, listed with a size: 32, missing: 0 ... PASS", exit 0.
- Sabotage: deleted the first merged+clean row from the report -> `--check` "missing: 1 ... FAIL", exit 1;
  regenerated -> PASS.

## Open
- Numbers change as sessions merge; re-run the tool for a current list (the weekly retro can call it).
