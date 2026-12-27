"""Automated headless test: anisotropic filtering really reaches 16x (c47menu MaxAnisotropy; part of quick_items'
plugin, OpenGL renderer).

The Graphics menu's "Anisotropic filtering" is the ini's Anisotropy (system.dll clamps it to 0..2) and RenderOpenGL
passes that number on as GL_TEXTURE_MAX_ANISOTROPY_EXT - "on" meant 2x. With the plugin, RenderOpenGL's
glTexParameteri import raises any anisotropy above 1 to MaxAnisotropy (16). C1_2 with Anisotropy 2 in the ini: every
texture the level creates gets 16x (c47menu_af records it: the renderer's own setter only runs when the setting is
applied, so the plugin adds the anisotropy where each texture's filter is set), and a screenshot of the street at a low angle is saved
(test-results/anisotropy_*.png) to compare by eye. `--stock`: without the plugin (expected to FAIL).
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

MUTATE = [("ini", "c47menu", "Menu", "MaxAnisotropy", "2")]   # tests/mutate.py (batch 1 proofs: tasks/notes/test-audit-antigravity.md)
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")

def main():
    stock = "--stock" in sys.argv
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[] if stock else [ASI],
                      extra_ini=["Anisotropy 2"], drop_ini=["Anisotropy"])
    ok = False
    try:
        g.advance(3)
        g.shot(os.path.join(TOOLS, "test-results", "anisotropy_%s.png" % ("stock" if stock else "plugin")))
        v = 0 if stock else g.plugin_call(ASI, "c47menu_af")
        used, per_texture = (v >> 16) & 0x7fff, bool(v >> 31)
        print("texture anisotropy set %d, on every new texture %s" % (used, per_texture))
        ok = used == 16 and per_texture
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
