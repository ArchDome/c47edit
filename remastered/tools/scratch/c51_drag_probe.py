"""C5_1: does a dragged SWAT body come to rest, and when? (soak step 17: "moving 13.1 cm in 3 s", 4-7 s after the drag)

  python tools/scratch/c51_drag_probe.py     (env: NOPLUG=1 = no c47menu (stock engine), N=4 bodies, BACK=2.5 s drag,
                                              SECS=30 s watched after the let-go, NAMES=comma list of SWAT names)
One game (lockstep, hidden, muted): level list -> C5_1; for each SWAT man: the soak's engine kill (BecomeRagDoll, no
push, script SleepForEver), 3 s, 47 beside the body, drag (hero vfunc 0x934), walk back BACK s, let go; then every
0.5 s the soak's body spot (test_saves_drag.wpos: particle centre, lowest y), the largest single-particle move and the
ragdoll's rest fields (rd+0x43 asleep?, rd+0x44 counter). Prints per body: motion in each 3 s window after the let-go.
"""
import os, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import numpy as np
import headless
import test_checkpoint as tc
import test_saves_all_levels as al
import test_saves_ragdoll as rgt
import test_saves_drag as DR

NOPLUG = bool(os.environ.get("NOPLUG"))
N = int(os.environ.get("N", "4"))
BACK = float(os.environ.get("BACK", "2.5"))
SECS = float(os.environ.get("SECS", "30"))
NAMES = [x for x in os.environ.get("NAMES", "").split(",") if x]


def gdrag(g, body):
    """hero vfunc 0x934(body) on the GAME thread (test_saves_drag.drag calls it from a remote thread: this probe's game
    died in hitmandlc+0x1992fd at the first call, twice)."""
    h = g.hero(); P = lambda v: struct.pack("<I", v)
    code = b"\x60\x68" + P(body) + b"\xb9" + P(h) + b"\x8b\x01\xff\x90" + P(0x934) + b"\x61\xc2\x04\x00"
    g.game_thread_call(g.remote.alloc(code), 0); g.step(5)


def main():
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[] if NOPLUG else [tc.ASI], cmds=["giveall"])
    try:
        g.capture_log(); g.menu_start_level("C5_1")
        sc = [l for l in g.take_log() if "cene" in l]
        if not any("C5_Sanitarium\\C5_1" in l for l in sc): print("C5_1 did not start", sc[-3:]); return
        if NOPLUG:                                              # stock: page the briefing laptop to its end (no AutoBriefing)
            for i in range(8):
                g._hero = 0
                try:
                    if any(abs(v) > 1 for v in g.hero_pos()): break
                except Exception: pass
                g.press("enter"); g.advance(3.0)
            g.advance(5.0); print("stock: 47 at", np.round(g.hero_pos()), [l.rstrip()[-40:] for l in g.take_log() if "cene" in l][-4:])
        else:
            g.press("esc"); g.advance(8.0); g.press("esc"); g.advance(3.0)
        # an intro scene still up: Esc it (test_saves_dead) - asked from the plugin; blind Escs opened the Options
        # screen in the running mission (the first two runs of this probe died in the drag call with it up)
        for i in range(6):
            if NOPLUG or not (g.plugin_call(tc.ASI, "c47menu_sv_state", ()) >> 1) & 1: break
            g.press("esc"); tc.run(g, 5.0)
        g.hold("forward", 1.5); tc.run(g, 5.0)
        cs = tc.chars(g)
        names = NAMES or sorted(n for n in cs if n.startswith("Police SWAT") and al.dead(g, cs[n]) is False)[:N]
        print("plugin" if not NOPLUG else "NO plugin", "; bodies:", names)
        for nm in names:
            t = cs[nm]; g._hero = 0
            q = al.pos(g, t)                                   # the soak kills a guard next to 47 (guard_victim: the nearest)
            print("  %s at %s, 47 at %s" % (nm, None if q is None else np.round(q), np.round(g.hero_pos())))
            try: q = np.array(al.wpos(g, t), dtype=float)
            except Exception: pass
            tc.move(g, g.hero(), (float(q[0]) + 150.0, float(q[1]) + 100.0, float(q[2]))); tc.run(g, 2.0)
            rgt.ragdoll_kill(g, t, (0.0, 0.0, 0.0))
            try: DR.set_state(g, t, "Being.SleepForEver")
            except Exception as e: print("  state:", e)
            tc.run(g, 3.0)
            if rgt.particles(g, t) is None: print("  %s: no ragdoll after the kill, skipped" % nm); continue
            p = DR.wpos(g, t)
            tc.move(g, g.hero(), (float(p[0]) + 70.0, float(p[1]) + 100.0, float(p[2]))); tc.run(g, 0.8)
            p0 = DR.bpos(g, t); gdrag(g, t); was = DR.dragging(g)
            g.hold("back", BACK); tc.run(g, 0.3)
            p1 = DR.bpos(g, t); gdrag(g, 0)
            moved = float(np.linalg.norm((p1 - p0)[[0, 2]])) if p0 is not None and p1 is not None else -1
            rows = []; P_prev = rgt.particles(g, t)
            for k in range(int(SECS * 2) + 1):
                w = DR.wpos(g, t); P = rgt.particles(g, t)
                rd, cps = rgt._cps(g, t)
                asleep = g.p.read(rd + 0x43, 1)[0] if rd else -1; cnt = struct.unpack("<i", g.p.read(rd + 0x44, 4))[0] if rd else -1
                pm = float(np.max(np.linalg.norm(P - P_prev, axis=1))) if P is not None and P_prev is not None else -1
                rows.append((k * 0.5, np.array(w, dtype=float), pm, asleep, cnt)); P_prev = P
                tc.run(g, 0.5)
            print("%s: dragging %s, moved %.0f cm, 47 at %s, body at %s" % (nm, was, moved, np.round(g.hero_pos()), np.round(rows[0][1])))
            for a in range(0, int(SECS) - 2, 3):
                i0, i1 = a * 2, (a + 3) * 2
                d = float(np.linalg.norm(rows[i1][1] - rows[i0][1]))
                pmx = max(r[2] for r in rows[i0 + 1:i1 + 1])
                print("   %4.0f-%-4.0f s: centre moved %5.1f cm, largest particle step / 0.5 s %5.1f cm, asleep %s, counter %s%s" % (
                      a, a + 3, d, pmx, rows[i1][3], rows[i1][4], "   <- soak window" if a == 4 or (a == 3) else ""))
            d47 = float(np.linalg.norm(rows[14][1] - rows[8][1]))
            print("   soak's window (4-7 s): %.1f cm" % d47)
    finally:
        try: g.close()
        except Exception as e: print("close:", e)


if __name__ == "__main__":
    main()
