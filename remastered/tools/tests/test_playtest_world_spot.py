"""Automated test: the playtest log's characters stand where they really stand (c47menu playtest.rs scan(), [Menu] PlaytestDebug=1).

A character's group +8 is his spot inside his PARENT group (C1_4's men under a moved room: 9 to 70 m off). The scan took that for
the world, so the F12 snapshot's list of characters near 47, their distances and "died, N m from 47" were wrong for them.
C1_4, lockstep, muted, god 1. 47 is put 3 m beside a man whose world spot (vfunc 0x190) is over 3 m from his group's +8, then F12:
  - the snapshot's JSON has that man within 60 cm of his world spot and within 5 m of 47;
  - control: every man near 47 who is not displaced is within 60 cm of his world spot too.
C47_PT_ASI=<older c47menu.asi>: the build from before the fix fails the first.
"""
import glob, json, math, os, shutil, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
for p in (os.path.join(TOOLS, "re"), TOOLS, HERE): sys.path.insert(0, p)
import headless
import detection_rig as R
from test_playtest_debug import newest, settle                       # (also names the f12 key)

RUN_ALONE = True                                                     # the install's Feedback folder, wall-clock plugin timing
ASI = os.environ.get("C47_PT_ASI") or os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra), flush=True)

def main():
    d = os.path.join(TOOLS, "test-results", "playtest_world_spot"); os.makedirs(d, exist_ok=True)
    asi = os.path.join(d, "c47menu.asi"); shutil.copy2(ASI, asi)
    with open(os.path.join(d, "c47menu.ini"), "w") as f: f.write("[Menu]\nPlaytestDebug=1\nSuspicion=0\n")
    feed = os.path.join(headless.GAME, "Feedback")
    if os.path.isdir(feed): shutil.rmtree(feed)
    g = headless.Game(R.C1_4, cmds=["god 1", "invisible 1"], lock=True, timeout=180, plugins=[asi])
    try:
        g.advance(3.0); g.press("esc"); g.advance(2.0); g._hero = 0; h = g.hero()
        bm, bp = g.remote.alloc(bytes(64)), g.remote.alloc(bytes(16))
        def pos(t):
            g.remote.call(g.p.u32(g.p.u32(t) + 0x190), (bm, bp), this=t); return np.array(struct.unpack("<3f", g.p.read(bp, 12)))
        men = [t for t in g.characters() if t != h]
        off = {t: float(np.linalg.norm(pos(t) - np.array(g.char_pos(t)))) for t in men}
        far = sorted((t for t in men if off[t] > 300), key=lambda t: off[t])
        check("a man under a displaced room is in the level", far)
        if not far: return
        t = far[-1]; name = R.name_of(g, t); print("  %s: his group's own numbers are %.0f m off" % (name, off[t] / 100))
        R.place(g, pos(t) + [300, 10, 0]); settle(g, 1.5)
        g.press("f12"); settle(g, 1.0); real = {x: pos(x) for x in men}
        j = newest(feed, "json", 1); check("the snapshot is there", j)
        if not j: return
        cs = json.load(open(j))["characters_within_30m"]; near = lambda c, x: np.linalg.norm(np.array(c["pos"]) - real[x])
        his = [c for c in cs if c["name"] == name]; k = min((near(c, t) for c in his), default=None)
        check("the displaced man is where he stands", k is not None and k < 60 and min(c["dist_m"] for c in his) < 5,
              "%d in the list by his name, %s cm off" % (len(his), None if k is None else round(k)))
        plain = [x for x in men if off[x] < 5]; bad = []
        for c in cs:
            same = [near(c, x) for x in plain if R.name_of(g, x) == c["name"]]
            if same and min(same) > 60: bad.append((c["name"], round(min(same))))
        check("control: the others too", not bad, "%d listed; off: %s" % (len(cs), bad))
    finally: g.close()

if __name__ == "__main__":
    main()
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
