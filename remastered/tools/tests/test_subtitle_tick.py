"""Automated headless test: a subtitle that first shows in the middle of a GetTickCount step stays up (Q55, Antigravity
audit 12-22; owner 041 C2_2: "the subtitles don't even pop up"; c47menu subtitles.rs el / SUB_SINCE / LINE_AT).

The bug: subtitles.rs stamps a new line with GetTickCount | 1. GetTickCount moves in 15.6 ms steps and the worker polls
every ~10 ms, so the next poll inside the same step read the elapsed time as 0xFFFFFFFF: the stale-line net (15 s)
took the line off ~10 ms after it showed, and a line put up again after an early RemoveText (the 016 hold) was
dropped at once. Real timing hits that about every other line, so this test makes it certain: the worker's clock is
frozen on an even tick (test export c47menu_sub_clock) - every poll is "in the same step" - and moved on by hand.

C1_4 (c47menu): lines are written to the HUD the way Dialog.ShowText does (IngameDisplay vfunc 0x64, as
test_subtitle_hold).
  1. same-step start: a line written with the clock frozen at E stays up 0.6 s (dozens of polls at E) and at E + 5 s,
     and the stale net still takes it off at E + 16 s;
  2. same-step hold: a line taken off 0.3 s after it showed (RemoveText) with the clock still at E2 is put up again
     and stays up while the clock stays there; it goes at E2 + its reading time + 0.3 s; the plugin counted 1 hold.
`--old` (mutate.py: OLD_WRAP) = the plugin's old unsigned elapsed (expected FAIL: both lines down at once).
exit 0 = pass
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import headless
import numpy as np
from test_subtitle_clear import subtitle_window

SHOWN = 0x100000
LINE = b"You were told to leave - this area is off limits. Turn around and walk away now."
E = 0x4000_0000                       # an even tick: | 1 makes the stamp one past it
OLD_WRAP = "--old" in sys.argv
MUTATE = [("const", "OLD_WRAP", True)]

def main():
    import test_checkpoint as tc, mem
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, plugins=[tc.ASI])
    res = {}
    clock = lambda t: g.plugin_call(tc.ASI, "c47menu_sub_clock", (t, 1 if OLD_WRAP else 0))
    try:
        g.advance(3)
        mid, a1, a2 = tc._msg(g, "MSG_WRITESUBTITLE"), tc._msg(g, "MSG_OSDADDOWNER"), tc._msg(g, "MSG_OSDREMOWNER")
        osd = 0
        for base, size, typ in mem.regions(g.p):            # IngameDisplay: ids at +0x150 / +0x154 / +0x164
            if osd or typ != 0x20000 or size > 64 << 20: continue
            try: buf = np.frombuffer(g.p.read(base, size), dtype="<u4")
            except OSError: continue
            for i in np.nonzero(buf == a1)[0]:
                if i + 5 < len(buf) and buf[i + 1] == a2 and buf[i + 5] == mid: osd = base + 4 * int(i) - 0x150; break
        sub = subtitle_window(g)
        write = lambda t: g.remote.call(g.p.u32(g.p.u32(osd) + 0x64), (g.remote.alloc(t + b"\0") if t else 0,), this=osd)
        up = lambda: bool(g.p.u32(sub + 0x3c) & SHOWN)
        offs = lambda: g.plugin_call(tc.ASI, "c47menu_subtitles")
        rd = g.plugin_call(tc.ASI, "c47menu_sub_read_ms", (len(LINE),))
        print("osd %#x subtitles %#x; reading time %d ms; %s elapsed" % (osd, sub, rd, "OLD unsigned" if OLD_WRAP else "fixed"))
        if not (osd and sub and rd): print("FAIL: HUD not found"); sys.exit(1)

        # 1. a line that first shows at E, polled again and again at E
        d0 = offs()
        clock(E); tc.run(g, 0.2)
        write(LINE); tc.run(g, 0.6); a = up()
        clock(E + 5000); tc.run(g, 0.3); b = up()
        clock(E + 16000); tc.run(g, 0.5); c = up()
        d1 = offs()
        print("same-step start: up after 0.6 s at E %s, at E+5 s %s, at E+16 s %s; lines taken off %d"
              % (a, b, c, (d1 & 0xffff) - (d0 & 0xffff)))
        res["same-step line stays up"] = a and b
        res["stale net still works"] = not c

        # 2. a line taken off early at E2 and put up again (the hold) while the clock stays at E2
        E2 = E + 20000
        write(None); clock(E2); tc.run(g, 0.2)
        write(LINE[:40]); tc.run(g, 0.3); w0 = up()
        write(None); tc.run(g, 0.8); held = up()           # RemoveText; the worker's poll puts it up again
        tc.run(g, 0.5); still = up()
        rd2 = g.plugin_call(tc.ASI, "c47menu_sub_read_ms", (40,))
        clock(E2 + rd2 + 300); tc.run(g, 0.5); gone = up()
        d2 = offs()
        print("same-step hold: up %s, after the early hide %s, 0.5 s later %s, after its reading time (%d ms) %s; holds %d"
              % (w0, held, still, rd2, gone, (d2 >> 16) - (d1 >> 16)))
        res["same-step hold stays up"] = w0 and held and still and (d2 >> 16) - (d1 >> 16) == 1
        res["hold ends after its time"] = not gone
        res["alive"] = g.alive()
    finally:
        try: clock(0)
        except Exception: pass
        g.close()
    for k, v in res.items(): print("%-28s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(res) and all(res.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
