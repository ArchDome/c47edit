"""Automated headless smoke test: suspicion + noise on every mission (playtest 030 ships them on everywhere).

Each level (private copy, loaded directly), god 1, c47menu with [Menu] Suspicion=1 Difficulty=1 and [Noise]
Enabled=1, 20 s of game time with 47 standing at his start:
  - the game is still alive (no crash, the harness can read memory),
  - the suspicion hook is installed (c47menu_sus[14] = 1) and the noise hook too (c47menu_noise[6] = 1),
  - the top fill is a sane number (0..1000).
The watchers that saw 47 ([0] hook calls) and the top fill are printed. `--levels C1_2,C4_1` runs only those.
"""
import glob, os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import headless
from test_suspicion import sym

RUN_ALONE = True
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
if os.environ.get("C47_SUS_ASI"): ASI = os.environ["C47_SUS_ASI"]
# tests/mutate.py: lib.rs:494 Suspicion=0 (no sight hook: sus[14] 0) and noise.rs:174 [Noise] Enabled=0 (no noise hook:
# noise[6] 0; the private ini has no [Throw] section, so nothing else installs it). A smoke test: it judges the hooks and alive only.
MUTATE = [("ini", "c47menu", "Menu", "Suspicion", "0"), ("ini", "c47menu", "Noise", "Enabled", "0")]
LEVELS =["C0_1", "C1_1", "C1_2", "C1_3", "C1_4", "C4_1", "C4_2", "C4_3", "C3_1", "C2_1", "C2_2", "C5_1", "C5_2"]
if "--levels" in sys.argv: LEVELS = sys.argv[sys.argv.index("--levels") + 1].split(",")

def plugin_dir():
    d = os.path.join(TOOLS, "test-results", "suspicion_all_levels"); os.makedirs(d, exist_ok=True)
    shutil.copy2(ASI, os.path.join(d, "c47menu.asi"))
    with open(os.path.join(d, "c47menu.ini"), "w") as f:
        f.write("[Menu]\nSuspicion=1\nDifficulty=1\nDifficultyFromProfile=0\n[Noise]\nEnabled=1\n")
    return os.path.join(d, "c47menu.asi")

def chapter_of(level):
    for d in os.listdir(headless.GAME):
        if d.startswith(level.split("_")[0] + "_") and os.path.exists(os.path.join(headless.GAME, d, level + ".zip")):
            return d
    return None

def run(level, asi):
    ch = chapter_of(level)
    if not ch: print("  %s: level zip not found   <- FAIL" % level); return False
    path, rel = headless.private_level(ch)
    shutil.copy2(os.path.join(headless.GAME, ch, level + ".zip"), path)
    try:
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], lock=True, plugins=[asi])
        try:
            g.advance(20.0)
            s = struct.unpack("<16I", g.p.read(sym(g, asi, "c47menu_sus"), 64))
            n = struct.unpack("<12I", g.p.read(sym(g, asi, "c47menu_noise"), 48))
            good = s[14] == 1 and n[6] == 1 and s[4] <= 1000
            print("  %-5s sus hook %d, noise hook %d, sight calls %d, watchers %d, top fill %.2f, noise calls %d   %s" % (
                level, s[14], n[6], s[0], s[11], s[4] / 1000.0, n[0], "ok" if good else "<- FAIL"))
            return good
        finally:
            g.close()
    except Exception as e:
        print("  %-5s %s: %s   <- FAIL" % (level, type(e).__name__, e)); return False
    finally:
        if os.path.exists(path):
            try: os.remove(path)
            except OSError: pass

if __name__ == "__main__":
    asi = plugin_dir()
    ok = all([run(lv, asi) for lv in LEVELS])
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)
