r"""Probe (a3-clock 12-24): what an Esc pause does to the game clock (sysinterface+0x37c5) and to the plugins that read
a clock drop as "a new 47", compared with a real load (F5, F9). Not a test: it prints, judges nothing.

python tools/scratch/clock_pause_probe.py [--no-load]      (12-24: C1_2 refused the F5 in its limo window: no load compared)

One game, silent, the four plugins from mod/assets/plugins. test_checkpoint.to_mission's level, "invisible 1".
Snapshots: before the pause, with the hub open, after it is closed, after the F9 load. Each: the clock, the last scene
the engine loaded (c47menu_airport_last), 47's address, c47turn_hero_gen, c47menu_rating_backs, c47menu_badass_get and the sysinterface dwords (a second sign for "a real new copy": a dword that is the same before and after
the pause but changes with the load is printed as a candidate).
Also: does the mission take keys after the hub (bullet time F: the time scale; F5 writes a quick save; F9 loads)?
"""
import os, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import test_checkpoint as tc
import test_saves as ts
import test_saves_all_levels as sal

PL = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins")
MENU, TURN = os.path.join(PL, "c47menu.asi"), os.path.join(PL, "c47turn.asi")
CLOCK, SCALE = 0x37c5, 0x398d
SI_DUMP = 0x4000
headless.Game.KEYS["f"] = (0x46, 0x21)

def main():
    g = headless.Game(None, cmds=["invisible 1"], lock=True, timeout=240, own_profile=True,
                      plugins=[os.path.join(PL, n + ".asi") for n in ("c47turn", "c47menu", "c47gfx", "c47hud")])
    call = lambda asi, name, *a: g.plugin_call(asi, name, a)
    snaps = {}
    def clock():
        si = g.sysinterface()
        return struct.unpack("<d", g.p.read(si + CLOCK, 8))[0], struct.unpack("<f", g.p.read(si + SCALE, 4))[0]
    def snap(tag):
        si = g.sysinterface(); t, sc = clock()
        try: g._hero = 0; hero = g.hero()
        except Exception: hero = 0
        scene = g.p.read(call(MENU, "c47menu_airport_last"), 64).split(b"\0")[0].decode("latin-1")
        s = dict(t=t, scale=sc, scene=scene, hero=hero, gen=call(TURN, "c47turn_hero_gen"),
                 backs=call(MENU, "c47menu_rating_backs"),
                 badass=[call(MENU, "c47menu_badass_get", i) for i in range(14)],
                 si=struct.unpack("<%dI" % (SI_DUMP // 4), g.p.read(si, SI_DUMP)))
        snaps[tag] = s
        print("%-12s clock %8.3f scale %.2f scene %-16s hero %#x hero_gen %d rating_backs %d badass %s" % (
            tag, t, sc, scene, hero, s["gen"], s["backs"], s["badass"])); sys.stdout.flush()
        return s
    def watch(secs, tag):
        """Advance `secs` real seconds; print every clock step back."""
        last = clock()[0]; w0 = time.time()
        while time.time() - w0 < secs:
            g.advance(0.1); t = clock()[0]
            if t < last - 0.05: print("   %s: clock back %.3f -> %.3f" % (tag, last, t))
            last = t
    try:
        tc.to_mission(g); tc.wait_limo(g)
        watch(8, "play"); snap("before")
        watch(2, "play"); snap("before2")
        g.press("esc"); watch(3, "hub open"); snap("hub")
        g.press("esc"); watch(3, "hub closed"); snap("after")
        watch(3, "play"); snap("after2")
        # keys after the hub
        g.press("f"); watch(1.0, "bullet"); bt = clock()[1]; g.press("f"); watch(1.0, "bullet off")
        print("bullet time after the hub: time scale %.2f (0.10 = on)" % bt)
        if "--no-load" not in sys.argv:
            sv = lambda: max([os.path.getmtime(p) for p in ts.quick_saves()] or [0])
            m0 = sv(); n = 0
            while n < 10 and sv() <= m0: g.press("f5"); n += 1; watch(1.5, "f5")
            print("F5: saved %s after %d presses" % (sv() > m0, n))
            loads0 = (call(MENU, "c47menu_sv_dbg") >> 8) & 0xff
            g.take_log(); g.press("f9"); g.advance(0.3)
            done = sal.wait_load(g, lambda name, *a: call(MENU, name, *a), loads0, "C1_2", sal.has_laptop("C1_2"), [0])
            print("F9: load done %s" % done)
            g.advance(3); snap("loaded")
            # the sign: same across the pause (before == after), changed by the hub or not, changed by the load
            b, h, a, l = (snaps[k]["si"] for k in ("before", "hub", "after", "loaded"))
            b2, a2 = snaps["before2"]["si"], snaps["after2"]["si"]
            cand = [i for i in range(len(b)) if b[i] == b2[i] == a[i] == a2[i] and l[i] != a[i] and b[i] > 0x10000]
            print("sysinterface dwords steady over the pause, changed by the load (%d):" % len(cand))
            for i in cand[:40]:
                print("   +%#06x  before %#010x  hub %#010x  after %#010x  loaded %#010x" % (i * 4, b[i], h[i], a[i], l[i]))
    finally:
        g.close()

if __name__ == "__main__":
    main()
