"""Automated headless test: typed cheats (c47menu cheats.rs; feature `cheats`, default off; spec
tasks/SPEC_DIFFICULTY_AND_PROGRESSION.md "Cheats").

Own c47menu.ini [Cheats] Enabled=1. Real menu route into C1_2 (test_checkpoint.to_mission).
  1. game time per frame at normal speed (lockstep: a fixed 1/30 s per frame) = the baseline rate.
  2. Esc (pause menu up), type "something to takeout" letter by letter (spaces skipped, as a player may): the plugin
     matches it (c47menu_cheats: 1 match, command queued, last cheat = 5 "Turbo x2"), the toast is drawn
     (screenshot test-results/cheats_toast.png), Esc back to the game: game time runs ~2x per frame
     (the time scale ZSysInterface+0x398d = 2; `ip_timemultiplier 2` did nothing measurable).
  3. the same phrase again in the pause menu: "Cheat off", game time back to ~1x.
  4. letters typed IN PLAY (no menu) are ignored: "say hello" in play -> no new match (the letters are game keys).
`--stock`: the main checkout's c47menu.asi without the module - expected to FAIL.
"""
import ctypes, os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import test_checkpoint as tc

RUN_ALONE = True                   # real menu route + the pause menu pointer scan runs on the wall clock
PLUG = os.path.join(TOOLS, "test-results", "cheats_plugin")
for c in "abcdefghijklmnopqrstuvwxyz":
    headless.Game.KEYS.setdefault("key_" + c, (ord(c.upper()), ctypes.windll.user32.MapVirtualKeyW(ord(c.upper()), 0)))

def rate(g, frames=60):
    t0 = g.time(); g.step(frames); return (g.time() - t0) / frames

def type_phrase(g, text):
    for c in text:
        if c != " ": g.press("key_" + c)

def main():
    stock = "--stock" in sys.argv
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(tc.ASI, os.path.join(PLUG, "c47menu.asi"))
    open(os.path.join(PLUG, "c47menu.ini"), "w").write("[Cheats]\nEnabled=%d\n" % (0 if stock else 1))
    asi = os.path.join(PLUG, "c47menu.asi")
    g = headless.Game(None, lock=True, timeout=180, own_profile=True, plugins=[asi])
    checks = {}
    try:
        tc.to_mission(g); tc.run(g, 2.0)
        from pe_util import Bin                               # state read from memory: a plugin_call between key presses
        b = Bin(asi); base = g.p.modules()["c47menu.asi"] - b.base   # loses the next press (the Esc that closes the menu)
        va = base + b.exports["c47menu_cheat_state"] if "c47menu_cheat_state" in b.exports else None
        st = lambda: struct.unpack("<4I", g.p.read(va, 16)) if va else (0, 0, 0, 0)
        r0 = rate(g)
        g.press("esc"); tc.run(g, 1.0)                        # pause menu (its pointer is found on the wall clock)
        type_phrase(g, "something to takeout"); tc.run(g, 0.3)
        s1 = st(); d = s1[0] | s1[1] << 16 | s1[2] << 24; last = s1[3]
        g.shot(os.path.join(TOOLS, "test-results", "cheats_toast.png"))
        print("pause menu: letters %d, matches %d, queued %d; last cheat %d, used %#x" % (d & 0xffff, d >> 16 & 0xff, d >> 24, last & 0xff, last >> 8))
        checks["phrase matched in the pause menu"] = d >> 16 & 0xff == 1 and d >> 24 == 1 and last & 0xff == 5
        g.press("esc"); tc.run(g, 1.0)
        g.shot(os.path.join(TOOLS, "test-results", "cheats_after_esc.png"))
        print("time scale now %.2f" % struct.unpack("<f", g.p.read(g.sysinterface() + 0x398d, 4))[0])
        r1 = rate(g)
        print("game time per frame: normal %.4f, turbo %.4f (x%.2f)" % (r0, r1, r1 / r0 if r0 else 0))
        checks["turbo x2"] = r0 > 0 and 1.8 < r1 / r0 < 2.2
        g.press("esc"); tc.run(g, 1.0)
        type_phrase(g, "somethingtotakeout"); tc.run(g, 0.3)
        g.press("esc"); tc.run(g, 1.0)
        r2 = rate(g)
        s2 = st(); d2 = s2[0] | s2[1] << 16 | s2[2] << 24
        print("again: matches %d; game time per frame %.4f (x%.2f)" % (d2 >> 16 & 0xff, r2, r2 / r0 if r0 else 0))
        checks["second time = off, x1"] = d2 >> 16 & 0xff == 2 and r0 > 0 and 0.9 < r2 / r0 < 1.1
        type_phrase(g, "say hello"); tc.run(g, 0.5)          # in play: game keys, not a cheat
        s3 = st(); d3 = s3[0] | s3[1] << 16 | s3[2] << 24
        print("typed in play: matches %d, letters seen %d (were %d)" % (d3 >> 16 & 0xff, d3 & 0xffff, d2 & 0xffff))
        checks["ignored in play"] = d3 >> 16 & 0xff == 2 and d3 & 0xffff == d2 & 0xffff
        checks["alive"] = g.alive()
    finally:
        g.close()
    for k, v in checks.items(): print("%-36s %s" % (k, "ok" if v else "FAIL"))
    ok = all(checks.values()) and bool(checks); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
