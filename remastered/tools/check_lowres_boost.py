r"""Check the C5_1 theatre texture boost is in a pack folder: python tools/check_lowres_boost.py [PACKDIR]  (default mod/assets/textures; exit 1 on failure)
Each of c47_tex_lowres_boost.DEFAULT must exist, be >= 512 px on both sides (16x of the 32 px original) and not be a blank / flat image."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
from PIL import Image
names = ["Wall_56", "Wall_57a", "Ceiling_15", "Floor_53"]
d = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(HERE), "mod", "assets", "textures")
bad = 0
for n in names:
    p = os.path.join(d, n + ".png")
    if not os.path.exists(p): print("MISSING", n); bad += 1; continue
    im = Image.open(p).convert("RGB"); sd = float(np.asarray(im, np.float32).std())
    ok = min(im.size) >= 512 and sd > 5
    print("ok  " if ok else "FAIL", n, im.size, "std %.1f" % sd); bad += not ok
sys.exit(1 if bad else 0)
