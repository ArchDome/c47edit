"""Automated headless test: a normal exit is recorded as clean, a killed game is not (tasks/notes/exit-vs-crash.md).

Playtest 038 ended with the menu's Quit (ExitProcess, no WM_CLOSE) and the companion read it as "game crashed". The c47menu
plugin now writes {"e":"exit"} to Feedback/session_<date>.jsonl on process exit (DLL_PROCESS_DETACH, lpReserved != 0);
tools/playtest_companion/exitkind.py decides clean / crash / vanished from the Feedback folder.
1. WM_CLOSE (the same ExitProcess path as the menu's Quit and Alt+F4): the game exits by itself (not terminated), an "exit"
   line is in the session log after the start of the run, exit_kind == "clean".
   It does not crash on the way out (2026-12-21): this game runs under its own crash catcher (watch.catch_crash), and
   headless.crash_verdict must find no unhandled exception, no NTSTATUS exit code and no fatal exception the game caught
   in its last 2 s; no new Feedback/crash_*.txt either (c47menu's crash report).
2. TerminateProcess (a forced kill, nothing runs): no "exit" line, exit_kind == "vanished" (the companion says "crashed").
Both games run on the hidden desktop, muted.   exit 0 = pass (3 of 3)
"""
import os, sys, shutil, glob, time, json, datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "playtest_companion"))
os.environ.setdefault("C47_LOW_PRIO", "1")
import headless
from exitkind import exit_kind

RUN_ALONE = True
# (2026-12-21: the old LOG_OK for "CRASHLOG: game died - exception c0000005 at kernel32.dll+" is gone. That line was the
# last of ~470 access violations raised AND CAUGHT inside IsBadReadPtr by c47menu's menu::ok during play, which close()
# took for the cause of death; both exits were clean. Now menu::ok asks VirtualQuery first and headless reports only
# unhandled exceptions, so a "game died" line here is a real crash and fails the run.)
# CLOSE_HOW "wm_close" = the test; "crash" = sabotage for tests/mutate.py: a game thread calls address 0x10 just before
# the WM_CLOSE, so the normal-exit path ends in a crash and the crash verdict must go red
CLOSE_HOW = "wm_close"
MUTATE = [("no_plugin", "c47menu"), ("const", "CLOSE_HOW", "crash")]
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
PLUG = os.path.join(TOOLS, "test-results", "exit_vs_crash_plugin")
PLUG_ASI = os.path.join(PLUG, "c47menu.asi")
K32 = headless.k32

def run(kill):
    feed = os.path.join(headless.GAME, "Feedback")
    t0 = time.time()
    crash = None if kill else []                    # the normal exit: our own crash catcher (run_all's C47_CRASHLOG one
    reports0 = set(glob.glob(os.path.join(feed, "crash_*.txt")))     # stands aside when a test passes its own list)
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[PLUG_ASI], sound=False,
                      crash=crash)
    try:
        g.advance(2.5)
        n0 = len(open(max(glob.glob(os.path.join(feed, "session_*.jsonl")), key=os.path.getmtime), "rb").read())
        if kill:
            K32.TerminateProcess(g.hproc, 1); K32.WaitForSingleObject(g.hproc, 10000); by_self = False
        else:
            g.fixed_step(False)
            if getattr(g, "_budget", None):
                import struct; g.p.write(g._budget, struct.pack("<i", 1 << 30))
            if CLOSE_HOW == "crash":
                import threading, inject
                print("MUTATE applied: a game thread calls address 0x10 before WM_CLOSE", flush=True)
                rem = inject.Remote(g.p)
                def bad():
                    try: rem.call(0x10, (), timeout=10)
                    except Exception: pass
                threading.Thread(target=bad, daemon=True).start(); time.sleep(0.5)
            headless.u32.PostMessageW(g.hwnd, 0x0010, 0, 0)
            by_self = K32.WaitForSingleObject(g.hproc, 15000) == 0
        gone = dt.datetime.now()
    finally:
        g.close()
    time.sleep(1)
    crashed = None
    if crash is not None:
        t = time.time() + 3
        while not any("exit" in e for e in crash if isinstance(e, dict)) and time.time() < t: time.sleep(0.1)
        bad = headless.crash_verdict(crash)
        new = sorted(set(glob.glob(os.path.join(feed, "crash_*.txt"))) - reports0)
        code = next((e.get("exit_code") for e in crash if isinstance(e, dict) and "exit" in e), None)
        print("normal exit: exit code %s, %d handled first-chance exception(s), crash: %s, new crash reports %s"
              % ("?" if code is None else "%#x" % code, sum(1 for e in crash if isinstance(e, dict) and "code" in e),
                 headless.crash_text(bad) if bad else "none", [os.path.basename(f) for f in new]))
        crashed = bad is not None or bool(new) or code is None
    log = max(glob.glob(os.path.join(feed, "session_*.jsonl")), key=os.path.getmtime)
    lines = open(log, "rb").read()[n0:].decode("utf-8", "replace").splitlines()
    ev = [json.loads(l) for l in lines if l.startswith("{")]
    return by_self, [e for e in ev if e.get("e") == "exit"], exit_kind(feed, gone), crashed

def main():
    os.makedirs(PLUG, exist_ok=True); shutil.copy2(ASI, PLUG_ASI)
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write("[Menu]\nPlaytestDebug=1\n")
    res = {}
    by_self, ex, kind, crashed = run(kill=False)
    print("normal exit: exited by itself %s, exit lines %d, kind %s" % (by_self, len(ex), kind))
    res["normal exit recorded as clean"] = by_self and len(ex) == 1 and kind == "clean"
    res["normal exit did not crash"] = crashed is False
    time.sleep(16)                                  # exit_kind matches an exit line within 15 s of the process end
    by_self, ex, kind, _ = run(kill=True)
    print("forced kill: exit lines %d, kind %s" % (len(ex), kind))
    res["forced kill recorded as crash"] = len(ex) == 0 and kind == "vanished"
    for k, v in res.items(): print("%-34s %s" % (k, "ok" if v else "FAIL"))
    ok = all(res.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
