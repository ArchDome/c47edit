"""Automated headless test: the health box shows in a fight before (or without) any shot (c47menu hud_hide.rs, 007).

C1_2 test copy: 47 starts 4 m from the door guard (RedDragonMember#door0), visible ("god 1" only), "giveall". Calm:
the health box is off screen and no guard is attacking. Then 47 draws the silenced Silverballer in front of the guard
(PageDown x3 + click; no shot fired by 47). Expected: the guard goes for 47 (Ctrl.AttackingTarget calls counted,
c47menu_attacks) and the health box is shown; the timeline shows whether that came before the first shot.
Screenshot: tools/test-results/hud_fight.png.
"""
import os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from headless import u32, wintypes, ctypes
from test_hold_context import wall

RUN_ALONE = True
POST = "RedDragonMember#door0"
PLUG = os.path.join(TOOLS, "test-results", "hud_fight_plugin")
ASI_SRC = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")

def build_level():
    def build(p):
        subprocess.run([sys.executable, os.path.join(TOOLS, "re", "place_near_post.py"), "C1_HongKong/C1_2.zip", POST,
                        "--dist", "400", "--dx", "0", "--dz", "-1", "--out", p], check=True, capture_output=True)
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_2.zip")
    return headless.cached_level("C1_HongKong", build, key=("hudfight", POST, 400),
                                 depends=[src, os.path.join(TOOLS, "re", "place_near_post.py")])

def main():
    import shutil
    os.makedirs(PLUG, exist_ok=True); shutil.copy2(ASI_SRC, os.path.join(PLUG, "c47menu.asi"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write("[HUD]\nHUDMode=1\nCombatHoldMs=4000\n")
    asi = os.path.join(PLUG, "c47menu.asi")
    path, rel = build_level()
    g = headless.Game(rel, lock=True, cmds=["god 1", "giveall"], plugins=[asi])  # no sound: with Sound.dll the install's ASI loader loads its own plugins
    ok = False
    try:
        wall(g, 2.0)
        h0 = g.plugin_call(asi, "c47menu_hud"); a0 = g.plugin_call(asi, "c47menu_attacks")
        print("calm: hud %#x attacks %d state %#x modules %s" % (h0, a0, g.plugin_call(asi, "c47menu_state"), [m for m in g.p.modules() if "c47" in m]))
        r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); c = ((r.bottom // 2) << 16) | (r.right // 2)
        for _ in range(3): g.press("pagedown"); g.step(3)
        u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c)
        timeline = []; first_attack = first_shot = None; health_before_shot = False
        t0 = time.time()
        for i in range(40):
            wall(g, 0.25)
            h = g.plugin_call(asi, "c47menu_hud"); a = g.plugin_call(asi, "c47menu_attacks"); s = g.plugin_call(asi, "c47menu_shots")
            t = round(time.time() - t0, 2)
            if a > a0 and first_attack is None: first_attack = t
            if s & 0xffff and first_shot is None: first_shot = t
            if (h >> 8) & 1 and first_shot is None: health_before_shot = True
            timeline.append((t, a - a0, s & 0xffff, (h >> 8) & 1))
            if first_attack is not None and health_before_shot and i > 8: break
        g.shot(os.path.join(TOOLS, "test-results", "hud_fight.png"))
        print("timeline (s, attacks, shots, health shown):", timeline)
        print("first attack at %s s, first shot at %s s, health before any shot: %s" % (first_attack, first_shot, health_before_shot))
        ok = (h0 >> 8) & 1 == 0 and (h0 >> 11) & 1 == 1 and a0 == 0 and first_attack is not None and health_before_shot and g.alive()
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
