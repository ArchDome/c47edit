"""Automated headless test: HUD scaling plugin (plugins/c47hud). Loads the built c47hud.asi like the ASI loader
would (before the renderer and level), with Scale=1.5 at 1280x720, and checks:
  - the game's logical resolution (ZSysInterface +0x19/+0x1d) became 853x480 (HUD layout space)
  - the renderer's resolution copy (+0x21/+0x25) stayed 1280x720 (3D view at full resolution)
  - the screenshot is 1280x720
Saves test-results/hud_scale_1.5.png for a look.  exit code 0 = pass
"""
import os, shutil, struct, sys, time, uuid
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

def main():
    asi = os.path.join(C47, "mod", "assets", "plugins", "c47hud.asi")
    d = os.path.join(headless.RUNS, "plug_" + uuid.uuid4().hex[:6]); os.makedirs(d)
    shutil.copy2(asi, os.path.join(d, "c47hud.asi"))
    open(os.path.join(d, "c47hud.ini"), "w").write("[HUD]\nScale=1.5\n")
    ok = False
    try:
        g = headless.Game("C1_4", cmds=["god 1"], res="1280x720", plugins=[os.path.join(d, "c47hud.asi")])
        try:
            time.sleep(1.5)
            w, h, cw, ch = struct.unpack("<iiii", g.p.read(g.sysinterface() + 0x19, 16))
            img = g.shot(os.path.join(TOOLS, "test-results", "hud_scale_1.5.png"))
        finally:
            g.close()
        print("logical %dx%d, render %dx%d, screenshot %dx%d" % (w, h, cw, ch, img.width, img.height))
        ok = (w, h) == (853, 480) and (cw, ch) == (1280, 720) and img.size == (1280, 720)
        print("PASS" if ok else "FAIL")
    finally:
        shutil.rmtree(d, ignore_errors=True)
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
