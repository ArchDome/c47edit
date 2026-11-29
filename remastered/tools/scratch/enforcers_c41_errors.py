"""Scratch: why does C4_1 lose a script with the enforcers_all patch? Boot the patched copy, recompile the patched
scripts with the game's own compiler and print its error lines."""
import os, sys, shutil, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, testcopy, rr_enforcers_all, gsc
rel = "C4_ColombianRainForest/C4_1.zip"
path, prel = headless.private_level("C4_ColombianRainForest")
shutil.copy2(os.path.join(headless.GAME, rel), path)
z = zipfile.ZipFile(path)
texts = {n: z.read(n).decode("latin-1") for n in z.namelist() if n.lower().endswith(".sdl") and "RRBarkPoll" in z.read(n).decode("latin-1")}
z.close()
out = rr_enforcers_all.patch_texts(texts)
print("patched:", list(out), {n: len(t) for n, t in out.items()})
testcopy.make(path, path, drop=("",), scripts={n: t.encode("latin-1") for n, t in out.items()})
try:
    g = headless.Game(prel.replace("\\", "/"), lock=True)
    try:
        print("compiled", g.scripts)
        c = gsc.GSC(g.p); c.set_interfaces(c.find_interfaces(("TrackLinkObj", "GeomObj", "Ctrl")))
        allsdl = [n for n in zipfile.ZipFile(path).namelist() if n.lower().endswith('.sdl') and '/std/' not in n.lower() and 'utils' not in n.lower()]
        for n in allsdl:
            r = c.compile(n.replace("/", chr(92)))
            if r["errors"] or r["count"][0] == r["count"][1]: print(n, "errors", r["errors"], "count", r["count"])
            for l in r["log"]:
                if "rror" in l or "line" in l or "abort" in l or "size" in l.lower(): print("   ", l[:200])
        c.restore()
    finally:
        g.close()
finally:
    os.remove(path)
