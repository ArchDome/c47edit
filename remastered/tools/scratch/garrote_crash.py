"""Scratch: test_garrote_drag crashes the game when 47 walks backwards while dragging (2026-11-30). Same run under the
crash catcher; prints every exception (module + rva) and whether plugins are loaded."""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import test_garrote_drag as T

path, rel = headless.cached_level("C1_HongKong", T.build, key=("garrote_drag", T.STATE, T.CHECK),
    depends=[os.path.join(headless.GAME, T.REL)])
crash = []
g = headless.Game(rel.replace("\\", "/"), cmds=["god 1", "invisible 1"], timeout=120, lock=True, crash=crash)
try:
    print("modules:", sorted(m for m in g.p.modules() if m.endswith((".asi", ".dlc", ".dll")) and "c47" in m or m.endswith(".asi")))
    g.capture_log()
    if "B" in sys.argv: g.advance(4.5)
    else:
        for _ in range(30):
            g.advance(0.5)
            if any("RRDRAGGING" in l for l in g.take_log()): break
    print("dragging; hold back")
    try:
        if "A" not in sys.argv: g.shot(os.path.join(TOOLS, "test-results", "garrote_crash.png")); g.hero_pos()
        g.hold("back", 2.0); g.advance(0.3); print("held ok")
    except OSError as e: print("\ndied:", e)
    time.sleep(1)
finally:
    try: g.close()
    except Exception: pass
    if os.path.exists(path): os.remove(path)
for ev in crash[:4]:
    print({k: v for k, v in (ev.items() if isinstance(ev, dict) else enumerate(ev)) if k not in ("modules", "mem")})
