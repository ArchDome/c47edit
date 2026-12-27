"""Automated test: 16 sound channels (switch sound_channels; playtest 004: "audio cut out when the VIP room by the
fountain got busy").

How many sounds play at once is Hitman.cfg <Sound NumBuffers="..">: GOG ships 8 (the owner's playtest copy too).
EngineData's config reader clamps it to 3..16 and passes it to the sound system ([sysi+0x38f5] vfunc 0x3c(UseHW,
UseStreaming, NumBuffers)); 16 is the most the game takes. The installer (c47rr_install.sound_channels) raises it to 16
and notes the old number for uninstall; build_mod does the same to the test install.
  1. static: install-step round trip on a copy of the clean Hitman.cfg: 8 -> 16, note written, uninstall -> 8 and the
     file byte-identical to the original; a cfg already at 16 is left alone.
  2. game: the test install's Hitman.cfg says 16 and C1_4 boots with Sound.dll using it - the engine's settings block
     in memory (the three volumes, MusicQuality, then NumBuffers; found by scratch/sound_buffers_probe.py) holds 16.
     The volumes and MusicQuality are read from the Hitman.cfg the game boots with (any order of the three volumes:
     the fixed 80 / 80 / 90 of the GOG file missed once the test install had MusicVol 90; review Q61).
`--stock`: part 2 with the clean Hitman.cfg, in a private copy of the test install under build/ (expected FAIL: 8).
"""
import os, re, shutil, struct, sys, tempfile, itertools
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "installer"))
import headless, mem, build_mod as B, c47rr_install as I

FRESH_CFG = os.path.join(C47, "Hitman Codename 47 GOG FRESH", "Hitman.cfg")
STOCK = "--stock" in sys.argv     # module switch for tests/mutate.py: part 2 with the clean Hitman.cfg (8 buffers)
MUTATE = [("const", "STOCK", True)]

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

def cfg_block(text):
    """(SfxVol, MusicVol, SpeechVol), MusicQuality from Hitman.cfg's <Sound ...> element (None if one is missing)."""
    m = re.search(r"<Sound\b[^>]*>", text, re.I); el = m.group(0) if m else ""
    def num(k):
        v = re.search(r'\b%s="(-?\d+)"' % k, el); return int(v.group(1)) if v else None
    vols = tuple(num(k) for k in ("SfxVol", "MusicVol", "SpeechVol"))
    return (None if None in vols else vols), num("MusicQuality")

def game(stock):
    # stock: the clean Hitman.cfg in a PRIVATE copy of the test install (as test_startlog --game). It used to be copied
    # over the SHARED TEST install's Hitman.cfg for the whole game while the test was not RUN_ALONE: every game started
    # meanwhile got the clean key bindings, and a test that snapshots Hitman.cfg (cfg_keys / cfg_keep) at that moment
    # would have put the clean file back for good.
    shared = headless.GAME; dest = None
    if stock:
        import time
        dest = os.path.join(C47, "build", "sound_channels_stock_%d" % int(time.time()))
        shutil.copytree(shared, dest); shutil.copy2(FRESH_CFG, os.path.join(dest, "Hitman.cfg")); headless.GAME = dest
    cfg = os.path.join(headless.GAME, "Hitman.cfg")
    try:
        text = open(cfg, encoding="latin-1").read(); want = B.numbuffers(text); vols, mq = cfg_block(text)
        print("game: Hitman.cfg volumes (Sfx, Music, Speech) %s, MusicQuality %s" % (vols, mq))
        if vols is None or mq is None: print("FAIL: no SfxVol / MusicVol / SpeechVol / MusicQuality in " + cfg); return False
        g = headless.Game("C1_HongKong/C1_4.zip", lock=True, sound=True, cmds=["god 1"])
        try:
            g.advance(3.0); found = []
            for base, size, typ in mem.regions(g.p):
                if size > 64 << 20: continue
                try: b = g.p.read(base, size)
                except OSError: continue
                for order in set(itertools.permutations(vols)):
                    pat = struct.pack("<4i", *order, mq); i = b.find(pat)
                    while i >= 0:
                        found.append(struct.unpack_from("<i", b, i + 16)[0]); i = b.find(pat, i + 1)
        finally:
            g.close()
    finally:
        headless.GAME = shared
        if dest:
            import time
            for _ in range(10):
                try: shutil.rmtree(dest); break
                except OSError: time.sleep(1)
    print("game: Hitman.cfg NumBuffers %s, the engine's settings block %s" % (want, found))
    return want == 16 and found == [16]

def main():
    stock = STOCK
    ok = (True if stock else static()) and game(stock)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
