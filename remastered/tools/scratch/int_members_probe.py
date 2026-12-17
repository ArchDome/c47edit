"""Probe (saves, playtest 007 rollback): which INT member words does play change, and are their start values the same
in a fresh copy of the level? Two games into C1_4 (real route), each: member blocks 3 s in (A / A2); game 1 then makes
Lei Ling escort 47 to her room (her state EscortHitmanToRoom, 47 kept 2 m behind her) and reads the blocks again
after ~40 s (B). Printed per character: the words with B != A that are not strings and not pointers (saves.rs
mem_restore's rule), with A, A2, B - "start same" = A == A2 (a value a fresh level starts with again, not a handle).
"""
import os, struct, sys, time, threading
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import numpy as np
import test_checkpoint as tc
import test_saves_alert as ta
import test_saves_c1_4 as t14

def blocks(g):
    out = {}
    for nm, t in tc.chars(g).items():
        try:
            vm = g.p.u32(t + 0xa43); b, e = g.p.u32(vm + 0xe0), g.p.u32(vm + 0xe4)
            sl, sn = g.p.u32(vm + 0xc2), g.p.u32(vm + 0xca)
            strs = set()
            for i in range(min(sn, 256)):
                o = g.p.u32(sl + 4 * i); strs |= {o, o + 4, o + 8, o + 12}
            out[nm] = (g.p.read(b, e - b), strs)
        except OSError: pass
    return out

def ptr(v): return 0x00400000 <= v < 0x7fff0000 and v & 3 == 0

res = {}
def game(k, escort):
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[tc.ASI])
    try:
        t14.to_level(g); tc.run(g, 3.0)
        res["A%d" % k] = blocks(g)
        if escort:
            cs = tc.chars(g); lei = cs["Concubine"]
            ta.set_state(g, lei, "C1_4_Lei.EscortHitmanToRoom")
            path = []
            for i in range(80):
                lp = np.array(g.char_pos(lei)); hp = np.array(g.hero_pos()); d = lp - hp; dist = np.linalg.norm(d[[0, 2]])
                if dist > 250: tc.move(g, g.hero(), lp - d / max(dist, 1) * 200)
                tc.run(g, 0.5); s = ta.state(g, lei)
                if not path or path[-1] != s: path.append(s)
                if s and s.endswith("WaitingInRoom"): tc.run(g, 2.0); break
            print("Lei Ling's states:", path)
            res["B"] = blocks(g)
    finally:
        g.close()

th = threading.Thread(target=game, args=(2, False)); th.start()
game(1, True); th.join()
A, A2, B = res.get("A1", {}), res.get("A2", {}), res.get("B", {})
for nm in sorted(B):
    if nm not in A: continue
    a, strs = A[nm]; b, _ = B[nm]; a2 = A2.get(nm, (b"", set()))[0]
    rows = []
    for o in range(0, min(len(a), len(b)) & ~3, 4):
        if o in strs: continue
        va, vb = struct.unpack_from("<I", a, o)[0], struct.unpack_from("<I", b, o)[0]
        if va == vb or ptr(va) or ptr(vb): continue
        v2 = struct.unpack_from("<I", a2, o)[0] if len(a2) >= o + 4 else None
        fb = struct.unpack("<f", struct.pack("<I", vb))[0]
        kind = "float" if 1e-6 < abs(fb) < 1e7 else ("ref?" if vb >> 18 and vb & 0x3ffff < 0x4000 else "int")
        rows.append("+%#05x A %#010x A2 %s B %#010x %s%s" % (o, va, "%#010x" % v2 if v2 is not None else "-", vb, kind,
                                                            "  start same" if v2 == va else ""))
    if rows:
        print(nm); [print("   ", r) for r in rows]
