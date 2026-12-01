"""Which decal path does a bullet hit take? test_lure set-up, test-only counters on HitmanDlc 0xfdd7cf1 (push esi; call
[eax+4] = the EngineData decal manager) and 0xfdd7d38 (mov ecx,ebx; call [edx+0x454] = the target's own decal), then
N shots (env SHOTS, default 3). Also prints vfunc 0x454's address (module + offset) of the target.
python tools/scratch/mv_decal_path.py"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import test_lure as L
PB = 0x0fcc0000
path, rel = L.build_level()
g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[L.ASI])
try:
    g.advance(1.5)
    dlc = g.p.modules()["hitmandlc.dlc"]; r = lambda a: a - PB + dlc
    cnt = g.remote.alloc(bytes(64))
    s1 = r(0xfdd7cf1); assert g.p.read(s1, 6) == bytes.fromhex("56ff5004eb49"), g.p.read(s1, 6).hex()
    c1 = b"\xff\x05" + struct.pack("<I", cnt) + b"\x56\xff\x50\x04"
    st1 = g.remote.alloc(c1 + bytes(5)); j = st1 + len(c1); g.patch_memory(j, b"\xe9" + struct.pack("<i", r(0xfdd7d40) - (j + 5)))
    g.patch_memory(s1, b"\xe9" + struct.pack("<i", st1 - (s1 + 5)) + b"\x90")
    s2 = r(0xfdd7d38); assert g.p.read(s2, 8) == bytes.fromhex("8bcbff9254040000"), g.p.read(s2, 8).hex()
    c2 = (b"\xff\x05" + struct.pack("<I", cnt + 4) + b"\x89\x1d" + struct.pack("<I", cnt + 8)
          + b"\x8b\xcb\xff\x92\x54\x04\x00\x00")
    st2 = g.remote.alloc(c2 + bytes(5)); j = st2 + len(c2); g.patch_memory(j, b"\xe9" + struct.pack("<i", r(0xfdd7d40) - (j + 5)))
    g.patch_memory(s2, b"\xe9" + struct.pack("<i", st2 - (s2 + 5)) + b"\x90\x90\x90")
    s0 = r(0xfdd76d0); assert g.p.read(s0, 5) == bytes.fromhex("558bec6aff")
    c0 = b"\xff\x05" + struct.pack("<I", cnt + 12) + b"\x55\x8b\xec\x6a\xff"
    st0 = g.remote.alloc(c0 + bytes(5)); j = st0 + len(c0); g.patch_memory(j, b"\xe9" + struct.pack("<i", r(0xfdd76d5) - (j + 5)))
    g.patch_memory(s0, b"\xe9" + struct.pack("<i", st0 - (s0 + 5)))
    s3 = r(0xfdd7b37); assert g.p.read(s3, 5) == bytes.fromhex("a900002000")
    c3 = (b"\xff\x05" + struct.pack("<I", cnt + 16) + b"\xa3" + struct.pack("<I", cnt + 20)
          + b"\x89\x1d" + struct.pack("<I", cnt + 24) + b"\xa9\x00\x00\x20\x00")
    st3 = g.remote.alloc(c3 + bytes(5)); j = st3 + len(c3); g.patch_memory(j, b"\xe9" + struct.pack("<i", r(0xfdd7b3c) - (j + 5)))
    g.patch_memory(s3, b"\xe9" + struct.pack("<i", st3 - (s3 + 5)))
    guard, fire = L.aim(g)
    if os.environ.get("KEY"):                                    # another weapon (c47menu quick key)
        headless.Game.KEYS.setdefault(os.environ["KEY"], (ord(os.environ["KEY"]), 0x07 if os.environ["KEY"] == "6" else 0x05))
        g.press(os.environ["KEY"]); g.advance(2.0)
    for _ in range(int(os.environ.get("SHOTS", "3"))):
        fire(); g.advance(1.0)
    a, b, tgt, e, nc, fl, ob = struct.unpack("<7I", g.p.read(cnt, 28))
    print("0xfdd76d0 entered %d; candidates %d (last flags %#x, obj %#x %s); manager path %d, vfunc 0x454 path %d" % (
        e, nc, fl, ob, "", a, b))
    if tgt:
        f = g.p.u32(g.p.u32(tgt) + 0x454); mods = g.p.modules()
        m = max((k for k, v in mods.items() if v <= f), key=lambda k: mods[k])
        print("target %#x vfunc 0x454 = %s+%#x" % (tgt, m, f - mods[m]))
finally:
    g.close()
