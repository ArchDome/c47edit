"""Automated headless test: knife stabs use the knife's damage (c47menu damage.rs kd_hook, [Menu] KnifeWeaponDamage=1;
owner's FIXES after playtest 007 "Knife damage buff STILL not taking effect").

Why: an NPC's hit reaches its script as SE_ProjectileHit (iHitPoints -= damage). The track-link's conversion
(HitmanDlc 0xfdfe170) gives a gun hit weapon damage x body-part factor, but a knife (weapon type 6) only
ftol(body-part factor): no weapon damage, so the mod's knife DamageMul x15 never counted (measured: x1, x15, x1000
and AmmoKnife NearDamage 10 all took the same stabs; ~6-7 from the front). kd_hook multiplies the factor by the
knife's vfunc 0x4e0(0) (NearDamage 3 x DamageMul 15 = 45).
C1_2, giveall, quick key 1 until a knife is in hand. The 4 nearest guards, one each from +x, +z, -x, -z: 47 is put
70 cm from the guard facing him, then stabs (fire button) until the guard is dead. Stabs that did not start (47's
state bit 0x8000000 not set) are not counted.
PASS: every guard dies within 4 started stabs and at least one stab went through the stub (export
c47menu_knife_hits; instant kills from behind do not). `--stock`: without the plugin (expected to FAIL).
exit 0 = pass
"""
import os, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import numpy as np
from pe_util import Bin

RUN_ALONE = False
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
headless.Game.KEYS.setdefault("one", (0x31, 0x02))
MAX_STABS = 4
MUTATE = [("ini", "c47menu", "Menu", "KnifeWeaponDamage", "0")]   # tests/mutate.py: damage.rs:44 (no_plugin would crash on modules()["c47menu.asi"]; batch 6 notes)

def main():
    stock = "--stock" in sys.argv
    u32 = headless.u32
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"],
                      plugins=[] if stock else [ASI])
    ok = False

    def place(h, pos, f):                         # 47 at pos facing f (his matrix row 0 = -forward)
        a, b = f[0], f[2]; m = [-a, 0, -b, 0, 1, 0, -b, 0, a]
        bm = g.remote.alloc(struct.pack("<9f", *m) + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", *pos) + bytes(4))
        g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (bm, bp), this=h)
    try:
        g.advance(2); g.press("esc"); g.advance(1)
        h = g.hero(); hn = None
        if not stock:
            from test_quick_items import held
            for _ in range(6):
                try: hn = held(g)[0]
                except Exception: hn = None
                if hn and "Knife" in hn: break
                g.press("one"); end = time.time() + 1.2
                while time.time() < end: g.step(1); time.sleep(0.01)
                g.advance(1.0)
        print("in hand:", hn)
        if stock: print("no c47menu: no quick key, no knife fix"); return
        hp0 = np.array(g.hero_pos())
        nm = lambda t: g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 40)
        chars = sorted([t for t in g.characters() if g.p.read(t + 0x76e, 1)[0] == 0 and "patrol" not in nm(t).lower()
                        and "limo" not in nm(t).lower()],                 # a walking guard walks out of reach
                       key=lambda t: np.linalg.norm(np.array(g.char_pos(t)) - hp0))[:4]
        b = Bin(ASI); base = g.p.modules()["c47menu.asi"] - b.base
        hits = lambda: g.p.u32(base + b.exports["c47menu_knife_hits"])
        res = []
        for k, d in enumerate(([1, 0, 0], [0, 0, 1], [-1, 0, 0], [0, 0, -1])):
            guard = chars[k]; d = np.array(d, float); n = None; started = 0; h0 = hits()
            for i in range(10):
                place(h, np.array(g.char_pos(guard)) + d * 70, -d); g.step(2)
                u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0)
                u32.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320)
                g.step(6); started += (g.p.u32(h + 0x3034) & 0x8000000) != 0; g.advance(2.0)
                if g.p.read(guard + 0x76e, 1)[0]: n = started; break
            name = g.p.cstr(g.p.u32(g.p.u32(guard + 0x44) + 0x34), 40)
            print("from %s: %s dead after %s started stabs (%d through the knife damage)" % (d, name, n, hits() - h0))
            res.append(n)
        ok = all(n is not None and n <= MAX_STABS for n in res) and hits() >= 1
    finally:
        g.close()
        print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
