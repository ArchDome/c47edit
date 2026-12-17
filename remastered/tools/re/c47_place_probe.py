"""C47: does the saves placement (vfunc 0x5a0) freeze a walking waiter, and does re-walking the old path end revive
his script? (h2-ragdoll lane; re-h2-walkers.md "placement").

C1_4 real route, headless, fresh level (no F5/F9: the saves bisect showed the placement alone stops them).
AsianWaiter_Yellow is watched until he walks (TLO +0x8c5 path), then ON THE GAME THREAD he is placed at his own spot
exactly as saves.rs does it (vfunc 0x190(&m, &q) -> vfunc 0x5a0(&m, &q)).
    python c47_place_probe.py place        # placement only: watch 40 s
    python c47_place_probe.py rewalk       # placement, then WalkToAbsolute (0xfdfebd0) to the path end he had
Pass for rewalk = he reaches the old end AND later walks somewhere else (his script got OBS_PATHFINISHED and went on).
"""
import os, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import test_checkpoint as tc
import test_saves_all_levels as al
from c47_walk_probe import state, walk_to, WALK_ABS

WHO = "AsianWaiter_Yellow"

def place_self(g, t):
    m = g.remote.alloc(bytes(52)); q = g.remote.alloc(bytes(16))
    P = lambda v: struct.pack("<I", v)
    code = (b"\x68" + P(q) + b"\x68" + P(m) + b"\xb9" + P(t) + b"\x8b\x01\xff\x90" + P(0x190)     # vfunc 0x190(&m, &q)
            + b"\x68" + P(q) + b"\x68" + P(m) + b"\xb9" + P(t) + b"\x8b\x01\xff\x90" + P(0x5a0)   # vfunc 0x5a0(&m, &q)
            + b"\xc2\x04\x00")
    g.game_thread_call(g.remote.alloc(code), 0); g.step(1)

def flags(g, t):
    return "941=%d 7db=%d" % (g.p.read(t + 0x941, 1)[0], g.p.u32(t + 0x7db))

def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "place"
    g = headless.Game(None, cmds=["god 1", "invisible 1"], lock=True, timeout=240, own_profile=True, plugins=[tc.ASI])
    call = lambda name, *a: g.plugin_call(tc.ASI, name, a)
    try:
        al.to_level(g, al.ROW["C1_4"], True)
        for i in range(6):
            if not (call("c47menu_sv_state") >> 1) & 1: break
            g.press("esc"); tc.run(g, 5.0)
        tc.run(g, 5.0)
        t = tc.chars(g)[WHO]
        end = None
        for k in range(60):                          # until he is mid-walk with a path
            s = state(g, t)
            if s["n"] > 1 and s["end"] is not None and np.linalg.norm(s["end"] - al.pos(g, t)) > 300: end = s["end"]; break
            tc.run(g, 0.5)
        print("before: pos %s %s %s" % (al.pos(g, t).round(), state(g, t), flags(g, t)))
        if end is None: print("never walking"); return
        place_self(g, t)
        print("placed: pos %s %s %s" % (al.pos(g, t).round(), state(g, t), flags(g, t)))
        if mode == "rewalk":
            tc.run(g, 0.5); walk_to(g, t, end, WALK_ABS)
            print("re-walk to %s sent" % end)
        p_prev = al.pos(g, t); reached = False; later = 0.0
        for k in range(80):
            tc.run(g, 0.5)
            p = al.pos(g, t)
            if mode == "rewalk" and np.linalg.norm(p - end) < 60: reached = True
            if reached and np.linalg.norm(p - end) > 150: later = max(later, float(np.linalg.norm(p - end)))
            if k % 6 == 0: print("  +%4.1f s pos %s  %s %s" % ((k + 1) * 0.5, p.round(), state(g, t), flags(g, t)))
        moved = float(np.linalg.norm(al.pos(g, t) - p_prev))
        print("RESULT mode=%s moved %.0f cm over 40 s; reached old end %s; moved on after it %.0f cm; alive %s"
              % (mode, moved, reached, later, g.alive()))
    finally:
        g.close()

if __name__ == "__main__":
    main()
