"""Automated headless test: Tzun warns 47 (in his suit) in the HQ, twice, then attacks.

python tests/test_tzun_warnings.py [--speed 8]
Builds the Tzun HQ test copy with debug prints (tools/test_tzun_copy.py --debug), runs it headless at N x speed,
and checks the script log (System.print / ip.uprintf captured through ZSysCom::LogMessage):
  ZUN WARN 1, then ZUN WARN 2 at least ~8 s of game time later (the warning cooldown), then ZUN WARN 3 (= attack)
within 60 s of game time (or the "Tzun is attacking!" HUD message, from the Locale hook).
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
    ok = False; events = []
    try:
        g = headless.Game(rel, cmds=["god 1"])
        try:
            g.capture_log(); g.capture_text(); g.speed(speed)
            t0 = g.time(); w0 = time.time()
            while g.alive() and g.time() - t0 < 60:
                for line in g.take_log():
                    m = re.search(r"\[\s*([\d.]+)\] : ZUN WARN (\d)", line)
                    if m: events.append((float(m.group(1)), int(m.group(2))))
                for tm, key, txt in g.take_text():
                    if key.endswith("ZunAttacks") and not any(n == 3 for _, n in events): events.append((tm, 3))
                if any(n == 3 for _, n in events): break
                time.sleep(0.1)
            wall = time.time() - w0
        finally:
            g.close()
        t = {n: tt for tt, n in events}
        ok = 1 in t and 2 in t and 3 in t and t[2] - t[1] >= 7.5 and t[3] - t[2] >= 7.5
        print("events (game time, warning):", events)
        print("%s  (last event at %.1f s game time; %.1f s wall at %gx)" % ("PASS" if ok else "FAIL", max([e[0] for e in events] + [0]), wall, speed))
    finally:
        if os.path.exists(path): os.remove(path)
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
