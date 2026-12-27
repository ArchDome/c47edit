"""Automated headless test: throw any item, Blood Money style (feature `throw_any`, stage 1; c47menu throw_any.rs;
tasks/notes/bm-throw.md).

C1_2 test copy (test_throwing_knives' level: 47 in the street, a guard 6 m off), "invisible 1", giveall, muted.
c47menu copied with its own ini: [Throw] Enabled=1 (Key 71 = G, TapMs 200, ChargeMs 800, MinCm 300, MaxCm 1500)
and quick keys 1 = a knife, 2 = a pistol, 3 = a submachine gun.
1. knife in hand, G held 1.0 s (full charge): one throw, charge 1000, the knife leaves 47's hand and lies at the
   throw's landing spot (within 150 cm), 300 cm or more from 47 (less only if a wall cut it short).
2. pistol in hand, G held 0.4 s: one throw with charge ~500, landing nearer than the full throw's distance (or cut
   by a wall), the pistol lies at its spot and is out of his hand.
3. submachine gun in hand, G tapped (5 frames): no throw, a stock drop instead (taps +1), the gun out of his hand,
   lying within 150 cm of 47.
--stock: the feature off ([Throw] Enabled=0) -> expected FAIL (G is the stock drop only, nothing is thrown).
"""
import os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import headless
import numpy as np
from test_throwing_knives import build_level

RUN_ALONE = False
MUTATE = [("ini", "c47menu", "Throw", "Enabled", "0")]   # tests/mutate.py (batch 13 notes: tasks/notes/audit-batch13.md)
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
PLUG = os.path.join(TOOLS, "test-results", "throw_any_plugins")
for k, v in {"one": (0x31, 0x02), "two": (0x32, 0x03), "three": (0x33, 0x04), "g": (0x47, 0x22)}.items():
    headless.Game.KEYS.setdefault(k, v)

def main():
    stock = "--stock" in sys.argv
    path, rel = build_level()
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(ASI, os.path.join(PLUG, "c47menu.asi"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f:
        f.write("[Throw]\nEnabled=%d\nKey=71\nTapMs=200\nChargeMs=800\nMinCm=300\nMaxCm=1500\nWallBackCm=60\nAnim=%d\n" % (0 if stock else 1, 0 if "--noanim" in sys.argv else 1)
                + "[Menu]\nQuickItems=1\nQuickTake=1\nQuick1Key=49\nQuick1=CloseCombatKnife*\n"
                + "Quick2Key=50\nQuick2=GunBeretta92*,GunHardBaller,-GunSawnOff*,Gun*\nQuick3Key=51\nQuick3=Sub*\n")
    asi = os.path.join(PLUG, "c47menu.asi")
    res = {}
    try:
        g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["invisible 1", "giveall"], plugins=[asi], timeout=150)
        try:
            from test_saves_items import world
            def ta():
                k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
                base = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(b"c47menu_throw\x00")))
                return struct.unpack("<32I", g.p.read(base, 128)) if base else (0,) * 32
            f32 = lambda u: struct.unpack("<f", struct.pack("<I", u))[0]
            in_hand = lambda: g.plugin_call(asi, "c47menu_throw_held")
            def pick(key):
                g.advance(1.0)       # 47's previous drop may still be playing (run8: the pistol key took nothing 4 times)
                for _ in range(6):
                    g.press(key); g.advance(1.5)
                    if in_hand(): return in_hand()
                buf = g.remote.alloc(bytes(12))
                r = g.plugin_call(asi, "c47menu_throw_raw", (buf,))
                raw = struct.unpack("<3I", g.p.read(buf, 12))
                print("   nothing held: raw [hero+0x4c] %#x, hero ids ok %d, hero %#x (export %d; test's hero %#x)"
                      % (raw[0], raw[1], raw[2], r, g.hero()))
                g.shot(os.path.join(TOOLS, "test-results", "throw_any_pick_%s.png" % key))
                return 0
            def lying_near(spot, before, r=150.0):
                """World items that were not there before, nearest the spot: [(model, cm)]."""
                # same model AND within 5 cm = was already there (stage 2: a throw at the guard lands at one spot in front
                # of him, so the pistol lies where the knife lies)
                new = [(m, p) for m, p in world(g) if not any(m == mo and np.linalg.norm((p - q)[[0, 2]]) < 5 for mo, q in before)]
                near = sorted(((m, float(np.linalg.norm((p - np.array(spot))[[0, 2]]))) for m, p in new), key=lambda x: x[1])
                return near, any(d < r for _, d in near)
            g.advance(2); g.press("esc"); g.advance(1)
            k0 = ta(); print("throw export:", k0)
            res["installed"] = k0[8] == 1

            def throw(name, key, hold_s, tap=False):
                it = pick(key)
                print("%s: item in hand %#x" % (name, it))
                if not it: return None
                before = world(g); a = ta(); hp = np.array(g.hero_pos())
                if tap: g.press("g")
                else: g.hold("g", hold_s)
                g.advance(3.0)
                b = ta()
                spot = [f32(b[5]), f32(b[6]), f32(b[7])] if b[1] > a[1] else list(hp)
                near, found = lying_near(spot, before)
                if "--diag" in sys.argv:
                    k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
                    dsb = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(b"c47menu_ds\x00")))
                    after = world(g)
                    print("   diag: drop_spot [installed, seen, placed, registered] %s; world items %d -> %d; 47 at %s, spot %s"
                          % (struct.unpack("<4I", g.p.read(dsb, 16)) if dsb else None, len(before), len(after),
                             np.round(hp), np.round(spot)))
                    print("   diag: nearest world items to 47 now:", sorted(((m, round(float(np.linalg.norm((p - hp)[[0, 2]]))),
                          np.round(p).tolist()) for m, p in after), key=lambda x: x[1])[:4])
                print("%s: throws +%d taps +%d refused +%d, held %d ms, charge %d, distance %d cm, wall-cut +%d, clips +%d, "
                      "drop failures +%d; new world items nearest the spot %s; hand now %#x"
                      % (name, b[1] - a[1], b[0] - a[0], b[2] - a[2], b[12], b[3], b[4], b[9] - a[9], b[10] - a[10],
                         b[14] - a[14], [(m, round(d)) for m, d in near[:3]], in_hand()))
                return dict(thrown=b[1] - a[1], taps=b[0] - a[0], charge=b[3], dist=b[4], cut=b[9] - a[9],
                            found=found, left_hand=in_hand() != it, from47=float(np.linalg.norm((np.array(spot) - hp)[[0, 2]])))

            k = throw("knife", "one", 1.0)
            if k:
                res["knife: one throw at full charge"] = k["thrown"] == 1 and k["charge"] >= 990
                res["knife: out of 47's hand, lying at the landing spot"] = k["left_hand"] and k["found"]
                res["knife: lands 3 m+ away (or cut by a wall)"] = k["from47"] >= 290 or k["cut"] > 0
            else: res["knife in hand"] = False
            p = throw("pistol", "two", 0.4)
            if p:
                res["pistol: one throw at part charge"] = p["thrown"] == 1 and 300 <= p["charge"] <= 700
                res["pistol: out of 47's hand, lying at the landing spot"] = p["left_hand"] and p["found"]
                res["pistol: nearer than a full throw (or cut by a wall)"] = p["dist"] < 1300 or p["cut"] > 0
            else: res["pistol in hand"] = False
            s = throw("smg tap", "three", 0, tap=True)
            if s:
                res["tap: the stock drop, no throw"] = s["thrown"] == 0 and s["taps"] == 1
                res["tap: the gun lies at 47's feet"] = s["left_hand"] and s["found"]
            else: res["smg in hand"] = False
            g.shot(os.path.join(TOOLS, "test-results", "throw_any_end.png"))
            res["alive"] = g.alive()
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)
    print(res)
    ok = all(res.values()) and len(res) >= 9
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
