"""Automated headless test: Tzun warns 47 (in his suit) in the HQ, twice, then attacks.

python tests/test_tzun_warnings.py
Builds the Tzun HQ test copy with debug prints (tools/test_tzun_copy.py --debug), runs it headless,
and checks the HUD messages (Locale GetEntry hook, installed from the first frame):
  "Tzun: leave this area." (ZunWarning1), at least ~8 s of game time later "Tzun: final warning!" (ZunWarning2),
  then at least ~8 s later "Tzun is attacking!" (ZunAttacks), within 60 s of game time.
Runs in lockstep (1/30 s per frame, uncapped, repeatable): about 20x real time. Restores the TEST install's C1_4.zip from build/release afterwards.
Exit code 0 = pass.
"""
import os, re, shutil, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

REL = os.path.join("C1_HongKong", "C1_4.zip")
# STOCK (the module switch): Tzun's script back to the clean install's (tzun_warnings off: no Zun* HUD lines), as test_dinner
STOCK = "--stock" in sys.argv
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (batch 13 notes: tasks/notes/audit-batch13.md)
ZUN = "Scripts/C1_HongKong/C1_4_Zun.sdl"
FRESH = os.path.join(C47, "Hitman Codename 47 GOG FRESH", "C1_HongKong", "C1_4.zip")

def build_copy(tool, args, p):
    subprocess.run([sys.executable, tool] + args + ["--out", p], cwd=TOOLS, check=True, capture_output=True)
    if STOCK:
        import zipfile, testcopy
        testcopy.make(p, p, drop=("C1_4_Zun.sdl",), scripts={ZUN: zipfile.ZipFile(FRESH).read(ZUN)})

def main():
    speed = float(sys.argv[sys.argv.index("--speed") + 1]) if "--speed" in sys.argv else 2.0
    tool = os.path.join(TOOLS, "test_tzun_copy.py")
    path, rel = headless.cached_level("C1_HongKong", lambda p: build_copy(tool, ["--debug"], p), key=("tzun", "--debug", STOCK),
        depends=[os.path.join(C47, "build", "release", REL), os.path.join(C47, "mod", "assets", "scripts", "C1_4_Zun.sdl"),
                 tool, os.path.join(TOOLS, "c47spk.py")])
    ok = False; seen = []
    try:
        g = headless.Game(rel, cmds=["god 1"], text=True, lock=True)    # text hook from frame 1; lockstep
        try:
            w0 = time.time()
            for _ in range(120):                                 # up to 60 s of game time
                g.advance(0.5)
                for tm, key, txt in g.take_text():
                    k = key.rsplit("/", 1)[-1]
                    if k.startswith("Zun"): seen.append((round(tm, 1), k))
                if any(k == "ZunAttacks" for _, k in seen): break
            wall = time.time() - w0; speed = 0
        finally:
            g.close()
        t = {}
        for tm, k in seen: t.setdefault(k, tm)
        order = [k for k in ("ZunWarning1", "ZunWarning2", "ZunAttacks") if k in t]
        ok = (order == ["ZunWarning1", "ZunWarning2", "ZunAttacks"] and t["ZunWarning2"] - t["ZunWarning1"] >= 7.5
              and t["ZunAttacks"] - t["ZunWarning2"] >= 7.5)
        print("HUD messages (game time, key):", seen)
        print("%s  (%.1f s wall, lockstep)" % ("PASS" if ok else "FAIL", wall))
    finally:
        if os.path.exists(path): os.remove(path)
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
