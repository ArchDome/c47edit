# Keeping the workspace tidy (owner asked for a protocol, 2026-12-27)

## When a work folder counts as finished
ALL of this is true:
1. its commit is inside `next` (the joined version);
2. nothing unsaved is in it (only mod/assets/dsoal/c47load.dll may differ);
3. nothing in it changed for 24 hours;
4. it is on no keep list and no helper says it is still needed (ask account 3 first).

## How it goes (tools/scratch/tidy.py; the old clear_worktrees.py --go is switched off)
1. `tidy.py list` only looks. It prints what could go, what stays and why, and a plan id.
2. Show the owner the number of folders and the GB. Ask.
3. After the owner's yes to THAT list: `tidy.py hold <plan id>`. A list is good for one day. No scheduled run uses `hold`.
4. Each folder is checked again, then copied WHOLE (also builds, logs, caches) to F:/C47-overflow/holding, and every file is compared.
   It is taken away from J: only if nothing changed meanwhile and no program uses it. Any doubt or error = it stays.
5. `tidy.py restore <name>` brings it back exactly as it was, links included.
6. The holding area is never emptied by a tool. After 30 days: show the owner its size and ask.
Also staying: unfinished merges, edits hidden from git, other projects inside, folders another folder links into, locked ones.
Test: `python tools/scratch/tidy_test.py <scratch folder>` (dummy project, 10 s). Must say ALL PASS after every change to tidy.py.
STATUS: waiting for the owner's approval. Do not run `hold` on real folders before that.
The first clearing (12-27, 193 folders) used the older way: only pictures, clips, sounds and notes were kept, no builds or caches.

## Where things go
- J: work in progress. F:/C47-overflow: saved pictures, old test installs and dumps, never sources.
- Under 100 GB free on J: tell the owner. Under 60 GB: no new work folder. Under 25 GB: builds stop.
- Reuse a finished folder of your own before making a new one.

## Never without the owner's own yes
Folders with unsaved work or outside `next`; playtests, saves, backups, the clean game folders; anything that is not this project.
Each is shown as a list with sizes first.
