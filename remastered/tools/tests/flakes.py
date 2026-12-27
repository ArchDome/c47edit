"""Flake rate per test and machine, from the result ledger run_all.py appends to (test-results/history.jsonl).

python tests/flakes.py [name ...] [--last N] [--all] [--here]
  name     only tests whose name contains one of these
  --last N look at each test's last N results (default 20)
  --all    also list tests with no flakes / failures
  --here   only this checkout's ledger (default: every checkout of this repo - the main one and its worktrees -
           whose tools/test-results/history.jsonl exists, so helper sessions' runs count too)

A result is FLAKY when it failed and then passed when re-run alone (run_all marks it). Flake rate = FLAKY / runs.
Prints per test: runs, PASS / FLAKY / FAIL / FAIL(log) / NORUN counts, the flake rate split by the machine the first
run was on (pc / laptop), the last result, and for quarantined tests (tests/QUARANTINE.txt) whether they can leave
(the last 20 results all clean PASS). Warns when a test is over 10 % flaky and not quarantined, and when the quarantine
list is over its budget (4). exit 0 always (a report).
"""
import json, os, subprocess, sys
from collections import defaultdict
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, HERE)
LEAVE_AFTER = 20; ENTER_RATE = 0.10; BUDGET = 4

def ledgers():
    own = os.path.join(TOOLS, "test-results", "history.jsonl")
    if "--here" in sys.argv: return [own]
    out = [own]
    try:
        r = subprocess.run(["git", "worktree", "list", "--porcelain"], cwd=TOOLS, capture_output=True, text=True)
        for l in r.stdout.splitlines():
            if l.startswith("worktree "):
                p = os.path.join(l[9:].strip(), "tools", "test-results", "history.jsonl")
                if os.path.normcase(os.path.abspath(p)) not in [os.path.normcase(os.path.abspath(x)) for x in out]: out.append(p)
    except OSError: pass
    return [p for p in out if os.path.exists(p)]

def load():
    rows = []
    for p in ledgers():
        for l in open(p, encoding="utf-8"):
            try: rows.append(json.loads(l))
            except ValueError: pass
    rows.sort(key=lambda r: r.get("date", ""))
    return rows

def main():
    args = sys.argv[1:]
    n = int(args[args.index("--last") + 1]) if "--last" in args else LEAVE_AFTER
    names = [a.lower() for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] != "--last")]
    import run_all
    q = run_all.quarantined()
    by = defaultdict(list)
    for r in load():
        t = r.get("test", "?")
        if names and not any(x in t.lower() for x in names): continue
        by[t].append(r)
    if not by:
        print("no results in %s" % (", ".join(ledgers()) or "test-results/history.jsonl (none yet)")); return
    print("%-40s %4s %4s %5s %4s %5s %5s  %-14s %-9s %s" % ("test (last %d each)" % n, "runs", "PASS", "FLAKY", "FAIL",
                                                           "LOG", "NORUN", "flaky pc/lapt", "last", "note"))
    warn = []; shown = 0
    for t in sorted(by):
        rs = by[t][-n:]
        c = defaultdict(int)
        for r in rs: c[r["st"]] += 1
        logf = sum(1 for r in rs if r["st"] == "FAIL" and r.get("log_fail"))
        per = {}
        for m in ("pc", "laptop"):
            mr = [r for r in rs if r.get("machine") == m]
            per[m] = "%d/%d" % (sum(r["st"] == "FLAKY" for r in mr), len(mr)) if mr else "-"
        rate = c["FLAKY"] / len(rs)
        base = t.split(" ")[0].lower()
        note = ""
        if base in q:
            clean = len(by[t]) >= LEAVE_AFTER and all(r["st"] == "PASS" for r in by[t][-LEAVE_AFTER:])
            note = "QUARANTINED, " + ("can leave (%d clean in a row)" % LEAVE_AFTER if clean else "stays")
        elif rate > ENTER_RATE and len(rs) >= 5:
            note = "over %d %% flaky: quarantine + fix card" % (100 * ENTER_RATE); warn.append(t)
        if not ("--all" in args or c["FLAKY"] or c["FAIL"] or c["NORUN"] or note): continue
        shown += 1
        print("%-40s %4d %4d %5d %4d %5d %5d  %-14s %-9s %s" % (t[:40], len(rs), c["PASS"], c["FLAKY"], c["FAIL"] - logf, logf,
                                                              c["NORUN"], "%s %s" % (per["pc"], per["laptop"]), rs[-1]["st"], note))
    total = sum(len(v[-n:]) for v in by.values()); fl = sum(r["st"] == "FLAKY" for v in by.values() for r in v[-n:])
    print("%d tests, %d results, %d flaky (%.1f %%); %d shown%s" % (len(by), total, fl, 100.0 * fl / max(1, total), shown,
                                                                   "" if "--all" in args else " (--all for every test)"))
    if len(q) > BUDGET: print("quarantine over budget: %d tests (max %d) - next session fixes flakes first" % (len(q), BUDGET))
    if warn: print("over %d %% flaky, not quarantined: %s" % (100 * ENTER_RATE, ", ".join(warn)))

if __name__ == "__main__":
    main()
