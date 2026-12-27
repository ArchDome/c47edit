"""Automated headless test (startup-death-1224): a game that quits during start-up is reported in plain words, and its
start-up record says what made it quit.

The case behind it: in the full runs of 12-24 three tests lost their game while the harness waited for the first frame
and all the harness said was "OSError: read failed at 1d10d0 (VirtualQueryEx failed; read error 299)". The one start-up
record kept (startup_092707.txt, test_saves_load_theme) showed the game's OWN quit: exit(1) from System.dll's main loop
13.7 s after the start, the same path a WM_CLOSE takes - but not what set it off.

This test makes that death on purpose: a menu game with c47gfx gets WM_CLOSE as soon as c47gfx has patched the engine
(its record says "enginedata patches done"; about 1.2 s after the start, before the game's first frame; a WM_CLOSE in
the first second, before the engine is up, ends the game with code 0 and no record - seen 12-24). System.dll's window procedure answers WM_CLOSE itself: it sets "quit asked" (sysinterface +6, what Quit()
sets), the main loop 0xffad1f0 sees it and calls exit(1) (0xffadff0). The window is only destroyed later, in the DLL's
detach (measured 12-24: no DestroyWindow / WM_QUIT before the exit line).
Pass:
  1. Game() raises GameGone whose text starts with "game exited during startup" and names the exit code (0x1 = the
     game's own quit), the life time, the crash catcher's verdict and the last line of the start-up record. Never the
     bare read error. (The old harness raised the bare read error whenever it looked while the process was being torn
     down: memory gone, handle not yet signalled.)
  2. c47gfx's record (C47GFX_STARTLOG_DIR) has, in this order: "WM_CLOSE posted to the game window",
     "ExitProcess code 0x00000001 from System.dll", and "quit facts: quit asked 1, engine reload 0, pump left by WM_QUIT 0"
     with "game window still there" - so a record of a real death tells a WM_CLOSE from outside (this), a Quit() call
     with no WM_CLOSE, a WM_QUIT (window destroyed first: DestroyWindow / PostQuitMessage lines with their callers), an
     engine reload and a caught main-loop exception apart.
`--stock`: without c47gfx (expected FAIL: no record).
`run(headless_module, plugin, out)` is used by tools/scratch/startup_before_after.py to run the same death against the
old harness and the old plugin.
"""
import glob, os, re, shutil, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)

RUN_ALONE = False
OUT = os.path.join(TOOLS, "test-results", "startup_death")
ORDER = ["WM_CLOSE posted to the game window", "ExitProcess code 0x00000001 from System.dll", "quit facts:"]

def run(headless, plugin, out):
    """One game that gets WM_CLOSE during start-up. Returns (exception or None, record text, seconds)."""
    rec = os.path.join(out, "record"); shutil.rmtree(rec, ignore_errors=True); os.makedirs(rec)

    posted = []; t0 = time.time()
    def patched():
        for f in glob.glob(os.path.join(rec, "startup_*.txt")):
            try:
                if b"enginedata patches done" in open(f, "rb").read(): return True
            except OSError: pass
        return False

    class Closed(headless.Game):
        def _no_message_box(self):                       # called on every poll of the start-up loop
            if self.hwnd and not posted and (patched() if plugin else True):
                posted.append(time.time() - getattr(self, "_t_resume", t0))
                headless.u32.PostMessageW(self.hwnd, 0x0010, 0, 0)          # WM_CLOSE, before the first frame
            return super()._no_message_box()

    os.environ["C47GFX_STARTLOG_DIR"] = rec
    err = None; g = None
    try:
        g = Closed(None, lock=True, timeout=90, own_profile=True, unique_class=True, crash=[],
                   plugins=[plugin] if plugin else [])
    except Exception as e: err = e
    finally:
        os.environ.pop("C47GFX_STARTLOG_DIR", None)
        if g is not None: g.close()
    files = glob.glob(os.path.join(rec, "startup_*.txt"))
    text = open(files[0], "rb").read().decode("latin-1") if files else ""
    return err, text, time.time() - t0, (posted[0] if posted else None)

def judge(err, text, posted=0.0):
    msg = "%s: %s" % (type(err).__name__, err) if err is not None else "(no exception: the game started)"
    pos = [text.find(k) for k in ORDER]
    before = text[:pos[1]] if pos[1] >= 0 else text
    facts = re.search(r"quit facts: ([^\r\n]*)", text)
    return msg, {
        "the test's WM_CLOSE went out (else the game ended by ITSELF: a real case, keep the output)": posted is not None,
        "Game() raises GameGone": type(err).__name__ == "GameGone",
        "the text starts with 'game exited during startup'": str(err).startswith("game exited during startup"),
        "it names exit code 0x1 as the game's own quit": "exit code 0x1 = 1: the game's own quit" in str(err),
        "it says how long the game lived": bool(re.search(r"\d+\.\d s after its start", str(err))),
        "it carries the crash catcher's verdict": "crash catcher: no unhandled exception" in str(err),
        "it quotes the end of the start-up record": "start-up record startup_" in str(err) and "quit facts" in str(err),
        "it quotes the WM_CLOSE line too": "WM_CLOSE posted to the game window" in str(err),
        "the record has the three lines in order": all(p >= 0 for p in pos) and pos == sorted(pos),
        "no DestroyWindow / WM_QUIT before the exit line": "DestroyWindow" not in before and "WM_QUIT" not in before,
        "quit facts: quit asked, no WM_QUIT, no reload, window still there": bool(facts) and
            "quit asked 1, engine reload 0, pump left by WM_QUIT 0" in facts.group(1) and "game window still there" in facts.group(1),
    }

def main():
    import headless
    from gfx_common import GFX
    stock = "--stock" in sys.argv
    os.makedirs(OUT, exist_ok=True)
    plug = None
    if not stock:
        plug = os.path.join(OUT, "c47gfx.asi"); shutil.copy2(GFX, plug)     # a copy: the build output stays unlocked
    err, text, secs, posted = run(headless, plug, OUT)
    msg, checks = judge(err, text, posted)
    print("WM_CLOSE posted %s; the harness said (after %.1f s):\n  %s" % ("%.1f s after the start" % posted if posted is not None else "NEVER", secs, msg))
    print("record:\n%s" % (text.rstrip() or "(none)"))
    for k, v in checks.items(): print("  %-75s %s" % (k, "ok" if v else "FAIL"))
    ok = all(checks.values()); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
