"""Scratch (playtest 004: "audio cut out when the VIP room got busy"): how many sound buffers does the game set up?
Hitman.cfg <Sound NumBuffers=".."> (EngineData clamps it to 3..16; GOG default 8). Boots C1_4 with Sound.dll and
prints the engine log lines about buffers (Sound.dll: "Allocated Buffers %d BufferSize %d kb", "Buffers %d", ...).
usage: python sound_buffers_probe.py [numbuffers]   (writes the TEST install's Hitman.cfg, restores it after)"""
import os, sys, re, shutil, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
n = sys.argv[1] if len(sys.argv) > 1 else None
cfg = os.path.join(headless.GAME, "Hitman.cfg"); bak = cfg + ".rrprobe"
shutil.copy2(cfg, bak)
try:
    if n:
        t = open(cfg, encoding="latin-1").read(); t = re.sub(r'NumBuffers="\d+"', 'NumBuffers="%s"' % n, t)
        open(cfg, "w", encoding="latin-1", newline="").write(t)
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, sound=True, cmds=["god 1"])
    try:
        g.capture_log(); g.advance(3.0)
        import struct
        si = g.sysinterface()
        print("cfg NumBuffers %s: sysi+0xe1 = %d, +0xdd %d, +0xe5 %d" % (n, struct.unpack("<i", g.p.read(si + 0xe1, 4))[0],
              struct.unpack("<i", g.p.read(si + 0xdd, 4))[0], g.p.read(si + 0xe5, 1)[0]))
        import mem, numpy as np, itertools
        for base, size, typ in mem.regions(g.p):
            if size > 64 << 20: continue
            try: b = g.p.read(base, size)
            except OSError: continue
            for vols in set(itertools.permutations((80, 80, 90))):
                pat = struct.pack("<4i", *vols, 1)
                i = b.find(pat)
                while i >= 0:
                    print("  settings block? at %#x (+0xd1 = %#x): vols %s, MusicQuality 1, NumBuffers %d, UseHW %d"
                          % (base + i, base + i - 0xd1, vols, struct.unpack_from("<i", b, i + 16)[0], b[i + 20]))
                    i = b.find(pat, i + 1)
        print("log lines:", len(g.log))
        for l in g.take_log():
            if re.search(r"(?i)buffer|channel|eax", l): print("  ", l.strip()[-100:])
    finally:
        g.close()
finally:
    shutil.copy2(bak, cfg); os.remove(bak)
