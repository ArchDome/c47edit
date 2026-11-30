"""Automated headless test: a starting test game never takes the foreground (the owner's typing went into test-game
windows, 2026-11-30). Starts C1_2 (all shipped plugins, like the suite does) and the main menu, and samples the
foreground window every 10 ms from before the process exists until 6 s after start: it must never belong to the game.
(Guards: headless _neuter_user32 - SetForegroundWindow / SetActiveWindow / BringWindowToTop no-ops - and the
no-activate wrappers on system.dll's and the renderer's window calls.) exit 0 = pass"""
import ctypes, os, sys, threading, time
from ctypes import wintypes
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
u32 = ctypes.windll.user32
PL = os.path.join(C47, "mod", "assets", "plugins")

def watch(stop, hits, pids):
    t0 = time.time()
    while not stop.is_set():
        fg = u32.GetForegroundWindow(); pid = wintypes.DWORD()
        if fg: u32.GetWindowThreadProcessId(fg, ctypes.byref(pid))
        if pid.value and pid.value in pids:
            if not hits:                                 # first one: which window, its styles, when
                buf = ctypes.create_unicode_buffer(64); u32.GetClassNameW(fg, buf, 64)
                print("   first taken at %.2f s by class %r style %08x exstyle %08x" % (time.time() - t0, buf.value,
                      u32.GetWindowLongW(fg, -16) & 0xffffffff, u32.GetWindowLongW(fg, -20) & 0xffffffff), flush=True)
            hits.append(pid.value)
        time.sleep(0.01)

def main():
    bad = []
    for label, kw in (("mission C1_2 + plugins", dict(level="C1_HongKong/C1_2.zip", plugins=[os.path.join(PL, p) for p in ("c47turn.asi", "c47menu.asi")])),
                      ("main menu", dict(level=None, own_profile=True))):
        stop, hits, pids = threading.Event(), [], set()
        t = threading.Thread(target=watch, args=(stop, hits, pids), daemon=True); t.start()
        lvl = kw.pop("level")
        g = headless.Game(lvl, lock=True, **kw)
        pids.add(g.pid)
        try:
            end = time.time() + 6
            while time.time() < end: g.step(1); time.sleep(0.01)
        finally:
            stop.set(); t.join(); g.close()
        print("%-24s foreground samples owned by the game: %d" % (label, len(hits)))
        if hits: bad.append(label)
    print("PASS" if not bad else "FAIL")
    sys.exit(1 if bad else 0)

if __name__ == "__main__":
    main()
