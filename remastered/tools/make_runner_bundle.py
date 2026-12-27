"""Bundle what a second PC (the owner's laptop) needs to RUN this project's headless tests - no building:
tools/ (minus test runs / results / downloads), mod/assets + mod/setup + mod/features.ini, AGENTS.md, the built test
install (build/Hitman Codename 47 TEST) and the clean GOG install (compile_check). Plugins come prebuilt
(mod/assets/plugins). Output: J:\\GameDev\\C47-runner\\C47 (same layout as here, so every tool path works), ~1 GB.
Copy that folder to the laptop (network share or USB) - the game files stay on the owner's own machines.
On the laptop: Python 3 + `pip install numpy pillow pefile capstone`, then e.g. `python tools/tests/run_all.py`.

python tools/make_runner_bundle.py [dest]       re-run after every ship to refresh (only changed files are copied)
"""
import filecmp, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(HERE)
DEST = os.path.join(sys.argv[1] if len(sys.argv) > 1 else r"J:\GameDev\C47-runner", "C47")
PARTS = ["tools", os.path.join("mod", "assets"), os.path.join("mod", "setup"), os.path.join("mod", "features.ini"),
         "AGENTS.md", os.path.join("build", "Hitman Codename 47 TEST"), "Hitman Codename 47 GOG FRESH",
         # read by tests too (2026-12-21 nightly: FileNotFoundError on the laptop without them): the hand-edited C47
         # levels (test_guard_patch_stack, test_laptop_texture_ids), the EAX table (test_eax_tuning, test_feature_load),
         # the plugins' Rust sources (test_loader_ready, test_startlog - static checks; target/ is skipped) and the
         # training-tips table (test_training_tips, test_second_pistol_names)
         os.path.join("mod", "handmade"), os.path.join("mod", "eax_tuning.ini"), "plugins",
         os.path.join("tasks", "notes", "training-tips.md")]
SKIP_DIRS = {"headless_runs", "test-results", "_downloads", "__pycache__", "target", "game-driver"}

def copy_tree(src, dst):
    n = 0
    if os.path.isfile(src):
        if not os.path.exists(dst) or not filecmp.cmp(src, dst, shallow=True):
            os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy2(src, dst); n += 1
        return n
    for d, ds, fs in os.walk(src):
        ds[:] = [x for x in ds if x not in SKIP_DIRS and not x.startswith("_tmp")]
        for f in fs:
            if f.lower().endswith(".log"): continue          # run logs (e.g. DDrawCompat's) are not inputs
            s = os.path.join(d, f); t = os.path.join(dst, os.path.relpath(s, src))
            if not os.path.exists(t) or not filecmp.cmp(s, t, shallow=True):
                os.makedirs(os.path.dirname(t), exist_ok=True); shutil.copy2(s, t); n += 1
    return n

def main():
    if os.path.splitdrive(DEST)[0].upper() == "C:": sys.exit("not on C: (AGENTS.md rule 1)")
    for p in PARTS:
        src = os.path.join(C47, p)
        if os.path.exists(src): print("%-40s %d file(s) updated" % (p, copy_tree(src, os.path.join(DEST, p))))
        else: print("missing", src)
    print("bundle:", DEST)

if __name__ == "__main__":
    main()
