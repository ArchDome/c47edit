"""Playtest 006: "slow motion + shooting: some guards still float in the air". test_lure's C1_2 copy (the door guard
9 m ahead), first person, silenced pistol aimed level at him; bullet time (scale SCALE, default 0.1) at FPS (165) lockstep,
SHOTS shots (default 4) 0.3 game s apart; then the body updates are logged: every body object the update runs for
(test stub at 0xfe59660's entry, a 16-entry ring), its top particle height above the guard's start and the sleep flag.
python tools/scratch/mv_rd_shot.py [--stock]"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
os.environ.setdefault("LURE_DY", "0")
import headless
import test_lure as L
import numpy as np
PB = 0x0fcc0000; RD_UPDATE = 0x0fe59660
PL = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins")
fps = float(os.environ.get("FPS", "165")); scale = float(os.environ.get("SCALE", "0.1")); shots = int(os.environ.get("SHOTS", "4"))
stock = "--stock" in sys.argv
path, rel = L.build_level()
g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1", "giveall"],
                  plugins=([] if stock else [os.path.join(PL, "c47turn.asi")]) + [L.ASI])
try:
    g.advance(1.5)
    guard, fire = L.aim(g)
    ground = g.char_pos(guard)[1]
    dlc = g.p.modules()["hitmandlc.dlc"]; site = RD_UPDATE - PB + dlc
    orig = g.p.read(site, 9)
    print("update entry bytes", orig.hex())
    # ring of the last 16 distinct-ish bodies: [idx] then 16 slots. stub: mov eax,[idx] ; and eax,15 ; mov [ring+eax*4],ecx ; inc [idx]
    buf = g.remote.alloc(bytes(4 + 64))
    code = (b"\x50\xa1" + struct.pack("<I", buf) + b"\x83\xe0\x0f\x89\x0c\x85" + struct.pack("<I", buf + 4)
            + b"\xff\x05" + struct.pack("<I", buf) + b"\x58" + orig)
    stub = g.remote.alloc(code + bytes(5)); j = stub + len(code)
    g.patch_memory(j, b"\xe9" + struct.pack("<i", site + 9 - (j + 5)))
    g.patch_memory(site, b"\xe9" + struct.pack("<i", stub - (site + 5)) + b"\x90" * 4)
    si = g.sysinterface()
    hp = lambda: struct.unpack("<i", g.p.read(guard + 0x3024, 4))[0]
    for _ in range(shots):                                  # shots in normal time (30 fps), bullet time from the first hit on
        fire(); g.step(6); print("shot %d: guard health %d" % (_ + 1, hp()))
        if hp() <= 0: break
    g.p.write(g._vdt, struct.pack("<d", 1.0 / fps)); g.p.write(si + 0x398d, struct.pack("<f", scale)); g.step(2)
    t0 = g.time()
    def bodies():
        return sorted(set(g.p.u32(buf + 4 + 4 * k) for k in range(16)) - {0})
    per = max(1, int(round(fps * 0.25 / scale)))
    while g.time() - t0 < float(os.environ.get("SECS", "5")):
        g.step(per)
        row = []
        for b in bodies():
            try:
                parts = g.p.u32(g.p.u32(b + 0x14) + 0xf); n = g.p.u32(g.p.u32(b + 0x14) + 0x28)
                ys = [struct.unpack("<f", g.p.read(parts + 0x39 * k + 0x10, 4))[0] for k in range(min(n, 16))]
                row.append("%08x n%d top %+.0f low %+.0f sleep %d steps %d still %d" % (b, n, max(ys) - ground, min(ys) - ground,
                           g.p.read(b + 0x43, 1)[0], struct.unpack("<i", g.p.read(b + 0x44, 4))[0], struct.unpack("<i", g.p.read(b + 0x1b4, 4))[0]))
            except OSError: row.append("%08x ?" % b)
        print("t %.2f  guard y %+.0f  calls %d | %s" % (g.time() - t0, g.char_pos(guard)[1] - ground, g.p.u32(buf), " | ".join(row)))
finally:
    g.close()
