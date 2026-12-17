"""Automated headless test: the death jingle (c47menu death_music.rs, ini DeathJingle; Sounds/DeathJingle.wav).

Real route (menu -> level list -> C1_2 -> laptop -> start), then 47 dies the way a fatal hit ends him (as
test_death_wait.py). Pass = the plugin started the jingle once (c47menu_death_music: starts 1, playing) within 3 s of
the death, it is still playing 6 s later (30 s file), and after Enter (the held failed end runs, the mission is left)
it is still the one jingle (starts stays 1; it plays on over the mission-failed laptop and ends with the mission's hero).
Sound on (Sound.dll / DirectSound loaded, as in the game; `--nosound`: without): the game's audio session must really carry
the jingle - its peak meter (tools/re/muteaudio.py peak_pid; the session stays muted for the PC, the meter still reads)
silent before the death and above 0.1 within 9 s after it (the jingle fades in). Needs the TEST install built with death_jingle on (the file Sounds/DeathJingle.wav).
"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from test_death_wait import kill, ASI

RUN_ALONE = True      # real menu route

def main():
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, plugins=[ASI], sound="--nosound" not in sys.argv)
    import muteaudio
    peak = lambda: muteaudio.peak_pid(g.pid) or 0.0
    ok = False
    try:
        g.capture_log()
        for s in g.MENU_TO_LEVEL_LIST.split(","):
            if s.startswith("w"): g.advance(float(s[1:]))
            else: g.press(s); g.advance(0.4)
        for k in ("arrowdown", "arrowdown", "arrowdown", "enter", "enter"): g.press(k); g.advance(0.6)
        g.advance(4); g.press("esc"); g.advance(10); g.take_log()
        before = g.plugin_call(ASI, "c47menu_death_music")
        pk0 = []
        for _ in range(8): g.advance(0.25); pk0.append(peak())
        kill(g); pk1 = []
        for _ in range(12): g.advance(0.25); pk1.append(peak())
        a = g.plugin_call(ASI, "c47menu_death_music")
        dsm, duck = g.plugin_call(ASI, "c47menu_dsm"), g.plugin_call(ASI, "c47menu_ds_duck")   # playtest 030: the game ducked under the jingle
        for _ in range(24): g.advance(0.25); pk1.append(peak())
        b = g.plugin_call(ASI, "c47menu_death_music")
        g.press("enter"); g.advance(8.0)
        c = g.plugin_call(ASI, "c47menu_death_music") if g.alive() else -1
        print("jingle state (starts | playing << 8 | in memory << 16): before %#x, 3 s after the death %#x, 9 s %#x, after Enter %#x" % (before, a, b, c))
        print("audio peaks of the game (0..1): 2 s before the death %s; after it %s" % ([round(x, 3) for x in pk0], [round(x, 3) for x in pk1]))
        mem = bool(b >> 16 & 1)                    # read into memory before the death (no disk read at the death: 022 build)
        print("jingle read into memory before the death: %s" % mem)
        heard = max(pk1) > 0.1 and max(pk0) < 0.05
        print("the jingle comes out of the game (peak meter): %s" % heard)
        hooked = dsm & 0xf == 1
        ducked = not hooked or (duck & 0xffff >= 1 and struct.unpack("<h", struct.pack("<H", duck >> 16))[0] == -1500)
        print("game sound ducked under the jingle (dsmute hooked %s, %d buffers): ducks %d, level %d mB -> %s" % (
              hooked, dsm >> 16, duck & 0xffff, struct.unpack("<h", struct.pack("<H", duck >> 16 & 0xffff))[0], ducked))
        ok = ducked and heard and before & 0xffff == 0 and a & 0xffff == 0x101 and b & 0xffff == 0x101 and c & 0xff == 1 and mem     # (it plays on over the mission-failed laptop; the next mission's 47 stops it)
    finally:
        g.close()
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
