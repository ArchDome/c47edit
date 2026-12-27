"""Live test: a weapon brought into a mission that never had it makes its shot sound (feature weapon_sounds,
tools/rr_weapon_sounds.py; owner playtest 035: "weapons that weren't natively in a mission dont have shooting audio").

Test games are muted, so the shot is judged by what the sound system DOES with it: a gun's PosBox_MuzzleExit state plays
its Sound, and Sound.dll turns a playing sound with a SoundEvent (SHOT / SILENT_SHOT) into the noise records guards hear
(tasks/notes/noise.md; c47menu [Noise] Enabled=1 counts them: c47menu_noise_types[10 + t] = type-t records from 47).
A sound ref with no sound object plays nothing, so no record either.
Level: a test copy of the test install's C1_2 with weapons C1_2 never had imported the way the armory does
(rr_armory_groups: RifleM16A2, RifleKalashnikovAK47), then rr_weapon_sounds (skipped with --stock). sound=True (muted per
process by the harness), god mode, giveall.
One game per imported weapon (a third gun in one headless game never fired):
  1. the Beretta 92 (native to C1_2) in hand (quick key 1 + a click: QuickTake), 47 3 m from someone, one shot (clicked
     again until 47's bullet hits something): a type-1 record from 47 (the baseline: the pipeline works);
  2. the imported weapon in hand (quick key 2 / 3), next to someone again, the same: a type-1 record from 47.
Pass = 1 and every 2.  --stock: the levels without rr_weapon_sounds (expected FAIL: the imported guns are silent).
"""
import os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import headless
import numpy as np
import test_checkpoint as tc

RUN_ALONE = True
PLUG = os.path.join(TOOLS, "test-results", "weapon_sounds_live_plugin")
NEW = ["RifleM16A2", "RifleKalashnikovAK47"]
STOCK = "--stock" in sys.argv   # the level without rr_weapon_sounds: expected FAIL (the imported guns are silent)
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (batch 13 notes: tasks/notes/audit-batch13.md)
for k, v in {"one": (0x31, 0x02), "two": (0x32, 0x03), "three": (0x33, 0x04)}.items():
    headless.Game.KEYS.setdefault(k, v)

def build_level(stock):
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_2.zip")
    fresh = os.path.join(os.path.dirname(TOOLS), "Hitman Codename 47 GOG FRESH")
    def build(p):
        import rr_armory_groups as A, rr_weapon_sounds as W, c47lvl as L
        tmp = p + ".src.zip"; shutil.copy2(src, tmp)
        gd = L._game_dir; L._game_dir = lambda z: headless.GAME          # the copy's Repeat packs = the install's
        try: A.apply_zip(tmp, p, A.donor_map(fresh), only=set(NEW), log=lambda m: None)
        finally: L._game_dir = gd; os.remove(tmp)
        if not stock: print("  " + W.apply_zip(p, headless.GAME, fresh, log=print))
    deps = [src] + [os.path.join(TOOLS, f) for f in ("rr_armory_groups.py", "rr_weapon_sounds.py", "c47lvl.py")]
    return headless.cached_level("C1_HongKong", build, key=("weapon_sounds_live", stock, tuple(NEW)), depends=deps)

def one_game(rel, asi, key2, new, res):
    """One game: the native Beretta, then `new` (quick key key2); a third gun in one game never fired (headless)."""
    g = headless.Game(rel.replace("\\", "/"), lock=True, timeout=200, cmds=["god 1", "giveall"], plugins=[asi], sound=True)
    try:
        def types():
            k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
            b = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(b"c47menu_noise_types\x00")))
            return np.array(struct.unpack("<20I", g.p.read(b, 80)), dtype=np.int64) if b else None
        def by_someone():
            h = np.array(g.hero_pos())
            cs = [np.array(g.char_pos(t)) for t in g.characters() if t != g.hero()]
            c = min((c for c in cs if np.linalg.norm(c - h) > 50), key=lambda c: np.linalg.norm(c - h))
            tc.move(g, g.hero(), tuple(float(x) for x in c + np.array([300.0, 5.0, 0]))); tc.run(g, 0.5)
        def in_hand():
            it = g.p.u32(g.hero() + 0x4c)
            return g.p.cstr(g.p.u32(g.p.u32(it + 0x70) + 0x34), 40) if it else "-"
        u32 = headless.u32
        r = headless.wintypes.RECT(); u32.GetClientRect(g.hwnd, headless.ctypes.byref(r))
        centre = ((r.bottom // 2) << 16) | (r.right // 2)
        g.advance(2); g.press("esc"); g.advance(1)
        have = [m for w, m, a in tc.inventory(g)]
        for w in (new,):
            if not any(m.lower().startswith(w.lower()[:8]) for m in have): tc.give(g, w)
        tc.run(g, 0.5)
        print("  inventory: %s" % sorted(set(m for w, m, a in tc.inventory(g))))
        for key, want in (("one", "GunBeretta92"), (key2, new)):
            for _ in range(3):                                  # QuickTake=1: the key picks the item, a click takes it
                g.press(key); tc.run(g, 0.5)
                u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, centre)
                tc.run(g, 3.0); held = in_hand()
                if held.lower().replace("_", "") in want.lower(): break
            by_someone(); t0 = types()
            for _ in range(4):                                  # a click now and then does not fire: until 47's bullet hits
                u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, centre)
                tc.run(g, 1.5); t1 = types()
                d = (t1 - t0) if t0 is not None and t1 is not None else np.zeros(20, dtype=np.int64)
                if d[16] or d[11] or d[19]: break               # 16 = a bullet impact from 47: the gun did fire
            res[want] = bool(d[11] > 0 or d[19] > 0) and held.lower().replace("_", "") in want.lower()
            print("  %s in hand (%s): records from 47 shot %d, silent shot %d; all: %s"
                  % (want, held, d[11], d[19], {t: int(d[t]) for t in range(20) if d[t]}), flush=True)
            if not g.alive(): print("  game died"); break
    finally:
        g.close()

def main():
    path, rel = build_level(STOCK)
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(tc.ASI, os.path.join(PLUG, "c47menu.asi"))
    base = open(os.path.join(headless.GAME, "scripts", "c47menu.ini"), encoding="latin-1").read()
    ini = headless.ini_set(base, "Noise", {"Enabled": "1"})
    ini = headless.ini_set(ini, "Menu", {"QuickItems": "1", "QuickTake": "1", "Quick1Key": "49", "Quick1": "GunBeretta92",
                                         "Quick2Key": "50", "Quick2": NEW[0], "Quick3Key": "51", "Quick3": NEW[1]})
    with open(os.path.join(PLUG, "c47menu.ini"), "w", encoding="latin-1") as f: f.write(ini)
    asi = os.path.join(PLUG, "c47menu.asi")
    res = {}
    try:
        for k, w in (("two", NEW[0]), ("three", NEW[1])):
            r = {}; one_game(rel, asi, k, w, r)
            res["Beretta before " + w] = r.get("GunBeretta92", False); res[w] = r.get(w, False)
    finally:
        try: os.remove(path)
        except OSError: pass
    ok = len(res) == 4 and all(res.values())
    print("  %s" % res)
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
