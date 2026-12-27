"""Static test (no game, ~5 s): bomb_save.rs's decisions (plugins/c47menu/src/bs_pure.rs) compiled on their own with the
host rustc (`rustc --test`, as test_plugin_units.py does) and run. a3-bomb-save; tasks/notes/a3-bomb-save.md.

What the unit tests walk (C2_2's bomb control: +0x30 time left, +0x34 armed, +0x37 disarmed, +0x38 exploding):
  - the mirror never writes a bomb nobody armed (so such a save loads like one from before the fix), never lets the fresh
    unarmed bomb of a load overwrite the saved clock, never writes a NaN clock;
  - a save with the clock running: armed again with its seconds (rounded up, 1 .. 3600) after HOLD s, once (three tries
    at most if the bomb does not arm), also with Boris alive or the LevelControl unknown;
  - a save with the bomb disarmed / never armed / the level saying disarmed: nothing;
  - a save from before the fix (no RR_BombState): Boris dead, not disarmed, unarmed -> armed on its own clock (his
    OnDead's ArmBomb2); Boris alive or no LevelControl -> nothing;
  - c2-2-suit's quiet way (RR_QwSleep / RR_QwQuiet): a sleeping bomb is never started by the old-save rule; a clock that
    ran at the save is restored with or without that branch;
  - the tick's warning index from the restored time.
Build output and rustc's temp files go to tools/test-results/bomb_save_units (J:, never C:). exit 0 = PASS
"""
import os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
OUT = os.path.join(TOOLS, "test-results", "bomb_save_units")
SRC = os.path.join(C47, "plugins", "c47menu", "src", "bs_pure.rs")

def rustc():
    r = shutil.which("rustc") or os.path.join(os.path.expanduser("~"), ".cargo", "bin", "rustc.exe")
    if not os.path.exists(r):
        print("SKIP: rustc not found on this machine (rustup, see plugins/README.md)"); sys.exit(0)
    return r

def main():
    os.makedirs(OUT, exist_ok=True)
    env = dict(os.environ, TMP=OUT, TEMP=OUT)
    exe = os.path.join(OUT, "bs_pure_test.exe")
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
