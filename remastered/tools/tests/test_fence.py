"""Automated headless test: C4_3 broken-fence shortcut (feature fence_shortcut, c47_fence.py) is walkable.

47 starts 1.6 m in front of the gap (x 51800, the fence line runs along x at z ~ -17160); after the level's ~10 s
start lock he walks forward 2.5 s. Built level: he must end up behind the fence line (z < -17240). Control: the
vanilla C4_3 (fence intact) must stop him before it. Lockstep; positions read from memory (headless.hero_pos).
"""
import os, sys, shutil
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, testcopy

STOCK = "--stock" in sys.argv   # the clean install's C4_3 as the "built" level (fence_shortcut off); a const sabotage
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (batch 4 proofs: tasks/notes/test-audit-antigravity.md)
FENCE_Z = -17160.0
START = np.array([51800.0, 120.0, -17000.0])

def walk(src):
    def build(p): shutil.copy2(src, p); testcopy.place_hero(p, START, hero_group="Jungle")
    path, rel = headless.cached_level("C4_ColombianRainForest", build, key=("fence", list(START)),
                                      depends=[src, os.path.join(TOOLS, "re", "testcopy.py"), os.path.join(TOOLS, "c47spk.py")])
    try:
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1", "invisible 1"], lock=True)
        try:
            g.advance(10.5)                                  # C4_3: input is locked for ~10 s at the start
            a = np.array(g.hero_pos()); g.hold("forward", 2.5); b = np.array(g.hero_pos())
            return a[2], b[2]
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)

def main():
    built = walk(os.path.join(C47, "Hitman Codename 47 GOG FRESH", "C4_ColombianRainForest", "C4_3.zip") if STOCK
                 else os.path.join(headless.GAME, "C4_ColombianRainForest", "C4_3.zip"))
    vanilla = walk(os.path.join(C47, "Hitman Codename 47 GOG FRESH", "C4_ColombianRainForest", "C4_3.zip"))
    print("built:   z %.0f -> %.0f" % built)
    print("vanilla: z %.0f -> %.0f (fence intact)" % vanilla)
    ok = built[1] < FENCE_Z - 80 and vanilla[1] > FENCE_Z - 80 and built[0] > FENCE_Z
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
