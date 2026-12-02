"""Automated headless test: the poisoned-soup cut sequence is voiced (feature poison_cut_voice, tools/rr_poison_cut.py).

Static: the release's C1_4 has the patched Tzun script (RRCUT / both ZunPoisonCut lines / state handler) and no
precompiled PSCR entry for it (so the game compiles it from the zip).
Live: test copy (tools/test_dinner_copy.py --clear 0 --poison 2): Lee Hong and Tzun go to dinner 3 s after load; 2 s
after Tzun sits down he plays the cut sequence as if 47 had served the soup. Expected (script log):
  - RRCUT start, then RRSAY .../1L, then RRSAY .../2Z, then RRCUT end <seconds>, in that order
  - 1L about DELAY1 after the start; 2Z after 1L's audio (>= 2 s later)
  - Lee Hong's escape line (leehong_voice, RRSAY .../LeeHong/Escape1) after RRCUT end, if leehong_voice is built
  - no script errors, the game still runs
Prints the cut sequence's measured length and whether 2Z ended before it (tune rr_poison_cut.DELAY1 / GAP from it).
"""
import os, re, subprocess, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, pscr, rr_poison_cut, c47spk as S

REL = os.path.join(C47, "build", "release")
LVL = os.path.join(REL, "C1_HongKong", "C1_4.zip")
ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra))

def static():
    t = zipfile.ZipFile(LVL).read(rr_poison_cut.MEMBER).decode("latin-1")
    check("Tzun script patched", "RRCUT start" in t and all(rr_poison_cut.PREFIX + l in t for l in rr_poison_cut.LINES)
          and "bRRCutEnd = true;" in t and rr_poison_cut.OLD not in t)
    ver, ents = pscr.split(S.Level(LVL).root.find("RCSP").maindata)
    check("no precompiled entry for C1_4_Zun", not any(e[0].replace(chr(92), "/").lower().endswith("c1_4_zun.sdl") for e in ents))

def live():
    tool = os.path.join(TOOLS, "test_dinner_copy.py"); args = ["--clear", "0", "--poison", "2"]
    path, rel = headless.cached_level("C1_HongKong", lambda p: subprocess.run(
        [sys.executable, tool] + args + ["--out", p], cwd=TOOLS, check=True, capture_output=True), key=("poison_cut", args),
        depends=[LVL, tool, os.path.join(TOOLS, "rr_poison_cut.py"), __file__])
    ev = []; errs = []; cut_len = None
    try:
        g = headless.Game(rel, cmds=["god 1"], text=True, lock=True)
        try:
            g.capture_log()
            for _ in range(160):                                  # up to 80 s of game time
                g.advance(0.5)
                for l in g.take_log():
                    if os.environ.get("POISON_DEBUG"): print(l)
                    m = re.search(r"\[\s*([\d.]+)\] : (RRSAY \S+|RRCUT \w+|RRTEST \w+)", l)
                    if m: ev.append((float(m.group(1)), m.group(2)))
                    m = re.search(r"RRCUT end ([\d.]+)", l)
                    if m: cut_len = float(m.group(1))
                    if "rror" in l: errs.append(l)
                if cut_len is not None and any(e.endswith("Escape1") for _, e in ev): break
            g.advance(8.0)
            for l in g.take_log():
                m = re.search(r"\[\s*([\d.]+)\] : (RRSAY \S+)", l)
                if m: ev.append((float(m.group(1)), m.group(2)))
                if "rror" in l: errs.append(l)
            alive = g.alive()
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)
    print("events:", ev); print("cut sequence length:", cut_len)
    t = {}
    for tm, e in ev: t.setdefault(e.split()[-1].rsplit("/", 1)[-1] if e.startswith("RRSAY") else e, tm)
    check("the test copy started the cut sequence", "RRCUT start" in t)
    check("Lee Hong's line (1L) spoken", "1L" in t)
    check("Tzun's line (2Z) spoken after it, >= 2 s later", "1L" in t and "2Z" in t and t["2Z"] - t["1L"] >= 2.0)
    check("cut sequence end seen after both lines started", cut_len is not None and "2Z" in t and t["RRCUT start"] + cut_len >= t["2Z"] - 0.5)
    if cut_len is not None and "2Z" in t:
        tail = t["2Z"] + 11.5 - (t["RRCUT start"] + cut_len)
        print("2Z ends %.1f s %s the cut sequence (tune DELAY1/GAP if it runs past)" % (abs(tail), "after" if tail > 0 else "before"))
    if any(e.endswith("Escape1") for _, e in ev):
        esc = [tm for tm, e in ev if e.endswith("Escape1")][0]
        check("Lee Hong's escape shout comes after the cut sequence", cut_len is not None and esc >= t["RRCUT start"] + cut_len - 0.5)
    check("no script errors", not errs, "; ".join(errs[:3]))
    check("the game is still running", alive)

if __name__ == "__main__":
    static()
    if "--static" not in sys.argv: live()
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
