"""Automated headless test: Tzun and a disguised 47 (feature tzun_warnings).

Same HQ test copy as test_tzun_warnings.py, but Tzun's checks see 47 in a Red Dragon disguise
(test_tzun_copy.py --suit RedDragon_Test). Expected: "Tzun is watching you closely." (ZunSuspicious) first, and only
after that a warning (ZunWarning1) - not the instant suit-reaction - within 90 s of game time. Lockstep.
"""
import os, subprocess, sys, time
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
    tool = os.path.join(TOOLS, "test_tzun_copy.py")
    args = ["--debug", "--suit", "RedDragon_Test"]
    path, rel = headless.cached_level("C1_HongKong", lambda p: build_copy(tool, args, p), key=("tzun", args, STOCK),
        depends=[os.path.join(C47, "build", "release", REL), os.path.join(C47, "mod", "assets", "scripts", "C1_4_Zun.sdl"),
                 tool, os.path.join(TOOLS, "c47spk.py")])
    seen = []; ok = False
    try:
        g = headless.Game(rel, cmds=["god 1"], text=True, lock=True)
        try:
            for _ in range(180):                                 # up to 90 s of game time
                g.advance(0.5)
                for tm, key, txt in g.take_text():
                    k = key.rsplit("/", 1)[-1]
                    if k.startswith("Zun"): seen.append((round(tm, 1), k))
                if any(k == "ZunWarning1" for _, k in seen): break
        finally:
            g.close()
        first = {}
        for tm, k in seen: first.setdefault(k, tm)
        ok = "ZunSuspicious" in first and "ZunWarning1" in first and first["ZunSuspicious"] < first["ZunWarning1"]
        print("HUD messages (game time, key):", seen[:12])
        print("PASS" if ok else "FAIL")
    finally:
        if os.path.exists(path): os.remove(path)
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
