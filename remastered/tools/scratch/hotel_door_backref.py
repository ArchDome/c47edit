"""Does a door's geometry point back at its door? Then a freed door whose geometry's address is in use again (243 "doors"
after two loads of C3_1's 241) can be told from the real one. Fresh level, then after N loads."""
import os, sys, struct, shutil
from collections import Counter, defaultdict
HERE = os.path.dirname(os.path.abspath(__file__)); T = os.path.dirname(HERE)
sys.path[:0] = [os.path.join(T, "re"), os.path.join(T, "tests")]
import headless, numpy as np
import test_checkpoint as tc, test_saves as ts, test_saves_all_levels as al, test_saves_hotel_doors as H
LV = "C3_1"; N = int(sys.argv[1]) if len(sys.argv) > 1 else 3
shutil.rmtree(ts.SAVES, ignore_errors=True)
g = headless.Game(None, cmds=["god 1"], lock=True, timeout=240, own_profile=True, plugins=[H.ASI])
call = lambda n, *a: g.plugin_call(H.ASI, n, a)
def look(tag):
    ds = [d for d, _ in H.scan(g)]; hit = Counter(); by = defaultdict(list)
    for d in ds:
        geo = g.p.u32(d + 0x91); by[geo].append(d); b = g.p.read(geo, 0x100)
        for o in range(0, 0xfd):
            if struct.unpack_from("<I", b, o)[0] == d: hit["geo+%#x" % o] += 1
            else:
                p = struct.unpack_from("<I", b, o)[0]
                if 0x100000 < p < 0x7fff0000 and o in range(0, 0x100):
                    try: q = g.p.read(p, 0x20)
                    except OSError: continue
                    for z in range(0, 0x1d):
                        if struct.unpack_from("<I", q, z)[0] == d: hit["[geo+%#x]+%#x" % (o, z)] += 1
    n = call("c47menu_sv_door", 0) and sum(1 for i in range(240, 250) if call("c47menu_sv_door", i))
    print("%s: %d doors (python), plugin has %d past index 239; %d geometries; back pointers: %s" % (tag, len(ds), n, len(by), hit.most_common(6)))
    for geo, l in by.items():
        if len(l) > 1:
            print("  geometry %#x shared by:" % geo)
            for d in l: print("    %#x: %s | flags %s" % (d, g.p.read(d, 0xa0).hex(), [k for k in range(0, 0xfd) if g.p.u32(geo + k) == d]))
try:
    al.to_level(g, al.ROW[LV], al.has_laptop(LV)); call("c47menu_sv_set_difficulty", 0); tc.run(g, 3)
    look("fresh")
    if "--open" in sys.argv:                       # as test_saves_hotel_doors: doors opened before the save
        ds = H.scan(g); sh = [d for d, _ in ds if H.show(g, d) == (False, False)]
        for d in sh[::20]: H.open_door(g, d)
        tc.run(g, 3)
    for i in range(30):
        g.press("f5"); tc.run(g, 1.5)
        if ts.quick_saves(): break
    for j in range(N):
        l0 = call("c47menu_sv_dbg") >> 8 & 0xff; g.take_log(); g.press("f9"); tc.run(g, 0.3)
        if not al.wait_load(g, call, l0, LV, al.has_laptop(LV), [0]): break
        look("load %d" % (j + 1))
    print("done, game alive:", g.alive())
except Exception as e: print("STOPPED:", repr(e)[:200], "alive", g.alive())
finally:
    g.close(); shutil.rmtree(ts.SAVES, ignore_errors=True)
