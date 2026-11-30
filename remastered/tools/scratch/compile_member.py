"""Probe: compile a level script text (from a test-copy builder) inside a running C1_4 and print the compiler errors.
usage: compile_member.py <module:function returning (member, text)>   e.g. tests.test_glass_gravity:script_text"""
import os, sys, importlib
T = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(T, "re")); sys.path.insert(0, T); sys.path.insert(0, os.path.join(T, "tests"))
import headless, gsc

def main():
    mod, fn = sys.argv[1].split(":")
    member, text = getattr(importlib.import_module(mod), fn)()
    g = headless.Game("C1_4", lock=True, cmds=["god 1", "invisible 1"])
    try:
        g.advance(1.0)
        c = gsc.GSC(g.p); c.set_interfaces(c.find_interfaces(("TrackLinkObj", "GeomObj", "Ctrl")))
        folder = member.split("/")[1]; name = "RRProbe_" + os.path.basename(member)
        path = os.path.join(headless.GAME, "Scripts", folder, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, "wb").write(text.encode("latin-1"))
        try:
            r = c.compile("Scripts\\" + folder + "\\" + name)
        finally:
            os.remove(path)
        print("errors", r["errors"], "warnings", r["warnings"])
        for l in r["log"][-20:]: print("  ", l[:240])
        c.restore()
    finally:
        g.close()

if __name__ == "__main__":
    main()
