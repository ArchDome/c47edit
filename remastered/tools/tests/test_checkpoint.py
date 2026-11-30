"""Automated headless test: checkpoint lite - F5 save, F8 load (c47menu checkpoint.rs; part of quick_items' plugin).

Real route (menu -> level list -> C1_2 -> laptop -> power), twice:
  game 1: 47 is moved 3 m, the 2 nearest NPCs are killed (Die native), health set to 90, 47 dressed as a Red Dragon (vfunc 0x504) -> F5. Then 47 is moved
          elsewhere -> F8: the plugin restarts the mission (death screen -> briefing laptop -> OK), the test starts it
          from the laptop (Esc = power) and the plugin replays the checkpoint.
  game 2: a NEW game process, no F5 at all -> F8: the checkpoint comes from <game>\\c47_checkpoint.bin (same level
          fingerprint) and is replayed the same way.
Expected each time: 47 within 50 cm of the saved spot with health 90, still in the Red Dragon outfit, both NPCs dead again, bodies within 50 cm.
`--stock`: without the plugin (expected to FAIL).
"""
import os, sys, time, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np

RUN_ALONE = True      # real menu route + wall-clock plugin logic
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
headless.Game.KEYS["f5"] = (0x74, 0x3F); headless.Game.KEYS["f8"] = (0x77, 0x42)
DIE = 0xfe009c0

def chars(g):
    out = {}
    for t in g.characters():
        if t == g.hero(): continue
        try: out[g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60)] = t
        except OSError: pass
    return out

def run(g, secs):
    end = time.time() + secs
    while time.time() < end: g.step(1); time.sleep(0.02)

def move(g, obj, pos):
    bm = g.remote.alloc(g.p.read(obj + 0x8c4, 36) + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", *pos) + bytes(4))
    g.remote.call(g.p.u32(g.p.u32(obj) + 0x5a0), (bm, bp), this=obj)

def dress(g):
    h = g.hero(); r = g.remote.call(g.p.u32(g.p.u32(h) + 0x508), (), this=h)
    return g.p.cstr(r, 80) if r else None

def to_mission(g):
    g.capture_log()
    for s in g.MENU_TO_LEVEL_LIST.split(","):
        if s.startswith("w"): g.advance(float(s[1:]))
        else: g.press(s); g.advance(0.4)
    for k in ("arrowdown", "arrowdown", "arrowdown", "enter", "enter"): g.press(k); g.advance(0.6)
    g.advance(4); g.press("esc"); g.advance(10)

def load_and_check(g, saved, save_pos, stock, tag):
    run(g, 1.0)                                              # "laptop up" is wall-clock (400 ms): let it lapse
    g.take_log(); g.press("f8")
    seen = []
    for _ in range(240):                                     # death screen ~20 s, briefing laptop, OK -> level reload
        run(g, 0.25); seen += [l for l in g.take_log() if "cene" in l]
        if any("Prescene push C1_HongKong" in l for l in seen) and any(l.rstrip().endswith("C1_2_Laptop") for l in seen[-3:]): break
    g.advance(3); g.press("esc"); g.advance(1)               # the briefing laptop's power button starts the mission
    run(g, 4.0)
    h2 = g.hero(); p = np.array(g.hero_pos()); hp2 = struct.unpack("<i", g.p.read(h2 + 0x3024, 4))[0]
    cs2 = chars(g); res = {}
    for nm, sp in saved.items():
        t = cs2.get(nm)
        res[nm] = (bool(t and g.p.read(t + 0x76e, 1)[0]), round(float(np.linalg.norm(np.array(g.char_pos(t)) - sp))) if t else None)
    dist = float(np.linalg.norm(p - save_pos)); dr = dress(g)
    dbg = 0 if stock else g.plugin_call(ASI, "c47menu_checkpoint")
    print("%s: 47 %.0f cm from the saved spot, health %d (saved 90), wearing %r; NPCs %s; plugin %#x" % (tag, dist, hp2, dr, res, dbg))
    return dist < 50 and hp2 == 90 and dr == "RedDragonMember" and all(d and (x is not None and x < 50) for d, x in res.values())

def main():
    stock = "--stock" in sys.argv
    plugins = [] if stock else [ASI]
    ck_file = os.path.join(headless.GAME, "c47_checkpoint.bin")
    if os.path.exists(ck_file): os.remove(ck_file)
    ok1 = ok2 = False
    g = headless.Game(None, lock=True, timeout=120, own_profile=True, plugins=plugins)
    try:
        to_mission(g)
        h = g.hero(); p0 = np.array(g.hero_pos())
        move(g, h, p0 + np.array([300.0, 10.0, 150.0])); g.advance(1.0)
        hp = np.array(g.hero_pos())
        near = sorted(chars(g).items(), key=lambda kv: np.linalg.norm(np.array(g.char_pos(kv[1])) - hp))[:2]
        die = g.p.modules()["hitmandlc.dlc"] + (DIE - 0x0fcc0000)
        for nm, t in near: g.remote.call(die, (), this=t)
        g.advance(4)
        g.p.write(h + 0x3024, struct.pack("<i", 90))
        path = g.p.modules()["hitmandlc.dlc"] + (0x0fee4f04 - 0x0fcc0000)        # the dress path the level start uses
        g.remote.call(g.p.u32(g.p.u32(h) + 0x504), (g.remote.alloc(b"RedDragonMember\0"), path), this=h); g.advance(1)
        saved = {nm: np.array(g.char_pos(t)) for nm, t in near}
        save_pos = np.array(g.hero_pos())
        g.press("f5"); run(g, 0.5)
        move(g, h, save_pos + np.array([-600.0, 10.0, 0.0])); g.advance(1.0)
        ok1 = load_and_check(g, saved, save_pos, stock, "same game, F8")
    finally:
        g.close()
    print("checkpoint file written:", os.path.exists(ck_file))
    g = headless.Game(None, lock=True, timeout=120, own_profile=True, plugins=plugins)
    try:
        to_mission(g)
        ok2 = load_and_check(g, saved, save_pos, stock, "new game, F8 from the file")
    finally:
        g.close()
        if os.path.exists(ck_file): os.remove(ck_file)
    ok = ok1 and ok2
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
