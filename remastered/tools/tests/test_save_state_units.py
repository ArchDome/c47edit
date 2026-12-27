"""Static test (no game, ~5 s): save_state.rs's decisions (plugins/c47menu/src/ss_pure.rs) compiled on their own with the
host rustc (`rustc --test`, as test_plugin_units.py does) and run. a3-save-state; tasks/notes/a3-save-state.md.

What the unit tests walk:
  - scene bools: which are kept (not the per-body death flags "b<Name>", not names too long for "RRB_<name>"), the mirror
    names, a mirror made only by a change from the level's start (so an old save and a save with nothing changed load
    the same) and then following the bool both ways, the cap (MAX_KEEP) that never stops an existing mirror;
  - C4_1 after a load: +0x1e8 set when ShowCutSequence says the idol cutscene was asked for (no second cutscene), the bool
    CutSequenceHasPlayed for an old save whose level had started it (lHasidol), nothing before the idol / outside C4_1;
  - C4_3: the plane's action shown 3 s after both LevelControl flags are set, twice at most.
Build output and rustc's temp files go to tools/test-results/save_state_units (J:, never C:). exit 0 = PASS
"""
import os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
OUT = os.path.join(TOOLS, "test-results", "save_state_units")
SRC = os.path.join(C47, "plugins", "c47menu", "src", "ss_pure.rs")

def rustc():
    r = shutil.which("rustc") or os.path.join(os.path.expanduser("~"), ".cargo", "bin", "rustc.exe")
    if not os.path.exists(r):
        print("SKIP: rustc not found on this machine (rustup, see plugins/README.md)"); sys.exit(0)
    return r

def main():
    os.makedirs(OUT, exist_ok=True)
    env = dict(os.environ, TMP=OUT, TEMP=OUT)
    exe = os.path.join(OUT, "ss_pure_test.exe")
    b = subprocess.run([rustc(), "--edition", "2021", "--test", "-O", SRC, "-o", exe], capture_output=True, text=True, env=env)
    if b.returncode:
        print("build failed\n" + b.stderr[-2000:]); print("FAIL"); sys.exit(1)
    r = subprocess.run([exe, "--test-threads", "1"], capture_output=True, text=True, env=env)
    print("\n".join(l for l in r.stdout.splitlines() if l.startswith(("test ", "test result")) or "panicked" in l))
    if r.returncode: print(r.stdout[-2000:])
    print("PASS" if r.returncode == 0 else "FAIL")
    sys.exit(0 if r.returncode == 0 else 1)

if __name__ == "__main__":
    main()
