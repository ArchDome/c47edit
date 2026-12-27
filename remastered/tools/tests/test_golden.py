"""Static test (no game, ~2 s): tools/re/golden.py, the golden-picture check, behaves as HEADLESS.md "Golden pictures"
says - on synthetic pictures in a private goldens folder (test-results/golden_selftest, env C47_GOLDENS).
pass = a missing golden FAILS (and says --bless); blessing writes it (and that run counts as FAIL); the same picture
       passes (0 %); scattered small noise in a few tiles passes; a changed region (a bar moved 6 px, a 10 %
       colour grade) FAILS with a diff picture; a size change FAILS; masks and region= keep changes outside them from
       counting; under mutate.py (C47_MUTATE) --bless writes nothing.   exit 0 = pass
"""
import os, shutil, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
D = os.path.join(TOOLS, "test-results", "golden_selftest")
shutil.rmtree(D, ignore_errors=True)
os.environ["C47_GOLDENS"] = D
os.environ.pop("C47_BLESS", None)
mutating = os.environ.pop("C47_MUTATE", None)    # this test sets it itself below
import golden

def scene(shift=0, grade=1.0, w=320, h=240):
    rng = np.random.default_rng(7)
    a = (rng.random((h, w, 3)) * 60 + 60).astype(np.float32)            # textured "street"
    a[40:180, 100 + shift:140 + shift] = (200, 60, 60)                   # a "bar"
    a[200:230, 10:120] = (40, 200, 40)                                   # a "HUD panel"
    return np.clip(a * grade, 0, 255).astype(np.uint8)

def main():
    res = {}
    base = scene()
    r = golden.check("selftest", "s", base)
    res["missing golden FAILS and says --bless"] = (not r.ok) and "--bless" in r.why
    sys.argv.append("--bless"); r = golden.check("selftest", "s", base); sys.argv.remove("--bless")
    res["--bless writes it, run counts as FAIL"] = (not r.ok) and os.path.exists(os.path.join(D, "selftest", "s.png"))
    r = golden.check("selftest", "s", base)
    res["same picture passes at 0 %"] = r.ok and r.score == 0.0
    noisy = base.copy(); noisy[0:8, 0:8] = 255; noisy[100:108, 300:308] = 0           # 2 small blips (moving walkers)
    res["2 blips (8 tiles of 1200) pass"] = golden.check("selftest", "s", noisy).ok
    r = golden.check("selftest", "s", scene(shift=6))
    res["bar moved 6 px FAILS with a diff picture"] = (not r.ok) and r.diff and os.path.exists(r.diff)
    res["10 % grade FAILS"] = not golden.check("selftest", "s", scene(grade=1.1))
    res["size change FAILS"] = (not golden.check("selftest", "s", scene(w=330)))
    res["masked change passes"] = golden.check("selftest", "s", scene(shift=6), masks=[(0.25, 0.1, 0.5, 0.9)]).ok
    res["change outside region passes"] = golden.check("selftest", "s", scene(shift=6), region=(0.0, 0.8, 0.4, 1.0)).ok
    moved = base.copy(); moved[200:230, 10:120] = moved[0:30, 200:310]
    res["region sees its own panel go"] = not golden.check("selftest", "s", moved, region=(0.0, 0.8, 0.4, 1.0))
    os.environ["C47_MUTATE"] = "[]"; sys.argv.append("--bless")
    golden.check("selftest", "s2", base)
    sys.argv.remove("--bless"); os.environ.pop("C47_MUTATE")
    res["no blessing under mutate.py"] = not os.path.exists(os.path.join(D, "selftest", "s2.png"))
    if mutating: os.environ["C47_MUTATE"] = mutating
    for k, v in res.items(): print("%-45s %s" % (k, "ok" if v else "FAIL"))
    ok = all(res.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
