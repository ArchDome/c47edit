"""Automated headless test: body blame + cooldown (switch body_blame, tools/rr_body_blame.py; playtest 004: "a guard
found the bodies, saw 47 next to them unarmed, and walked away. He should blame 47. The danger alert cools down").

C1_2 (built; a private copy with all scripts recompiled from the zip's sources), DefaultScene boot, no god mode
("god 1" doesn't stop guards' shots here; 47's health is topped up while he is away instead).
The guard = BlueLotusMember#SE2 (a street guard: 47 in his suit is allowed there). The nearest rank-and-file NPC is
killed (the scripts' Die native) and put at the guard's feet (NPC track-link objects carry no facing, so "in front"
is unknown); 47 (unarmed, own suit) 2 m from the guard.
  1. blame: within 25 s RRBLAME is logged and the guards shoot 47 (health < 150).
  2. cooldown: 47 is moved 92 m away (by the farthest NPC) for AWAY = 14 s, unseen (no hits), then back 6 m from the
     guard: RRCOOL is logged and 47 keeps his health for 15 s. The copy's cooldown is TEST_COOLDOWN = 10 s instead
     of 120 s: the far side's guards know his outfit from the broadcast and find him after ~20 s (measured), and the
     cooldown only runs while nobody sees him.
`--stock` (expected FAIL): the same copy with the body_blame changes taken out of Guard.sdl (the guard shows
"found a dead Blue Lotus member", looks round and goes back; no blame).
"""
import math, os, struct, sys, time, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, testcopy, rr_body_blame as B
import numpy as np

GUARD = os.environ.get("BLAME_GUARD", "BlueLotusMember#SE2")   # a street guard: 47 in his suit is allowed there
DIE = 0xfe009c0
TEST_COOLDOWN, AWAY = 10.0, 14.0

def unpatch(t):
    nl = "\r\n" if "\r\n" in t else "\n"
    t = t.replace("\r\n", "\n")
    for old, new in ((B.FUNCS_ANCHOR, B.FUNCS + B.FUNCS_ANCHOR), (B.EXAMINE_END_OLD, B.EXAMINE_END_NEW), (B.LOOK_OLD, B.LOOK_NEW),
                     (B.NEWTARGET_OLD, B.NEWTARGET_NEW), (B.ISTARGET_OLD, B.ISTARGET_NEW)):
        assert t.count(new) == 1, ("built Guard.sdl lacks the body_blame patch", new[:50])
        t = t.replace(new, old)
    return t.replace("\n", nl)

def build(p, stock):
    import shutil
    shutil.copy2(os.path.join(headless.GAME, "C1_HongKong", "C1_2.zip"), p)
    z = zipfile.ZipFile(p); n = [x for x in z.namelist() if os.path.basename(x).lower() == "guard.sdl"][0]
    t = z.read(n).decode("latin-1"); z.close()
    if stock: t = unpatch(t)
    else:      # the test copy's cooldown is TEST_COOLDOWN s (the far side's guards find 47 after ~20 s)
        old = "> %.1f) {" % B.COOLDOWN; assert t.count(old) == 1; t = t.replace(old, "> %.1f) {" % TEST_COOLDOWN)
    scripts = {n: t.encode("latin-1")}
    testcopy.make(p, p, drop=("",), scripts=scripts)

def name(g, t):
    try: return g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60)
    except OSError: return ""

def place(g, obj, pos, like=None):
    m = g.p.read((like or obj) + 0x8c4, 36)
    bm = g.remote.alloc(m + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", *pos) + bytes(4))
    g.remote.call(g.p.u32(g.p.u32(obj) + 0x5a0), (bm, bp), this=obj)

def hp(g): return struct.unpack("<i", g.p.read(g.hero() + 0x3024, 4))[0]

def run(rel):
    g = headless.Game(rel.replace("\\", "/"), lock=True, timeout=120, text=True)
    res = {"log": []}
    def pump():
        for l in g.take_log():
            if "RRBLAME" in l or "RRCOOL" in l: res["log"].append((round(g.time(), 1), l.strip()[-20:]))
    try:
        g.capture_log(); g.advance(2.0)
        hp0 = np.array(g.hero_pos())                         # (characters() includes 47's own track-link object)
        cs = {name(g, t): t for t in g.characters() if np.linalg.norm(np.array(g.char_pos(t)) - hp0) > 50}
        guard = cs[GUARD]; gp = np.array(g.char_pos(guard))
        # NPC track-link objects carry no facing (+0x8c4 is zero, scratch/guard_facing_probe.py): the body goes right at
        # the guard's feet (60 cm), 47 2 m from him (within 4 m of the guard = "near"). Victim: a rank-and-file
        # "...Member#n" NPC (killing a mission character, e.g. BlueLotusNegotiator, or several guards ends C1_2)
        victims = sorted((t for n, t in cs.items() if n != GUARD and "Member#" in n), key=lambda t: np.linalg.norm(np.array(g.char_pos(t)) - gp))[:1]
        res["victim"] = [name(g, v) for v in victims]; print("   victims", res["victim"], flush=True)
        die = g.p.modules()["hitmandlc.dlc"] + (DIE - 0x0fcc0000)
        for v in victims: g.remote.call(die, (), this=v)
        g.advance(0.5)
        place(g, victims[0], gp + np.array([60.0, 0.0, 0.0]))       # (their own +0x8c4 bytes, as checkpoint.rs does)
        g.advance(0.5); print("   bodies placed", flush=True)
        fwd = np.array([0.7071, 0.0, 0.7071])
        place(g, g.hero(), gp + fwd * 200.0); g.advance(0.2)
        h0 = hp(g); t0 = g.time(); res["blame_hp"] = (h0, h0)
        while g.time() - t0 < 25 and hp(g) == h0:
            g.advance(0.1); pump()
        res["blame_hp"] = (h0, hp(g)); res["blamed"] = any("RRBLAME" in x[1] for x in res["log"]); print("  ", res, flush=True)
        res["hud"] = sorted(set(k for t, k, s in g.take_text() if "Info" in k or "Warn" in k))
        res["where"] = (np.round(gp), [np.round(np.array(g.char_pos(v))) for v in victims], np.round(np.array(g.hero_pos())))
        res["blame_hp"] = (h0, hp(g)); res["blamed"] = any("RRBLAME" in x[1] for x in res["log"])
        # cooldown
        heal = lambda: g.p.write(g.hero() + 0x3024, struct.pack("<i", 150))   # ("god 1" doesn't stop their shots)
        heal()
        g.cmd("invisible 1")
        for _ in range(10): g.advance(0.1); heal()
        far = max(cs.values(), key=lambda t: np.linalg.norm(np.array(g.char_pos(t)) - gp))   # out of sight: by the
        away = np.array(g.char_pos(far)) + np.array([100.0, 0.0, 0.0])                     # farthest NPC
        place(g, g.hero(), away); res["away_m"] = round(float(np.linalg.norm((away - gp)[[0, 2]])) / 100)
        hits = []
        for _ in range(int(AWAY * 4)): g.advance(0.25); hits.append(hp(g) < 150); heal(); pump()
        res["hit_seconds"] = sum(hits) / 4.0
        g.cmd("invisible 0"); place(g, g.hero(), np.array(g.char_pos(guard)) + fwd * 600.0)   # back, 6 m from him
        g.advance(0.1); heal(); print("   back in view", flush=True)
        h1 = hp(g); t1 = g.time()
        while g.time() - t1 < 15 and hp(g) == h1:
            g.advance(0.5); pump()
        res["cool_hp"] = (h1, hp(g)); res["cooled"] = any("RRCOOL" in x[1] for x in res["log"])
    except Exception as e:
        res["error"] = "%s: %s" % (type(e).__name__, str(e)[:80])
    finally:
        g.close()
    return res

def main():
    stock = "--stock" in sys.argv
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_2.zip")
    path, rel = headless.cached_level("C1_HongKong", lambda p: build(p, stock), key=("body_blame", stock, TEST_COOLDOWN),
                                      depends=[src, os.path.join(TOOLS, "rr_body_blame.py"), os.path.abspath(__file__)])
    try:
        r = run(rel)
    finally:
        if os.path.exists(path): os.remove(path)
    print("error:", r.get("error"), "; 47 away %s m; seconds with hits while away" % r.get("away_m"), r.get("hit_seconds"))
    print("%s: victim %s; blame: logged %s, 47 health %s; cooldown: logged %s, 47 health %s\n   log %s\n   HUD %s\n"
          "   where (guard, bodies, 47) %s"
          % ("stock" if stock else "fixed", r.get("victim"), r.get("blamed"), r.get("blame_hp"), r.get("cooled"), r.get("cool_hp"), r["log"], r.get("hud"), r.get("where")))
    ok = (r.get("blamed") and r["blame_hp"][1] < r["blame_hp"][0] and r.get("cooled") and r["cool_hp"][1] == r["cool_hp"][0])
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
