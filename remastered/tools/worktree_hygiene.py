"""Worktree hygiene report (Q10, 2026-12-23). READ ONLY: it deletes, moves and prunes nothing.

    python tools/worktree_hygiene.py            write tasks/notes/worktree-hygiene.md (in this checkout)
    python tools/worktree_hygiene.py --check    exit 1 unless that report lists every worktree that is merged
                                                into main and clean right now, with a size, and has the
                                                old-logs section

What it lists:
  - every registered git worktree (git worktree list --porcelain; the main checkout is skipped): branch, merged
    into main or not (git merge-base --is-ancestor <tip> main), clean or not (git status --porcelain, untracked
    files count as dirty), size on disk, last commit date;
  - folders in C47-wt that are not registered worktrees (left over after a remove, or never one);
  - *.log files older than 14 days anywhere in C47-wt.
Sizes are apparent sizes (sum of file lengths). Junctions are NOT followed: worktree_setup.py links the clean GOG
install, mod/handmade and the audio tool into every worktree, and counting them would add the GOG install to each.
A branch with no commits of its own (reflog = only "Created from") is merged by definition; it is marked "no own
commits" so nobody mistakes it for finished work.
"""
import os, sys, subprocess, time, re

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))     # this checkout
REPORT = os.path.join(HERE, "tasks", "notes", "worktree-hygiene.md")
OLD_DAYS = 14
REPARSE = 0x400                                                     # FILE_ATTRIBUTE_REPARSE_POINT
# Files that worktree_setup.py / build_plugins.py rewrite in every worktree (c47load.dll is tracked and rebuilt, the
# plugins folder is the build's output). A worktree whose only changes are these is not clean by git, but holds no
# work of its own: the report marks it "build output only" (12-23: 70+ of the merged worktrees were just this).
BUILD_OUTPUTS = ("mod/assets/dsoal/c47load.dll", "mod/assets/plugins/")


def git(*args, cwd=HERE, check=False):
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if check and r.returncode: raise RuntimeError("git %s: %s" % (" ".join(args), r.stderr.strip()))
    return r


def main_checkout():
    common = git("rev-parse", "--path-format=absolute", "--git-common-dir", check=True).stdout.strip()
    return os.path.normpath(os.path.dirname(os.path.normpath(common)))


def norm(p): return os.path.normcase(os.path.normpath(p))


def worktrees():
    """Registered worktrees except the main checkout: dicts path, head, branch (or None), locked, prunable."""
    out, cur = [], None
    for line in git("worktree", "list", "--porcelain", check=True).stdout.splitlines():
        if line.startswith("worktree "):
            cur = {"path": os.path.normpath(line[9:]), "head": "", "branch": None, "locked": False, "prunable": False}
            out.append(cur)
        elif cur is None: continue
        elif line.startswith("HEAD "): cur["head"] = line[5:]
        elif line.startswith("branch "): cur["branch"] = line[7:].replace("refs/heads/", "", 1)
        elif line.startswith("locked"): cur["locked"] = True
        elif line.startswith("prunable"): cur["prunable"] = True
    main = norm(main_checkout())
    return [w for w in out if norm(w["path"]) != main]


def walk(root, logs_before=None, logs=None):
    """Apparent size of root without following junctions/symlinks; optionally collect old *.log files."""
    total, stack = 0, [root]
    while stack:
        d = stack.pop()
        try: it = os.scandir(d)
        except OSError: continue
        with it:
            for e in it:
                try: st = e.stat(follow_symlinks=False)
                except OSError: continue
                if getattr(st, "st_file_attributes", 0) & REPARSE or e.is_symlink(): continue
                if e.is_dir(follow_symlinks=False): stack.append(e.path); continue
                total += st.st_size
                if logs is not None and e.name.lower().endswith(".log") and st.st_mtime < logs_before:
                    logs.append((e.path, st.st_size, st.st_mtime))
    return total


def mb(n): return "%.1f MB" % (n / 1048576) if n < 1024 ** 3 else "%.2f GB" % (n / 1024 ** 3)


def state(w):
    """Fill merged / clean / own_commits / last commit date for one worktree."""
    tip = w["head"]
    w["merged"] = bool(tip) and git("merge-base", "--is-ancestor", tip, "main").returncode == 0
    w["own"] = True
    if w["branch"] and w["merged"]:
        rl = git("reflog", "show", "--format=%gs", "refs/heads/" + w["branch"]).stdout.splitlines()
        w["own"] = not (len(rl) <= 1 or all(s.startswith("branch: Created from") or s.startswith("reset:") for s in rl))
    w["date"] = git("log", "-1", "--format=%cd", "--date=format:%Y-%m-%d %H:%M", tip).stdout.strip() if tip else "?"
    ct = git("log", "-1", "--format=%ct", tip).stdout.strip() if tip else ""
    # a session that just got merged often keeps working in its worktree: recent = maybe still in use
    w["recent"] = ct.isdigit() and time.time() - int(ct) < 24 * 3600
    if w["prunable"] or not os.path.isdir(w["path"]):
        w["clean"], w["dirty"] = None, "folder missing"
        return w
    st = git("status", "--porcelain", cwd=w["path"])
    if st.returncode: w["clean"], w["dirty"] = None, "git status failed"
    else:
        lines = st.stdout.splitlines()
        unt = sum(1 for l in lines if l.startswith("??"))
        paths = [l[3:].strip().strip('"') for l in lines]
        w["clean"] = not lines
        w["build_only"] = bool(lines) and all(p.startswith(BUILD_OUTPUTS) for p in paths)
        w["dirty"] = "" if not lines else "%d changed, %d untracked: %s%s" % (
            len(lines) - unt, unt, ", ".join(paths[:3]), ", ..." if len(paths) > 3 else "")
    return w


def write():
    t0 = time.time()
    main = main_checkout()
    wt_root = os.path.join(os.path.dirname(main), "C47-wt")
    ws = [state(w) for w in worktrees()]
    for w in ws: w["size"] = walk(w["path"]) if os.path.isdir(w["path"]) else 0
    registered = {norm(w["path"]) for w in ws}
    loose = []                                                      # C47-wt folders that are not worktrees
    for e in sorted(os.scandir(wt_root), key=lambda e: e.name.lower()):
        if e.is_dir(follow_symlinks=False) and norm(e.path) not in registered:
            loose.append((e.name, walk(e.path), os.path.exists(os.path.join(e.path, ".git"))))
    logs, cutoff = [], time.time() - OLD_DAYS * 86400
    wt_total = walk(wt_root, cutoff, logs)
    logs.sort(key=lambda x: x[2])

    merged_clean = sorted([w for w in ws if w["merged"] and w["clean"]], key=lambda w: -w["size"])
    merged_dirty = sorted([w for w in ws if w["merged"] and w["clean"] is False], key=lambda w: -w["size"])
    missing = [w for w in ws if w["clean"] is None]
    open_ = sorted([w for w in ws if not w["merged"]], key=lambda w: w["date"], reverse=True)
    rel = lambda p: os.path.relpath(p, os.path.dirname(main)).replace("\\", "/")
    L = ["# Worktree hygiene (Q10)", "",
         "Written by `python tools/worktree_hygiene.py` on %s (took %d s). REPORT ONLY: nothing was deleted, moved"
         " or pruned. Sizes are apparent sizes without the junctions worktree_setup.py makes (GOG FRESH, mod/handmade,"
         " the audio tool). Paths are relative to J:\\GameDev." % (time.strftime("%Y-%m-%d %H:%M"), time.time() - t0), "",
         "## Summary", "",
         "- Registered worktrees (main checkout not counted): %d" % len(ws),
         "- Merged into main and clean: **%d**, %s" % (len(merged_clean), mb(sum(w["size"] for w in merged_clean))),
         "  (of them with no commits of their own: %d)" % sum(1 for w in merged_clean if not w["own"]),
         "- Merged but with local changes: %d, %s" % (len(merged_dirty), mb(sum(w["size"] for w in merged_dirty))),
         "  (of them only rebuilt build outputs, %s: %d, %s)" % (" / ".join(BUILD_OUTPUTS),
             sum(1 for w in merged_dirty if w["build_only"]), mb(sum(w["size"] for w in merged_dirty if w["build_only"]))),
         "- Not merged: %d, %s" % (len(open_), mb(sum(w["size"] for w in open_))),
         "- Registered but folder missing / status failed: %d" % len(missing),
         "- Folders in C47-wt that are not registered worktrees: %d, %s" % (len(loose), mb(sum(s for _, s, _ in loose))),
         "- *.log files in C47-wt older than %d days: %d, %s" % (OLD_DAYS, len(logs), mb(sum(s for _, s, _ in logs))),
         "- C47-wt in all: %s" % mb(wt_total), "",
         "Removing a merged + clean worktree would be `git worktree remove <path>` then `git branch -d <branch>`"
         " (owner / coordinator decision; the weekly retro reports, it does not remove).", "",
         "## Merged into main and clean (biggest first)", "",
         "| Worktree | Branch | Last commit | Size | Note |", "|---|---|---|---|---|"]
    for w in merged_clean:
        note = ("no own commits" if not w["own"] else "") + (" locked" if w["locked"] else "") + (
            " commit < 24 h ago: may still be in use" if w["recent"] else "")
        L.append("| %s | %s | %s | %s | %s |" % (rel(w["path"]), w["branch"] or "(detached " + w["head"][:8] + ")",
                                                w["date"], mb(w["size"]), note.strip()))
    L += ["", "## Merged but not clean (look before removing)", "",
          "\"build output only\" = the only changes are files the build rewrites (%s); no work of its own." %
          " / ".join(BUILD_OUTPUTS), "",
          "| Worktree | Branch | Last commit | Size | Local changes |", "|---|---|---|---|---|"]
    for w in sorted(merged_dirty, key=lambda w: (not w["build_only"], -w["size"])):
        L.append("| %s | %s | %s | %s | %s%s |" % (rel(w["path"]), w["branch"] or "(detached " + w["head"][:8] + ")",
                 w["date"] + (" (< 24 h: may be in use)" if w["recent"] else ""), mb(w["size"]),
                 "**build output only** - " if w["build_only"] else "", w["dirty"]))
    L += ["", "## Registered but folder missing or unreadable", ""]
    L += ["- %s (%s) %s" % (rel(w["path"]), w["branch"] or "detached", w["dirty"]) for w in missing] or ["(none)"]
    L += ["", "## Not merged (newest first)", "",
          "| Worktree | Branch | Last commit | Size | Clean |", "|---|---|---|---|---|"]
    for w in open_:
        L.append("| %s | %s | %s | %s | %s |" % (rel(w["path"]), w["branch"] or "(detached " + w["head"][:8] + ")",
                                                w["date"], mb(w["size"]), "yes" if w["clean"] else (w["dirty"] or "?")))
    L += ["", "## C47-wt folders that are not registered worktrees", "",
          "| Folder | Size | Has .git |", "|---|---|---|"]
    L += ["| %s | %s | %s |" % (n, mb(s), "yes" if g else "no") for n, s, g in loose]
    L += ["", "## *.log files in C47-wt older than %d days (oldest first)" % OLD_DAYS, "",
          "| File | Modified | Size |", "|---|---|---|"]
    L += ["| %s | %s | %s |" % (rel(p), time.strftime("%Y-%m-%d", time.localtime(m)), mb(s)) for p, s, m in logs]
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    with open(REPORT, "w", encoding="utf-8", newline="\n") as f: f.write("\n".join(L) + "\n")
    print("wrote %s: %d merged+clean (%s), %d merged dirty, %d not merged, %d loose folders, %d old logs (%s)" % (
        REPORT, len(merged_clean), mb(sum(w["size"] for w in merged_clean)), len(merged_dirty), len(open_),
        len(loose), len(logs), mb(sum(s for _, s, _ in logs))))


def check():
    """The report must list every worktree that is merged + clean NOW, each with a size, plus the old-logs section."""
    if not os.path.exists(REPORT): print("FAIL: no report at", REPORT); return 1
    text = open(REPORT, encoding="utf-8").read()
    sec = text.split("## Merged into main and clean", 1)
    if len(sec) < 2: print("FAIL: no merged+clean section"); return 1
    body = sec[1].split("\n## ", 1)[0]
    rows = {}
    for line in body.splitlines():
        m = re.match(r"\| ([^|]+) \| [^|]+ \| [^|]+ \| ([0-9.]+ [MG]B) \|", line)
        if m: rows[m.group(1).strip()] = m.group(2)
    main = main_checkout()
    rel = lambda p: os.path.relpath(p, os.path.dirname(main)).replace("\\", "/")
    want = [rel(w["path"]) for w in map(state, worktrees()) if w["merged"] and w["clean"]]
    # this checkout gets a commit after the report is written: it then counts as not merged, which is fine
    miss = [p for p in want if p not in rows]
    ok_logs = "older than %d days" % OLD_DAYS in text and "| File | Modified | Size |" in text
    print("merged+clean now: %d, listed with a size: %d, missing: %d, old-logs section: %s" % (
        len(want), len(want) - len(miss), len(miss), ok_logs))
    for p in miss[:20]: print("  missing:", p)
    if miss or not ok_logs or not want and not rows: print("FAIL"); return 1
    print("PASS"); return 0


if __name__ == "__main__":
    sys.exit(check() if "--check" in sys.argv[1:] else write())
