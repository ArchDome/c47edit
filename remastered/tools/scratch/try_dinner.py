"""Scratch: dinner scene (Lee Hong + Tzun at the table, 47 2.5 m from Lee's chair, guards kept): who says what, when."""
import os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
path, rel = headless.private_level("C1_HongKong")
try:
    subprocess.run([sys.executable, os.path.join(TOOLS, "test_dinner_copy.py"), "--clear", "0", "--out", path] + sys.argv[1:],
                   cwd=TOOLS, check=True, capture_output=True)
    g = headless.Game(rel, cmds=["god 1"], text=True, lock=True)
    try:
        g.capture_log(); ev = []
        for _ in range(120):
            g.advance(0.5)
            for l in g.take_log():
                m = re.search(r"\[\s*([\d.]+)\] : (RRSAY \S+)", l)
                if m: ev.append((float(m.group(1)), m.group(2)))
            for tm, key, txt in g.take_text():
                if "/Info/" in key or key.rsplit("/", 1)[-1].startswith("Zun"): ev.append((round(tm, 1), "HUD " + key))
        for e in ev[:40]: print(e)
    finally:
        g.close()
finally:
    if os.path.exists(path): os.remove(path)
