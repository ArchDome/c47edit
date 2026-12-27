"""startup-death-1224: what does a crash on the game's MAIN thread look like from outside?
A menu game with c47gfx; after 40 frames a null write runs on the game thread (game_thread_call). Prints what the harness
says and the end of c47gfx's start-up record (exit line, quit facts: "main loop exceptions").
    python tools/scratch/main_thread_crash.py"""
import glob, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from gfx_common import GFX
out = os.path.join(TOOLS, "test-results", "startup_death", "main_crash"); shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
plug = os.path.join(out, "c47gfx.asi"); shutil.copy2(GFX, plug)
os.environ["C47GFX_STARTLOG_DIR"] = out
g = headless.Game(None, lock=True, timeout=120, own_profile=True, unique_class=True, crash=[], plugins=[plug])
try:
    g.step(40)
    code = bytes([0xC7, 0x05, 0, 0, 0, 0, 1, 0, 0, 0, 0xC2, 4, 0])  # mov dword ptr [0], 1 ; ret 4
    try:
        g.game_thread_call(g.remote.alloc(code), 0)
        for i in range(20): g.step(30)
        print("the game is still running after the null write (600 frames)")
    except Exception as e: print("harness: %s: %s" % (type(e).__name__, e))
finally:
    g.close()
for f in glob.glob(os.path.join(out, "startup_*.txt")):
    print("record:\n  " + "\n  ".join(open(f, encoding="latin-1").read().splitlines()[-6:]))
