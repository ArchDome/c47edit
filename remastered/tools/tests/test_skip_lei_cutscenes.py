"""Automated headless test: Esc skips C1_4's two Lei Ling cut sequences (switch skip_lei_cutscenes, tools/rr_skip_cutscene.py:
MustFinish 1 -> 0 on both lists, plus ground marks for a skipped ladder sequence).

Test copies of the built C1_4 (the patch applied here if the build has it off; `--stock` = MustFinish 1, no patch,
expected FAIL): Lei's StartingPoint goes straight to the sequence's state after 5 s (test only), prints when it starts
and when CutSequence_End comes back; Esc is pressed 3 s in.
  ladder (state CutSeq_Ladder, FreeConcubine.zip - roof -> backyard fire stairs, ~14.9 s): CutSequence_End within
    1.5 s of Esc; "RRLEI ladder skipped"; 4 s later 47 is on the backyard ground (y < 100) within 3 m of where a full
    viewing leaves him (4181, 14, 3956), and Lei (the character at her ground mark Pos_Concubine04 right after) has
    started her run to rPosSafeBackyard (> 1.5 m closer to it).
  goodbye (PlayCutSeq_GoodBye, C1_4_ConcubineExit.zip, ~12.6 s): CutSequence_End within 1.5 s of Esc; 47 within 1 m of
    the full-viewing end (5848, 14, 1365); Lei (the character nearest 47 right after) runs off (> 1.5 m in 4 s).
Full-viewing numbers from `scratch/lei_cutseq_probe.py`.
"""
import os, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, testcopy, rr_skip_cutscene as R
import c47spk as S
import numpy as np

MEMBER = R.LEI_MEMBER
START_OLD = '\t\tip.uprintf( "LEI: WaitForCustomers called by StartingPoint" );\n\t\tSwitchState( WaitForCustomers );\n'
STATES = {"ladder": "CutSeq_Ladder", "goodbye": "PlayCutSeq_GoodBye"}
END_OLD = "\t\twaitForEvent( CutSequence_End );\n"
END_NEW = '\t\twaitForEvent( CutSequence_End );\n\t\tSystem.print("RRCS end");\n'
ESC_AT = 3.0
LADDER_HERO = np.array([4181.0, 14.0, 3956.0]); LEI_MARK = np.array([4263.0, 0.0, 4186.0]); LEI_SAFE = np.array([5852.0, 2.0, 1294.0])
GOODBYE_HERO = np.array([5848.0, 14.0, 1365.0])
FRESH = os.path.join(os.path.dirname(TOOLS), "Hitman Codename 47 GOG FRESH")
STOCK = "--stock" in sys.argv   # MustFinish 1, Lei's script from the clean install (so it also runs on a build with the switch on)
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (batch 11: tasks/notes/audit-batch11.md)

def h(a, b): return float(np.linalg.norm((np.asarray(a) - np.asarray(b))[[0, 2]]))

def source(which, stock):
    z = zipfile.ZipFile(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")); t = z.read(MEMBER).decode("latin-1"); z.close()
    if not stock and "rRRLadderEndHm" not in t: t = R.patch_lei_text(t)
    if stock and "rRRLadderEndHm" in t:              # the build has the switch on: the clean install's script (batch 11)
        z = zipfile.ZipFile(os.path.join(FRESH, "C1_HongKong", "C1_4.zip")); t = z.read(MEMBER).decode("latin-1"); z.close()
    nl = "\r\n" if "\r\n" in t else "\n"; t = t.replace("\r\n", "\n")
    assert t.count(START_OLD) == 1 and t.count(END_OLD) == 2
    t = t.replace(START_OLD, '\t\tSleep(5.0);\n\t\tSystem.print("RRCS start");\n\t\tSwitchState( %s );\n' % STATES[which])
    return t.replace(END_OLD, END_NEW).replace("\n", nl)

def build(p, which, stock):
    lv = S.Level(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"))
    if stock:
        for name, path in R.LEI:
            o = R._find(lv, name, path); o.dbl.entries[R._flags(o)][2] = 1; lv.dirty.add(o)
    else:
        R.apply(lv, R.LEI); R.add_lei_refs(lv)
    lv.dirty.add(lv.objects[0]); tmp = p + ".lv.zip"; lv.save(tmp)
    testcopy.make(tmp, p, drop=("",), scripts={MEMBER: source(which, stock).encode("latin-1")}); os.remove(tmp)

def run(which, stock):
    path, rel = headless.cached_level("C1_HongKong", lambda p: build(p, which, stock), key=("skip_lei", which, stock, source(which, stock)),
        depends=[os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), os.path.join(TOOLS, "rr_skip_cutscene.py")])
    r = {}
    try:
        g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1"])
        try:
            g.capture_log(); g.advance(0.5)
            t0 = t_esc = t_end = None; log = []
            while g.time() < 60.0 and t_end is None:
                g.advance(0.1)
                for l in g.take_log():
                    if "RRCS start" in l: t0 = g.time()
                    if "RRCS end" in l: t_end = g.time()
                    if "RRLEI" in l: log.append(l.strip()[-25:])
                if t0 is not None and t_esc is None and g.time() - t0 >= ESC_AT:
                    g.press("esc"); t_esc = g.time()
            g.advance(0.5)
            hero = np.array(g.hero_pos())
            pos = {c: np.array(g.char_pos(c)) for c in g.characters()}
            if which == "ladder": lei = min(pos, key=lambda c: h(pos[c], LEI_MARK))
            else: lei = min((c for c in pos if h(pos[c], hero) > 50), key=lambda c: h(pos[c], hero))
            l0 = pos[lei]; g.advance(4.0)
            for l in g.take_log():
                if "RRLEI" in l: log.append(l.strip()[-25:])
            r = dict(t0=t0, took=(t_end - t_esc) if (t_end and t_esc) else None, total=(t_end - t0) if (t_end and t0) else None,
                     hero=np.array(g.hero_pos()), lei0=l0, lei=np.array(g.char_pos(lei)), log=log)
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)
    return r

def main():
    stock = STOCK
    ok = True
    for which in ("ladder", "goodbye"):
        r = run(which, stock)
        if which == "ladder":
            good = (r["took"] is not None and r["took"] < 1.5 and any("ladder skipped" in l for l in r["log"]) and r["hero"][1] < 100
                    and h(r["hero"], LADDER_HERO) < 300 and h(r["lei"], LEI_SAFE) < h(r["lei0"], LEI_SAFE) - 150)
            print("%s ladder: CutSequence_End %s s after Esc (sequence %s s), %s; 47 at %s (%.0f cm from the full-viewing spot); "
                  "Lei %s -> %s (%.0f cm closer to her backyard safe spot) -> %s" % ("stock" if stock else "fixed",
                  None if r["took"] is None else round(r["took"], 2), None if r["total"] is None else round(r["total"], 1), r["log"],
                  np.round(r["hero"]), h(r["hero"], LADDER_HERO), np.round(r["lei0"]), np.round(r["lei"]),
                  h(r["lei0"], LEI_SAFE) - h(r["lei"], LEI_SAFE), "ok" if good else "BAD"))
        else:
            good = (r["took"] is not None and r["took"] < 1.5 and h(r["hero"], GOODBYE_HERO) < 100 and h(r["lei"], r["lei0"]) > 150)
            print("%s goodbye: CutSequence_End %s s after Esc (sequence %s s); 47 at %s (%.0f cm from the full-viewing spot); "
                  "Lei moved %.0f cm in 4 s -> %s" % ("stock" if stock else "fixed", None if r["took"] is None else round(r["took"], 2),
                  None if r["total"] is None else round(r["total"], 1), np.round(r["hero"]), h(r["hero"], GOODBYE_HERO),
                  h(r["lei"], r["lei0"]), "ok" if good else "BAD"))
        ok = ok and good
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
