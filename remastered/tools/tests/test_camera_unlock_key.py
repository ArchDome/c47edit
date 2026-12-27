"""Automated headless test: F3 unlocks the camera to orbit around 47 and back (owner's ideas inbox 2026-12-03; c47menu camera.rs
CAM_FREE_KEY, ini [Menu] CameraUnlockKey, default 0x72). The plugin's c47menu_cam[0] (read by c47turn) is the mode: 0 classic
(locked behind 47), 1 unlocked. F3 -> 1, F3 -> 0; the other camera keys are untouched (F2 still cycles the view mode).
`--stock` = without the plugin (expected FAIL).   exit 0 = pass
"""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

MUTATE = [("ini", "c47menu", "Menu", "CameraUnlockKey", "0")]   # tests/mutate.py (batch 1 proofs: tasks/notes/test-audit-antigravity.md)
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
RUN_ALONE = True
headless.Game.KEYS.update({"f3": (0x72, 0x3D)})

def main():
    stock = "--stock" in sys.argv
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[] if stock else [ASI])
    ok = False
    def mode():
        k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
        cam = g.remote.call(k, (g.plugin_handles[ASI], g.remote.alloc(b"c47menu_cam\0")))
        return g.p.u32(cam)
    try:
        g.advance(1.5)
        if stock or ASI not in g.plugin_handles: print("FAIL (no c47menu)"); sys.exit(1)
        m0 = mode(); g.press("f3"); g.advance(0.5); m1 = mode(); g.press("f3"); g.advance(0.5); m2 = mode()
        print("camera mode: start %d, after F3 %d, after F3 again %d" % (m0, m1, m2))
        ok = (m0, m1, m2) == (0, 1, 0)
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
