"""Compare two full-run result files (run_all output) and say what changed.

    python tests/nightly_diff.py <baseline.txt> <new.txt>

Prints a short markdown report: new failures, fixed tests, still failing, new flaky, tests that vanished.
Exit 1 when there is a new failure (a test that failed or was cut now but passed, was flaky or did not exist
in the baseline), else 0. The known-fail list may only shrink: a new failure is never "known".
Game-free; used by the nightly routine (tasks/ROUTINES.md).
"""
import re, sys

# group 3 = the test's own arguments (e.g. "--levels C1_4"): one file can run as several rows, and each is its own
# result (12-22: playthrough_messy C1_4 FAIL was hidden behind the C5_1 PASS row of the same file)
ROW = re.compile(r"^(PASS|FAIL(?:\(log\))?|FLAKY|CUT|SKIP|NORUN|KNOWN)\s.*?(tests[\\/][\w.]+\.py)([^|]*)")
BAD = ("FAIL", "CUT")


def rows(path):
    out = {}
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            m = ROW.match(line)
            if m:
                name = m.group(2).replace("\\", "/").split("/")[-1][:-3]
                args = " ".join(m.group(3).split())
                if args: name += " " + args
                out[name] = (m.group(1).split("(")[0], line.split("| ", 1)[-1].strip()[:160])
    return out


def main(argv):
    if len(argv) != 3:
        print(__doc__); return 2
    base, new = rows(argv[1]), rows(argv[2])
    for path, r in ((argv[1], base), (argv[2], new)):
        if r and not any(s == "PASS" for s, _ in r.values()):    # run_all prints only non-PASS rows to the console:
            print("%s has no PASS rows - it is the console copy, not the full result file; use the copy of "
                  "test-results/last_run.txt taken right after the run" % path)
            return 2
    new_fail = sorted(t for t, (s, _) in new.items() if s in BAD and base.get(t, ("",))[0] not in BAD)
    fixed = sorted(t for t, (s, _) in new.items() if s == "PASS" and base.get(t, ("",))[0] in BAD)
    still = sorted(t for t, (s, _) in new.items() if s in BAD and base.get(t, ("",))[0] in BAD)
    flaky = sorted(t for t, (s, _) in new.items() if s == "FLAKY" and base.get(t, ("",))[0] != "FLAKY")
    gone = sorted(t for t in base if t not in new)
    print("# Full run vs baseline\n\nbaseline: %s\nnew: %s\n" % (argv[1], argv[2]))
    for title, names in (("New failures", new_fail), ("Fixed", fixed), ("Still failing", still),
                         ("Newly flaky", flaky), ("Missing from the new run", gone)):
        print("## %s (%d)" % (title, len(names)))
        for t in names:
            print("- %s: %s" % (t, new.get(t, base.get(t))[1]))
        print()
    return 1 if new_fail else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
