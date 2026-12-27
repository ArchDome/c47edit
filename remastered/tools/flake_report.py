"""Game-free flake and failure report from history.jsonl (plus optional row logs).

Usage:
  python tools/flake_report.py [path/to/history.jsonl] [--top 20]
  python tools/flake_report.py --selftest
"""
import collections, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
C47 = os.path.dirname(HERE)
DEFAULT_HISTORY = os.path.join(C47, "comms", "data", "history.jsonl")


def load_rows(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def summarize(rows):
    """Aggregate per-test and per-machine pass/flaky/fail counts from history.jsonl rows."""
    per = collections.defaultdict(lambda: {
        "pass": 0, "flaky": 0, "fail": 0, "norun": 0,
        "pc_pass": 0, "pc_flaky": 0, "pc_fail": 0,
        "lap_pass": 0, "lap_flaky": 0, "lap_fail": 0,
        "full_bad": 0, "partial_bad": 0, "unretried_fail": 0,
    })
    totals = collections.Counter()
    for r in rows:
        t = r["test"]
        st = r["st"]
        m = r.get("machine", "")
        w = r.get("where", "")
        d = per[t]
        totals[(w, st)] += 1
        if st == "PASS":
            d["pass"] += 1
            if m == "pc": d["pc_pass"] += 1
            elif m == "laptop": d["lap_pass"] += 1
        elif st == "FLAKY":
            d["flaky"] += 1
            if w.startswith("laptop"): d["lap_flaky"] += 1
            else: d["pc_flaky"] += 1
            if r.get("partial"): d["partial_bad"] += 1
            else: d["full_bad"] += 1
        elif st == "FAIL":
            d["fail"] += 1
            if w.startswith("laptop"): d["lap_fail"] += 1
            else: d["pc_fail"] += 1
            if w in ("laptop", "pc"): d["unretried_fail"] += 1
            if r.get("partial"): d["partial_bad"] += 1
            else: d["full_bad"] += 1
        elif st == "NORUN":
            d["norun"] += 1
    return dict(per), dict(totals)


def classify(d):
    """Short pattern tag from a test's aggregated counts."""
    lap_bad = d["lap_fail"] + d["lap_flaky"]
    pc_bad = d["pc_fail"] + d["pc_flaky"]
    if lap_bad > 0 and pc_bad == 0:
        return "laptop-only"
    if d["full_bad"] > 0 and d["partial_bad"] == 0:
        return "full-run-only"
    if d["flaky"] > 0 and d["fail"] == 0:
        return "pure-flake"
    if d["fail"] > 0 and d["flaky"] == 0:
        return "hard-fail"
    return "mixed"


def format_report(per, totals, top=20):
    lines = ["=== Overall by (where, status) ==="]
    for (w, st), n in sorted(totals.items()):
        lines.append("  %-12s %-6s %4d" % (w, st, n))
    ranked = sorted(
        ((d["fail"] + d["flaky"], d["flaky"], d["fail"], -d["pass"], t, d)
         for t, d in per.items() if d["fail"] + d["flaky"] > 0),
        reverse=True,
    )
    lines.append("\n=== Top %d failing/flaky tests (of %d with any bad row / %d total) ===" % (
        min(top, len(ranked)), len(ranked), len(per)))
    lines.append("%-32s %4s %4s %4s %5s  %s" % ("test", "FAIL", "FLAK", "PASS", "rate", "pattern (pc/lap, full/part)"))
    for tot, fk, fl, _, t, d in ranked[:top]:
        n = d["pass"] + d["fail"] + d["flaky"]
        rate = 100.0 * tot / n if n else 0.0
        tag = classify(d)
        detail = "%s (pc:%dF/%df lap:%dF/%df full:%d part:%d)" % (
            tag, d["pc_fail"], d["pc_flaky"], d["lap_fail"], d["lap_flaky"], d["full_bad"], d["partial_bad"])
        lines.append("%-32s %4d %4d %4d %4.0f%%  %s" % (t, fl, fk, d["pass"], rate, detail))
    return "\n".join(lines)


def selftest():
    sample = [
        {"test": "test_a", "st": "PASS", "machine": "pc", "where": "pc", "partial": False},
        {"test": "test_a", "st": "FLAKY", "machine": "laptop", "where": "laptop>pc", "partial": False},
        {"test": "test_b", "st": "FAIL", "machine": "pc", "where": "pc>pc", "partial": True},
        {"test": "test_c", "st": "FAIL", "machine": "laptop", "where": "laptop", "partial": False},
    ]
    per, totals = summarize(sample)
    assert per["test_a"]["lap_flaky"] == 1 and classify(per["test_a"]) == "laptop-only"
    assert per["test_b"]["pc_fail"] == 1 and classify(per["test_b"]) == "hard-fail"
    assert per["test_c"]["unretried_fail"] == 1 and classify(per["test_c"]) == "laptop-only"
    out = format_report(per, totals, top=5)
    assert "test_a" in out and "test_b" in out and "test_c" in out
    print("selftest: PASS")


def main():
    if "--selftest" in sys.argv:
        selftest(); return
    args = []
    top = 20
    it = iter(sys.argv[1:])
    for a in it:
        if a == "--top":
            top = int(next(it, "20"))
        elif not a.startswith("-"):
            args.append(a)
    path = args[0] if args else DEFAULT_HISTORY
    if not os.path.exists(path):
        sys.exit("not found: %s" % path)
    per, totals = summarize(load_rows(path))
    print(format_report(per, totals, top=top))


if __name__ == "__main__":
    main()
