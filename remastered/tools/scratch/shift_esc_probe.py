"""Scratch: vanilla Shift+Esc in a mission = the engine's "QuitLevel" action (HitmanDlc action table: {"QuitLevel",
"VK_ESCAPE+VK_SHIFT"}; LevelControl update 0xfd06a70 pushes "<scene>_pre" -> StatePreScene 0xfd3b600 -> level).
Real route to C1_2, walk, then hold Shift (key "run") and press Esc. Records the scene log, 47's position and the
game/wall time until the level is back.  No plugins.  python scratch/shift_esc_probe.py   (no arguments)"""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

g = headless.Game(None, lock=True, timeout=120, own_profile=True)
log = lambda: [l.split(")", 1)[-1].strip()[-90:] for l in g.take_log() if "cene" in l]
try:
    g.capture_log()
    for s in g.MENU_TO_LEVEL_LIST.split(","):
        if s.startswith("w"): g.advance(float(s[1:]))
        else: g.press(s); g.advance(0.4)
    for k in ("arrowdown", "arrowdown", "arrowdown", "enter", "enter"): g.press(k); g.advance(0.6)
    g.advance(4); g.press("esc"); g.advance(10); print("mission:", log())
    for _ in range(4):
        if g.hero_pos()[0] != 0: break
        g.menu_click(503, 413); g.advance(8); print("more:", log())
    g.shot().save(os.path.join(TOOLS, "test-results", "shift_esc_before.png"))
    g.hold("forward", 2.0); g.advance(0.5)
    p0 = [round(v) for v in g.hero_pos()]; print("before: 47 at", p0, "game time %.1f" % g.time())
    t0, w0 = g.time(), time.time()
    g.key_down("run"); g.step(3); g.press("esc"); g.step(3); g.key_up("run")
    seen = []
    for i in range(60):
        g.advance(0.25); seen += log()
        if any("Prescene push" in s for s in seen): break
    print("after Shift+Esc (%.2f s game, %.1f s wall): %s" % (g.time() - t0, time.time() - w0, seen))
    for i in range(12):
        g.advance(0.5); seen2 = log()
        try: pos = [round(v) for v in g.hero_pos()]
        except Exception as e: pos = str(e)[:40]
        print("t+%.1f s game (%.1f wall): 47 %s %s" % (g.time() - t0, time.time() - w0, pos, seen2))
    g.shot().save(os.path.join(TOOLS, "test-results", "shift_esc_after.png")); print("alive", g.alive())
finally:
    g.close()
