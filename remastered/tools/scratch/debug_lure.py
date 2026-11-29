"""Scratch: the lure test setup + every Msg_Sound the guards' main handler gets (type, distance). Weapon by giveall
list index (3 = Silverballer silenced, 2 = loud)."""
import os, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, testcopy, rr_small_talk
import test_lure_wip as T

pages = int(sys.argv[1]) if len(sys.argv) > 1 else 3
_orig_build = None
def patch_print(p):
    z = zipfile.ZipFile(p); m = [n for n in z.namelist() if n.lower().endswith("/guard.sdl")][0]
    s = z.read(m).decode("latin-1"); z.close()
    h = list(rr_small_talk.MAIN_HANDLER.finditer(s))[-1].start()
    k = s.index("Msg_Sound:", h); k = s.index("Handler {", k) + len("Handler {")
    nl = "\r\n" if "\r\n" in s else "\n"
    s = s[:k] + nl + '				System.print("RRSND");' + s[k:]
    testcopy.make(p, p, scripts={m: s.encode("latin-1")})
# reuse the test, with the build extended
import subprocess
def build(p):
    subprocess.run([sys.executable, os.path.join(TOOLS, "re", "place_near_post.py"), "C1_HongKong/C1_2.zip", T.POST,
                    "--dist", "900", "--dx", "0", "--dz", "-1", "--out", p], check=True, capture_output=True)
    patch_print(p)
orig_cached = headless.cached_level
headless.cached_level = lambda chapter, b, key, depends=(): orig_cached(chapter, build, key=("lure-debug3",) + tuple(key), depends=depends)
orig_take = headless.Game.take_log
def take_log(self):
    lines = orig_take(self)
    for l in lines:
        if "RRSND" in l or "RRLURE" in l: print("   ", l.split(":", 2)[-1].strip())
    return lines
headless.Game.take_log = take_log
sys.argv = [sys.argv[0]]
try: T.main()
except SystemExit: pass
