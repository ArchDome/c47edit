"""C47: restart one character's walk to a point from code (h2-ragdoll lane; recipe in tasks/notes/re-h2-walkers.md).

C1_4 real route, headless (tools/re/headless.py: hidden desktop, own game process). A waiter is watched for 12 s
(positions, TLO +0x8c5 path, +0x8ee gait, +0xa43 observer); then, ON THE GAME THREAD (g.game_thread_call), the
scripts' own WalkToAbsolute native (HitmanDlc 0xfdfebd0, thiscall(tlo, float pos[3]), ret 4) sends him back to the
spot he was at 12 s earlier (a point he walked through, so on the walk mesh). Then 15 s of positions / path state.
    python c47_walk_probe.py [--run]      # --run: RunToAbsolute (0xfdfee20) instead
"""
import os, struct, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import test_checkpoint as tc
import test_saves_all_levels as al

WALK_ABS, RUN_ABS = 0x0fdfebd0, 0x0fdfee20

def state(g, t):
    path = g.p.u32(t + 0x8c5)
    n = g.p.u32(path + 8) if path else 0
    end = struct.unpack("<3f", g.p.read(g.p.u32(path + 0xc) + 16 * (n - 1) + 4, 12)) if path and 0 < n < 500 else None
    return dict(path=hex(path), n=n, end=None if end is None else np.array(end).round(), dist=round(struct.unpack("<f", g.p.read(t + 0x8de, 4))[0]),
                gait=g.p.u32(t + 0x8ee), result=g.p.u32(t + 0x7db), observer=hex(g.p.u32(t + 0xa43)), req=hex(g.p.u32(t + 0x8e2)))

def walk_to(g, t, pos, fn_addr):
    v = g.remote.alloc(struct.pack("<3f", *pos))
    fn = g.p.modules()["hitmandlc.dlc"] + (fn_addr - 0x0fcc0000)
    code = (bytes([0x68]) + struct.pack("<I", v) + bytes([0xb9]) + struct.pack("<I", t) + bytes([0xb8]) + struct.pack("<I", fn)
            + bytes([0xff, 0xd0, 0xc2, 0x04, 0x00]))                    # push pos; mov ecx, tlo; call fn; ret 4
    g.game_thread_call(g.remote.alloc(code), 0); g.step(1)

def main():
    fn_addr = RUN_ABS if "--run" in sys.argv else WALK_ABS
    asi = tc.ASI
    g = headless.Game(None, cmds=["god 1", "invisible 1"], lock=True, timeout=240, own_profile=True, plugins=[asi])
    call = lambda name, *a: g.plugin_call(asi, name, a)
    try:
        al.to_level(g, al.ROW["C1_4"], True)
        for i in range(6):
            if not (call("c47menu_sv_state") >> 1) & 1: break
            g.press("esc"); tc.run(g, 5.0)
        tc.run(g, 5.0)
        cs = tc.chars(g)
        print("waiters:", [n for n in cs if "aiter" in n])
        # watch every waiter 12 s, pick one that moved
        ws = {n: t for n, t in cs.items() if "aiter" in n and al.dead(g, t) is False}
        track = {n: [] for n in ws}
        for k in range(24):
            for n, t in ws.items(): track[n].append(al.pos(g, t))
            tc.run(g, 0.5)
        moved = {n: max(np.linalg.norm(p - track[n][0]) for p in track[n] if p is not None) for n in ws}
        print("moved in 12 s:", {n: round(m) for n, m in moved.items()})
        who = max(moved, key=moved.get); t = ws[who]
        tr = [p for p in track[who] if p is not None]
        far = max(tr, key=lambda p: np.linalg.norm(p - tr[-1]))
        print("picked %s, now %s, target %s (%.0f cm away)" % (who, tr[-1].round(), far.round(), np.linalg.norm(far - tr[-1])))
        print("before:", state(g, t))
        walk_to(g, t, far, fn_addr)
        print("call returned, game alive:", g.alive())
        for k in range(30):
            tc.run(g, 0.5)
            if k % 3 == 0:
                p = al.pos(g, t); s = state(g, t)
                print("  +%4.1f s  pos %s  to target %5.0f cm  %s" % ((k + 1) * 0.5, p.round(), np.linalg.norm(p - far), s))
        print("game alive at the end:", g.alive())
    finally:
        g.close()

if __name__ == "__main__":
    main()
