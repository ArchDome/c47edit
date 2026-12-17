"""Test: c47gfx's start-up stage log (plugins/c47gfx/src/startlog.rs): <game>\\Feedback\\startup_<hhmmss>.txt gets one
line per start-up stage, appended with the file closed after each line, so a first-launch death (playtests 016/017:
no crash file) shows how far start-up got.

Default = static (instant, no game): startlog.rs opens with FILE_APPEND_DATA + OPEN_ALWAYS per line, and the stages
are wired: worker start, each DLL's "loader ready" + "patches done" (renderopengl, hitmandlc, enginedata), system.dll,
first frame, window in front.
`--game`: also a fresh copy of the test install with a Feedback folder, launched once (C1_2, muted, 12 s of game time);
the file must hold the worker line, hitmandlc ready + done, in that order. `--stock` = main's sources: FAIL.
"""
import glob, os, shutil, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); ROOT = os.path.dirname(TOOLS)

STAGES = [b"c47gfx loaded (worker running)", b"renderopengl.dll loader ready", b"renderopengl patches done",
          b"hitmandlc.dlc loader ready", b"hitmandlc patches done", b"enginedata.dll loader ready",
          b"enginedata patches done", b"system.dll patches done", b"first frame", b"game window in front"]

def static(root):
    src = os.path.join(root, "plugins", "c47gfx", "src")
    p = os.path.join(src, "startlog.rs")
    if not os.path.exists(p): print("no startlog.rs"); return False
    s = open(p, "rb").read()
    per_line = b"(core::ptr::addr_of!(PATH) as *const u8, 4, 3, 0, 4, 0x80, 0)" in s and b"FnClose>(F[2]))(h)" in s
    allsrc = b"".join(open(f, "rb").read() for f in glob.glob(os.path.join(src, "*.rs")))
    missing = [st.decode() for st in STAGES if st not in allsrc]
    print("append + close per line: %s; stages missing: %s" % (per_line, missing or "none"))
    return per_line and not missing

def game():
    sys.path.insert(0, os.path.join(TOOLS, "re"))
    import headless
    src = headless.GAME
    dest = os.path.join(ROOT, "build", "startlog_copy_%d" % int(time.time()))
    shutil.copytree(src, dest); os.makedirs(os.path.join(dest, "Feedback"), exist_ok=True)
    asi = os.path.join(dest, "_p", "c47gfx.asi"); os.makedirs(os.path.dirname(asi))
    shutil.copy2(os.path.join(ROOT, "mod", "assets", "plugins", "c47gfx.asi"), asi)
    headless.GAME = dest
    try:
        g = headless.Game("C1_HongKong/C1_2.zip", lock=True, plugins=[asi])
        try: g.advance(12)
        finally: g.close()
        logs = glob.glob(os.path.join(dest, "Feedback", "startup_*.txt"))
        text = open(logs[0], "rb").read() if logs else b""
        print("log %s:\n%s" % (os.path.basename(logs[0]) if logs else "(none)", text.decode("latin-1").rstrip()))
        idx = [text.find(s) for s in (STAGES[0], STAGES[3], STAGES[4])]
        return all(i >= 0 for i in idx) and idx == sorted(idx)
    finally:
        headless.GAME = src
        for _ in range(10):
            try: shutil.rmtree(dest); break
            except OSError: time.sleep(1)

def main():
    root = r"J:\GameDev\C47" if "--stock" in sys.argv else ROOT
    ok = static(root)
    if ok and "--game" in sys.argv: ok = game()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
