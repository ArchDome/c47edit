"""Automated test: 16 sound channels (switch sound_channels; playtest 004: "audio cut out when the VIP room by the
fountain got busy").

How many sounds play at once is Hitman.cfg <Sound NumBuffers="..">: GOG ships 8 (the owner's playtest copy too).
EngineData's config reader clamps it to 3..16 and passes it to the sound system ([sysi+0x38f5] vfunc 0x3c(UseHW,
UseStreaming, NumBuffers)); 16 is the most the game takes. The installer (c47rr_install.sound_channels) raises it to 16
and notes the old number for uninstall; build_mod does the same to the test install.
  1. static: install-step round trip on a copy of the clean Hitman.cfg: 8 -> 16, note written, uninstall -> 8 and the
     file byte-identical to the original; a cfg already at 16 is left alone.
  2. game: the test install's Hitman.cfg says 16 and C1_4 boots with Sound.dll using it - the engine's settings block
     in memory (three volumes 80 / 80 / 90, MusicQuality 1, then NumBuffers; found by scratch/sound_buffers_probe.py)
     holds 16.
`--stock`: part 2 with the clean Hitman.cfg (expected FAIL: 8).
"""
import os, re, shutil, struct, sys, tempfile, itertools
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "installer"))
import headless, mem, build_mod as B, c47rr_install as I

FRESH_CFG = os.path.join(C47, "Hitman Codename 47 GOG FRESH", "Hitman.cfg")

def static():
    d = tempfile.mkdtemp(prefix="c47snd_", dir=headless.RUNS)
    try:
        cfg = os.path.join(d, "Hitman.cfg"); shutil.copy2(FRESH_CFG, cfg); orig = open(cfg, "rb").read()
        I.sound_channels(d, B); after = B.numbuffers(open(cfg, encoding="latin-1").read())
        noted = os.path.exists(os.path.join(d, I.CFG_NOTE))
        I.sound_channels(d, B); again = B.numbuffers(open(cfg, encoding="latin-1").read())   # second install: no change
        I.sound_channels(d, None, uninstall=True); back = open(cfg, "rb").read()
        print("static: %d -> %d (note %s), reinstall %d, uninstall identical to the original %s"
              % (B.numbuffers(orig.decode("latin-1")), after, noted, again, back == orig))
        return after == 16 and noted and again == 16 and back == orig
    finally:
        shutil.rmtree(d, ignore_errors=True)

def game(stock):
    cfg = os.path.join(headless.GAME, "Hitman.cfg"); bak = cfg + ".rrtest"
    if stock: shutil.copy2(cfg, bak); shutil.copy2(FRESH_CFG, cfg)
    try:
        want = B.numbuffers(open(cfg, encoding="latin-1").read())
        g = headless.Game("C1_HongKong/C1_4.zip", lock=True, sound=True, cmds=["god 1"])
        try:
            g.advance(3.0); found = []
            for base, size, typ in mem.regions(g.p):
                if size > 64 << 20: continue
                try: b = g.p.read(base, size)
                except OSError: continue
                for vols in set(itertools.permutations((80, 80, 90))):
                    i = b.find(struct.pack("<4i", *vols, 1))
                    while i >= 0:
                        found.append(struct.unpack_from("<i", b, i + 16)[0]); i = b.find(struct.pack("<4i", *vols, 1), i + 1)
        finally:
            g.close()
    finally:
        if stock: shutil.copy2(bak, cfg); os.remove(bak)
    print("game: Hitman.cfg NumBuffers %s, the engine's settings block %s" % (want, found))
    return want == 16 and found == [16]

def main():
    stock = "--stock" in sys.argv
    ok = (True if stock else static()) and game(stock)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
