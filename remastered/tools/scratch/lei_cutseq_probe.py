"""Probe (2026-11-30): C1_4 Lei Ling's cut sequences - ladder/roof (state CutSeq_Ladder, FreeConcubine.zip) and goodbye
(PlayCutSeq_GoodBye, C1_4_ConcubineExit.zip). Test copy: her StartingPoint goes straight to that state after 5 s; prints
around the sequence; samples 47 and Lei. usage: lei_cutseq_probe.py ladder|goodbye [--esc SECS] [--mustfinish 0|1]
"""
import os, sys, zipfile
T = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(T, "re")); sys.path.insert(0, T)
import headless, testcopy, rr_skip_cutscene
import c47spk as S
import numpy as np

MEMBER = "Scripts/C1_HongKong/C1_4_Lei.sdl"
START_OLD = '\t\tip.uprintf( "LEI: WaitForCustomers called by StartingPoint" );\n\t\tSwitchState( WaitForCustomers );\n'
STATES = {"ladder": "CutSeq_Ladder", "goodbye": "PlayCutSeq_GoodBye"}
END_OLD = "\t\twaitForEvent( CutSequence_End );\n"
END_NEW = '\t\twaitForEvent( CutSequence_End );\n\t\tSystem.print("RRCS end");\n'

SENDI = "--sendi" in sys.argv
FULL = "--full" in sys.argv      # + the R&R Lei patch (ground marks after a skipped ladder sequence)
def source(which):
    z = zipfile.ZipFile(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")); t = z.read(MEMBER).decode("latin-1"); z.close()
    if FULL: t = rr_skip_cutscene.patch_lei_text(t)
    nl = "\r\n" if "\r\n" in t else "\n"; t = t.replace("\r\n", "\n")
    assert t.count(START_OLD) == 1 and t.count(END_OLD) == 2
    t = t.replace(START_OLD, '\t\tSleep(5.0);\n\t\tSystem.print("RRCS start");\n\t\tSwitchState( %s );\n' % STATES[which])
    t = t.replace(END_OLD, END_NEW)
    if SENDI:   # start them like the CIA agent does: with the requester ref
        for r in ("rCutSeqRoof", "rCSGoodBye_List"):
            old = '\t\tTrackLinkObj.sendcommand( %s, "CutSequence_Start" );\n' % r
            assert t.count(old) == 1, r
            t = t.replace(old, '\t\tGeomObj.SendCommand_i( %s, "CutSequence_Start", iRRMe );\n' % r)
        for st in ("CutSeq_Ladder", "PlayCutSeq_GoodBye"):     # NIF arguments must be variables
            old = "\tstate %s()\n\t{\n" % st
            assert t.count(old) == 1, st
            t = t.replace(old, old + "\t\tint iRRMe = GeomObj.Ref();\n")
    return t.replace("\n", nl)

def build(p, which, mustfinish):
    lv = S.Level(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"))
    for name, path in rr_skip_cutscene.LISTS:
        o = [o for o in lv.objects if o.classname == "ZLIST" and o.name == name and o.path == path][0]
        if mustfinish is not None: o.dbl.entries[rr_skip_cutscene._flags(o)][2] = mustfinish; lv.dirty.add(o)
    if FULL: rr_skip_cutscene.add_lei_refs(lv)
    lv.dirty.add(lv.objects[0]); tmp = p + ".lv.zip"; lv.save(tmp)
    testcopy.make(tmp, p, drop=("",), scripts={MEMBER: source(which).encode("latin-1")}); os.remove(tmp)

def run(which, esc=None, mustfinish=None, plugins=(), secs=60.0):
    path, rel = headless.cached_level("C1_HongKong", lambda p: build(p, which, mustfinish), key=("lei_cs3", which, mustfinish, FULL, source(which)),
                                      depends=[os.path.join(T, "rr_skip_cutscene.py")])
    out = {}
    try:
        g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1"], plugins=list(plugins))
        try:
            g.capture_log(); g.advance(0.5)
            t0 = t_esc = t_end = None
            while g.time() < secs and t_end is None:
                g.advance(0.1)
                for l in g.take_log():
                    if "RRCS start" in l: t0 = g.time(); c0 = {c: np.array(g.char_pos(c)) for c in g.characters()}
                    if "RRCS end" in l: t_end = g.time()
                if esc is not None and t0 is not None and t_esc is None and g.time() - t0 >= esc:
                    g.press("esc"); t_esc = g.time()
            out.update(t0=t0, t_esc=t_esc, t_end=t_end, hero=np.array(g.hero_pos()))
            out["moved"] = {hex(c): np.round(g.char_pos(c)) for c in c0 if np.linalg.norm(np.array(g.char_pos(c)) - c0[c]) > 300}
            g.advance(4.0); out["hero4"] = np.array(g.hero_pos())
            out["moved4"] = {hex(c): np.round(g.char_pos(c)) for c in c0 if np.linalg.norm(np.array(g.char_pos(c)) - c0[c]) > 300}
            out["log"] = [l.strip()[-50:] for l in g.take_log() if "RRLEI" in l or "rror" in l][:6]
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)
    return out

if __name__ == "__main__":
    which = sys.argv[1]
    esc = float(sys.argv[sys.argv.index("--esc") + 1]) if "--esc" in sys.argv else None
    mf = int(sys.argv[sys.argv.index("--mustfinish") + 1]) if "--mustfinish" in sys.argv else None
    r = run(which, esc, mf)
    print({k: (np.round(v) if isinstance(v, np.ndarray) else v) for k, v in r.items()})
