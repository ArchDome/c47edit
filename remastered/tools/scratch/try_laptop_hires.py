"""Build a laptop with rr_laptop_hires and run probe_weapon_preview on it (private copy in the test install).
python try_laptop_hires.py C1_HongKong/C1_4_Laptop.zip [--wide]"""
import os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import headless, rr_laptop_hires, probe_weapon_preview as P
rel = sys.argv[1]; wide = "--wide" in sys.argv
path, prel = headless.private_level(rel.split("/")[0])
src = os.path.join(headless.GAME, rel)
try:
    if "--stock" in sys.argv: shutil.copy2(src, path)
    else: print(rr_laptop_hires.add_hires(src, path, os.path.join(os.path.dirname(TOOLS), "Hitman Codename 47 GOG FRESH")))
    P.probe_laptop(prel.replace("\\", "/"), wide=wide)
finally:
    if os.path.exists(path): os.remove(path)
