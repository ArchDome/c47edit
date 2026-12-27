"""Automated headless test: the playtest crash report (owner's ideas inbox 2026-12-03; c47menu playtest.rs pt_crash_report).

When the game dies with an unhandled exception the plugin's filter writes <game>\\Feedback\\crash_<hhmmss>.txt: the exception
code, module+offset, registers, return addresses from the stack and the last events of the session log (and the one-line
"crash" event in session_<date>.jsonl, as before). This test uses the harmless fault export c47menu_pt_fake_crash (the report
for a made-up exception 0xe0c47001 inside the plugin; nothing is raised, the game keeps running):
1. the file exists and names the code 0xe0c47001, "c47menu.asi+" (module + offset), "regs eip", "stack refs" and "last events";
2. a "crash" event is in the session log (c47menu_pt[13] counts it);
3. it prints HitmanDlc's data behind the Jade Figurine crash (rva 0x22074c "rItem", 8 bytes; 0x23c4a4 the type table's "r"
   row, all 20 bytes) as shipped; with the row's "r" blanked by the test, then with the row's letter count (0x23c4a8, 1)
   changed - each put back before the game runs on - a report says CHANGED for the row only, with the new byte;
   (DataTrap=0 here: the write trap makes these pages read-only, and this test writes to them from outside: test_data_trap.py)
4. the game is still alive and steps afterwards.
`--stock` = PlaytestDebug=0 (no filter: expected FAIL).   exit 0 = pass
"""
import os, sys, shutil, glob
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Menu", "PlaytestDebug", "0")]
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
PLUG = os.path.join(TOOLS, "test-results", "crash_report_plugin")
PLUG_ASI = os.path.join(PLUG, "c47menu.asi")

def main():
    stock = "--stock" in sys.argv
    os.makedirs(PLUG, exist_ok=True); shutil.copy2(ASI, PLUG_ASI)
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write("[Menu]\nPlaytestDebug=%d\nDataTrap=0\nDataHeal=0\n" % (0 if stock else 1))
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
        spots = lambda t: {l.split()[0]: l for l in t.splitlines() if l.startswith("  +0x002")}
        s1 = spots(txt); A, B = "+0x0022074c", "+0x0023c4a4"
        res["both spots printed, as shipped"] = (set(s1) == {A, B} and all(l.endswith("| as shipped") for l in s1.values())
                                                 and ": 72 49 74 65 6d 00 00 00 |rItem...|" in s1[A]
                                                 and ": 20 20 20 72 01 00 00 00 05 00 00 00 04 00 00 00 04 00 00 00 |" in s1[B])
        row = g.p.modules()["hitmandlc.dlc"] + 0x23c4a4
        for off, new, tag, want in ((3, b"\0", "the row's r blanked", "20 20 20 00 01"), (4, b"\2", "the row's letter count 2", "20 20 20 72 02 00 00 00 05")):
            old = g.p.read(row + off, 1); g.p.write(row + off, new)
            try: g.plugin_call(PLUG_ASI, "c47menu_pt_fake_crash", (buf,))
            finally: g.p.write(row + off, old)
            s2 = spots(open(g.p.read(buf, 320).split(b"\0")[0].decode("latin-1"), encoding="latin-1").read())
            print("%s:\n%s" % (tag, "\n".join(s2.values())))
            res["named: " + tag] = (set(s2) == {A, B} and s2[A] == s1[A] and s2[B].endswith("| CHANGED") and want in s2[B])
        g.advance(0.5)
        res["game alive"] = g.alive()
    finally:
        g.close()
    for k, v in res.items(): print("%-34s %s" % (k, "ok" if v else "FAIL"))
    ok = all(res.values()) and len(res) == 9
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
