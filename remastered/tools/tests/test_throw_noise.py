"""Automated headless test: a thrown item's landing noise lures a guard (feature `throw_any`, stage 3; c47menu
throw_any.rs noise_frame -> coin.rs sound_event, Msg_Sound type 21; Guard.sdl patched with tools/rr_coin.py;
tasks/notes/bm-throw.md).

test_coin's level (C1_2 test copy, 47 12 m from the door guard RedDragonMember#door0, Guard.sdl with rr_coin),
"invisible 1" (the AI can't see 47) + giveall, muted, lockstep. c47menu copied with its own ini: [Throw] Enabled=1
(ChargeMs 800, MinCm 300, MaxCm 1500, NoiseCm 1500, NoiseType 21), quick key 2 = a pistol. 47 turned to face the guard.
1. pistol, G held 0.32 s (charge ~0.4, ~780 cm straight ahead), the target search shifted 300 cm sideways (test
   export: nobody hit; the nearest guard turned out ~3 m off, so the item lands ~5 m past him): one throw, one
   landing noise, the guard told; one guard's script logs RRCOIN and exactly one character walks >= 150 cm towards the
   landing spot (ending within 2 m) within 8 s - the claimer, not always the door guard (one investigator per sound).
--stock: [Throw] Enabled=0 -> expected FAIL (G is the stock drop: no throw, no noise).
"""
import math, os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import headless
from headless import u32
import numpy as np
from test_coin import build_level

RUN_ALONE = False
MUTATE = [("ini", "c47menu", "Throw", "Enabled", "0"), ("ini", "c47menu", "Throw", "NoiseCm", "0")]   # tests/mutate.py (batch 13 notes: tasks/notes/audit-batch13.md)
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
PLUG = os.path.join(TOOLS, "test-results", "throw_noise_plugins")
for k, v in {"two": (0x32, 0x03), "g": (0x47, 0x22)}.items():
    headless.Game.KEYS.setdefault(k, v)

def main():
    stock = "--stock" in sys.argv
    path, rel = build_level()
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(ASI, os.path.join(PLUG, "c47menu.asi"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f:
        f.write("[Throw]\nEnabled=%d\nTapMs=150\nChargeMs=800\nMinCm=300\nMaxCm=1500\nNoiseCm=1500\nNoiseType=21\n" % (0 if stock else 1)
                + "[Menu]\nQuickItems=1\nQuickTake=1\nQuick2Key=50\nQuick2=GunBeretta92*,GunHardBaller,-GunSawnOff*,Gun*\n")
    asi = os.path.join(PLUG, "c47menu.asi")
    res = {}
    try:
        g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["invisible 1", "giveall"], plugins=[asi], timeout=150)
        try:
            def ta():
                k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
                base = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(b"c47menu_throw\x00")))
                return struct.unpack("<40I", g.p.read(base, 160)) if base else (0,) * 40
            f32 = lambda u: struct.unpack("<f", struct.pack("<I", u))[0]
            in_hand = lambda: g.plugin_call(asi, "c47menu_throw_held")
            g.capture_log(); g.advance(2); g.press("esc"); g.advance(1)
            for _ in range(6):
                if in_hand(): break
                g.press("two"); g.advance(1.5)
            print("pistol in hand: %#x" % in_hand())
            res["installed"] = ta()[8] == 1
            h = np.array(g.hero_pos())
            others = [t for t in g.characters() if np.linalg.norm(np.array(g.char_pos(t)) - h) > 100]
            # the door guard: test_coin's level puts 47 12 m from him (others turned out ~3 m away: not him)
            guard = min(others, key=lambda t: abs(float(np.linalg.norm((np.array(g.char_pos(t)) - h)[[0, 2]])) - 1200))
            act = lambda: (u32.PostMessageW(g.hwnd, 0x001C, 1, 0), u32.PostMessageW(g.hwnd, 0x0006, 1, 0), g.step(2))
            p0 = np.array(g.hero_pos()); g.hold("forward", 0.3); d = np.array(g.hero_pos()) - p0
            off = math.degrees(math.atan2(d[2], d[0])) - g.hero_yaw()
            def heading_err():
                h = np.array(g.hero_pos()); gp = np.array(g.char_pos(guard))
                want = math.degrees(math.atan2(gp[2] - h[2], gp[0] - h[0]))
                return (want - (g.hero_yaw() + off) + 180) % 360 - 180
            for _ in range(40):
                e = heading_err()
                if abs(e) < 2: break
                act(); g.turn(-e * 4, 0); g.step(4)
                if abs(heading_err()) > abs(e): g.turn(e * 8, 0); g.step(4)
            hp = np.array(g.hero_pos()); gp0 = np.array(g.char_pos(guard))
            print("47 %.0f cm from the guard, heading error %.1f" % (np.linalg.norm((gp0 - hp)[[0, 2]]), heading_err()))
            print("characters within 15 m:", sorted(round(float(np.linalg.norm((np.array(g.char_pos(t)) - hp)[[0, 2]]))) for t in g.characters()
                  if float(np.linalg.norm((np.array(g.char_pos(t)) - hp)[[0, 2]])) < 1500))
            a = ta(); g.take_log()
            # the target search's line shifted 300 cm sideways (test export): nobody is hit, the item lands straight
            # ahead, past the guard (he must walk back to it)
            g.plugin_call(asi, "c47menu_throw_test_lat", (300,))
            g.hold("g", 0.32); g.advance(1.5)
            b = ta()
            spot = np.array([f32(b[35 + i]) for i in range(3)]) if b[32] > a[32] else np.array([f32(b[5 + i]) for i in range(3)])
            d0 = float(np.linalg.norm((np.array(g.char_pos(guard)) - spot)[[0, 2]])); dmin = d0
            near = [t for t in g.characters() if float(np.linalg.norm((np.array(g.char_pos(t)) - spot)[[0, 2]])) < 1500]
            c0 = {t: float(np.linalg.norm((np.array(g.char_pos(t)) - spot)[[0, 2]])) for t in near}; cmin = dict(c0)
            logs = [l for l in g.take_log() if "RRCOIN" in l]
            for _ in range(16):
                g.advance(0.5)
                logs += [l for l in g.take_log() if "RRCOIN" in l]
                dmin = min(dmin, float(np.linalg.norm((np.array(g.char_pos(guard)) - spot)[[0, 2]])))
                for t in near: cmin[t] = min(cmin[t], float(np.linalg.norm((np.array(g.char_pos(t)) - spot)[[0, 2]])))
            for l in logs: print("   log:", l.strip())
            g.shot(os.path.join(TOOLS, "test-results", "throw_noise_lured.png"))
            print("pistol: throws +%d, charge %d, distance %d cm, target %s, noises +%d, told %d; spot %s (47 %.0f cm away);"
                  " guard to spot %.0f -> closest %.0f cm; hand now %#x"
                  % (b[1] - a[1], b[3], b[4], "none" if b[18] == a[18] else hex(b[18]), b[32] - a[32], b[34],
                     np.round(spot).tolist(), float(np.linalg.norm((spot - hp)[[0, 2]])), d0, dmin, in_hand()))
            res["one throw, no target"] = b[1] - a[1] == 1 and b[18] == a[18]
            res["one landing noise, the guard told"] = b[32] - a[32] == 1 and b[34] >= 1
            print("   everyone within 15 m of the spot: [cm at landing -> closest]", [(round(c0[t]), round(cmin[t])) for t in near])
            # one investigator per sound (rr_lure.RRLureFree, d89c7a2): the first guard whose handler runs claims the
            # spot - not always the door guard, not always the nearest. Pass = he logged RRCOIN and exactly one
            # character walked >= 150 cm towards the spot and got within 2 m of it.
            walkers = [t for t in near if c0[t] - cmin[t] >= 150 and cmin[t] <= 200]
            print("   walked to the spot: %d character(s)%s" % (len(walkers), " (the door guard)" if guard in walkers else ""))
            res["one guard comes to look"] = sum(x.strip().endswith("RRCOIN") for x in logs) == 1 and len(walkers) == 1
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
