"""Automated headless test: the coin bought in the laptop shop (c47menu coin.rs, shop_rows.rs, tools/rr_coin_item.py;
tasks/notes/coin-shop.md). The install's own levels, with its own c47menu.ini.

Static (the test install's levels, as built):
  1. every mission (C?_?.zip but the training) has the item "Coin" and the loose coin RRCoinFly; every laptop has the
     item, and every laptop that sells the compass (or any equipment) has the coin's bit in its equipment list.
Game 1, the real route (menu -> C1_2 -> laptop -> Equipment; clicks on the coin's checkbox, the lowest row):
  2. the row costs the ini's price; a tick takes it from the money, an untick gives it back, a second tick takes it once.
  3. in the mission six coins are thrown and six land; 47 still has one "coin" item (nothing used up).
  4. F5, F9: he still has it and throws. F11 F11 (restart): the laptop has the coin ticked again, he has it and throws.
     A coin is in the air at the F9 and at the restart: it never lands in the new copy, and there the next coin is seen again.
Game 2, C1_2 straight (nothing bought):
  5. the coin key throws nothing (c47menu_coin_shop[1] counts the refusal);
  6. after "giveall" he throws; a hold flies further than a tap; the coin is shown and its landing sound was started.
  7. the wall: 47 stands about 1 m from a wall with a guard behind it and throws at it as far as he can. The coin is
     stopped by the wall, is heard on 47's side of it, in the open to his hand (that spot is what the guards are told). A hard throw at a
     near wall comes back past him, up to 4 m (tools/scratch/coin_flight_sim.py).
  8. the coin key in the Esc menu, held into it, and by a dead 47 throws nothing (c47menu_coin_air[8] counts them),
     neither then nor after the menu.
Hitman.sav is put back. MUTATE: [Coin] Shop=0 (= thrown without buying) -> red at 5.
exit 0 = pass
"""
import configparser, glob, math, os, shutil, struct, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless, c47spk as S, rr_coin_item as C
import test_checkpoint as tc
from test_syringe_c1_4 import place_live
from test_coin import wait_cutscene

RUN_ALONE = True                                       # laptop clicks
MUTATE = [("ini", "c47menu", "Coin", "Shop", "0")]
OUT = os.path.join(TOOLS, "test-results")
PLUG = os.path.join(OUT, "coin_shop_plugins")
SRC_ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
ASI = os.path.join(PLUG, "c47menu.asi")
CHECKBOX_X = 150
f32 = lambda v: struct.unpack("<f", struct.pack("<I", v))[0]

def plugin():
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(SRC_ASI, ASI)
    ini = os.path.join(PLUG, "c47menu.ini"); shutil.copy2(os.path.join(headless.GAME, "scripts", "c47menu.ini"), ini)
    cp = configparser.RawConfigParser(strict=False); cp.optionxform = str; cp.read(ini)
    return dict(cp["Coin"])

class Coin:
    """The plugin's test exports."""
    def __init__(self, g):
        self.g = g; g.KEYS["y"] = (0x59, 0x15); self.at = {}
    def words(self, name, n=8):
        g = self.g
        if name not in self.at:
            k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
            self.at[name] = g.remote.call(k, (g.plugin_handles[ASI], g.remote.alloc(name.encode() + b"\0")))
        return struct.unpack("<%dI" % n, g.p.read(self.at[name], 4 * n))
    def main(self): return self.words("c47menu_coin")
    def shop(self): return self.words("c47menu_coin_shop")
    def air(self): return self.words("c47menu_coin_air", 9)
    def row(self):
        """(price, ticked, money) of the open shop's coin row, or None."""
        b = self.g.remote.alloc(bytes(12))
        return struct.unpack("<3i", self.g.p.read(b, 12)) if self.g.plugin_call(ASI, "c47menu_coin_row", (b,)) else None
    def free(self): return wait_cutscene(self.g, ASI)       # (no coin is thrown in a cutscene)
    def in_air(self, free=True):
        """A coin thrown and still flying: (throws, landings) now."""
        if free: self.free()
        a = self.main(); self.g.press("y"); self.g.step(3); b = self.main()
        if b[0] != a[0] + 1 or b[1] != a[1]: print("   no coin in the air: %s -> %s" % (a[:2], b[:2]))
        return (b[0], b[1]) if b[0] == a[0] + 1 and b[1] == a[1] else None
    def throw(self, hold=0.0, wait=2.5):
        """The key, then `wait` s. (thrown, landed, the spot heard)"""
        self.free(); a = self.main()
        if hold: self.g.hold("y", hold)
        else: self.g.press("y")
        self.g.advance(wait); b = self.main()
        return b[0] - a[0], b[1] - a[1], np.array([f32(v) for v in b[4:7]])

def items(g): g._hero = 0; return [m for _, m, _ in tc.inventory(g)]
def coins(g): return sum(1 for m in items(g) if m.lower() in (C.MODEL.lower(), C.STATE.lower(), C.ITEM.lower()))

def static_checks(res):
    bad = []
    for z in sorted(glob.glob(os.path.join(headless.GAME, "C*", "C?_?.zip"))):
        lv = S.Level(z); names = {o.name for o in lv.objects}
        if "Compass" in names and not {C.ITEM, C.FLY} <= names: bad.append(os.path.basename(z))
    laps = sorted(glob.glob(os.path.join(headless.GAME, "C*", "C?_?_Laptop.zip")))
    for z in laps:
        lv = S.Level(z); o, e = C.mask(lv)
        m = e[2] if o is not None and isinstance(e[2], int) else 0
        if C.group(lv) is None or (m and not m & C.BIT): bad.append(os.path.basename(z))
    print("levels without the coin: %s (%d laptops)" % (bad or "none", len(laps)))
    res["1 every mission and laptop has the coin"] = not bad and len(laps) >= 10

def shop_row(g, c):
    """The coin's checkbox y (the list scrolled to its end): the low rows clicked until the coin's tick changes."""
    for _ in range(4): g.press("pagedown"); g.step(4); g.advance(0.3)
    for y in (320, 335, 305, 290, 275):
        t = c.row()[1]
        g.menu_click(CHECKBOX_X, y); g.advance(1.0)
        if c.row()[1] != t: return y
        g.menu_click(CHECKBOX_X, y); g.advance(1.0)     # another item's box: back as it was
    return None

def laptop_wait(g, secs=150):
    """A load / restart runs until the briefing laptop has gone and 47 stands in the mission."""
    end = time.time() + secs; seen = []
    while time.time() < end:
        g.advance(0.25); time.sleep(0.05); seen += [l for l in g.take_log() if "cene" in l]
        if any("Prescene push" in l for l in seen) and any("C1_2_Laptop" in l for l in seen[-3:]): return True
    return False

def game1(res, ini):
    sav = os.path.join(headless.GAME, "Hitman.sav"); bak = sav + ".rrcoin"; shutil.copy2(sav, bak)
    root = os.path.join(headless.GAME, "C47Saves"); had = set(glob.glob(os.path.join(root, "**"), recursive=True))
    g = headless.Game(None, lock=True, timeout=180, own_profile=True, plugins=[ASI])
    try:
        g.capture_log(); c = Coin(g)
        g.menu_start_level("C1_2", laptop_pages=4); g.advance(2)
        r0 = c.row(); print("the row (price, ticked, money): %s; exports %s" % (r0, c.shop()))
        res["2 the row has the ini's price"] = r0 is not None and r0[0] == int(ini["Price"])
        if r0 is None: return
        y = shop_row(g, c); g.menu_point(320, 330); g.advance(0.5); g.shot(os.path.join(OUT, "coin_shop_row.png"))
        rows = [c.row()]
        if y is None: res["2 the checkbox works"] = False; return
        while rows[-1][1] or len(rows) < 4:             # ... until it was ticked and unticked at least once, unticked now
            g.menu_click(CHECKBOX_X, y); g.advance(1.0); rows.append(c.row())
        g.menu_click(CHECKBOX_X, y); g.advance(1.0); rows.append(c.row())
        print("clicks at y %d (price, ticked, money): %s" % (y, rows))
        p = rows[0][0]
        res["2 tick pays, untick refunds, never twice"] = all(b[1] != a[1] and b[2] - a[2] == (-p if b[1] else p) for a, b in zip(rows, rows[1:])) and rows[-1][1] == 1
        g.shot(os.path.join(OUT, "coin_shop_bought.png"))
        g.press("enter"); g.advance(10); tc.wait_limo(g)
        n0 = coins(g); t = [c.throw(wait=2.0)[:2] for _ in range(6)]; n1 = coins(g)
        print("in the mission: %d coin item(s), throws %s, then %d; items %s" % (n0, t, n1, items(g)))
        res["3 six throws, six landings, still one coin"] = t == [(1, 1)] * 6 and n0 == n1 == 1
        # save, load
        g.plugin_call(ASI, "c47menu_sv_set_difficulty", (0,))      # (the menu route starts on Professional: no saves)
        g.press("f5"); tc.run(g, 3.0); g.shot(os.path.join(OUT, "coin_shop_f5.png")); g.take_log(); fly = c.in_air(); g.press("f9")   # (it may still land before the load starts)
        up = laptop_wait(g); tc.power_briefing(g); tc.wait_ready(g, False); tc.run(g, 5.0); n = coins(g); gone = c.main()[:2]; s0 = c.shop(); t = c.throw(); s1 = c.shop()
        print("after F9: level reloaded %s, %d coin item(s), throw %s; the coin in the air %s -> %s, moved %d, exports %s" % (up, n, t[:2], fly, gone, s1[2] - s0[2], s1))
        res["4 save + load keeps it"] = up and n == 1 and t[:2] == (1, 1)
        res["4 load: the flying coin is gone, the next seen"] = fly is not None and gone in (fly, (fly[0], fly[0])) and s0[7] & 1 == 1 and s1[2] - s0[2] > 20
        # restart
        g.shot(os.path.join(OUT, "coin_shop_after_load.png")); u = headless.u32; g.take_log(); c.free()
        for i in range(2):
            if i: fly = c.in_air(free=False)                       # (no wait: the second F11 must follow the first)
            u.PostMessageW(g.hwnd, 0x0100, 0x7a, 1 | (0x57 << 16)); g.step(5)
            u.PostMessageW(g.hwnd, 0x0101, 0x7a, 1 | (0x57 << 16) | (3 << 30)); g.advance(1.0)
        up = laptop_wait(g); g.advance(3); g.plugin_call(ASI, "c47menu_laptop_space", (4,)); g.advance(0.5); g.press("sneak"); g.advance(10); tc.wait_ready(g, False); tc.wait_limo(g); n = coins(g); gone = c.main()[:2]; s0 = c.shop(); t = c.throw(); s1 = c.shop()
        g.shot(os.path.join(OUT, "coin_shop_after_restart.png"))
        print("after a restart: level reloaded %s, %d coin item(s), throw %s; the coin in the air %s -> %s, moved %d, exports %s" % (up, n, t[:2], fly, gone, s1[2] - s0[2], s1))
        res["4 restart keeps it"] = up and n == 1 and t[:2] == (1, 1)
        res["4 restart: the flying coin is dropped, the next seen"] = fly is not None and gone == fly and s0[7] & 1 == 1 and s1[2] - s0[2] > 20
    finally:
        g.close(); shutil.copy2(bak, sav); os.remove(bak)
        for f in set(glob.glob(os.path.join(root, "**"), recursive=True)) - had:   # only what this game saved
            if os.path.isfile(f): os.remove(f)

def rays(g, ls):
    """[(p, d)] -> where each camera ray (mask 5) first hits, or None (test_camera_floor.py's)."""
    scene = g.p.u32(g.p.u32(g.sysinterface() + 0x59) + 0x10a); fn = g.p.u32(g.p.u32(scene) + 0x3c0); out = []
    blk = g.remote.alloc(bytes(0x100 * 12)); rs = g.remote.alloc(bytes(48))
    for k in range(0, len(ls), 12):
        code = b""; data = b""; part = ls[k:k + 12]
        for i, (p, d) in enumerate(part):
            b = bytearray(0x100); struct.pack_into("<6f", b, 0, *p, *d); struct.pack_into("<d", b, 0x38, 1.0); b[0x44] = 1; data += bytes(b)
            code += (b"\x6a\xff\x6a\x05\x68" + struct.pack("<I", blk + 0x100 * i) + b"\xb9" + struct.pack("<I", scene) + b"\xb8" + struct.pack("<I", fn)
                     + b"\xff\xd0\xa3" + struct.pack("<I", rs + 4 * i))
        g.p.write(blk, data); g.remote._run(code + b"\xc2\x04\x00", rs, 60)
        out += [np.array(struct.unpack("<3f", g.p.read(blk + 0x100 * i + 0x2c, 12))) if g.p.u32(rs + 4 * i) & 0xff else None for i in range(len(part))]
    return out

def wall_places(g, most=6):
    """Places about 1 m from a wall with a character 2..12 m behind it, on his height: [(who, 47's place, heading)]."""
    out = []; hero = g.hero(); D = [np.array([math.cos(a), 0, math.sin(a)]) for a in np.radians(np.arange(0, 360, 30))]
    for who in g.characters():
        if who == hero: continue
        gp = np.array(g.char_pos(who)); chest = gp + [0, 130, 0]
        for d, hit in zip(D, rays(g, [(chest, -d * 1200) for d in D])):
            if hit is None or np.linalg.norm(hit - chest) < 200: continue
            # the wall seen from its other side: a ray back at it from up to 3 m beyond
            for thick in (120, 200, 300):
                at = hit - d * (thick + 100); back, down, up = rays(g, [(at, d * (thick + 100)), (at, np.array([0, -200.0, 0])), (at, np.array([0, 60.0, 0]))])
                if back is None or down is None or up is not None: continue
                near = np.linalg.norm(back - at)
                if 70 < near < 130 and abs(down[1] - gp[1]) < 60: out.append((who, at * [1, 0, 1] + [0, down[1] + 5, 0], math.degrees(math.atan2(d[2], d[0])))); break
            if len(out) >= most: return out
    return out

def game2(res, ini):
    g = headless.Game("C1_HongKong/C1_2.zip", cmds=["god 1", "invisible 1"], timeout=150, lock=True, plugins=[ASI])
    try:
        g.capture_log(); g.advance(3.0); c = Coin(g)
        t = c.throw(); s = c.shop(); print("nothing bought: throw %s, refused %d, items %s" % (t[:2], s[1], items(g)))
        g.shot(os.path.join(OUT, "coin_shop_none.png"))
        res["5 not bought: no throw"] = t[:2] == (0, 0) and s[1] == 1
        g.cmd("giveall"); g.advance(2.0); print("after giveall: %d items, %d coin(s)" % (len(items(g)), coins(g)))
        tap = c.throw(); a = f32(c.air()[6]); g.advance(1.0)
        c.free(); g.key_down("y"); g.advance(1.2); g.key_up("y"); g.advance(0.5); g.shot(os.path.join(OUT, "coin_shop_flight.png")); g.advance(2.0)
        b = f32(c.air()[6]); s = c.shop(); m = c.main()
        print("giveall: tap %s thrown for %.0f cm, hold %.0f cm; camera frames %d; exports %s" % (tap[:2], a, b, c.air()[7], s))
        res["6 tap = NearCm, hold = ThrowCm"] = tap[:2] == (1, 1) and abs(a - float(ini["NearCm"])) < 30 and abs(b - float(ini["ThrowCm"])) < 5
        res["6 seen and heard"] = s[2] > 20 and s[3] >= 2 and s[7] & 1 == 1 and c.air()[7] > 0
        # the Esc menu, and the key held into it
        c.free(); a = c.main()[0]; d0 = c.air()[8]; g.press("esc"); g.advance(1.0); g.press("y"); g.advance(0.5); d1 = c.air()[8]
        g.shot(os.path.join(OUT, "coin_shop_esc.png")); g.press("esc"); g.advance(2.0); b1 = c.main()[0]
        g.key_down("y"); g.advance(0.2); g.press("esc"); g.advance(1.0); g.key_up("y"); g.step(3); g.press("esc"); g.advance(2.0)
        b2 = c.main()[0]; t = c.throw()
        print("Esc menu: throws %d -> %d -> %d, dropped presses %d -> %d; then in the mission %s" % (a, b1, b2, d0, d1, t[:2]))
        res["8 nothing thrown from the Esc menu"] = a == b1 == b2 and d1 == d0 + 1 and t[:2] == (1, 1)
        # the wall
        done = []
        for who, at, deg in wall_places(g):
            place_live(g, tuple(float(x) for x in at), deg); g.advance(1.5)
            h = np.array(g.hero_pos()); m0 = c.main(); w0 = c.shop()[6]
            g.key_down("y"); g.advance(1.2); g.key_up("y"); g.step(3)
            v = np.array([f32(x) for x in c.air()[3:6]]) * [1, 0, 1]; far = f32(c.air()[6])
            d = v / max(np.linalg.norm(v), 1e-3); hand = h + [0, 130, 0]
            hit = rays(g, [(hand, d * 300)])[0]
            if hit is None or c.main()[0] == m0[0] or c.shop()[6] > w0: k = None      # already bounced: his way was d turned round
            else: k = float(np.dot(hit - hand, d))
            if c.shop()[6] > w0:
                hit = rays(g, [(hand, -d * 300)])[0]; d = -d; k = None if hit is None else float(np.dot(hit - hand, d))
            g.advance(2.5); m1 = c.main(); spot = np.array([f32(x) for x in m1[4:7]]); gp = np.array(g.char_pos(who))
            if k is None or not 40 < k < 170 or m1[1] == m0[1]: print("   place %s: no wall in the throw's way (%s)" % (np.round(at), k)); continue
            clear = rays(g, [(hand, spot + [0, 3, 0] - hand)])[0]             # his hand to the spot: open (that way round: from outside the ray sees 47)
            side, away = float(np.dot(spot - hand, d)), float(np.linalg.norm((spot - h)[[0, 2]]))
            behind = float(np.dot(gp - hand, d))
            print("   wall %.0f cm ahead, a man %.0f cm that way; thrown for %.0f, heard at %s: %.0f cm that way, %.0f cm from 47, told %d, walls hit %d%s"
                  % (k, behind, far, np.round(spot), side, away, m1[3], c.shop()[6] - w0, "" if clear is None else ", NOT open to his hand"))
            done.append(behind > k and side < k and away < 500 and c.shop()[6] > w0 and clear is None)
            if len(done) == 1: g.shot(os.path.join(OUT, "coin_shop_wall.png"))
            if len(done) >= 3: break
        res["7 a wall 1 m away: heard on 47's side"] = len(done) >= 1 and all(done)
        # dead
        g._hero = 0; h = g.hero(); g.p.write(h + 0x3024, struct.pack("<i", 0)); g.step(2)
        a = c.main()[0]; d0 = c.air()[8]; g.press("y"); g.advance(0.5); b = c.main()[0]; hp = struct.unpack("<i", g.p.read(h + 0x3024, 4))[0]
        print("dead (health %d): throws %d -> %d, dropped presses %d -> %d" % (hp, a, b, d0, c.air()[8]))
        res["8 a dead 47 throws nothing"] = hp <= 0 and a == b and c.air()[8] == d0 + 1
        res["game still runs"] = g.alive()
    finally:
        g.close()

def main():
    ini = plugin(); res = {}
    print("installed [Coin]:", ini)
    res["installed ini: Enabled, Shop, Visible"] = all(ini.get(k) == "1" for k in ("Enabled", "Shop", "Visible"))
    static_checks(res)
    if "--game2" not in sys.argv: game1(res, ini)
    if "--game1" not in sys.argv: game2(res, ini)
    for k, v in res.items(): print("%-50s %s" % (k, "ok" if v else "FAIL"))
    ok = all(res.values()) and (len(res) == 16 or len(sys.argv) > 1)
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
