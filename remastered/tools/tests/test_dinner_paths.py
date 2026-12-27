"""Automated headless test: Tzun walks to Lee Hong's dinner table without cutting through a wooden pole (switch
dinner_paths, tools/rr_dinner_paths.py).

Test copy of the built C1_4 (the patch applied here if the build has it off; `--stock` = the built Zun script without
it): the herbalist sends GoToDinner to Lee Hong and Tzun (and ServeSoupPosition to the chef) 3 s in, as after 47 hands
him the jade figure. Tzun is the character standing at his HQ post (PosHQ_Zun1, -44, 100, 12231) at the start; he is
then spawned in the garden and walks into Restaurant1 to his chair. His horizontal distance to the six poles (50 x 50
cm, WoodPole_04 / 15-19) is sampled 5x a second. Fixed: never closer than 55 cm to a pole's centre (25 cm half-width
+ ~25 cm body + a margin) and he gets to the table (within 2 m of Lee Hong's table, Table01_04 -1091, 5248); stock:
39 cm from WoodPole_04 = 14 cm inside it (measured 2026-11-30, tools/scratch/pillar_probe.py --dinner).
"""
import os, sys, zipfile, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, testcopy, rr_dinner_paths
import numpy as np

# the module switch (tests/mutate.py const): the built Zun script WITHOUT the pole detour (= --stock; un-patched here
# when the build has dinner_paths on)
STOCK = "--stock" in sys.argv
MUTATE = [("const", "STOCK", True)]
HERB = "Scripts/C1_HongKong/C1_4_HerbShopOwner.sdl"
DINNER = """	state RRDinner()
	{
		Sleep(3.0);
		GeomObj.SendCommand( refLeeHong, "GoToDinner" );
		GeomObj.SendCommand( refZun, "GoToDinner" );
		GeomObj.SendCommand( refChef, "ServeSoupPosition" );
		System.print("RRDINNER sent");
		SwitchState( StartingPoint );
	}

"""
POLES = {"WoodPole_18": (-1325, 5175), "WoodPole_19": (-875, 5175), "WoodPole_17": (-875, 5625),
         "WoodPole_04": (-1325, 5625), "WoodPole_15": (-475, 5625), "WoodPole_16": (-475, 5175)}
ZUN_HQ = np.array([-44.0, 100.0, 12231.0])
TABLE = np.array([-1091.0, 5248.0])
MARK = "R&R: round the pole"

def zun_text():
    """(member, source) - the built Zun script with the patch (for tools/scratch/compile_member.py)."""
    z = zipfile.ZipFile(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"))
    zt = z.read(rr_dinner_paths.MEMBER).decode("latin-1"); z.close()
    return rr_dinner_paths.MEMBER, zt if MARK in zt else rr_dinner_paths.patch_text(zt)

def build(p, stock):
    shutil.copy2(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), p)
    z = zipfile.ZipFile(p); t = z.read(HERB).decode("latin-1"); zt = z.read(rr_dinner_paths.MEMBER).decode("latin-1"); z.close()
    nl = "\r\n" if "\r\n" in t else "\n"; t = t.replace("\r\n", "\n")
    assert t.count("\t\tSetStartState( StartingPoint );") == 1
    t = t.replace("\t\tSetStartState( StartingPoint );", "\t\tSetStartState( RRDinner );")
    i = t.index("\tstate "); t = t[:i] + DINNER + t[i:]
    scripts = {HERB: t.replace("\n", nl).encode("latin-1")}
    if stock:
        if MARK in zt:                  # the build has dinner_paths on: take the detour out again (rr_dinner_paths' own texts)
            znl = "\r\n" if "\r\n" in zt else "\n"; u = zt.replace("\r\n", "\n")
            S0 = rr_dinner_paths.STATE_HEAD
            if u.count(rr_dinner_paths.new_text()) != 1 or u.count(S0 + rr_dinner_paths.DECL) != 1:
                raise SystemExit("--stock: the built Zun script's pole detour is not rr_dinner_paths' current text")
            u = u.replace(rr_dinner_paths.new_text(), rr_dinner_paths.OLD).replace(S0 + rr_dinner_paths.DECL, S0)
            assert MARK not in u
            scripts[rr_dinner_paths.MEMBER] = u.replace("\n", znl).encode("latin-1")
    elif MARK not in zt:
        scripts[rr_dinner_paths.MEMBER] = rr_dinner_paths.patch_text(zt).encode("latin-1")
    testcopy.make(p, p, drop=("",), scripts=scripts)

def main():
    stock = STOCK
    path, rel = headless.cached_level("C1_HongKong", lambda p: build(p, stock),
        key=("dinner_paths", stock, DINNER, rr_dinner_paths.new_text(), rr_dinner_paths.DECL),
        depends=[os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), os.path.join(TOOLS, "rr_dinner_paths.py")])
    ok = False
    try:
        g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1"])
        try:
            g.capture_log(); g.advance(0.5)
            zun = min(g.characters(), key=lambda c: np.linalg.norm(np.array(g.char_pos(c)) - ZUN_HQ))
            d0 = np.linalg.norm(np.array(g.char_pos(zun)) - ZUN_HQ)
            best = (1e9, None, None); table = 1e9; spawned = False
            for k in range(int(70 / 0.2)):
                g.advance(0.2)
                p = np.array(g.char_pos(zun))
                if p[2] < 9000: spawned = True                 # left the HQ (spawned by the restaurant)
                if not spawned: continue
                if k % 5 == 0 and "--track" in sys.argv: print("  %5.1f s  %s" % (k * 0.2, np.round(p)))
                table = min(table, float(np.linalg.norm(p[[0, 2]] - TABLE)))
                for n, (px, pz) in POLES.items():
                    d = float(np.hypot(p[0] - px, p[2] - pz))
                    if d < best[0]: best = (d, n, k * 0.2)
            sent = any("RRDINNER" in l for l in g.take_log())
            print("%s: Tzun (found %.0f cm from his HQ post) spawned for dinner %s; closest to a pole %.0f cm (%s at %.1f s); "
                  "closest to Lee Hong's table %.0f cm; dinner sent %s"
                  % ("stock" if stock else "fixed", d0, spawned, best[0], best[1], best[2] or 0, table, sent))
            ok = spawned and sent and best[0] >= 55 and table < 200
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
