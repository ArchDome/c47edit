"""Automated headless test: a subtitle taken off too early stays up for its reading time (owner, playtest 016: "the
C1_4 bartender's line only flashed"; c47menu subtitles.rs LINE_* / sub_hold).

C1_4 (c47menu): a long line is written to the HUD the way Dialog.ShowText does (IngameDisplay vfunc 0x64(text), as
test_subtitle_clear) and taken off 0.3 s later (vfunc 0x64(NULL) = RemoveText's hide). Reading time of that line
(c47menu_sub_read_ms): ~len / 14 chars a second + 0.6 s.
Pass: the line is up again soon after the early hide, still up at 60 % of its reading time, down after it (+1 s);
the plugin counted one hold. Then a second line replaced by a third at once: the third is up, no hold for the
second (a new line always wins).   `--stock` = without the plugin (expected FAIL: down at once).   exit 0 = pass
"""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import headless
import numpy as np
from test_subtitle_clear import subtitle_window

SHOWN = 0x100000
LINE = b"Well - if you do have just a little spare time, I think you would find a visit to our Massage Parlor worth it."

# tests/mutate.py: without c47menu (the hold, subtitles.rs LINE_* / sub_hold, has no ini switch; no_plugin would crash
# in plugin_call, STOCK skips those reads)
STOCK = "--stock" in sys.argv
MUTATE = [("const", "STOCK", True)]

def main():
    stock = STOCK
    import test_checkpoint as tc, mem
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, plugins=[] if stock else [tc.ASI])
    res = {}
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
        read_ms = 0 if stock else g.plugin_call(tc.ASI, "c47menu_sub_read_ms", (len(LINE),))
        rd = (read_ms or 8000) / 1000.0
        print("osd %#x subtitles %#x; reading time for %d chars: %.1f s" % (osd, sub, len(LINE), rd))
        t0 = time.time()                                     # the plugin's clock is the wall clock (GetTickCount)
        write(LINE); tc.run(g, 0.3); up0 = up()
        write(None); tc.run(g, 0.05); right_after = up()     # the early hide
        seen = []
        for t in (0.9, rd * 0.6, rd + 1.0):
            tc.run(g, t - (time.time() - t0)); seen.append((round(t, 1), up()))
        holds = 0 if stock else g.plugin_call(tc.ASI, "c47menu_subtitles") >> 16
        print("line up %s, just after the early hide %s, then (s, up) %s; holds %d" % (up0, right_after, seen, holds))
        res["held for its reading time"] = up0 and seen[0][1] and seen[1][1] and not seen[2][1] and holds == 1
        # a new line wins: line 2, then line 3 right away; line 3 must be the one up, and no hold of line 2
        write(b"Second line."); tc.run(g, 0.3); k2 = g.p.u32(sub + 0x80)
        write(b"Third line, replacing it."); tc.run(g, 1.0); k3 = g.p.u32(sub + 0x80)
        holds2 = 0 if stock else g.plugin_call(tc.ASI, "c47menu_subtitles") >> 16
        print("after a replacing line: up %s, text buffer changed %s, holds %d" % (up(), k3 != k2, holds2))
        res["a new line replaces"] = up() and k3 != k2 and holds2 == holds
        res["alive"] = g.alive()
    finally:
        g.close()
    for k, v in res.items(): print("%-28s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(res) and all(res.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
