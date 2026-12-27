"""Automated headless test: guard warnings play in-world. 47 steps into a C1_4 lobby door guard's doorway; the
guard must warn him through the in-world speech state (RRSAY print in rr_free_speech.RRSpeech) with a NoEntrance
line, instead of the old dialog cutscene.

python tests/test_free_speech.py      exit code 0 = pass
"""
import os, re, shutil, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

REL = os.path.join("C1_HongKong", "C1_4.zip")
STOCK = "--stock" in sys.argv   # the clean install's C1_4 (free_speech off: the old dialog cutscene); a const sabotage
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (batch 4 proofs: tasks/notes/test-audit-antigravity.md)

def main():
    args = [REL.replace("\\", "/"), "AsianBodyguard_YoungLobby4", "--dist", "130", "--dx", "1", "--dz", "0"]
    tool = os.path.join(TOOLS, "re", "place_near_post.py")
    src = os.path.join(C47, "Hitman Codename 47 GOG FRESH", REL) if STOCK else os.path.join(headless.GAME, REL)
    if STOCK: args += ["--src", src]
    path, rel = headless.cached_level("C1_HongKong", lambda p: subprocess.run(
        [sys.executable, tool] + args + ["--out", p], check=True, capture_output=True), key=("free_speech", args),
        depends=[src, tool, os.path.join(TOOLS, "c47spk.py")])
    said = []; ok = False
    try:
        g = headless.Game(rel, cmds=["god 1"], lock=True)        # lockstep: input lands on exact frames
        try:
            g.capture_log()
            tries = 0
            def warned(): return any("NoEntrance" in k for k in said)
            # (lingering in the doorway can also get small talk first - that is fine, keep going)
            while g.alive() and not warned() and tries < 5:
                g.hold("back", 1.0); g.hold("forward", 1.0); tries += 1     # leave and re-enter the warning box
                for _ in range(12):                                          # up to 6 s of game time
                    g.advance(0.5)
                    for line in g.take_log():
                        m = re.search(r"RRSAY (\S+)", line)
                        if m: said.append(m.group(1))
                    if warned(): break
        finally:
            g.close()
        strings = headless.load_strings()
        for k in said: print("guard said:", k, "-", strings.get(k.strip("/").lower(), "?"))
        ok = any("NoEntrance" in k for k in said)
        print(("PASS (entry %d)" % tries) if ok else "FAIL: no in-world NoEntrance warning")
    finally:
        if os.path.exists(path): os.remove(path)
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
