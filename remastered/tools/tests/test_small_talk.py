"""Automated headless test: guard small talk. 47 (in his suit) walks up to a C1_2 restaurant door guard; the guard
must say one of the restored Provocation / Repel / GoAway lines (RRSAY print in rr_small_talk.RRBark).

python tests/test_small_talk.py      exit code 0 = pass
"""
import os, re, shutil, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

REL = os.path.join("C1_HongKong", "C1_2.zip")
STOCK = "--stock" in sys.argv   # 47 placed in the clean install's C1_2 (guard_small_talk is a level-script feature)
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (batch 11: tasks/notes/audit-batch11.md)

def main():
    args = [REL.replace("\\", "/"), "RedDragonMember#door0", "--dist", "350", "--dx", "0", "--dz", "-1"]
    tool = os.path.join(TOOLS, "re", "place_near_post.py")
    src = os.path.join(C47, "Hitman Codename 47 GOG FRESH", REL) if STOCK else os.path.join(headless.GAME, REL)
    if STOCK: args += ["--src", src]
    path, rel = headless.cached_level("C1_HongKong", lambda p: subprocess.run(
        [sys.executable, tool] + args + ["--out", p], check=True, capture_output=True), key=("small_talk", args),
        depends=[src, tool, os.path.join(TOOLS, "c47spk.py")])
    said = []; ok = False
    try:
        g = headless.Game(rel, cmds=["god 1"], lock=True)        # lockstep: repeatable
        try:
            g.capture_log()
            g.hold("forward", 1.2)                                  # walk up to the guard
            for _ in range(40):                                     # up to 20 s of game time
                g.advance(0.5)
                for line in g.take_log():
                    m = re.search(r"RRSAY (AllLevels/\w+/(Provocation|Repel|GoAway)/\d+G)", line)
                    if m: said.append(m.group(1))
                if said: break
        finally:
            g.close()
        strings = headless.load_strings()
        ok = bool(said)
        for k in said: print("guard said:", k, "-", strings.get(k.lower(), "?"))
        print("PASS" if ok else "FAIL: no small talk within 15 s of game time")
    finally:
        if os.path.exists(path): os.remove(path)
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
