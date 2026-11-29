"""Automated headless test: Tzun warns 47 (in his suit) in the HQ, twice, then attacks.

python tests/test_tzun_warnings.py [--speed 8]
Builds the Tzun HQ test copy with debug prints (tools/test_tzun_copy.py --debug), runs it headless at N x speed,
and checks the HUD messages (Locale GetEntry hook, installed from the first frame):
  "Tzun: leave this area." (ZunWarning1), at least ~8 s of game time later "Tzun: final warning!" (ZunWarning2),
  then at least ~8 s later "Tzun is attacking!" (ZunAttacks), within 60 s of game time.
Runs at 4x by default: at higher speeds under CPU load a frame can step up to 0.1 s x speed of game time. Restores the TEST install's C1_4.zip from build/release afterwards.
Exit code 0 = pass.
"""
import os, re, shutil, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

REL = os.path.join("C1_HongKong", "C1_4.zip")

def main():
    speed = float(sys.argv[sys.argv.index("--speed") + 1]) if "--speed" in sys.argv else 4.0
    path, rel = headless.private_level("C1_HongKong")
    subprocess.run([sys.executable, os.path.join(TOOLS, "test_tzun_copy.py"), "--debug", "--out", path], cwd=TOOLS, check=True, capture_output=True)
    ok = False; seen = []
    try:
        g = headless.Game(rel, cmds=["god 1"], text=True)       # text hook from the first frame
        try:
            g.speed(speed)
            t0 = g.time(); w0 = time.time()
            while g.alive() and g.time() - t0 < 60 and not any(k == "ZunAttacks" for _, k in seen):
                for tm, key, txt in g.take_text():
                    k = key.rsplit("/", 1)[-1]
                    if k.startswith("Zun"): seen.append((round(tm, 1), k))
                time.sleep(0.1)
            wall = time.time() - w0
        finally:
            g.close()
        t = {}
        for tm, k in seen: t.setdefault(k, tm)
        order = [k for k in ("ZunWarning1", "ZunWarning2", "ZunAttacks") if k in t]
        ok = (order == ["ZunWarning1", "ZunWarning2", "ZunAttacks"] and t["ZunWarning2"] - t["ZunWarning1"] >= 7.5
              and t["ZunAttacks"] - t["ZunWarning2"] >= 7.5)
        print("HUD messages (game time, key):", seen)
        print("%s  (%.1f s wall at %gx)" % ("PASS" if ok else "FAIL", wall, speed))
    finally:
        if os.path.exists(path): os.remove(path)
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
