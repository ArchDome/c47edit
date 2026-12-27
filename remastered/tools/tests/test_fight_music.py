"""Automated headless test: fight / low-health music (c47menu fight_music.rs, feature fight_music, ini [FightMusic]).

C1_2 with the plugin and its own ini (Enabled=1, LowHealth=50, StopSecs=2) and Sounds\\FightMusic.wav in the test
install (copied from music-preview/ like build_mod does). Pass =
  - full health for 3 s: no loop started (export c47menu_fight_music: starts | playing << 8 | enabled << 9);
  - health set to 30 % of the most seen: within 2 s the loop starts and keeps playing;
  - health back to full: it stops within 6 s of wall-clock time (StopSecs counts real time); no second start.
`--stock`: Enabled=0 (expected to FAIL: never starts).
"""
import os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

MUTATE = [("ini", "c47menu", "FightMusic", "Enabled", "0")]   # tests/mutate.py (batch 4 proofs: tasks/notes/test-audit-antigravity.md)
ASI = os.path.join(C47, "mod", "assets", "plugins", "c47menu.asi")
WAV = [os.path.join(C47, "music-preview", "Romania", "Mellow Fighting.wav"),
       os.path.join(os.path.dirname(os.path.dirname(C47)), "C47", "music-preview", "Romania", "Mellow Fighting.wav"),
       # a worktree under <main>\.claude\worktrees (the laptop gets the file in its own folder: remote.FROM_MAIN)
       os.path.join(C47.split(os.sep + ".claude" + os.sep)[0], "music-preview", "Romania", "Mellow Fighting.wav")]

def main():
    stock = "--stock" in sys.argv
    src = next((w for w in WAV if os.path.exists(w)), None)
    if not src: print("FAIL: Mellow Fighting.wav not found in music-preview/"); sys.exit(1)
    # the plugin plays <game>\Sounds\FightMusic.wav: the shared test install has it only when the build has fight_music on
    # (off by default). Put in for this run and taken out again afterwards (batch 4 audit: it used to stay behind).
    wav = os.path.join(headless.GAME, "Sounds", "FightMusic.wav"); added = not os.path.exists(wav)
    if added:
        os.makedirs(os.path.dirname(wav), exist_ok=True); shutil.copy2(src, wav)
    try: run(stock)
    finally:
        if added:
            for _ in range(20):                      # the game process may hold it for a moment after close
                try: os.remove(wav); break
                except FileNotFoundError: break
                except PermissionError: time.sleep(0.5)

def run(stock):
    d = os.path.join(TOOLS, "test-results", "fight_music"); os.makedirs(d, exist_ok=True)
    asi = os.path.join(d, "c47menu.asi"); shutil.copy2(ASI, asi)
    with open(os.path.join(d, "c47menu.ini"), "w") as f:
        f.write("[FightMusic]\nEnabled=%d\nLowHealth=50\nHitSecs=0\nStopSecs=2\n" % (0 if stock else 1))
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["invisible 1"], plugins=[asi])
    state = lambda: g.plugin_call(asi, "c47menu_fight_music")
    ok = False
    try:
        g.advance(3.0)
        h = g.hero(); full = struct.unpack("<i", g.p.read(h + 0x3024, 4))[0]
        s0 = state(); print("full health %d: state 0x%x" % (full, s0))
        quiet = (s0 & 0x1ff) == 0
        g.p.write(h + 0x3024, struct.pack("<i", max(1, full * 3 // 10))); g.advance(2.0)
        s1 = state(); g.advance(2.0); s2 = state()
        print("low health: 0x%x then 0x%x" % (s1, s2))
        started = (s1 & 0xff) == 1 and s1 & 0x100 and s2 & 0x100
        g.p.write(h + 0x3024, struct.pack("<i", full))
        t0 = time.time()                     # StopSecs is wall-clock (the worker's tick), lockstep game time runs faster
        while time.time() - t0 < 6.0:
            g.advance(0.5); s3 = state()
            if not s3 & 0x100: break
        print("healed: 0x%x after %.1f s" % (s3, time.time() - t0))
        stopped = not (s3 & 0x100) and (s3 & 0xff) == 1
        ok = bool(quiet and started and stopped and g.alive())
        print("quiet at full %s, loops at low %s, stops when healed %s" % (quiet, bool(started), stopped))
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    if not ok: sys.exit(1)

if __name__ == "__main__":
    main()
