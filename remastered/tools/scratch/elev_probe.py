"""Probe: 47 placed in C1_4's Shaft04 elevator car. Who is his parent, are +0x8e8 / +8 world or car-local,
what pitch does throw_any use there, where does a thrown knife go. Muted, lockstep, private level copy."""
import os, shutil, struct, sys
TOOLS = r"J:\GameDev\C47\tools"
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, testcopy
import numpy as np

CAR = np.array([-4861.0, 730.0, 1797.0])
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
PLUG = os.path.join(TOOLS, "test-results", "elev_probe_plugins")
for k, v in {"one": (0x31, 0x02), "g": (0x47, 0x22)}.items():
    headless.Game.KEYS.setdefault(k, v)

def build(p):
    shutil.copy2(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), p)
    testcopy.place_hero(p, CAR)

def name(g, o):
    try:
        n = g.p.u32(o + 0x34); return g.p.read(n, 48).split(b"\0")[0].decode("latin-1")
    except Exception: return "?"

def chain(g, o, n=5):
    out = []
    for _ in range(n):
        if not o: break
        out.append((name(g, o), [round(x) for x in struct.unpack("<3f", g.p.read(o + 8, 12))]))
        o = g.p.u32(o + 0x44)
    return out

def main():
    path, rel = headless.private_level("C1_HongKong")
    build(path)
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(ASI, os.path.join(PLUG, "c47menu.asi"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f:
        f.write("[Throw]\nEnabled=1\nTapMs=150\nChargeMs=1000\nMinCm=100\nMaxCm=900\nAnim=1\n"
                "[Menu]\nQuickItems=1\nQuickTake=1\nQuick1Key=49\nQuick1=CloseCombatKnife*\n")
    asi = os.path.join(PLUG, "c47menu.asi")
    try:
        g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["invisible 1", "giveall"], plugins=[asi], timeout=180)
        try:
            from test_saves_items import world
            def ta():
                k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
                base = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(b"c47menu_throw\x00")))
                return struct.unpack("<64I", g.p.read(base, 256)) if base else (0,) * 64
            fl = lambda b, i: struct.unpack("<f", struct.pack("<I", b[i]))[0]
            si = lambda b, i: struct.unpack("<i", struct.pack("<I", b[i]))[0]
            g.advance(2); g.press("esc"); g.advance(1)
            h = g.hero()
            print("hero +0x8e8", [round(x) for x in g.hero_pos()], "placed at", CAR.tolist())
            print("hero chain (name, +8):", chain(g, h))
            for _ in range(6):
                if g.plugin_call(asi, "c47menu_throw_held"): break
                g.press("one"); g.advance(1.5)
            print("knife in hand:", hex(g.plugin_call(asi, "c47menu_throw_held")))
            for yaw_step in (0, 1, 2):
                for _ in range(8):
                    d = (0.0, 90.0, -90.0)[yaw_step] - g.hero_yaw()
                    d = (d + 180) % 360 - 180
                    if abs(d) < 4: break
                    g.turn(int(-d / 0.0325)); g.advance(0.4)
                a = ta()
                hp = np.array(g.hero_pos())
                before = [p for m, p in world(g) if "knife" in m.lower()]
                g.shot(os.path.join(TOOLS, "test-results", "elev_probe_%d.png" % yaw_step)); g.hold("g", 1.5); g.advance(3.0)
                b = ta()
                spot = np.array([fl(b, i) for i in (5, 6, 7)])
                ks = [p for m, p in world(g) if "knife" in m.lower() and not any(float(np.linalg.norm(p - q)) < 5 for q in before)]
                print("yaw %.0f: throws +%d refused +%d why %d, wall %d, cam pitch %.1f deg, elevation %.1f deg, dist %d,"
                      " spot %s (%.0f cm from 47), knife now %s"
                      % (g.hero_yaw(), b[1] - a[1], b[2] - a[2], b[48], b[9] - a[9], si(b, 57) / 10, si(b, 53) / 10, b[4],
                         np.round(spot).tolist(), float(np.linalg.norm((spot - hp)[[0, 2]])), [np.round(k).tolist() for k in ks]))
                # re-arm for the second throw
                for _ in range(4):
                    if g.plugin_call(asi, "c47menu_throw_held"): break
                    g.press("one"); g.advance(1.5)
            
            print("alive", g.alive())
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)

if __name__ == "__main__":
    main()
