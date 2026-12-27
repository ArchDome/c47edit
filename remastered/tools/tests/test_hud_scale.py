"""Automated headless test: HUD scaling plugin (plugins/c47hud). Loads the built c47hud.asi like the ASI loader
would (before the renderer and level), with Scale=1.5 at 1280x720, and checks:
  - the game's logical resolution (ZSysInterface +0x19/+0x1d) became 853x480 (HUD layout space)
  - the renderer's resolution copy (+0x21/+0x25) stayed 1280x720 (3D view at full resolution)
  - the screenshot is 1280x720
  - hotkeys (posted to the game window): Ctrl+- -> Scale=1.25 in the ini and logical 1024x576;
    Ctrl+= twice -> back to 1.5 (capped at height/480); '-' without Ctrl does nothing
Saves test-results/hud_scale_1.5.png and hud_scale_1.25.png for a look.  exit code 0 = pass
"""
import configparser, os, shutil, struct, sys, time, uuid
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

MUTATE = [("no_plugin", "c47hud")]   # tests/mutate.py (batch 5 proofs: tasks/notes/test-audit-antigravity.md)

def ini_scale(path):
    c = configparser.ConfigParser(); c.read(path); return c.get("HUD", "Scale", fallback="?")

def main():
    asi = os.path.join(C47, "mod", "assets", "plugins", "c47hud.asi")
    d = os.path.join(headless.RUNS, "plug_" + uuid.uuid4().hex[:6]); os.makedirs(d)
    shutil.copy2(asi, os.path.join(d, "c47hud.asi"))
    ini = os.path.join(d, "c47hud.ini")
    open(ini, "w").write("[HUD]\nScale=1.5\n")
    res = os.path.join(TOOLS, "test-results")
    checks = []
    try:
        g = headless.Game("C1_4", cmds=["god 1"], res="1280x720", plugins=[os.path.join(d, "c47hud.asi")])
        def logical(): return struct.unpack("<iiii", g.p.read(g.sysinterface() + 0x19, 16))
        def chord(key):
            g.key_down("ctrl"); time.sleep(0.05); g.press(key); time.sleep(0.05); g.key_up("ctrl"); time.sleep(1.2)
        try:
            time.sleep(1.5)
            w, h, cw, ch = logical()
            img = g.shot(os.path.join(res, "hud_scale_1.5.png"))
            checks.append(("start: logical 853x480, render 1280x720, shot 1280x720", (w, h, cw, ch, img.size),
                           (w, h) == (853, 480) and (cw, ch) == (1280, 720) and img.size == (1280, 720)))
            g.press("minus"); time.sleep(1.2)
            checks.append(("- alone: no change", (ini_scale(ini), logical()[:2]),
                           ini_scale(ini) == "1.5" and logical()[:2] == (853, 480)))
            chord("minus")
            checks.append(("Ctrl+-: 1.25, 1024x576", (ini_scale(ini), logical()[:2]),
                           ini_scale(ini) == "1.25" and logical()[:2] == (1024, 576)))
            g.shot(os.path.join(res, "hud_scale_1.25.png"))
            chord("equals"); chord("equals")
            checks.append(("Ctrl+= x2: capped at 1.50, 853x480", (ini_scale(ini), logical()[:2]),
                           ini_scale(ini) == "1.50" and logical()[:2] == (853, 480)))
        finally:
            g.close()
    finally:
        shutil.rmtree(d, ignore_errors=True)
    for name, got, ok in checks:
        print("%-4s %-55s %s" % ("ok" if ok else "FAIL", name, got))
    ok = len(checks) == 4 and all(c[2] for c in checks)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
