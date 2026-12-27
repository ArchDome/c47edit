"""Unit test, no game (~35 s): run_all's per-test timeout counts only the test's OWN time, not time queued for a game slot
or a ship's lock (run_all.py OwnClock + slot_state, headless.py _slot_info "waiting" / "waiting-ship").

12-23 nightly: 4 of 10 "failures" were tests killed at 900 s while still queued for a slot, logged as "0 s queued"
(headless prints "waited N s for a game slot" only once the slot is got, so the old count saw none).

1. OwnClock alone, a simulated clock: 2000 s queued then 800 s running -> not over (timeout 900); 950 s running -> over
   ("its own time"); 4 h queued -> over by the 3 h cap; the queued seconds are counted to within a tick.
2. run_local on fake tests (C47_SLOT_INFO_DIR = a private folder; each fake writes its own <pid>.json as headless does),
   TIMEOUT = 3 s, cap = 9 s:
   a. queued 6 s (state "waiting"), then 1 s "playing", exit 0 -> not killed, rc 0  (the old count ended it at 3 s);
   b. 6 s "playing" -> TIMEOUT, rc 124, its own time ~3 s and 0 s queued in the message;
   c. "waiting-ship" forever -> TIMEOUT by the cap at ~9 s, the queued seconds in the message (not 0);
   d. a wait seen only as a finished "waited 5 s for a game slot" line (a game in a child process), then 9 s running
      -> TIMEOUT at ~8 s (3 s own + the 5 s reported), not at 3 s.
   e. 12 s "waiting-owner" (the owner plays; longer than the 9 s cap), then 1 s "playing", exit 0 -> not killed, rc 0.
3. OwnClock: 4 h "waiting-owner" then 100 s own -> not over (the owner's time is out of the cap, 12-26); a finished
   "waited 14400 s for the owner's game" line alone -> not over either; 4 h "waiting-ship" still is (1.).
exit 0 = all hold."""
import os, sys, shutil, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
SLOTS = os.path.join(TOOLS, "test-results", "queue_timeout_unit")
os.environ["C47_SLOT_INFO_DIR"] = SLOTS                       # before run_all is imported (it reads it at import)
sys.path.insert(0, HERE)
import run_all as R

FAKE = r'''import json, os, sys, time
d = os.environ["C47_SLOT_INFO_DIR"]; f = os.path.join(d, "%d.json" % os.getpid())
def state(s):
    json.dump({"pid": os.getpid(), "state": s, "since": time.time()}, open(f + ".tmp", "w")); os.replace(f + ".tmp", f)
for s, secs in PLAN:
    if s == "say": print("headless: waited %d s for a game slot" % secs, flush=True); continue
    if s == "say-owner": print("headless: waited %d s for the owner's game" % secs, flush=True); continue
    state(s); time.sleep(secs)
os.remove(f); print("PASS"); sys.exit(0)
'''

def fake(name, plan):
    p = os.path.join(SLOTS, name + ".py")
    open(p, "w").write("PLAN = %r\n" % (plan,) + FAKE)
    return p

def clock_unit():
    res = {}
    seq = [("waiting", 2000), ("playing", 800)]
    st = {"s": None}; c = R.OwnClock(0.0, lambda: st["s"]); t = 0.0
    for s, secs in seq:
        st["s"] = s
        for _ in range(int(secs)): t += 1.0; c.tick(t)
    res["2000 s queued + 800 s own: not over (queued %.0f, own %.0f)" % (c.queued, c.own(t))] = c.over(t, 900, 10800) is None and abs(c.queued - 2000) <= 1
    for _ in range(150): t += 1.0; c.tick(t)
    why = c.over(t, 900, 10800)
    res["+150 s own (950): over by its own time (%s)" % why] = bool(why) and "own" in why
    st["s"] = "waiting-ship"; c = R.OwnClock(0.0, lambda: st["s"]); t = 0.0
    for _ in range(4 * 3600): t += 1.0; c.tick(t)
    why = c.over(t, 900, 10800)
    res["4 h queued: over by the cap (%s)" % why] = bool(why) and "cap" in why
    st["s"] = "waiting-owner"; c = R.OwnClock(0.0, lambda: st["s"]); t = 0.0
    for _ in range(4 * 3600): t += 1.0; c.tick(t)
    st["s"] = "playing"
    for _ in range(100): t += 1.0; c.tick(t)
    why = c.over(t, 900, 10800)
    res["4 h waiting for the owner + 100 s own: not over (owner %.0f s, own %.0f s)" % (c.owner, c.own(t))] = why is None and abs(c.owner - 4 * 3600) <= 1
    st["s"] = None; c = R.OwnClock(0.0, lambda: st["s"]); t = 0.0
    c.saw(b"headless: waited 14400 s for the owner's game\r\n")
    for _ in range(4 * 3600 + 100): t += 1.0; c.tick(t)
    why = c.over(t, 900, 10800)
    res["a reported 14400 s owner wait + 100 s own: not over (%s)" % why] = why is None and c.owner == 14400
    c = R.OwnClock(0.0, lambda: None); c.saw(b"headless: waited 50 s for a game slot\n")
    res["a slot wait is not an owner wait (queued %.0f, owner %.0f)" % (c.queued, c.owner)] = c.queued == 50 and c.owner == 0
    return res

def run_unit():
    res = {}
    R.TIMEOUT = 3; R.TEST_CAP = 9.0
    a = fake("fake_queued", [("waiting", 6.0), ("playing", 1.0)])
    b = fake("fake_hung", [("playing", 6.0)])
    c = fake("fake_ship", [("waiting-ship", 60.0)])
    d = fake("fake_child", [("say", 5), ("playing", 9.0)])
    e = fake("fake_owner", [("waiting-owner", 12.0), ("playing", 1.0)])
    for name, path in (("a", a), ("b", b), ("c", c), ("d", d), ("e", e)):
        t0 = time.time(); _, rc, dt, out, _ = R.run_local([path]); text = "\n".join(out)
        tl = [l for l in out if l.startswith("TIMEOUT")]
        print("%s: rc %s after %.1f s; %s" % (name, rc, dt, tl[0] if tl else "(no timeout)"))
        if name == "a": res["a. queued 6 s, ran 1 s: not killed, rc 0"] = rc == 0 and not tl and "PASS" in text
        if name == "b": res["b. ran 6 s: TIMEOUT at ~3 s, 0 s queued"] = rc == 124 and bool(tl) and dt < 5.5 and " 0 s queued" in tl[0]
        if name == "c": res["c. ship-lock wait forever: TIMEOUT by the cap at ~9 s, queued > 0"] = (
            rc == 124 and bool(tl) and "cap" in tl[0] and 8.0 <= dt < 12.0 and " 0 s queued" not in tl[0])
        if name == "d": res["d. a reported 5 s wait: TIMEOUT at ~8 s, not 3"] = rc == 124 and bool(tl) and 7.0 <= dt < 9.5
        if name == "e": res["e. waited 12 s for the owner (cap 9 s), ran 1 s: not killed, rc 0"] = rc == 0 and not tl and "PASS" in text
    return res

def main():
    shutil.rmtree(SLOTS, ignore_errors=True); os.makedirs(SLOTS)
    res = {}
    try:
        res.update(clock_unit()); res.update(run_unit())
    finally:
        shutil.rmtree(SLOTS, ignore_errors=True)
    for k, v in res.items(): print("  %-78s %s" % (k, "ok" if v else "FAIL"))
    ok = all(res.values())
    print("PASS" if ok else "FAIL"); return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
