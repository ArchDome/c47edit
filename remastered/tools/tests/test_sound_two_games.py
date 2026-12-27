"""Automated headless test (two games at once, muted, hidden): games with sound leave each other alone.

Sound.dll plays its streams (speech, music) in a thread that waits on events by name; all games of a Windows session shared
them, so one game's "play" woke the other's thread, which had nothing queued and crashed at sound.dll+0x764a
(tasks/notes/sound-names.md). headless.py gives each game names of its own.

Two games start into the menu's intro in lockstep, so neither moves before both are up. Its music, Sounds/HitmanIntro.wav, is a
stream, ordered about 35 s in. Game 2 runs through its intro while game 1 waits, then game 1 while game 2 waits, then both by
turns. In each game two counters:
  ordered   Sound.dll +0x7167, a stream was queued and "StartStream" is set
  played    Sound.dll +0x7648, this game's own thread woke up and took a stream
PASS: both alive at the end, each ordered at least one stream, and each game's own thread took every stream it ordered.
`--shared` (the red run): both games get ONE set of names, private to this pair, so no other game is touched: must FAIL.
"""
import os, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
if "--shared" in sys.argv: os.environ["C47_STREAM_TAG"] = "%06x" % (os.getpid() & 0xffffff)
import headless
RUN_ALONE = False
INTRO = 90         # game seconds at most until a game has ordered its intro music
SITES = {"ordered": (0x7167, "a1", 5), "played": (0x7648, "8be8c685b900000001", 9)}      # rva, first bytes, whole instructions

def count(g):
    base = g.p.modules()["sound.dll"]; g._n = {}
    for what, (rva, want, size) in SITES.items():
        at = base + rva; orig = g.p.read(at, size)
        if not orig.startswith(bytes.fromhex(want)): raise RuntimeError("unknown bytes at sound.dll+%#x: %s" % (rva, orig.hex()))
        n = g.remote.alloc(bytes(4)); code = b"\x9c\xf0\xff\x05" + struct.pack("<I", n) + b"\x9d" + orig     # pushfd; lock inc [n]; popfd
        mem = g.remote.alloc(code + b"\xe9" + bytes(4))
        g.p.write(mem + len(code) + 1, struct.pack("<i", at + size - (mem + len(code) + 5)))
        g.patch_memory(at, b"\xe9" + struct.pack("<i", mem - (at + 5)) + b"\x90" * (size - 5)); g._n[what] = n
def seen(g): return {w: g.p.u32(a) for w, a in g._n.items()}

def main():
    games = []; ok = True
    try:
        for i in range(2):
            g = headless.Game(None, sound=True, lock=True, timeout=200, own_profile=True, crash=[]); games.append(g); count(g)
            print("game %d: pid %d, stream events %s" % (i + 1, g.pid, sorted(n.decode() for n in g.stream_names.values())), flush=True)
        dead = lambda: [i + 1 for i, g in enumerate(games) if not g.alive()]
        def run(i, secs, until=lambda: False):
            t = 0
            while t < secs and not dead() and not until(): games[i].advance(1); t += 1
            return t
        for i in (1, 0):
            t = run(i, INTRO, lambda: seen(games[i])["ordered"] > 0); time.sleep(1)
            print("game %d ran %d s of its intro, the other waited: dead %s" % (i + 1, t, dead() or "none"), flush=True)
        for _ in range(10): run(0, 1); run(1, 1)
        for i, g in enumerate(games):
            if not g.alive(): print("game %d DIED: %s" % (i + 1, g._end_facts())); ok = False; continue
            n = seen(g); good = n["ordered"] >= 1 and n["played"] >= n["ordered"]; ok &= good
            print("game %d: alive; streams ordered %d, played by its own thread %d   %s" % (i + 1, n["ordered"], n["played"], "ok" if good else "<- FAIL"))
    finally:
        for g in games: g.close()
    print("PASS" if ok and len(games) == 2 else "FAIL"); sys.exit(0 if ok and len(games) == 2 else 1)

if __name__ == "__main__": main()
