"""Automated headless test: throwing knives (feature `knives`; c47menu knives.rs; tasks/notes/throwing-knives.md).

C1_2 test copy: 47 starts 6 m from the door guard (RedDragonMember#door0), "invisible 1" so nobody shoots, no god
mode (the enemy phase must lower 47's health). c47menu copied with its own ini: [Knives] Enabled=1, NeedKnife=0
(stage 1 does not pick the knife in the test), Damage=5, Count=4, CadenceMs=1200.
1. enemy thrower: the guard is made the thrower (test export, = his script setting RR_KnifeThrower): within 8 s he
   throws all 4 knives and stops (left 0), 47 standing still is hit each time and loses health + armour = hits x 5.
   Then thrower 0: no more throws.
2. player, facing away: the throw key (T) finds no target (refused +1), the guard lives.
3. player, facing the guard (a knife in hand: giveall + quick key 1): T -> one throw; 47's swing clip starts
   (ThrowAnim); the engine's knife hit kills him (no Die fallback); the knife leaves 47's hand and lies within 2 m of
   where he died (Visible). Screenshots: knives_throw_anim.png (mid-swing), knives_kill.png, knives_kill_later.png
   (ragdoll). The throw sound call is printed only (C1_2's characters have no sound list).
0. before all that: line-of-sight probes (clear to the guard, the floor blocks).
--stock: the feature off ([Knives] Enabled=0) -> expected FAIL.
"""
import math, os, shutil, subprocess, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless
from headless import u32
import numpy as np

RUN_ALONE = False
MUTATE = [("ini", "c47menu", "Knives", "Enabled", "0")]   # tests/mutate.py (batch 13 notes: tasks/notes/audit-batch13.md)
headless.Game.KEYS.setdefault("one", (0x31, 0x02))     # quick key 1 (test_knife_damage)
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
PLUG = os.path.join(TOOLS, "test-results", "knives_plugins")
POST = "RedDragonMember#door0"
DIST = 600

def build_level():
    def build(p):
        subprocess.run([sys.executable, os.path.join(TOOLS, "re", "place_near_post.py"), "C1_HongKong/C1_2.zip", POST,
                        "--dist", str(DIST), "--dx", "0", "--dz", "-1", "--out", p], check=True, capture_output=True)
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_2.zip")
    return headless.cached_level("C1_HongKong", build, key=("knives", POST, DIST),
        depends=[src, os.path.join(TOOLS, "re", "place_near_post.py")])

def main():
    stock = "--stock" in sys.argv
    nofb = "--nofallback" in sys.argv      # diagnosis: the posted Msg_InstantDeath alone (no Die native); informational
    path, rel = build_level()
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(ASI, os.path.join(PLUG, "c47menu.asi"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f:
        f.write("[Knives]\nEnabled=%d\nKey=84\nNeedKnife=0\nDamage=5\nCount=4\nCadenceMs=1200\nDieFallback=%d\nVisible=1\n" % (0 if stock else 1, 0 if nofb else 1)
                + "[Menu]\nQuickItems=1\nQuickTake=0\nQuick1Key=49\nQuick1=CloseCombatKnife*,CloseCombat*\n")
    asi = os.path.join(PLUG, "c47menu.asi")
    res = {}
    try:
        g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["invisible 1", "giveall"], plugins=[asi], timeout=150)
        def kn():
            k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
            base = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(b"c47menu_knives\x00")))
            return struct.unpack("<28I", g.p.read(base, 112)) if base else None
        dead = lambda t: g.p.read(t + 0x76e, 1)[0] == 1
        health = lambda: struct.unpack("<2i", g.p.read(g.hero() + 0x3024, 8))
        g.KEYS["t"] = (0x54, 0x14)
        try:
            if nofb: g.capture_log()
            g.advance(2); g.press("esc"); g.advance(1)
            # a knife in hand (test_knife_damage's way: giveall, quick key 1), so the throw can use the engine's hit
            held = lambda: (g.plugin_call(asi, "c47menu_knife_held") if not stock else 0)
            for _ in range(6):
                if held() & 1: break
                g.press("one"); g.advance(1.2)
            try:
                sys.path.insert(0, HERE); from test_quick_items import held as held_name
                hn = held_name(g)[0]
            except Exception as e: hn = "? (%s)" % e
            if not stock:
                buf = g.remote.alloc(bytes(256))
                n = g.plugin_call(asi, "c47menu_knife_held_names", (buf, 256))
                print("holding_knife reads item|group|type ref: %r" % g.p.read(buf, n).decode("latin-1"))
            print("knife in hand: %s, its weapon ref found: %s; the item menu says %r"
                  % (bool(held() & 1), bool(held() & 2), hn))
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
            def face(extra=0.0):
                for _ in range(40):
                    e = (heading_err() + extra + 180) % 360 - 180
                    if abs(e) < 3: break
                    act(); g.turn(-e * 4, 0); g.step(4)
                    e2 = (heading_err() + extra + 180) % 360 - 180
                    if abs(e2) > abs(e): g.turn(e * 8, 0); g.step(4)
                return (heading_err() + extra + 180) % 360 - 180
            k0 = kn(); print("knives export:", k0)
            res["installed"] = k0 is not None and k0[7] == 1
            dist = float(np.linalg.norm((np.array(g.char_pos(guard)) - np.array(g.hero_pos()))[[0, 2]]))
            print("47 %.0f cm from the guard" % dist)

            # 0. line of sight (stage 2): the knives' ray (c47menu_knife_los, feet positions, chest height added)
            fb = lambda v: struct.unpack("<I", struct.pack("<f", float(v)))[0]
            probes = []
            def los(a, b):     # queued, runs on the game thread next frame: [15] 1 blocked, 2 clear, 3 no scene
                try: g.plugin_call(asi, "c47menu_knife_los", tuple(fb(v) for v in (*a, *b)))
                except KeyError: return -1
                for _ in range(10):
                    g.step(1); r = (kn() or (0,) * 28)[15]
                    if r:
                        k = kn(); f = lambda u: struct.unpack("<f", struct.pack("<I", u))[0]
                        probes.append("%.0f/%.0f" % (f(k[16]), f(k[17])))
                        return {1: 0, 2: 1, 3: 2}[r]
                return -1
            hp_, gp_ = list(g.hero_pos()), list(g.char_pos(guard))
            to_guard = los(hp_, gp_)
            under = los(hp_, [hp_[0] + 300, hp_[1] - 1000, hp_[2]])
            sweep = [los(hp_, [hp_[0] + 2500 * math.cos(a), hp_[1], hp_[2] + 2500 * math.sin(a)])
                     for a in np.linspace(0, 2 * math.pi, 16, endpoint=False)]
            print("los: to the guard %d, into the floor %d, 16-way sweep at 25 m %s (1 clear, 0 blocked, 2 no scene)"
                  % (to_guard, under, "".join(str(x) for x in sweep)))
            print("los probes hit/len cm:", " ".join(probes))
            res["los: clear to the guard in the open"] = to_guard == 1
            res["los: the floor blocks"] = under == 0

            # 1. enemy thrower
            hp0 = health(); k1 = kn() or (0,) * 28
            try: g.plugin_call(asi, "c47menu_knife_test_thrower", (guard,))
            except KeyError: pass
            g.advance(8.0)
            k2 = kn() or (0,) * 28; hp1 = health()
            thrown, hits, miss = k2[3] - k1[3], k2[4] - k1[4], k2[5] - k1[5]
            lost = (hp0[0] + hp0[1]) - (hp1[0] + hp1[1])
            print("enemy: throws %d, hits %d, misses %d, left %d; health+armour %s -> %s (lost %d)"
                  % (thrown, hits, miss, k2[8], hp0, hp1, lost))
            res["enemy: 4 knives thrown, then none left"] = thrown == 4 and k2[8] == 0
            res["enemy: a still 47 is hit every time"] = hits == 4 and miss == 0
            res["enemy: health + armour lost = hits x 5"] = lost == hits * 5 and hits > 0
            try: g.plugin_call(asi, "c47menu_knife_test_thrower", (0,))
            except KeyError: pass
            g.advance(3.0); k3 = kn() or (0,) * 28
            res["enemy: stops when told"] = k3[3] == k2[3]

            # 2. player, facing away
            print("facing away, heading error %.0f" % face(180.0))
            ka = kn() or (0,) * 28; g.press("t"); g.advance(2.0); kb = kn() or (0,) * 28
            # someone else may stand behind 47 (C1_2's street): judge by WHO was targeted, not by "no throw"
            other = kb[0] > ka[0] and kb[12] != guard
            print("away: throws +%d, refused +%d, target %s, guard dead %s"
                  % (kb[0] - ka[0], kb[2] - ka[2], "another character" if other else ("the guard!" if kb[0] > ka[0] else "none"), dead(guard)))
            res["player: the guard behind 47 is not the target"] = (kb[2] == ka[2] + 1 or other) and not dead(guard)

            # 3. player, facing the guard
            print("facing the guard, heading error %.0f" % face())
            g.press("t")
            if nofb: g.take_log()
            g.advance(0.25); g.shot(os.path.join(TOOLS, "test-results", "knives_throw_anim.png"))     # mid-swing
            for _ in range(6):
                g.advance(0.5)
                if nofb: print("   guard root %s, +0x76e %d" % (np.round(g.char_pos(guard)), g.p.read(guard + 0x76e, 1)[0]))
                elif dead(guard): break
            if nofb:
                for l in g.take_log()[-25:]: print("   log:", l.strip()[:120])
            kc = kn() or (0,) * 28
            print("facing: throws +%d, kills +%d, last distance %d cm, guard dead %s, kill path %d (1 event, 2 Die native)"
                  % (kc[0] - kb[0], kc[1] - kb[1], kc[6], dead(guard), kc[11]))
            g.shot(os.path.join(TOOLS, "test-results", "knives_kill.png"))
            res["player: one throw kills the guard"] = kc[0] == kb[0] + 1 and kc[1] == kb[1] + 1 and kc[12] == guard and dead(guard)
            print("engine knife hits +%d, held weapon ref %#x" % (kc[18] - kb[18], kc[19]))
            if kc[19]:      # a knife was held: the real hit path must have killed him, before the Die fallback
                res["player: the engine's knife hit kills (no Die fallback)"] = kc[18] == kb[18] + 1 and kc[11] == 1
                # the visible knife: 47 dropped it (MSG_DROPITEM) and drop_spot put it down at the guard
                print("knife drops sent +%d (wrapper found by %d: 1 hand, 2 inventory)" % (kc[20] - kb[20], kc[21]))
                print("throw sound: PlaySound calls +%d, returned sound ref %#x (0 = no match in 47's sound list)" % (kc[23] - kb[23], kc[22]))
                print("throw clip started +%d" % (kc[24] - kb[24]))
                res["anim: 47's swing clip played at the throw"] = kc[24] == kb[24] + 1
                # informational: 47 and C1_2's guards have no actor sound list (+0x8c1, filled from level data), so no call yet
                gp = np.array(g.char_pos(guard))      # where he died (a ragdoll's root can read garbage later)
                g.advance(4.0)
                g.shot(os.path.join(TOOLS, "test-results", "knives_kill_later.png"))     # the ragdoll after the clip
                try:
                    from test_saves_items import world
                    near = [(m, float(np.linalg.norm((p - gp)[[0, 2]]))) for m, p in world(g)]
                    near.sort(key=lambda x: x[1])
                    print("world items nearest the guard:", [(m, round(d)) for m, d in near[:4]])
                    knife_near = any(d < 200 and ("knife" in m.lower() or "closecombat" in m.lower()) for m, d in near)
                except Exception as e:
                    print("world items: %r" % e); knife_near = False
                res["visible: the knife lies at the guard, not in 47's hand"] = kc[20] == kb[20] + 1 and knife_near and not (held() & 1)
            res["alive"] = g.alive()
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)
    print(res)
    ok = all(res.values()) and len(res) >= 10
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
