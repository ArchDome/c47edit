"""Automated headless test: bullet holes (and other decals of EngineData's decal manager) last much longer (playtest 004:
"bullet decals and all damage last much longer"; c47turn Decals section, c47turn.ini [Physics] DecalSeconds=300).

The manager ([ZSysInterface+0x59] vfunc 4 = 0xff645d0 -> 0xff75530; a bullet hit registers its "BulletHole" there from
HitmanDlc 0xfdd7cf2) keeps each entry's start time t. Its update fades an entry from t = 5 s on (the doubles at
0xff90480 = 5.0, read at 0xff75bcf / 0xff75bde, and 0xff904a0 = 1/5 at 0xff75be4) and deletes it at 10 s (0xff90490,
read at 0xff75ac4); more than 50 on one surface (cmp eax,0x32 at 0xff7558e) age the oldest (0xff755da).
What this test can check: in a running C1_2 with the shipped plugin set, the update's five operands point at doubles
holding the new fade start (300 s), removal (310 s) and 1/fade length (0.1), the per-surface limit is 127, and three
pistol shots at the street run through the patched code without trouble.
NOT checked: a bullet hole fading on screen - no surface hit in these headless set-ups ever got a decal (the hit
handler 0xfdd76d0 runs, but its 2 m box query around the impact returns no decal-taking object; scratch/mv_decal_path.py).
--stock: without c47turn (expected FAIL: 5 / 10 / 0.2 / 50).   exit 0 = pass
"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import test_lure as L
RUN_ALONE = True      # mouse aiming (as test_lure)
MUTATE = [("ini", "c47turn", "Physics", "DecalSeconds", "0")]   # 0 = the decal patch off (c47turn lib.rs DC_ON)
PL = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins")
ED = 0x0ff60000
SITES = ((0x0ff755dc, "fade start (age the oldest)"), (0x0ff75bd1, "fade start"), (0x0ff75be0, "fade start"),
         (0x0ff75ac6, "removal"), (0x0ff75be6, "1 / fade length"))

def main():
    stock = "--stock" in sys.argv
    path, rel = L.build_level()
    plugins = ([] if stock else [os.path.join(PL, "c47turn.asi")]) + [L.ASI]
    g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=plugins)
    ok = False
    try:
        g.advance(1.5)
        ed = g.p.modules()["enginedata.dll"]
        vals = [struct.unpack("<d", g.p.read(g.p.u32(s - ED + ed), 8))[0] for s, _ in SITES]
        cap = g.p.read(0x0ff75590 - ED + ed, 1)[0]
        for (s, name), v in zip(SITES, vals): print("operand %#x (%s): %.3f" % (s, name, v))
        print("per-surface limit: %d" % cap)
        guard, fire = L.aim(g)
        for _ in range(3): fire(); g.advance(1.0)
        g.advance(5.0); alive = g.alive()
        print("three shots + 5 s: game still running %s" % alive)
        ok = vals[:3] == [300.0] * 3 and vals[3] == 310.0 and abs(vals[4] - 0.1) < 1e-9 and cap == 127 and alive
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
