"""Probe: which C1_4 characters walk into the restaurant's wood poles / pillars? usage: pillar_probe.py [secs] [--stock]
Samples every character's position every 0.2 s and reports the closest approach (horizontal, cm) to each pole /
pillar centre near Lee Hong's table (Restaurant1, Bar1). Characters are named by their nearest level start position."""
import os, sys, struct
T = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(T, "re")); sys.path.insert(0, T)
import headless
from c47spk import Level
import numpy as np

# world (x, z) of the pole meshes' pivots (Restaurant1 WoodPole_xx, Bar1 Pillar_xx), level data
POLES = {"WoodPole_18": (-1325, 5175), "WoodPole_19": (-875, 5175), "WoodPole_17": (-875, 5625),
         "WoodPole_04": (-1325, 5625), "WoodPole_15": (-475, 5625), "WoodPole_16": (-475, 5175),
         "Pillar_09": (-1050, 4150), "Pillar_10": (-1480, 3729), "Pillar_12": (-450, 4150), "Pillar_13": (-1850, 4099)}

def starts():
    lv = Level(os.path.join(T, "..", "Hitman Codename 47 GOG FRESH", "C1_HongKong", "C1_4.zip"))
    S = lv.root.find("SOPP").maindata; out = {}
    for o in lv.objects:
        if o.path == ["Characters"]:
            out[o.name] = np.array(struct.unpack_from("<3f", S, lv.header(o.hoff)[4]))
    return out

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

def build_dinner(p):
    import zipfile, shutil, testcopy
    shutil.copy2(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), p)
    z = zipfile.ZipFile(p); t = z.read(HERB).decode("latin-1"); z.close()
    nl = "\r\n" if "\r\n" in t else "\n"; t = t.replace("\r\n", "\n")
    t = t.replace("\t\tSetStartState( StartingPoint );", "\t\tSetStartState( RRDinner );", 1)
    i = t.index("\tstate ")
    t = t[:i] + DINNER + t[i:]
    scripts = {HERB: t.replace("\n", nl).encode("latin-1")}
    if "--fix" in sys.argv:                       # rr_dinner_paths on the built Zun script (build with it off)
        import rr_dinner_paths
        z = zipfile.ZipFile(p); zt = z.read(rr_dinner_paths.MEMBER).decode("latin-1"); z.close()
        if "R&R: round the pole" not in zt: zt = rr_dinner_paths.patch_text(zt)
        scripts[rr_dinner_paths.MEMBER] = zt.encode("latin-1")
    testcopy.make(p, p, drop=("",), scripts=scripts)

def main():
    secs = float(sys.argv[1]) if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else 240.0
    st = starts()
    level, path = "C1_4", None
    if "--dinner" in sys.argv:
        path, rel = headless.cached_level("C1_HongKong", build_dinner, key=("pillar_dinner", DINNER, "--fix" in sys.argv, open(os.path.join(T, "rr_dinner_paths.py")).read()),
                                          depends=[os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")])
        level = rel.replace("\\", "/")
    g = headless.Game(level, lock=True, cmds=["god 1", "invisible 1"])
    g.capture_log()
    try:
        g.advance(0.5)
        chars = g.characters()
        names = {}
        for c in chars:
            p = np.array(g.char_pos(c))
            n = min(st, key=lambda k: np.linalg.norm(st[k] - p)); names[c] = "%s(%.0f)" % (n, np.linalg.norm(st[n] - p))
        best = {}
        for k in range(int(secs / 0.2)):
            g.advance(0.2)
            for c in chars:
                try: p = g.char_pos(c)
                except Exception: continue
                for pn, (px, pz) in POLES.items():
                    d = ((p[0] - px) ** 2 + (p[2] - pz) ** 2) ** 0.5
                    if abs(p[1] - 100) < 150 and d < 80 and d < best.get((c, pn), (1e9,))[0]:
                        best[(c, pn)] = (d, k * 0.2, tuple(np.round(p)))
        for (c, pn), (d, t, p) in sorted(best.items(), key=lambda kv: kv[1][0]):
            print("%-60s %-12s closest %5.1f cm at %6.1f s  %s" % (names[c], pn, d, t, [int(v) for v in p]))
        print([l for l in g.take_log() if "RRDINNER" in l or "rror" in l][:5])
    finally:
        g.close()
        if path and os.path.exists(path): os.remove(path)

if __name__ == "__main__":
    main()
