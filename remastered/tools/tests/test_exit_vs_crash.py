"""Automated headless test: a normal exit is recorded as clean, a killed game is not (tasks/notes/exit-vs-crash.md).

Playtest 038 ended with the menu's Quit (ExitProcess, no WM_CLOSE) and the companion read it as "game crashed". The c47menu
plugin now writes {"e":"exit"} to Feedback/session_<date>.jsonl on process exit (DLL_PROCESS_DETACH, lpReserved != 0);
tools/playtest_companion/exitkind.py decides clean / crash / vanished from the Feedback folder.
1. WM_CLOSE (the same ExitProcess path as the menu's Quit and Alt+F4): the game exits by itself (not terminated), an "exit"
   line is in the session log after the start of the run, exit_kind == "clean".
2. TerminateProcess (a forced kill, nothing runs): no "exit" line, exit_kind == "vanished" (the companion says "crashed").
Both games run on the hidden desktop, muted.   exit 0 = pass (2 of 2)
"""
import os, sys, shutil, glob, time, json, datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "playtest_companion"))
os.environ.setdefault("C47_LOW_PRIO", "1")
import headless
from exitkind import exit_kind

RUN_ALONE = True
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
PLUG = os.path.join(TOOLS, "test-results", "exit_vs_crash_plugin")
PLUG_ASI = os.path.join(PLUG, "c47menu.asi")
K32 = headless.k32

def run(kill):
    feed = os.path.join(headless.GAME, "Feedback")
    t0 = time.time()
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[PLUG_ASI], sound=False)
    try:
        g.advance(2.5)
        n0 = len(open(max(glob.glob(os.path.join(feed, "session_*.jsonl")), key=os.path.getmtime), "rb").read())
        if kill:
            K32.TerminateProcess(g.hproc, 1); K32.WaitForSingleObject(g.hproc, 10000); by_self = False
        else:
            g.fixed_step(False)
            if getattr(g, "_budget", None):
                import struct; g.p.write(g._budget, struct.pack("<i", 1 << 30))
            headless.u32.PostMessageW(g.hwnd, 0x0010, 0, 0)
            by_self = K32.WaitForSingleObject(g.hproc, 15000) == 0
        gone = dt.datetime.now()
    finally:
        g.close()
    time.sleep(1)
    log = max(glob.glob(os.path.join(feed, "session_*.jsonl")), key=os.path.getmtime)
    lines = open(log, "rb").read()[n0:].decode("utf-8", "replace").splitlines()
    ev = [json.loads(l) for l in lines if l.startswith("{")]
    return by_self, [e for e in ev if e.get("e") == "exit"], exit_kind(feed, gone)

def main():
    os.makedirs(PLUG, exist_ok=True); shutil.copy2(ASI, PLUG_ASI)
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write("[Menu]\nPlaytestDebug=1\n")
    res = {}
    by_self, ex, kind = run(kill=False)
    print("normal exit: exited by itself %s, exit lines %d, kind %s" % (by_self, len(ex), kind))
    res["normal exit recorded as clean"] = by_self and len(ex) == 1 and kind == "clean"
    time.sleep(16)                                  # exit_kind matches an exit line within 15 s of the process end
    by_self, ex, kind = run(kill=True)
    print("forced kill: exit lines %d, kind %s" % (len(ex), kind))
    res["forced kill recorded as crash"] = len(ex) == 0 and kind == "vanished"
    for k, v in res.items(): print("%-34s %s" % (k, "ok" if v else "FAIL"))
    ok = all(res.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
