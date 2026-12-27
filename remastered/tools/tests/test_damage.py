"""Automated headless test: weapon damage multipliers count at close range (c47menu DamageMulAllRanges + the mod's
balance switches one_hit_sniper / one_hit_knives).

The game's damage for a hit is the weapon's vfunc 0x4e0(distance) (HitmanDlc 0xfdaf9b0): below NearRange it returned
the ammo's NearDamage without the weapon's DamageMul, so the mod's sniper / knife buffs never counted up close. On the
game thread this test calls that function for the R93 and a knife at 5 m (C1_2: both in the level) and compares
with NearDamage x DamageMul: R93 12 x 3 = 36 (x chest factor 0.6-1.2 >= 20 hitpoints = one-shot), knife 3 x 3 = 9
(a stab counts it only with KnifeWeaponDamage, damage.rs; test_knife_damage counts the stabs). `--stock`: without the plugin (expected to FAIL: 12 and 3).
"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np
MUTATE = [("ini", "c47menu", "Menu", "DamageMulAllRanges", "0")]

ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
WANT = {"RifleR93Tactical": 36.0, "CloseCombatKnifeOyabun": 9.0}

def main():
    stock = "--stock" in sys.argv
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[] if stock else [ASI])
    ok = False
    try:
        g.advance(1.5)
        dlc = g.p.modules()["hitmandlc.dlc"]; rb = dlc - 0x0fcc0000
        fn_dmg = 0x0fdaf9b0 + rb
        raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
        found = {}
        for p in raw[(raw != 0) & (raw != 0xffffffff)]:
            p = int(p)
            try:
                vt = g.p.u32(p)
                if dlc <= vt < dlc + 0x300000 and g.p.u32(vt + 0x4e0) == fn_dmg:
                    nm = g.p.cstr(g.p.u32(p + 0x34), 40)
                    if nm in WANT and nm not in found: found[nm] = p
            except OSError: pass
        out = g.remote.alloc(bytes(8))
        res = {}
        for nm, obj in found.items():
            P = lambda v: struct.pack("<I", v)
            code = (b"\x60" + b"\x68" + struct.pack("<f", 500.0) + b"\xb9" + P(obj) + b"\xb8" + P(fn_dmg) + b"\xff\xd0"
                    + b"\xd9\x1d" + P(out) + b"\x61\xc2\x04\x00")      # pushad; push 5 m; ecx=weapon; call; fstp [out]
            g.game_thread_call(g.remote.alloc(code), 0)
            res[nm] = struct.unpack("<f", g.p.read(out, 4))[0]
            mul = struct.unpack("<f", g.p.read(obj + 0x14c, 4))[0]; near = struct.unpack("<f", g.p.read(obj + 0x144, 4))[0]
            print("%-24s damage at 5 m %.1f (DamageMul %.1f, NearRange %.0f), want %.1f" % (nm, res[nm], mul, near, WANT[nm]))
        ok = len(res) == len(WANT) and all(abs(res[n] - WANT[n]) < 0.01 for n in WANT)
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
