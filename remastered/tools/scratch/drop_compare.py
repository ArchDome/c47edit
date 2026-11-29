"""Scratch: run try_fps_fire.py for several camera drops and stack the first four frames of each into one image."""
import os, subprocess, sys
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
D = os.path.join(TOOLS, "test-results", "fps")
drops = sys.argv[1:] or ["20", "35", "50"]
for d in drops:
    subprocess.run([sys.executable, os.path.join(HERE, "try_fps_fire.py"), d], check=True)
rows = [Image.open(os.path.join(D, "fpfire%s_sheet.png" % d)).crop((0, 0, 1280, 240)) for d in drops]
s = Image.new("RGB", (1280, 240 * len(rows)))
for i, r in enumerate(rows): s.paste(r, (0, 240 * i))
s.save(os.path.join(D, "drop_compare.png")); print("saved", drops)
