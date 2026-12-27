"""Automated test: installer switch eax_reverb (DSOAL = DirectSound3D + EAX on OpenAL Soft; owner: reverb in the sewers,
greyed-out Options > Sound "Use hardware" / "Use EAX").

Static, on a copy of the game folder's loader files:
  1. on: dsound.dll = the mod's loader (c47load), the old one (widescreen fix's ASI loader) kept, DSOAL (as dsoal.dll) +
     dsoal-aldrv.dll + alsoft.ini placed; a second install changes nothing; an edited alsoft.ini is left alone.
  2. off (or uninstall): dsound.dll byte-identical to the old one again; the added files and notes gone.
  3. no dsound.dll before: off removes the loader again, leaving the folder empty.
(winmm.dll / version.dll cannot replace dsound.dll as the loader: Windows loads the system ones first, for shell32 -
 found with a real launch, tools/tests/test_eax_real.py.)
"""
import os, shutil, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "installer"))
import c47rr_install as I

LOADER = os.path.join(C47, "mod", "setup", "dsound.dll")
import atexit
_TMP = []                     # the temp folders go again at exit (C: is nearly full; 25 were left behind by 2026-12-21)
def tmpdir(prefix):
    d = tempfile.mkdtemp(prefix=prefix); _TMP.append(d); return d
atexit.register(lambda: [shutil.rmtree(d, ignore_errors=True) for d in _TMP])
I.DATA = os.path.join(tmpdir("c47eax_data_"), "data")
shutil.copytree(os.path.join(C47, "mod", "assets"), os.path.join(I.DATA, "assets"), ignore=shutil.ignore_patterns("plugins", "fence", "icons", "scripts"))

class Sw:
    def __init__(s, v): s.v = v
    def on(s, k): return s.v

def snap(d): return {f: open(os.path.join(d, f), "rb").read() for f in sorted(os.listdir(d))}

ok = True
def check(name, cond):
    global ok; ok &= bool(cond); print("%-4s %s" % ("ok" if cond else "FAIL", name))

g = tmpdir("c47eax_game_"); shutil.copy2(LOADER, os.path.join(g, "dsound.dll")); loader = open(LOADER, "rb").read()
A = os.path.join(I.DATA, "assets", "dsoal")
I.eax_reverb(g, Sw(True))
rd = lambda f: open(os.path.join(g, f), "rb").read()
check("dsound.dll is c47load", rd("dsound.dll") == open(os.path.join(A, "c47load.dll"), "rb").read())
check("dsoal.dll is DSOAL", rd("dsoal.dll") == open(os.path.join(A, "dsoal.dll"), "rb").read())
check("dsoal-aldrv.dll + alsoft.ini placed", all(os.path.exists(os.path.join(g, f)) for f in ("dsoal-aldrv.dll", "alsoft.ini")))
check("old dsound.dll kept", rd(I.EAX_DSOUND) == loader)
open(os.path.join(g, "alsoft.ini"), "w").write("[general]" + chr(10) + "frequency=44100" + chr(10))
before = snap(g); I.eax_reverb(g, Sw(True)); check("second install changes nothing (own alsoft.ini kept)", snap(g) == before)
I.eax_reverb(g, Sw(False))
check("switched off: dsound.dll is the old one again", rd("dsound.dll") == loader)
check("switched off: only dsound.dll (+ your alsoft.ini) left", sorted(os.listdir(g)) == ["alsoft.ini", "dsound.dll"])
I.eax_reverb(g, Sw(True)); I.eax_reverb(g, None, uninstall=True)
check("uninstall: dsound.dll is the old one again", rd("dsound.dll") == loader and "dsoal.dll" not in os.listdir(g))

g2 = tmpdir("c47eax_none_"); I.eax_reverb(g2, Sw(True)); check("no old dsound.dll: loader placed", "dsound.dll" in os.listdir(g2))
I.eax_reverb(g2, Sw(False)); check("... and removed again", os.listdir(g2) == [])
print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
