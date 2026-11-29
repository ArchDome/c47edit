"""Scratch: which of our files does backup_to_fork.py NOT send to GitHub (grouped by extension)?"""
import collections, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS)
import backup_to_fork as B
sent = set(B.collect())
SKIP = {"__pycache__", "test-results", "headless_runs", "target", ".git", "_tmp_install", "_downloads", "cache"}
miss = collections.defaultdict(list)
for top in ("tools", "plugins", "tasks", "mod"):
    for d, ds, fs in os.walk(os.path.join(B.C47, top)):
        ds[:] = [x for x in ds if x not in SKIP]
        for f in fs:
            p = os.path.join(d, f); rel = os.path.relpath(p, B.C47).replace("\\", "/")
            if rel not in sent:
                area = rel.split("/")[0] + "/" + (rel.split("/")[1] if rel.count("/") > 1 else "")
                miss[(area, os.path.splitext(f)[1].lower())].append((rel, os.path.getsize(p)))
for (area, ext), items in sorted(miss.items()):
    print("%-22s %-7s %5d files %8.1f MB  e.g. %s" % (area, ext, len(items), sum(s for _, s in items) / 1e6,
                                                   [r.split("/")[-1] for r, _ in items[:3]]))
print("sent to GitHub:", len(sent), "files")
