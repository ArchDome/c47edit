"""Automated headless test (Q40): the start-up record names a quiet exit - ExitProcess and who called it.

Playtest 041, 12:24:38: hitman.exe vanished 9 s after "game window in front" (startup_122438.txt) with no crash file and no
Windows event 1000, so nothing said why. c47gfx (startlog.rs) now hooks kernel32!ExitProcess / TerminateProcess while
the record is on and writes "<ms> ExitProcess code 0x... from <module>+0x... < ..." before the process goes.

The game: C1_2, c47gfx (a copy in test-results), env C47GFX_STARTLOG_DIR = a fresh folder (the record goes there; no copy
of the install with a Feedback folder needed). After 5 s of game time the hooks must be in (c47gfx_exit_hooks(0) & 3),
then the game calls ExitProcess(42) itself (export c47gfx_test_exit: kernel32's ExitProcess, as any game code calls it).
Pass: the process ends with exit code 42, and the record has the hooks line and the line
"ExitProcess code 0x0000002a from c47gfx.asi+0x....." (the caller: the export's call). The later
"process exit (DLL detach)" line is printed, not judged.
`--stock`: no plugin -> no record -> expected FAIL.
"""
import ctypes, glob, os, re, shutil, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from gfx_common import GFX

RUN_ALONE = False
OUT = os.path.join(TOOLS, "test-results", "exit_record")
MUTATE = [("env", "C47GFX_EXITHOOK", "0")]       # startlog.rs hook_exit: no hooks -> no ExitProcess line
CODE = 42

def main():
    stock = "--stock" in sys.argv
    shutil.rmtree(OUT, ignore_errors=True)
    rec = os.path.join(OUT, "record"); os.makedirs(rec)
    plug = os.path.join(OUT, "c47gfx.asi"); shutil.copy2(GFX, plug)       # a copy: the build output stays unlocked
    os.environ["C47GFX_STARTLOG_DIR"] = rec
    try: g = headless.Game("C1_HongKong/C1_2.zip", lock=True, timeout=120, plugins=[] if stock else [plug])
    finally: os.environ.pop("C47GFX_STARTLOG_DIR", None)
    hooks, code, called = 0, None, False
    try:
        g.advance(5)
        if not stock: hooks = g.plugin_call(plug, "c47gfx_exit_hooks", (0,))
        print("hooks 0x%x (1 ExitProcess, 2 TerminateProcess, 4/8 bytes unknown, 16 off by env)" % hooks)
        if not stock:
            called = True
            try: g.plugin_call(plug, "c47gfx_test_exit", (CODE,))
            except Exception as e: print("the call did not come back (the game ended): %s" % type(e).__name__)
        t0 = time.time()
        while g.alive() and time.time() - t0 < 15: time.sleep(0.2)
        if not g.alive():
            c = ctypes.c_ulong(); ctypes.windll.kernel32.GetExitCodeProcess(int(g.hproc), ctypes.byref(c)); code = c.value
    finally:
        g.close()
    files = glob.glob(os.path.join(rec, "startup_*.txt"))
    text = open(files[0], "rb").read().decode("latin-1") if files else ""
    print("record %s:\n%s" % (os.path.basename(files[0]) if files else "(none)", text.rstrip()))
    m = re.search(r"ExitProcess code 0x%08x from (\S+)\+0x[0-9a-f]+" % CODE, text)
    checks = {
        "a start-up record written": bool(files),
        "exit hooks in (ExitProcess, TerminateProcess)": hooks & 3 == 3,
        "the game called ExitProcess(%d) and ended with that code (got %s)" % (CODE, code): called and code == CODE,
        "the record names ExitProcess, its code and caller (%s)" % (m.group(1) if m else "-"): bool(m) and m.group(1).lower() == "c47gfx.asi",
    }
    for k, v in checks.items(): print("  %-75s %s" % (k, "ok" if v else "FAIL"))
    ok = all(checks.values()); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
