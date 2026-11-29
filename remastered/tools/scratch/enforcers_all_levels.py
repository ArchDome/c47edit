"""Scratch: does the enforcers_all patch compile in every level? Scripts compiled: patched copy vs the built level."""
import os, sys, glob, shutil, zipfile
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, testcopy, rr_enforcers_all
levels = sorted(os.path.relpath(p, headless.GAME).replace("\\", "/") for p in glob.glob(os.path.join(headless.GAME, "C*", "C?_?.zip")))

def count(rel):
    g = headless.Game(rel, cmds=["god 1"], lock=True)
    try:
        g.advance(1); return g.scripts
    finally:
        g.close()

def run(rel):
    chapter = rel.split("/")[0]
    path, prel = headless.private_level(chapter)
    shutil.copy2(os.path.join(headless.GAME, rel), path)
    z = zipfile.ZipFile(path)
    texts = {n: z.read(n).decode("latin-1") for n in z.namelist() if n.lower().endswith(".sdl") and "RRBarkPoll" in z.read(n).decode("latin-1")}
    z.close()
    out = rr_enforcers_all.patch_texts(texts)
    try:
        if not out: return rel, "no small talk here (not patched)"
        testcopy.make(path, path, drop=("",), scripts={n: t.encode("latin-1") for n, t in out.items()})
        a = count(rel); b = count(prel.replace("\\", "/"))
        return rel, "%s  built %s, patched %s (%d scripts patched)" % ("OK " if a == b else "BAD", a, b, len(out))
    finally:
        if os.path.exists(path): os.remove(path)

with ThreadPoolExecutor(3) as ex:
    for rel, res in ex.map(run, levels): print("%-32s %s" % (rel, res), flush=True)
