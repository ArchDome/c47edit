"""Measure compiled script sizes with the game's own compiler (for the ~39.6 KB stock limit / gsc patch).

python re/measure_size.py C1_HongKong/C1_2.zip Scripts/C1_HongKong/C1_2_BlueLotusMember.sdl [more members ...]
Boots the level from the TEST install, compiles each member (from build/release) as a loose copy with
tools/re/gsc.py, takes the precompile block and prints the compiled image size (or the compile error).
"""
import os, sys, subprocess, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import gsc, pscr, c47test

def size(g, text, folder, tag):
    r = gsc.compile_text(g, text, folder, "RRM")
    bad = [l for l in r["log"] if "abort" in l or "rror" in l]
    nm = "RRM%d.sdl" % gsc._n[0]
    try:
        ver, ents = pscr.split(g.precompile_block()); sz = [len(e[1]) for e in ents if e[0].endswith(nm)]
        sz = sz[0] if sz else None
    except Exception as e:
        sz = "block error %s" % e
    print("%-44s %-8s %s" % (tag, sz, ("FAIL " + bad[0][-80:]) if bad else "ok"), flush=True)

def main():
    level, members = sys.argv[1], sys.argv[2:]
    subprocess.run([sys.executable, os.path.join(TOOLS, "c47test.py"), os.path.basename(level)[:-4], "--keep", "--wait", "4"], capture_output=True)
    g = gsc.GSC(); g.set_interfaces(g.find_interfaces(("TrackLinkObj", "GeomObj", "Ctrl")))
    z = zipfile.ZipFile(os.path.join(C47, "build", "release", level))
    for m in members:
        size(g, z.read(m).decode("latin-1"), m.split("/")[1], os.path.basename(m))
    g.restore(); c47test.kill()

if __name__ == "__main__":
    main()
