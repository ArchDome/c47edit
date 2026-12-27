"""Linux lanes in run_all (tools/lanes.py). No game runs, no WSL: a fake lane answers for the tests.

Checks run_all.LinuxLanes: a PASS in a lane is a result; a fail, a crash, a skipped test, a pass whose log contradicts it
and a lane held by another program are all handed back to Windows (no result row, never offered to a lane again); a
parallel job waits while RUN_ALONE tests want the lanes; every lane is free again afterwards. And lanes.lin / ok_tests.
"""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import lanes, run_all

class Fake:
    Busy = lanes.Busy
    def __init__(self, answers): self.answers = answers; self.ran = []
    def ok_tests(self): return {c for c in self.answers}
    def run_test(self, cmd, timeout, lane):
        self.ran.append(cmd[0]); a = self.answers[cmd[0]]
        if isinstance(a, Exception): raise a
        return a

def main():
    t = lambda n: os.path.join("tests", "test_zz_%s.py" % n)
    ans = {t("pass"): (0, "numbers\nPASS"), t("fail"): (1, "FAIL"), t("crash"): (3, "CRASHLOG: gone"), t("skip"): (0, "SKIP: opt-in"),
           t("log"): (0, "Traceback (most recent call last)\nPASS"), t("busy"): lanes.Busy("taken"), t("broken"): OSError("no wsl")}
    fake = Fake(ans); L = run_all.LinuxLanes(fake, ["1", "2"]); L.mod_locked = lambda: False
    res = {}; rows = {c: L.try_job([c], lambda: None) for c in ans}
    row = rows[t("pass")]
    res["a pass in a lane is a result"] = bool(row) and row[1] == 0 and row[4] == "linux"
    res["everything else goes to Windows"] = all(rows[c] is None for c in ans if c != t("pass"))
    n = len(fake.ran); again = [L.try_job([c], lambda: None) for c in ans if c != t("pass")]
    res["never offered to a lane again"] = again == [None] * 6 and len(fake.ran) == n
    res["handed back with the reason"] = len(L.back) == 6
    res["not on the list: not run"] = L.try_job([t("other")], lambda: None) is None and len(fake.ran) == n
    L.alone_left = lambda: True
    res["RUN_ALONE tests come first"] = L.try_job([t("pass")], lambda: None) is None and len(fake.ran) == n
    res["both lanes free afterwards"] = sorted(L.free) == ["1", "2"]
    res["Windows path to Linux path"] = lanes.lin("J:\\GameDev\\C47\\tools") == "/mnt/j/GameDev/C47/tools"
    keep = lanes.OK_LIST
    fd, p = tempfile.mkstemp(dir=os.path.join(TOOLS, "test-results") if os.path.isdir(os.path.join(TOOLS, "test-results")) else None); os.close(fd)
    try:
        with open(p, "w", encoding="utf-8") as f: f.write("# head\ntest_a   # why\n\ntest_b\n")
        lanes.OK_LIST = p
        res["list file with comments"] = lanes.ok_tests() == {os.path.join("tests", "test_a.py"), os.path.join("tests", "test_b.py")}
    finally: lanes.OK_LIST = keep; os.remove(p)
    for c in ans:                                       # the outputs it saved for the fake failures
        f = os.path.join(TOOLS, "test-results", "failed", "linux_" + os.path.basename(c)[:-3] + ".txt")
        if os.path.exists(f): os.remove(f)
    for k, v in res.items(): print("  %-34s %s" % (k, "ok" if v else "FAIL"))
    ok = all(res.values()); print("PASS" if ok else "FAIL"); return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
