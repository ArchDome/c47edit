"""Test: guards see and shoot 47 at the keyhole as anywhere else, and the peek goes on (owner 2026-12-25: "why can't he just
be peeking through and guards can still shoot him and detect him like normal? ... I dont like having to force the player to
exit the keyhole"; c47menu keyhole.rs).

C1_2 (test_disarm's copy, its real fight as in test_pain_voice): 47 stands at a closed door, seen, with the Uzi, no god mode;
the door guard, 3.5 m behind him, is shot once and fights back. Pass =
  control: the guard's bullets take health while 47 just stands there;
  hit: the same while he peeks, and the peek is still up after 3 hits;
  heard: 47's pain grunts are played during the peek (nothing is written on the screen: owner 12-25);
  height: the camera is 45-55 % up that door (C1_2 Door2_01, 100..330 in the level file);
  death: with 1 health left the next bullet kills him; that ends the peek (reason 4 = dead, or 7 = his death
  scene plays: whichever is seen first) and the keyhole camera stops.
MUTATE: EndOnHurt=1 (the old rule) -> "hit" fails.  exit 0 = pass
"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
for d in (os.path.join(TOOLS, "re"), HERE, TOOLS): sys.path.insert(0, d)
import headless, numpy as np
import test_keyhole as K, test_disarm as D, test_pain_voice as V

MUTATE = [("ini", "c47menu", "Keyhole", "EndOnHurt", "1")]
OUT = os.environ.get("KF_OUT") or os.path.join(TOOLS, "test-results", "keyhole_fight")
SPOT = (-565.0, 114.0, 2848.0)                        # 75 cm before Door2_01 (x -490, z 2800..2900, y 100..330), storage side

def put(g, t, pos, m):
    bm = g.remote.alloc(struct.pack("<9f", *m) + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", *pos) + bytes(4))
    g.remote.call(g.p.u32(g.p.u32(t) + 0x5a0), (bm, bp), this=t)

def main():
    path, rel = D.build_level(False)
    K.PLUG = OUT + "_plugins"; asi = K.plugin()
    ini = os.path.join(K.PLUG, "c47menu.ini"); t = open(ini, encoding="latin-1").read().replace("SpottedPercent=50\n", "SpottedPercent=0\n").replace("EndOnHurt=1\n", "EndOnHurt=0\n")
    open(ini, "w", encoding="latin-1").write(t); os.makedirs(OUT, exist_ok=True); res = {}
    g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["giveall"], plugins=[asi], timeout=240, sound=True)
    try:
        g.KEYS["k"] = (0x4B, 0x25); g.KEYS.setdefault("three", (0x33, 0x04))
        g.advance(2); g.press("esc"); g.advance(1); g.press("three"); g.advance(2)
        headless.u32.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(2)                     # the Uzi out (test_pain_voice)
        headless.u32.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320); g.advance(1.0)
        k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
        sym = lambda n: g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(n + b"\0")))
        kh = sym(b"c47menu_keyhole"); pain = V.PainHook(g); call = lambda e, a=(): g.plugin_call(asi, e, a)
        on = lambda: g.p.u32(kh); h = g.hero(); hp = lambda: struct.unpack("<i", g.p.read(h + 0x3024, 4))[0]
        life = lambda v: g.p.write(h + 0x3024, struct.pack("<2i", v, 0)); life(5000)
        at = lambda t: np.array(g.char_pos(t)); pos = np.array(g.hero_pos())
        guard = min((t for t in g.characters() if np.linalg.norm(at(t) - pos) > 100), key=lambda t: np.linalg.norm(at(t) - pos))
        for i in range(6): g.p.write(guard + 0x1fa + 4 * i, struct.pack("<f", 0.01))                # he survives the shot
        # at once: after ~25 s the level plays its scene of the target leaving, and no peek starts in a scene
        n = np.array((1.0, 0.0)); K.move(g, h, SPOT); g.advance(0.5); K.face(g, 0.0); t = 0.0
        while t < 8 and not g.p.u32(kh + 48): g.advance(0.1); t += 0.1
        if not g.p.u32(kh + 48): print("no door to peek through at", np.round(g.hero_pos()).tolist()); sys.exit(1)
        pos = np.array(g.hero_pos()); print("47 at %s, the prompt came after %.1f s" % (np.round(pos).tolist(), t))
        def fight(secs, want, peek):
            """Seconds until `want` hits (or secs), hits; provokes again every 6 s without a hit."""
            life(5000); last, hits, t = 5000, 0, 0.0
            put(g, guard, (pos[0] - 350 * n[0], pos[1], pos[2] - 350 * n[1]), struct.unpack("<9f", g.p.read(h + 0x8c4, 36))); g.advance(0.2)
            while t < secs and hits < want and (on() or not peek):
                if hits == 0 and round(t * 10) % 60 == 0: call("c47menu_disarm_test_hit", (guard, call("c47menu_disarm_gunref", (guard,)), 0))
                g.advance(0.1); t += 0.1; v = hp(); hits += v < last; last = v
                if peek and hits == 1 and not os.path.exists(os.path.join(OUT, "1_hit_while_peeking.png")): g.shot(os.path.join(OUT, "1_hit_while_peeking.png"))
            return t, hits
        for f in os.listdir(OUT): os.remove(os.path.join(OUT, f))
        t, hits = fight(20, 3, False); print("standing: %d hits in %.1f s, guard %.0f cm away" % (hits, t, np.linalg.norm(at(guard) - pos))); res["control: guards hit"] = hits >= 3
        K.move(g, h, pos); K.face(g, float(np.degrees(np.arctan2(n[1], n[0])))); g.advance(0.3)
        g.advance(0.7); print("before K: door in range %#x, facing %.0f, at %s, moved %.0f cm" % (g.p.u32(kh + 48), K.facing(g), np.round(g.hero_pos()).tolist(), np.linalg.norm(np.array(g.hero_pos()) - pos)))
        g.shot(os.path.join(OUT, "0_before_k.png"))
        g.press("k"); g.advance(0.4); start = on(); pain.take(); t, hits = fight(20, 3, True)
        print("peeking %d: %d hits in %.1f s, peek after them %d (end reason %d)" % (start, hits, t, on(), g.p.u32(kh + 32)))
        grunts = [hd for s, hd in pain.take() if "Pain" in s]; print("pain grunts while peeking:", ["%#x" % x for x in grunts]); res["heard"] = any(grunts)
        res["hit: still peeking"] = start == 1 and hits >= 3 and on() == 1
        up = (struct.unpack("<f", g.p.read(kh + 68, 4))[0] - 100.0) / 230.0; print("camera %.0f %% up the door" % (100 * up)); res["height"] = 0.45 <= up <= 0.55
        life(1); t = 0.0
        while t < 20 and hp() > 0: g.advance(0.1); t += 0.1
        g.advance(1.0); why = g.p.u32(kh + 32); f0 = g.p.u32(kh + 36); g.advance(0.5); f1 = g.p.u32(kh + 36); g.shot(os.path.join(OUT, "2_dead.png"), blank_ok=True)
        print("1 health: %d after %.1f s, peek %d, end reason %d, keyhole camera frames since %d" % (hp(), t, on(), why, f1 - f0))
        for i in range(3): g.advance(1.0); g.shot(os.path.join(OUT, "3_later%d.png" % i), blank_ok=True)
        res["death ends it"] = hp() <= 0 and on() == 0 and why in (4, 7) and f1 == f0
    finally:
        g.close()
    for a, v in res.items(): print("  %-22s %s" % (a, "ok" if v else "FAIL"))
    ok = len(res) == 5 and all(res.values()); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
