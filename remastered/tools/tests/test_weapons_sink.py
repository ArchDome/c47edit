"""Live test: a weapon that ends up over water sinks like a body (owner playtest 035: "Make sure weapons fall through
water too"; features water_walls / water_splash / wide_sea, tools/rr_water_walls.py).

Per water level (test install copy, god + invisible + giveall, no sound, no plugins): 47 is put LIFT cm over the water
and lets go of a gun at once (Beretta 92, then Hardballer ...) (MSG_DROPITEM: the engine's own drop, 0xfd9e2a0, wakes the item's rigid body at
his hand - the way a gun gets into the water when its holder is shot at the edge or 47 drops it falling; moving an item
that is already lying and re-waking its rigid body from a test crashed the game, tasks/notes/weapon-audio-water.md).
Its height is read every 0.25 s for SECS s. Pass per spot: it ends more than DEPTH cm under the water surface (or on
the pool floor, under the surface) - not resting on the surface.
Spots (water surface heights from the level data, tasks/notes/weapon-audio-water.md):
  C1_4 sea (OceanWater, y -686), Lee Hong's garden stream (River Surface, y -800), C2_1 harbour (WaterTop, y -414),
  C2_2 harbour (WaterTop, y 415, Shot 1), C3_1 pool (WaterDefineBox top -56, floor -150), C4_1 river (y -50) and under
  bridge 2 (its water sheet is Shot 1).
--stock: the clean install's levels (expected FAIL: C2_2's harbour water is a floor there).   exit 0 = pass
python tests/test_weapons_sink.py [--stock] [C2_2 ...]
"""
import glob, os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "scratch"))
import headless
import numpy as np
import test_checkpoint as tc

RUN_ALONE = False
FRESH = os.path.join(os.path.dirname(TOOLS), "Hitman Codename 47 GOG FRESH")
SECS = 6
DEPTH = 60.0
GUNS = ("Beretta92", "Hardballer", "DesertEagle", "Uzi", "HKMP5")
STOCK = "--stock" in sys.argv   # the clean install's levels: expected FAIL (C2_2's harbour water is a floor there)
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (batch 13 notes: tasks/notes/audit-batch13.md)
LIFT = 200.0                                  # 47 is put this high over the water
# (level, label, spot x, z, water surface y, floor y under it or None)
SPOTS = [("C1_4", "sea", 0.0, 30000.0, -686.0, None),
         ("C1_4", "garden stream", -4180.0, 6400.0, -800.0, None),
         ("C2_1", "harbour", -2000.0, 4000.0, -414.0, None),
         ("C2_2", "harbour", -6000.0, -11000.0, 415.0, None),
         ("C3_1", "pool", 0.0, 4400.0, -56.0, -150.0),
         ("C4_1", "river", 18900.0, -7200.0, -50.0, None),
         ("C4_1", "river under bridge 2", 52700.0, 16800.0, -50.0, None)]
P = lambda v: struct.pack("<I", v)

def level_path(tag, stock):
    root = FRESH if stock else headless.GAME
    src = glob.glob(os.path.join(root, "C*", tag + ".zip"))[0]
    ch = os.path.basename(os.path.dirname(src))
    path, rel = headless.private_level(ch); shutil.copy2(src, path)
    return path, rel

def getpos(g, o):
    m = g.remote.alloc(bytes(64)); q = g.remote.alloc(bytes(16))
    g.remote.call(tc._vf(g, o, 0x190), (m, q), this=o)
    return m, np.array(struct.unpack("<3f", g.p.read(q, 12)))

def drop(g, wrapper):
    """MSG_DROPITEM to 47 for `wrapper` on the game thread (scratch/item_msg_probe.py send)."""
    rb = g.p.modules()["hitmandlc.dlc"] - 0x0fcc0000
    buf = g.remote.alloc(bytes(0x80)); name = g.remote.alloc(b"rItem\0"); mid = tc._msg(g, "MSG_DROPITEM"); h = g.hero()
    ref = g.p.u32(wrapper - 4)
    code = (b"\x60" + b"\xb9" + P(buf) + b"\xb8" + P(0x0fe80250 + rb) + b"\xff\xd0"
            + b"\x68" + P(ref) + b"\x68" + P(name) + b"\xb9" + P(buf) + b"\xb8" + P(0x0fe80610 + rb) + b"\xff\xd0"
            + b"\x6a\x00" + b"\x68" + P(buf) + b"\x68" + P(mid) + b"\xb9" + P(h) + b"\x8b\x01" + b"\xff\x90" + P(0x268)
            + b"\xb9" + P(buf) + b"\xb8" + P(0x0fe803f0 + rb) + b"\xff\xd0" + b"\x61\xc2\x04\x00")
    g.game_thread_call(g.remote.alloc(code), 0); g.step(2)

def run_level(tag, spots, stock):
    path, rel = level_path(tag, stock)
    out = []; used = set()
    g = headless.Game(rel.replace("\\", "/"), lock=True, timeout=150, cmds=["god 1", "invisible 1", "giveall"])
    try:
        g.advance(2); g.press("esc"); g.advance(1)
        for label, x, z, surf, floor in spots:
            inv = [(w, m) for w, m, a in tc.inventory(g)]            # a gun not dropped yet (giveall gives only once)
            ws = [w for pref in GUNS for w, m in inv if m == pref and w not in used]
            if not ws: out.append((label, False, "no gun left in the inventory: %s" % [m for w, m in inv])); continue
            w = ws[0]; used.add(w)
            tc.move(g, g.hero(), (x, surf + LIFT, z)); g.step(1)        # 47 in the air over the water ...
            drop(g, w)                                                  # ... lets go of the gun: the engine's own drop
            ys = []
            for _ in range(SECS * 4):
                g.advance(0.25)
                if not g.alive(): break
                ys.append(float(getpos(g, w)[1][1]))
            if not ys: out.append((label, False, "game died")); break
            end = ys[-1]
            lim = (floor + 20.0) if floor is not None else (surf - DEPTH)
            ok = end < lim
            out.append((label, ok, "47 at (%d, %d, %d) drops it: heights every 0.5 s %s -> end %d (pass < %d)"
                        % (x, surf + LIFT, z, [round(v) for v in ys[1::2]], end, lim)))
    finally:
        g.close()
        try: os.remove(path)
        except OSError: pass
    return out

def main():
    stock = STOCK
    only = [a for a in sys.argv[1:] if not a.startswith("--")]
    levels = []
    for s in SPOTS:
        if (not only or s[0] in only) and s[0] not in levels: levels.append(s[0])
    res = {}
    for tag in levels:
        for label, ok, txt in run_level(tag, [s[1:] for s in SPOTS if s[0] == tag], stock):
            res["%s %s" % (tag, label)] = ok
            print("  %s %s: %s  %s" % (tag, label, "ok" if ok else "FLOATS/STOPS", txt), flush=True)
    ok = bool(res) and all(res.values())
    print("  %s" % res)
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
