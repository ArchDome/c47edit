"""Automated headless test: enforcers in every mission (feature enforcers_all, tools/rr_enforcers_all.py; off by default).

Test copy of the built C1_2 (with guard small talk): the colleague patch is applied here (the switch may be off in
the build), 47 starts 2.5 m in front of the door guard (RedDragonMember#door0), and the poll's suit line is replaced
by the guard's own outfit (test only: the guard sees 47 in his uniform). Expected within 60 s of game time: the
hint (RRCOLLEAGUE hint) and later the guard sees through it (RRCOLLEAGUE spotted), in that order. A second run
without the suit swap (47 in his own suit) must print neither. Lockstep.
"""
import os, subprocess, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, testcopy, rr_enforcers_all

POST = "RedDragonMember#door0"
# the module switch (tests/mutate.py const): PATCH False = the colleague patch is not applied (enforcers_all off, as in
# the default build); the disguised run then has no poll to report
PATCH = True
MUTATE = [("const", "PATCH", False)]

def build(p, disguised):
    subprocess.run([sys.executable, os.path.join(TOOLS, "re", "place_near_post.py"), "C1_HongKong/C1_2.zip", POST,
                    "--dist", "250", "--dx", "0", "--dz", "-1", "--out", p], check=True, capture_output=True)
    z = zipfile.ZipFile(p)
    texts = {n: z.read(n).decode("latin-1") for n in z.namelist()
             if n.lower().endswith(".sdl") and "RRBarkPoll" in z.read(n).decode("latin-1")}
    z.close()
    out = rr_enforcers_all.patch_texts(texts) if PATCH else {}   # (scripts the build already patched are skipped)
    out.update({n: t for n, t in texts.items() if "RRColleaguePoll" in t and n not in out})
    if PATCH: assert out, "no small-talk guard scripts to patch"
    if disguised:
        for n, t in out.items():
            out[n] = t.replace(rr_enforcers_all.SUIT_LINE, "string sRRC47 = sGuardDress;")
    testcopy.make(p, p, drop=("",), scripts={n: t.encode("latin-1") for n, t in out.items()})

def run(disguised):
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_2.zip")
    path, rel = headless.cached_level("C1_HongKong", lambda p: build(p, disguised),
        key=("enforcers_all", POST, disguised, rr_enforcers_all.FUNCTION, PATCH),
        depends=[src, os.path.join(TOOLS, "rr_enforcers_all.py"), os.path.join(TOOLS, "re", "place_near_post.py")])
    lines = []
    try:
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], lock=True)
        try:
            g.capture_log(); g.advance(1.0)
            for _ in range(60):
                g.advance(1.0)
                lines += [l for l in g.take_log() if "RRCOLLEAGUE" in l]
                if any("spotted" in l for l in lines): break
            print("scripts compiled:", g.scripts)
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)
    return lines

def main():
    on = run(True)
    off = run(False)
    for l in on: print("disguised:", l.strip()[-40:])
    print("own suit: %d colleague lines" % len(off))
    hint = next((i for i, l in enumerate(on) if "hint" in l), None)
    spot = next((i for i, l in enumerate(on) if "spotted" in l), None)
    ok = hint is not None and spot is not None and hint < spot and not off
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
