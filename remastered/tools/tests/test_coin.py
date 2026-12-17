"""Automated headless test: the coin (feature `coin`; c47menu coin.rs + tools/rr_coin.py on Guard.sdl).

C1_2 test copy (test_lure's set-up): 47 starts 12 m from the door guard (RedDragonMember#door0); Guard.sdl patched
with rr_coin. c47menu copied with its own ini: [Coin] Enabled=1, ThrowCm=600 (lands ~6 m from the guard).
47 is turned to face the guard.
1. seen: 47 visible ("invisible 0"); the coin key (Y) -> one throw, one landing, the guard is told; if his script
   says RRCOINSEEN (he saw 47) he must NOT walk to the spot. If he never saw 47 (no RRCOINSEEN) this part is
   informational.
2. unseen: "invisible 1" (the AI can't see 47), Y again -> the guard logs RRCOIN and walks >= 1.5 m towards the spot
   within 8 s.
3. coins never run out: 5 more throws, 5 more landings.
"""
import math, os, shutil, subprocess, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, testcopy, struct
import rr_coin
from headless import u32
import numpy as np

RUN_ALONE = True
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
PLUG = os.path.join(TOOLS, "test-results", "coin_plugins")
POST = "RedDragonMember#door0"
DIST = 1200

def build_level():
    def build(p):
        subprocess.run([sys.executable, os.path.join(TOOLS, "re", "place_near_post.py"), "C1_HongKong/C1_2.zip", POST,
                        "--dist", str(DIST), "--dx", "0", "--dz", "-1", "--out", p], check=True, capture_output=True)
        z = zipfile.ZipFile(p); m = [n for n in z.namelist() if os.path.basename(n).lower() == "guard.sdl"][0]
        t = z.read(m).decode("latin-1"); z.close()
        testcopy.make(p, p, drop=("",), scripts={m: rr_coin.patch_guard(t).encode("latin-1")})
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_2.zip")
    return headless.cached_level("C1_HongKong", build, key=("coin", POST, DIST, rr_coin.COIN),
        depends=[src, os.path.join(TOOLS, "re", "place_near_post.py"), os.path.join(TOOLS, "rr_coin.py")])

def main():
    path, rel = build_level()
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(ASI, os.path.join(PLUG, "c47menu.asi"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write("[Coin]\nEnabled=1\nKey=89\nThrowCm=600\nRadiusCm=1500\nFlightMs=700\n")
    asi = os.path.join(PLUG, "c47menu.asi")
    res = {}; logs = []
    try:
        g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1"], plugins=[asi], timeout=150)
        def coin():
            k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
            base = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(b"c47menu_coin\x00")))
            return struct.unpack("<8I", g.p.read(base, 32)) if base else None
        def log():
            new = [l for l in g.take_log() if "RRCOIN" in l]
            for l in new: print("   log:", l.strip())
            logs.extend(new); return new
        g.KEYS["y"] = (0x59, 0x15)
        try:
            g.capture_log(); g.advance(2)
            h = np.array(g.hero_pos())
            others = [t for t in g.characters() if np.linalg.norm(np.array(g.char_pos(t)) - h) > 100]
            guard = min(others, key=lambda t: np.linalg.norm(np.array(g.char_pos(t)) - h))
            def heading_err():
                h = np.array(g.hero_pos()); gp = np.array(g.char_pos(guard))
                want = math.degrees(math.atan2(gp[2] - h[2], gp[0] - h[0]))
                return (want - (g.hero_yaw() + off) + 180) % 360 - 180
            act = lambda: (u32.PostMessageW(g.hwnd, 0x001C, 1, 0), u32.PostMessageW(g.hwnd, 0x0006, 1, 0), g.step(2))
            p0 = np.array(g.hero_pos()); g.hold("forward", 0.3); d = np.array(g.hero_pos()) - p0
            off = math.degrees(math.atan2(d[2], d[0])) - g.hero_yaw()
            for _ in range(40):
                e = heading_err()
                if abs(e) < 3: break
                act(); g.turn(-e * 4, 0); g.step(4)
                if abs(heading_err()) > abs(e): g.turn(e * 8, 0); g.step(4)
            c0 = coin(); print("coin export:", c0)
            res["installed"] = c0 is not None and c0[7] == 1
            hp = np.array(g.hero_pos()); gp0 = np.array(g.char_pos(guard))
            print("47 %.0f cm from the guard, heading error %.0f deg" % (np.linalg.norm((gp0 - hp)[[0, 2]]), heading_err()))
            def throw_and_watch(label):
                c1 = coin(); g.take_log()
                g.press("y"); g.advance(1.5)
                c2 = coin()
                spot = np.array([struct.unpack("<f", struct.pack("<I", c2[4 + i]))[0] for i in range(3)])
                g0 = np.array(g.char_pos(guard)); d0 = float(np.linalg.norm((g0 - spot)[[0, 2]])); dmin = d0
                new = log()
                for _ in range(16):
                    g.advance(0.5); new += log()
                    dmin = min(dmin, float(np.linalg.norm((np.array(g.char_pos(guard)) - spot)[[0, 2]])))
                print("%s: throws +%d, landings +%d, told %d; spot %s; guard to spot %.0f -> closest %.0f cm"
                      % (label, c2[0] - c1[0], c2[1] - c1[1], c2[3], np.round(spot), d0, dmin))
                return c2[0] - c1[0], c2[1] - c1[1], c2[3], d0, dmin, new
            # 1. seen
            g.cmd("invisible 0"); g.advance(1.0)
            t, l, told, d0, dmin, new = throw_and_watch("seen")
            res["seen: thrown, landed, guard told"] = t == 1 and l == 1 and told >= 1
            seen = any("RRCOINSEEN" in x for x in new)
            # other guards in range who can't see 47 may still go (their own RRCOIN lines): judge the watched one by
            # his walk (he is the one facing 47 from a few metres)
            if seen: res["seen: not fooled"] = d0 - dmin < 100
            else: print("informational: the guard did not see 47 at the landing (no RRCOINSEEN)")
            g.shot(os.path.join(TOOLS, "test-results", "coin_seen.png"))
            g.advance(12.0)
            # 2. unseen
            g.cmd("invisible 1"); g.advance(1.0)
            t, l, told, d0, dmin, new = throw_and_watch("unseen")
            g.shot(os.path.join(TOOLS, "test-results", "coin_lured.png"))
            res["unseen: guard comes to look"] = any(x.strip().endswith("RRCOIN") for x in new) and d0 - dmin >= 150
            # 3. infinite
            c1 = coin()
            for _ in range(5): g.press("y"); g.advance(1.2)
            c2 = coin()
            res["coins never run out"] = c2[0] - c1[0] == 5 and c2[1] - c1[1] == 5
            res["alive"] = g.alive()
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)
    print(res)
    ok = all(res.values()) and len(res) >= 5
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
