"""Scratch: does DamageMul work? C1_4 copy with 47 1.5 m from the HQ lobby guard (ragdoll_fps2's placement), face him,
pick WEAPON (quick key 6 until it is in hand; knives: key 3), one shot / stab, read his health (+0x3024) before and
after, and whether he died.  python scratch/damage_probe.py [RifleR93Tactical | CloseCombatKnifeKitchen ...] [aim_dy]"""
import os, sys, struct, math, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests")); sys.path.insert(0, TOOLS)
import headless, place_near_guard
from test_quick_items import ASI
import numpy as np
WEAPON = sys.argv[1] if len(sys.argv) > 1 else "RifleR93Tactical"
AIM_DY = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
u32 = headless.u32
src = os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")
path, rel = headless.cached_level("C1_HongKong", lambda p: place_near_guard.run("RedDragonMemberTriadHQLobby2", "NoGoTraidHQ1", dst=p),
                                  key=("ragdoll_lobby",), depends=[src])
g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[ASI])
try:
    g.advance(1.5)
    h = np.array(g.hero_pos())
    hp_of = lambda t: struct.unpack("<i", g.p.read(t + 0x3024, 4))[0]
    others = [t for t in g.characters() if t != g.hero() and np.linalg.norm(np.array(g.char_pos(t)) - h) > 40]
    guard = min(others, key=lambda t: np.linalg.norm(np.array(g.char_pos(t)) - h))
    p0 = np.array(g.hero_pos()); g.hold("back", 0.3); dd = np.array(g.hero_pos()) - p0
    off = math.degrees(math.atan2(-dd[2], -dd[0])) - g.hero_yaw()
    def he():
        h = np.array(g.hero_pos()); gp = np.array(g.char_pos(guard))
        return (math.degrees(math.atan2(gp[2] - h[2], gp[0] - h[0])) - (g.hero_yaw() + off) + 180) % 360 - 180
    for _ in range(60):
        e = he()
        if abs(e) < 2: break
        u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0)
        g.turn(-e * 4, 0); g.step(4)
        if abs(he()) > abs(e): g.turn(e * 8, 0); g.step(4)
    from test_quick_items import held as menu_held
    def held():
        try: return menu_held(g)[0]
        except Exception: return None
    key = "3" if WEAPON.startswith("CloseCombat") else "6"
    for _ in range(10):
        if held() and WEAPON.lower() in held().lower(): break
        g.press(key); end = time.time() + 1.2
        while time.time() < end: g.step(1); time.sleep(0.01)
        g.advance(1.0)
    if AIM_DY: g.turn(0, AIM_DY); g.step(4)
    hp = lambda: g.p.read(guard + 0x76e, 1)[0]                     # 1 = dead (the Die native sets it)
    gap = float(np.linalg.norm((np.array(g.char_pos(guard)) - np.array(g.hero_pos()))[[0, 2]]))
    print("holding %s, guard %.0f cm away, aim err %.1f deg, dead flag %d" % (held(), gap, he(), hp()))
    gp0 = np.array(g.char_pos(guard))
    u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0)
    u32.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320)
    g.advance(2.0)
    print("after one hit: dead flag %d, guard moved %.0f cm" % (hp(), float(np.linalg.norm(np.array(g.char_pos(guard)) - gp0))))
    g.shot(os.path.join(TOOLS, "test-results", "damage_probe_%s.png" % WEAPON))
finally:
    g.close()
    if os.path.exists(path): os.remove(path)
