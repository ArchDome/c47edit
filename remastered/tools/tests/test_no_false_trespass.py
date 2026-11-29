"""Automated headless test: no trespass warnings outside restricted zones (C1_4, feature guard_escort).

Regression for the "warned, then shot" bug: GSC evaluates every operand of &&, so a guard that merely saw 47
anywhere ran RRTrespassHostile() and started an escort (warning -> "left" -> final warning -> attack). 47 starts on
the restaurant balcony walkway next to the balcony door guard (outside every NoGo box), walks back and forth for
30 s of game time: no RRTrespass* HUD message, no "guards alarmed", 47 alive (no god mode).
"""
import os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, testcopy

START = (-2302.0, 60.0, 4803.0)            # balcony walkway by AsianBodyguardRest1BalconyDooors

def main():
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")
    def build(p): shutil.copy2(src, p); testcopy.place_hero(p, START)
    path, rel = headless.cached_level("C1_HongKong", build, key=("no_false_trespass", START),
                                      depends=[src, os.path.join(TOOLS, "re", "testcopy.py")])
    hud = []; ok = False
    try:
        g = headless.Game(rel.replace("\\", "/"), lock=True, text=True)
        try:
            def collect(): hud.extend(k.rsplit("/", 1)[-1] for _, k, _ in g.take_text()
                                      if "/Info/RR" in k or "Alarmed" in k)
            for k in range(10):
                g.hold("forward" if k % 2 == 0 else "back", 1.0); g.advance(2.0); collect()
            alive = g.alive()
            try: hero = g.hero()
            except Exception: hero = 0
        finally:
            g.close()
        print("HUD:", hud)
        ok = alive and bool(hero) and not hud
        print("PASS" if ok else "FAIL")
    finally:
        if os.path.exists(path): os.remove(path)
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
