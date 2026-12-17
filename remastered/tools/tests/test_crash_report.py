"""Automated headless test: the playtest crash report (owner's ideas inbox 2026-12-03; c47menu playtest.rs pt_crash_report).

When the game dies with an unhandled exception the plugin's filter writes <game>\\Feedback\\crash_<hhmmss>.txt: the exception
code, module+offset, registers, return addresses from the stack and the last events of the session log (and the one-line
"crash" event in session_<date>.jsonl, as before). This test uses the harmless fault export c47menu_pt_fake_crash (the report
for a made-up exception 0xe0c47001 inside the plugin; nothing is raised, the game keeps running):
1. the file exists and names the code 0xe0c47001, "c47menu.asi+" (module + offset), "regs eip", "stack refs" and "last events";
2. a "crash" event is in the session log (c47menu_pt[13] counts it);
3. the game is still alive and steps afterwards.
`--stock` = PlaytestDebug=0 (no filter: expected FAIL).   exit 0 = pass
"""
import os, sys, shutil, glob
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

RUN_ALONE = True
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
PLUG = os.path.join(TOOLS, "test-results", "crash_report_plugin")
PLUG_ASI = os.path.join(PLUG, "c47menu.asi")

def main():
    stock = "--stock" in sys.argv
    os.makedirs(PLUG, exist_ok=True); shutil.copy2(ASI, PLUG_ASI)
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write("[Menu]\nPlaytestDebug=%d\n" % (0 if stock else 1))
    feed = os.path.join(headless.GAME, "Feedback")
    before = set(glob.glob(os.path.join(feed, "crash_*.txt")))
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[PLUG_ASI])
    res = {}
    try:
        g.advance(2.5)
        buf = g.remote.alloc(bytes(320))
        n = g.plugin_call(PLUG_ASI, "c47menu_pt_fake_crash", (buf,))
        path = g.p.read(buf, 320).split(b"\0")[0].decode("latin-1")
        print("crash events %d, report file %r" % (n, path))
        txt = open(path, encoding="latin-1").read() if path and os.path.exists(path) else ""
        print(txt[:1200])
        res["file written"] = bool(txt) and path not in before
        res["names the code"] = "0xe0c47001" in txt
        res["module + offset"] = "c47menu.asi+0x" in txt
        res["registers, stack refs, events"] = all(k in txt for k in ("regs eip", "stack refs", "last events"))
        res["crash event logged"] = n >= 1
        g.advance(0.5)
        res["game alive"] = g.alive()
    finally:
        g.close()
    for k, v in res.items(): print("%-34s %s" % (k, "ok" if v else "FAIL"))
    ok = all(res.values()) and len(res) == 6
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
