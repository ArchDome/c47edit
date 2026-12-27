"""Static test: make_playtest.last_preset() - a new playtest keeps the newest playtest's preset (playtest-preset.txt,
first line). Playtest 041 was made with the old default "none" while 040 ran playtest023, so the owner played without
throwing, the live timer and the suspicion bar (2026-12-22). Fake playtest folders, no game."""
import os, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); sys.path.insert(0, TOOLS)
import make_playtest as M

W = os.path.join(TOOLS, "test-results", "tmp_make_playtest_preset")
shutil.rmtree(W, ignore_errors=True); os.makedirs(W)
M.ROOT = W

def folder(name, preset=None):
    d = os.path.join(W, name); os.makedirs(d)
    if preset is not None:
        open(os.path.join(d, "playtest-preset.txt"), "w").write(preset + "\n\n; The preset for this playtest: ...\n")
    return d

checks = {}
checks["no playtests -> none"] = M.last_preset() == "none"
folder("039 2026-12-19 a", "graphics_new")
folder("040 2026-12-19 b", "playtest023")
folder("_feedback_archive")                                   # not a playtest
checks["newest (040) preset kept"] = M.last_preset() == "playtest023"
d41 = folder("041 2026-12-22 c", "suspicion.forgiving")
checks["newest (041) wins over 040"] = M.last_preset() == "suspicion.forgiving"
os.remove(os.path.join(d41, "playtest-preset.txt"))
checks["newest without the file -> none"] = M.last_preset() == "none"
folder("042 2026-12-23 d", "")
checks["empty first line -> none"] = M.last_preset() == "none"
shutil.rmtree(W, ignore_errors=True)
for k, v in checks.items(): print("  %-34s %s" % (k, "ok" if v else "FAIL"))
ok = all(checks.values())
print("PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
