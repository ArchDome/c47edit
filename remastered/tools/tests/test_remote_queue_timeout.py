"""Unit test, no game, no laptop (~45 s): the laptop lane's per-test timeout counts only the test's OWN time, not time
its games queue for a laptop slot (remote.run_test -> remote_agent.run_own / tools/laptop_jobs.py), plus the 3 h cap.

As tests/test_remote_agent.py: the "ssh" command is this PC's Python running remote.py's bootstrap, the laptop folders
a scratch folder in re/headless_runs. Fake tests write their headless slot state where the agent points
C47_SLOT_INFO_DIR, as headless.py's _slot_info does. Own limit 3 s, cap 9 s (run_test's real values are checked first,
then shrunk on their way to the agent):
0. run_test sends "cap" = C47_TEST_CAP - 30 (default 10770) beside "timeout", and waits cap + 90 for the call.
1. the agent runs the test itself (C47_LAPTOP_DIRECT=1):
   a. queued 6 s, then 1 s running -> rc 0 (the old p.communicate(timeout) ended it at 3 s);
   b. hung -> TIMEOUT at ~3 s, "on the laptop", 0 s queued;
   c. queued forever -> TIMEOUT by the cap at ~9 s; its leftover state file removed.
2. the signed-in job runner (laptop_jobs.py started on the scratch jobs folder) runs it:
   a. queued 6 s then 1 s -> rc 0;  b. hung -> TIMEOUT at ~3 s "in the laptop's signed-in session";
   d. a job without "cap" (an agent from before) queued 6 s -> TIMEOUT at ~3 s, as before.
exit 0 = all hold."""
import json, os, shutil, subprocess, sys, time
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAKE = os.path.join(TOOLS, "re", "headless_runs", "remote_qt_%d" % os.getpid())
sys.path.insert(0, TOOLS)
import remote, laptop_jobs

FAKE_TEST = r'''import json, os, sys, time
d = os.environ.get("C47_SLOT_INFO_DIR", "slotinfo_unset"); os.makedirs(d, exist_ok=True)   # (unset: old agent)
f = os.path.join(d, "%d.json" % os.getpid())
def state(s):
    json.dump({"pid": os.getpid(), "state": s, "since": time.time()}, open(f + ".tmp", "w")); os.replace(f + ".tmp", f)
for s, secs in PLAN:
    state(s); time.sleep(secs)
os.remove(f); print("PASS"); sys.exit(0)
'''

ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra), flush=True)

def main():
    shutil.rmtree(FAKE, ignore_errors=True)
    SL = os.path.join(FAKE, "C47-slots")
    boot = remote.BOOT.split(' -c "', 1)[1][:-1]
    remote._ssh = lambda *extra, timeout_connect=5: [sys.executable, "-c", boot]
    remote.SLOTS_DIR = SL; remote.ROOT = os.path.join(SL, remote.NAME)
    os.environ["C47_AGENT_FREE"] = "4"            # the fake laptop's game slots: free
    tdir = os.path.join(remote.ROOT, "tools", "tests"); os.makedirs(tdir)
    def fake(name, plan):
        open(os.path.join(tdir, name + ".py"), "w").write("PLAN = %r\n" % (plan,) + FAKE_TEST)
        return ["tests/" + name + ".py"]
    real_call = remote._call; seen = {}
    def shrink(args, payload=None, timeout=120):  # record what run_test sends, then use 3 s / 9 s
        if args.get("mode") == "run":
            seen.update(args=dict(args), timeout=timeout)
            args = dict(args, timeout=3, cap=9); timeout = 9 + 90
        return real_call(args, payload, timeout)
    remote._call = shrink
    def run(name, plan):
        t0 = time.time(); rc, text = remote.run_test(fake(name, plan), timeout=900, slot=0)
        dt = time.time() - t0; tl = [l for l in text.splitlines() if l.startswith("TIMEOUT")]
        print("  %s: rc %s after %.1f s; %s" % (name, rc, dt, tl[0] if tl else "(no timeout)"), flush=True)
        return rc, dt, tl[0] if tl else ""
    runner = None
    try:
        os.environ["C47_LAPTOP_DIRECT"] = "1"
        rc, dt, tl = run("fake_qa", [("waiting", 6.0), ("playing", 1.0)])
        a = seen["args"]
        check("0. run_test sends cap %s (timeout %s), call timeout %s" % (a.get("cap"), a.get("timeout"), seen["timeout"]),
              a.get("cap") == float(os.environ.get("C47_TEST_CAP", "10800")) - 30 and seen["timeout"] == a["cap"] + 90
              and a["timeout"] <= 300)
        check("1a. direct: queued 6 s, ran 1 s -> rc 0", rc == 0 and not tl)
        rc, dt, tl = run("fake_qb", [("playing", 30.0)])
        check("1b. direct: hung -> TIMEOUT ~3 s on the laptop, 0 s queued",
              rc == 124 and dt < 8 and "on the laptop" in tl and " 0 s queued" in tl)
        rc, dt, tl = run("fake_qc", [("waiting", 60.0)])
        left = os.listdir(os.path.join(SL, "slotinfo")) if os.path.isdir(os.path.join(SL, "slotinfo")) else ["(no folder)"]
        check("1c. direct: queued forever -> TIMEOUT by the cap ~9 s, state file gone (%s)" % left,
              rc == 124 and 8 <= dt < 14 and "cap" in tl and not left)

        os.environ["C47_LAPTOP_DIRECT"] = "0"
        jobs = os.path.join(SL, "jobs"); os.makedirs(jobs)
        runner = subprocess.Popen([sys.executable, os.path.join(TOOLS, "laptop_jobs.py"), jobs])
        for _ in range(50):
            if os.path.exists(os.path.join(jobs, "runner.json")): break
            time.sleep(0.1)
        rc, dt, tl = run("fake_ra", [("waiting", 6.0), ("playing", 1.0)])
        check("2a. runner: queued 6 s, ran 1 s -> rc 0", rc == 0 and not tl)
        rc, dt, tl = run("fake_rb", [("playing", 30.0)])
        check("2b. runner: hung -> TIMEOUT ~3 s in the signed-in session",
              rc == 124 and dt < 9 and "signed-in session" in tl and " 0 s queued" in tl)
        jid = "oldagent"; argv = [sys.executable, fake("fake_rd", [("waiting", 6.0), ("playing", 1.0)])[0]]
        job = {"argv": argv, "cwd": os.path.join(remote.ROOT, "tools"), "env": {}, "timeout": 3}   # no "cap"
        laptop_jobs.JOBS = os.path.join(FAKE, "jobs_direct"); os.makedirs(laptop_jobs.JOBS)
        open(os.path.join(laptop_jobs.JOBS, jid + ".running"), "w").close()
        t0 = time.time(); laptop_jobs.run_job(jid, job); dt = time.time() - t0
        rc = int(open(os.path.join(laptop_jobs.JOBS, jid + ".rc")).read())
        print("  fake_rd (job without cap): rc %s after %.1f s" % (rc, dt))
        check("2d. a job without cap -> TIMEOUT at ~3 s, as before", rc == 124 and dt < 6)
    finally:
        if runner: runner.kill(); runner.wait()
        remote._call = real_call
        shutil.rmtree(FAKE, ignore_errors=True)
    print("PASS" if ok else "FAIL"); return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
