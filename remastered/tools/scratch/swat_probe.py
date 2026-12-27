"""C5_1 SWAT probe (Q57): start the SWAT at once (SwatActivator's go code + cut sequence skipped) in a test copy of the
release level, put 47 somewhere, log the SWAT men's positions vs 47's and the scripts' debug prints.
Usage: python tools/scratch/swat_probe.py [--src release|test] [--secs N] [--hero x,y,z] [--hide x,y,z@t] ...
"""
import math, os, re, sys, zipfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, testcopy, struct
import numpy as np

def world_spots(g, tlos):
    """world positions (TLO vfunc 0x190; test_playthrough_messy.world_spots)"""
    if not tlos: return []
    P = lambda v: struct.pack("<I", v)
    buf = g.remote.alloc(bytes(64 + 16 * len(tlos)))
    code = b"\x60"
    for i, t in enumerate(tlos):
        code += b"\x68" + P(buf + 64 + 16 * i) + b"\x68" + P(buf) + b"\xb9" + P(t) + b"\x8b\x01\xff\x90" + P(0x190)
    code += b"\x61\xc2\x04\x00"
    g.game_thread_call(g.remote.alloc(code), 0); g.step(1)
    raw = g.p.read(buf + 64, 16 * len(tlos))
    return [struct.unpack_from("<3f", raw, 16 * i) for i in range(len(tlos))]
from test_suspicion import place

def arg(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d

SRC = os.path.join(C47, "build", "release", "C5_Sanitarium", "C5_1.zip")
if arg("--src") == "test": SRC = os.path.join(headless.GAME, "C5_Sanitarium", "C5_1.zip")

def member(z, base): return [n for n in z.namelist() if n.lower().endswith("/" + base)][0]

def build(p):
    z = zipfile.ZipFile(SRC); sw = {}
    n = member(z, "swatactivate.sdl"); t = z.read(n).decode("latin-1").replace("\r\n", "\n")
    for a, b in (("waitForCondition(bGotGoCode);", "sleep(2.0);"), ("waitForEvent(CutSequence_End);", "sleep(0.5);"),
                 ('GeomObj.SendCommand_i(rCutSequence, "CutSequence_Start", irefThis);', "")):
        assert t.count(a) == 1, a; t = t.replace(a, b)
    t = t.replace("iRefThis = GeomObj.Ref();", 'iRefThis = GeomObj.Ref(); System.print("SWST activator ctor");')
    t = t.replace("\tstate SwatCutDone() {\n", '\tstate SwatCutDone() {\n\t\tSystem.print("SWST activator done");\n')
    sw[n] = t.replace("\n", "\r\n").encode("latin-1")
    if "--debug" in sys.argv:
        for base in ("swatbase.sdl", "swatmember.sdl"):
            n = member(z, base); t = z.read(n).decode("latin-1").replace("\r\n", "\n")
            # every state entry prints its name
            t = re.sub(r"(\n\t+state (\w+)\(\)\s*\{\n)", lambda m: m.group(1) + '\t\t\tSystem.print("SWST " # iTeamRank # " ' + m.group(2) + '");\n', t)
            sw[n] = t.replace("\n", "\r\n").encode("latin-1")
    testcopy.make(SRC, p, scripts=sw)

def main():
    path, rel = headless.cached_level("C5_Sanitarium", build, key=("swat_probe", 4, "--debug" in sys.argv, SRC),
                                      depends=[SRC, __file__])
    try:
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], text=True, lock=True)
        try:
            g.capture_log()
            def name(t): return g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60)
            hero = arg("--hero")
            g.advance(float(arg("--wait", "22")))
            if hero:
                place(g, tuple(float(v) for v in hero.split(",")), 0.0)
            t0 = g.time(); last = -99
            secs = float(arg("--secs", "60"))
            while g.time() - t0 < secs:
                g.advance(0.5)
                for l in g.take_log():
                    if ("SWST" in l and "MoveHot" not in l) or "SM" in l or "rror" in l or "TC" in l: print("   LOG", l.strip()[:150])
                if g.time() - last >= 3.0:
                    last = g.time(); hp = g.hero_pos()
                    cs = [c for c in g.characters() if name(c).startswith("Police SWAT")]
                    sw = list(zip([name(c) for c in cs], world_spots(g, cs)))
                    near = sorted((math.dist((p[0], p[2]), (hp[0], hp[2])), n, p) for n, p in sw)
                    print("t=%5.1f hero=(%d,%d,%d) swat=%d nearest: %s" % (g.time() - t0, hp[0], hp[1], hp[2], len(sw),
                          "; ".join("%s %d cm (%d,%d,%d)" % (n[-3:], d, p[0], p[1], p[2]) for d, n, p in near[:4])))
                    print("      local:", ["%s(%d,%d,%d)" % ((name(c)[-3:],) + tuple(g.char_pos(c))) for c in cs[:4]])
            print("alive", g.alive())
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)

if __name__ == "__main__":
    main()
