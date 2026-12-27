"""Frame by frame around one wall crossing of test_hunt_walls: python walls_trace.py <delay> <c47menu.asi> <name> <from s> <to s>"""
import os, sys, struct, math
HERE = os.path.dirname(os.path.abspath(__file__)); T0 = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [os.path.join(T0, "tests"), T0, os.path.join(T0, "re")]
DELAY, ASI, NAME, A, B = float(sys.argv[1]), sys.argv[2], sys.argv[3], float(sys.argv[4]), float(sys.argv[5]); sys.argv = [sys.argv[0], "--track"]
import headless, test_hunt_walls as W
W.DELAY = DELAY; W.ASI = os.path.abspath(ASI)
adv = headless.Game.advance; S = {}
def advance(g, secs):
    if not (A < g.time() < B): return adv(g, secs)
    if not S:
        S["t"] = next(t for t in g.characters() if W.T.name_of(g, t) == NAME)
        asi = next(k for k in g.plugin_handles if "c47menu" in k); k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
        ex = lambda n: g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(n + b"\0")))
        S["d"] = ex(b"c47menu_npc"); S["e"] = ex(b"c47menu_npc_one"); S["p"] = ex(b"c47menu_npc_probe"); S["b"] = g.remote.alloc(bytes(24))
        if S["e"]: g.p.write(S["e"], struct.pack("<I", S["t"]))
    dt = struct.unpack("<d", g.p.read(g._vdt, 8))[0]
    def hit(p, h): g.p.write(S["b"], struct.pack("<6f", *p, *h)); return g.remote.call(S["p"], (S["b"],))
    for _ in range(max(1, int(round(secs / dt)))):
        p0 = S.get("pos"); g.step(1); p = g.char_pos(S["t"]); S["pos"] = p; d = struct.unpack("<11i", g.p.read(S["d"], 44))
        one = struct.unpack("<I11f", g.p.read(S["e"], 48))[1:] if S["e"] else ()
        def sweep(u, v):                      # the test's own box (3 cm, 1.1 m up, every 5 cm): first solid point on u -> v
            n = int(math.dist(u, v) / 5) + 1
            return next(([round(x + (y - x) * i / n) for x, y in zip(u, v)] for i in range(n + 1) if hit([x + (y - x) * i / n + (110 if j == 1 else 0) for j, (x, y) in enumerate(zip(u, v))], (3, 3, 3)) == 1), None)
        fr = (one[9], p[1], one[10]) if one else p; f0 = S.get("free"); S["free"] = fr
        if f0 and math.dist(f0, fr) < 600: print("  S %.3f held way %s -> %s (%.0f cm) solid %s | read way solid %s" % (g.time(), [round(v) for v in f0], [round(v) for v in fr], math.dist(f0, fr), sweep(f0, fr), sweep(p0, p) if p0 else None), flush=True)
        print("  F %.3f %s step %5.1f thin %d wide %d test %d npc %s | %s" % (g.time(), [round(v, 1) for v in p], math.dist(p, p0) if p0 else 0, hit((p[0], p[1] + 90, p[2]), (6, 30, 6)), hit((p[0], p[1] + 60, p[2]), (25, 50, 25)),
              hit((p[0], p[1] + 110, p[2]), (3, 3, 3)), d[:5], [round(v, 1) for v in one]), flush=True)
headless.Game.advance = advance
W.main()
