"""test_hunt_walls + every frame of every NPC from the recording plugin (mkrec.py): python walls_rec.py <delay> <rec.asi> [offset|plain]
Checks each guard's way three ways with the test's own box, away from doors: FRAME = one frame's corrected move goes through solid
scenery (a real crossing); CHORD = the straight line over 0.1 s cuts solid scenery; GAP = how far he is behind the engine's spot."""
import json, math, os, runpy, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); T0 = os.path.dirname(os.path.dirname(HERE)); sys.path[:0] = [os.path.join(T0, "tests"), T0, os.path.join(T0, "re")]
import headless, levelnav, test_hunt_ai as T
OUT = os.path.join(T0, "test-results", "rec_%s_%s.json" % (os.path.basename(sys.argv[2]).split(".")[0], sys.argv[1])); close0 = headless.Game.close
def close(g):
    try: analyse(g)
    except Exception as e: print("REC failed:", repr(e))
    return close0(g)
def analyse(g):
    asi = next(k for k in g.plugin_handles if "c47menu" in k); k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
    ex = lambda n: g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(n + b"\0")))
    R, fn = ex(b"c47menu_npc_rec"), ex(b"c47menu_npc_probe"); n = g.p.u32(R); raw = b""
    for i in range(0, n * 32, 1 << 20): raw += g.p.read(R + 4 + i, min(1 << 20, n * 32 - i))
    MAXB = 4000; boxes, outb, r4 = g.remote.alloc(bytes(24 * MAXB)), g.remote.alloc(bytes(MAXB)), g.remote.alloc(bytes(4))
    def hits(bs):
        r = b""
        for i in range(0, len(bs), MAXB):
            part = bs[i:i + MAXB]; g.p.write(boxes, b"".join(struct.pack("<6f", *x) for x in part))
            code = (b"\x56\x57\x53\xbe" + struct.pack("<I", boxes) + b"\xbf" + struct.pack("<I", outb) + b"\xbb" + struct.pack("<I", len(part)) + b"\x56\xb8" + struct.pack("<I", fn)
                    + b"\xff\xd0\x88\x07\x83\xc6\x18\x47\x4b\x75\xef\x5b\x5f\x5e\xa3" + struct.pack("<I", r4) + b"\xc2\x04\x00")
            g.remote._run(code, r4, 60); r += g.p.read(outb, len(part))
        return r
    def sweeps(steps):
        bs, idx = [], []
        for a, b in steps:
            m = int(math.dist(a, b) / 5) + 1; idx.append((len(bs), m + 1))
            for i in range(m + 1): bs.append([u + (v - u) * i / m + (110 if j == 1 else 0) for j, (u, v) in enumerate(zip(a, b))] + [3, 3, 3])
        r = hits(bs) if bs else b""
        return [next((bs[s + i][:3] for i in range(c) if r[s + i] == 1), None) for s, c in idx]
    doors = [tuple(d[1]) for d in levelnav.load(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")).door_objs]
    by = {}
    for i in range(n):
        ms, t = struct.unpack_from("<II", raw, i * 32); by.setdefault(t, []).append((ms, struct.unpack_from("<3f", raw, i * 32 + 8), struct.unpack_from("<3f", raw, i * 32 + 20)))
    out = {}; tot = [0, 0]; gaps = []
    for t, v in by.items():
        name = T.name_of(g, t) or hex(t); fr, ch = [], []
        for j in range(1, len(v)):
            if v[j][0] - v[j - 1][0] < 60 and 1 < math.dist(v[j][2], v[j - 1][2]) < 600: fr.append((j, v[j - 1][2], v[j][2]))
            q = next((x for x in reversed(v[max(0, j - 20):j]) if v[j][0] - x[0] >= 99), None)
            if q and v[j][0] - q[0] < 140 and 4 < math.dist(q[2], v[j][2]) < 600: ch.append((j, q[2], v[j][2]))
        for kind, L in ((0, fr), (1, ch)):
            for (j, a, b), w in zip(L, sweeps([(a, b) for _, a, b in L])):
                if w and min(math.dist(w, d) for d in doors) >= 180:
                    tot[kind] += 1
                    print("   %s %7.2f %-40s %s -> %s (%.0f cm) at %s" % (("FRAME", "CHORD")[kind], v[j][0] / 1000, name, [round(x) for x in a], [round(x) for x in b], math.dist(a, b), [round(x) for x in w]))
        out[name] = v; gaps += [math.dist(x[1], x[2]) for x in v]
    gaps.sort(); json.dump(out, open(OUT, "w"))
    print("REC %d records, %d NPCs; frame moves through solid: %d; 0.1 s chords through solid: %d; engine's step past him: 99 %% %.0f cm" % (n, len(by), tot[0], tot[1], gaps[int(len(gaps) * .99)] if gaps else 0), flush=True)
headless.Game.close = close
sys.argv = [os.path.join(HERE, "walls_run.py"), sys.argv[1], sys.argv[2], (sys.argv + ["offset"])[3]]
runpy.run_path(sys.argv[0], run_name="__main__")
