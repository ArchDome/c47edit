"""Automated headless test: hold-G throw fixes from playtest 018 (c47menu throw_any.rs; tasks/notes/bm-throw.md,
FIXES "Owner playtest 018").

C1_2 test copy (test_throw_any's level), "invisible 1", giveall, muted, lockstep; real G key messages (posted to the
game window, never the desktop; the mouse moves are posted WM_MOUSEMOVE, nothing is clipped or moved).
c47menu with its own ini: [Throw] Enabled=1 (TapMs 200, ChargeMs 800, MinCm 300, MaxCm 1500), quick keys 1 = knife,
2 = pistol, 3 = SMG (QuickTake=1).
C. tap (018: "a G tap plays the rest of the throw animation"): SMG in hand, G tapped -> the stock drop (taps +1, the gun
   leaves his hand), and NO raise clip was started (raises +0, clips +0).
A. primed pose (018: "a clear primed pose while G is held"): knife in hand, G held 2.5 s -> one raise, then the held
   pose replayed every frame while G was down (>= 40 replays), then one throw.
B. pitch (018: "can't aim up / throw in a high arc"): the camera looked up (posted mouse move: ~+27 deg) -> the throw's
   elevation = camera pitch + LiftDeg (within 3 deg), clearly above case 2's level-camera throw, and the item flies
   higher: its highest point in flight is >= 120 cm above where it left 47's hand and 60 cm above A's.
   (Order A, B, C: C1_2's limo cutscene starts ~30 s in and blocks item picks for 15-18 s; C presses through it.)
D. G reliability: every release with an item in hand was taken (refused +0 in A-C, why = 0).
--stock: [Throw] HoldPose=0, Pitch=0 -> expected FAIL (no held pose, the throw ignores the camera).
"""
import os, shutil, struct, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import headless
import numpy as np
from test_throwing_knives import build_level

RUN_ALONE = False
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
PLUG = os.path.join(TOOLS, "test-results", "throw_g_plugins")
for k, v in {"one": (0x31, 0x02), "two": (0x32, 0x03), "three": (0x33, 0x04), "g": (0x47, 0x22)}.items():
    headless.Game.KEYS.setdefault(k, v)
i32 = lambda u: struct.unpack("<i", struct.pack("<I", u))[0]

def main():
    stock = "--stock" in sys.argv
    path, rel = build_level()
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(ASI, os.path.join(PLUG, "c47menu.asi"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f:
        f.write("[Throw]\nEnabled=1\nKey=71\nTapMs=200\nChargeMs=800\nMinCm=300\nMaxCm=1500\nWallBackCm=60\nAnim=1\n"
                + ("HoldPose=0\nPitch=0\n" if stock else "HoldPose=1\nPitch=1\nLiftDeg=12\n")
                + "[Menu]\nQuickItems=1\nQuickTake=1\nQuick1Key=49\nQuick1=CloseCombatKnife*\n"
                + "Quick2Key=50\nQuick2=GunBeretta92*,GunHardBaller,-GunSawnOff*,Gun*\nQuick3Key=51\nQuick3=Sub*\n")
    asi = os.path.join(PLUG, "c47menu.asi")
    res = {}
    try:
        g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["invisible 1", "giveall"], plugins=[asi], timeout=150)
        try:
            from test_saves_items import world
            from pe_util import Bin
            b = Bin(asi); fpv = g.p.modules()["c47menu.asi"] - b.base + b.exports["c47menu_fpview"]
            def ta():
                k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
                base = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(b"c47menu_throw\x00")))
                return struct.unpack("<64I", g.p.read(base, 256)) if base else (0,) * 64
            in_hand = lambda: g.plugin_call(asi, "c47menu_throw_held")
            def pitch():
                v = struct.unpack("<16f", g.p.read(fpv, 64))
                return math.degrees(math.asin(max(-1.0, min(1.0, v[1] / max(1e-6, math.sqrt(v[0] ** 2 + v[1] ** 2 + v[2] ** 2))))))
            def pick(key, tries=6):
                g.advance(1.0)
                for t in range(tries):
                    g.press(key); g.advance(1.5)
                    if in_hand():
                        if t > 1: print("   (%s took %d presses)" % (key, t + 1))
                        return in_hand()
                return 0
            def max_rise(before, secs, y0):
                """Highest new loose item above y0 (cm) while it flies, sampled every 2 frames."""
                top = -1e9
                for _ in range(int(secs * 15)):
                    g.step(2)
                    for m, p in world(g):
                        if not any(m == mo and np.linalg.norm(p - q) < 5 for mo, q in before): top = max(top, float(p[1]) - y0)
                return top
            g.advance(2); g.press("esc"); g.advance(1)
            k0 = ta(); print("installed", k0[8])

            # A. held pose, level camera
            it = pick("one"); print("A. knife in hand %#x, camera pitch %.1f" % (it, pitch()))
            lvl = None
            if it:
                hp = np.array(g.hero_pos()); before = world(g); a = ta()
                g.hold("g", 2.5)
                top = max_rise(before, 1.5, hp[1] + 140.0)
                c = ta(); g.advance(1.0)
                lvl = dict(e=i32(c[53]) / 10.0, top=top, vy=struct.unpack("<f", struct.pack("<I", c[43]))[0])
                print("   raises +%d pose replays +%d throws +%d refused +%d why %d; elevation %.1f deg, flight %d ms, v0 %d, "
                      "highest point %+.0f cm over the launch" % (c[51] - a[51], c[52] - a[52], c[1] - a[1], c[2] - a[2], c[48],
                                                                 lvl["e"], c[54], c[55], top))
                res["hold: one raise"] = c[51] - a[51] == 1
                res["hold: primed pose held while G is down"] = c[52] - a[52] >= 40
                res["hold: thrown"] = c[1] - a[1] == 1 and c[2] == a[2]
            else: res["knife in hand"] = False

            # B. pitch: look up, throw the pistol
            g.turn(0, -300); g.advance(0.5); g.turn(0, -300); g.advance(0.5)
            it = pick("two"); cam = pitch(); print("B. pistol in hand %#x, camera pitch %.1f" % (it, cam))
            if it and lvl:
                hp = np.array(g.hero_pos()); before = world(g); a = ta()
                g.hold("g", 1.0)
                top = max_rise(before, 3.0, hp[1] + 140.0)
                c = ta()
                e = i32(c[53]) / 10.0
                print("   throws +%d refused +%d why %d; camera %.1f deg -> elevation %.1f deg (level throw %.1f), flight %d ms, "
                      "highest point %+.0f cm over the launch (level throw %+.0f)" % (c[1] - a[1], c[2] - a[2], c[48], cam, e,
                                                                                    lvl["e"], c[54], top, lvl["top"]))
                res["pitch: camera looked up"] = cam > 15
                res["pitch: elevation = camera + LiftDeg"] = abs(e - (cam + 12.0)) < 3.0
                res["pitch: steeper than the level throw"] = e > lvl["e"] + 10
                res["pitch: flies high"] = top >= 120 and top > lvl["top"] + 60
                res["pitch: thrown"] = c[1] - a[1] == 1 and c[2] == a[2]
            else: res["pistol in hand"] = False
            g.turn(0, 600); g.advance(0.5)
            # C. tap
            # C1_2's limo cutscene plays about now and eats quick keys for 15-18 s (key 3 never starts a pick: c47menu_quick
            # unchanged); press through it (20 x 1.5 s), the SMG comes on the first press after it
            it = pick("three", 20); print("C. smg in hand %#x" % it)
            if it:
                a = ta(); g.press("g"); g.advance(3.0); c = ta()
                print("   taps +%d throws +%d refused +%d raises +%d clips +%d, why %d, hand now %#x"
                      % (c[0] - a[0], c[1] - a[1], c[2] - a[2], c[51] - a[51], c[10] - a[10], c[48], in_hand()))
                res["tap: the stock drop"] = c[0] - a[0] == 1 and c[1] == a[1] and in_hand() != it
                res["tap: no raise clip"] = c[51] == a[51] and c[10] == a[10]
                res["tap: not refused"] = c[2] == a[2]
            else: res["smg in hand"] = False

            res["alive"] = g.alive()
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)
    print(res)
    ok = all(res.values()) and len(res) >= 12
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
