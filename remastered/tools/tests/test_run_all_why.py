"""Unit test, no game (<1 s): run_all.why() picks the line that says why a test failed, for history.jsonl "why"
(flake audit 12-23: the summary's last line is mostly a bare "FAIL"). Samples are real failure outputs, shortened."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_all as R

CASES = [
    ("FAIL", ["text pixels: left column 8875", "page opens                     ok", "rebind on the page             FAIL",
              "alive                          ok", "FAIL"], "rebind on the page             FAIL"),
    ("FAIL", ["mission not up after 90 s", "Traceback (most recent call last):", '  File "x.py", line 3',
              "OSError: read failed at 1d10d0 (VirtualQueryEx failed; read error 299)"],
     "OSError: read failed at 1d10d0 (VirtualQueryEx failed; read error 299)"),
    ("FAIL", ["headless: still waiting for the slot gate (840 s; another session's game holds it)", "",
              "TIMEOUT after 900 s (hung test ended; 0 s of it queued for game slots)"],
     "TIMEOUT after 900 s (hung test ended; 0 s of it queued for game slots)"),
    ("FLAKY", ["stops judged 129", "BAD stops: [(3, 30, 28)]", "FAIL", "(failed on the laptop, passed alone here: FAIL)"],
     "BAD stops: [(3, 30, 28)]"),
    ("NORUN", ["SKIP: opt-in", "(exit 0 but it did not test anything here: SKIP: opt-in)"],
     "(exit 0 but it did not test anything here: SKIP: opt-in)"),
    ("FAIL", ["something odd", "FAIL"], "FAIL"),                                  # nothing better: the last line
    ("FAIL", [], ""),
]

def main():
    ok = True
    for st, out, want in CASES:
        got = R.why(st, out); good = got == want; ok &= good
        print("%-4s %-5s %s" % ("ok" if good else "FAIL", st, got if good else "%r, wanted %r" % (got, want)))
    long = R.why("FAIL", ["x" * 500 + " FAIL"]); ok &= len(long) == 200
    print("%-4s capped at 200 chars (%d)" % ("ok" if len(long) == 200 else "FAIL", len(long)))
    print("PASS" if ok else "FAIL"); return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
