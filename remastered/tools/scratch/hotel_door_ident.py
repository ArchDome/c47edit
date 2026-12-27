"""What tells the hotel's doors apart: per door its geometry's object-table index and the chain of parents, on the fresh
level and after a save / load (review-1224 finding 1, part 2: 241 doors, only 85 with a name + local place of their own)."""
import os, sys, struct, shutil, pickle
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__)); T = os.path.dirname(HERE)
sys.path[:0] = [os.path.join(T, "re"), os.path.join(T, "tests")]
import headless, numpy as np
import test_checkpoint as tc, test_saves as ts, test_saves_all_levels as al, test_saves_hotel_doors as H
from test_saves_doors import door_state
LV = sys.argv[1] if len(sys.argv) > 1 else "C3_1"
shutil.rmtree(ts.SAVES, ignore_errors=True)
g = headless.Game(None, cmds=["god 1"], lock=True, timeout=240, own_profile=True, plugins=[H.ASI])
call = lambda n, *a: g.plugin_call(H.ASI, n, a)
def dump():
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4"); idx = {int(p): i for i, p in enumerate(raw) if p and p != 0xffffffff}
    out = []
    for d, k in H.scan(g):
        geo = g.p.u32(d + 0x91); ch = []; o = geo
        for _ in range(8):
            try: o = g.p.u32(o + 0x44); nm = g.p.cstr(g.p.u32(o + 0x34), 48); p = tuple(round(v, 1) for v in struct.unpack("<3f", g.p.read(o + 8, 12)))
            except OSError: break
            ch.append((nm, p))
        out.append(dict(d=d, k=k, i=idx[geo], ch=ch, st=door_state(g, d)[1:]))
    return out
try:
    al.to_level(g, al.ROW[LV], al.has_laptop(LV)); call("c47menu_sv_set_difficulty", 0); tc.run(g, 5)
    a = dump()
    for r in a[:6]: print(r)
    for i in range(30):
        g.press("f5"); tc.run(g, 1.5)
        if ts.quick_saves(): break
    l0 = call("c47menu_sv_dbg") >> 8 & 0xff; g.take_log(); g.press("f9"); tc.run(g, 0.3)
    print("load", al.wait_load(g, call, l0, LV, al.has_laptop(LV), [0])); b = dump()
    pickle.dump((a, b), open(sys.argv[2], "wb"))
    for nm, f in (("name + local", lambda r: r["k"]), ("+ parent", lambda r: (r["k"], str(r["ch"][:1]))), ("+ chain", lambda r: (r["k"], str(r["ch"]))), ("table index", lambda r: r["i"]), ("index + name", lambda r: (r["i"], r["k"]))):
        ca, cb = Counter(map(f, a)), Counter(map(f, b))
        print("%-14s distinct %d / %d of %d / %d; in both copies %d" % (nm, len(ca), len(cb), len(a), len(b), len(ca.keys() & cb.keys())))
    ma = {str((r["k"], r["ch"])): r["st"] for r in a}; mb = {str((r["k"], r["ch"])): r["st"] for r in b}
    df = [(k[:60], ma[k], mb[k]) for k in ma if k in mb and ma[k] != mb[k]]
    print("nothing was touched before the save, yet %d doors differ after the load (status, locked):" % len(df)); [print("  ", x) for x in df[:12]]
    print("locked before %d, after %d" % (sum(r["st"][1] for r in a), sum(r["st"][1] for r in b)))
finally:
    g.close(); shutil.rmtree(ts.SAVES, ignore_errors=True)
