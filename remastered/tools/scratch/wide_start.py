"""Scratch: does C1_4 start headless with the widescreen fix + a given c47menu build (+ the other plugins)?
python scratch/wide_start.py MENU_ASI [level] [--only-menu] [--no-wide]"""
import os, sys, shutil, uuid, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
C47 = os.path.dirname(TOOLS)
menu = os.path.abspath(sys.argv[1]); level = next((a for a in sys.argv[2:] if not a.startswith("--")), "C1_HongKong/C1_4.zip")
d = os.path.join(headless.RUNS, "ws_" + uuid.uuid4().hex[:6]); os.makedirs(d)
plugins = []
if "--no-wide" not in sys.argv:
    for n in ("h1w.asi", "h47.ini"): shutil.copy2(os.path.join(C47, "mod", "setup", "scripts", n), d)
    plugins.append(os.path.join(d, "h1w.asi"))
shutil.copy2(menu, os.path.join(d, "c47menu.asi"))
if "--only-menu" not in sys.argv:
    plugins += [os.path.join(C47, "mod", "assets", "plugins", n) for n in ("c47hud.asi", "c47turn.asi")]
plugins.append(os.path.join(d, "c47menu.asi"))
t = time.time()
try:
    g = headless.Game(level, lock=True, cmds=["god 1"], plugins=plugins, timeout=120, res="1280x720")
    g.advance(2); print("OK", round(time.time() - t), "s"); g.close()
except Exception as e:
    print("FAIL", type(e).__name__, str(e)[:80], round(time.time() - t), "s")
