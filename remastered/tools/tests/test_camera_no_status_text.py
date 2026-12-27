"""Automated headless test: the camera keys show NO status text (owner, playtest 015: "remove the camera status text"
that popped up on F3 and the zoom / distance key). c47menu camera.rs: F2 (view mode), F3 (unlock), V (distance) still
work but no longer call toast(). c47menu_toast(0) returns the frames the message overlay has drawn a message on.

C1_4 (god, invisible): F3, F3, V, V, V, F2, F2, F2 -> no message frames, while the keys still change the camera
(c47menu_cam: [0] unlock mode, [2] distance index, [9] view mode). Positive control: c47menu_toast(7) afterwards
must draw (the overlay works in this run).   `--stock` = without the plugin (expected FAIL).   exit 0 = pass
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

MUTATE = [("no_plugin", "c47menu")]   # tests/mutate.py (batch 1 proofs: tasks/notes/test-audit-antigravity.md)
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
RUN_ALONE = True
headless.Game.KEYS.update({"f2": (0x71, 0x3C), "f3": (0x72, 0x3D), "v": (0x56, 0x2F)})

def main():
    stock = "--stock" in sys.argv
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[] if stock else [ASI])
    ok = False
    try:
        g.advance(1.5)
        if stock or ASI not in g.plugin_handles: print("FAIL (no c47menu)"); sys.exit(1)
        k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
        cam = g.remote.call(k, (g.plugin_handles[ASI], g.remote.alloc(b"c47menu_cam\0")))
        def cams(): return (g.p.u32(cam), g.p.u32(cam + 8), g.p.u32(cam + 36) & 0xff)
        def frames(i=0): return g.plugin_call(ASI, "c47menu_toast", (i,))
        f0 = frames(); c0 = cams(); seen = {c0}
        for key in ("f3", "f3", "v", "v", "v", "f2", "f2", "f2"):
            g.press(key); g.advance(0.5); seen.add(cams())
        f1 = frames()
        print("camera (unlock, distance, mode) seen: %s" % sorted(seen))
        print("message frames during the camera keys: %d" % (f1 - f0))
        frames(7); g.advance(0.5); f2 = frames()
        print("positive control (toast 7): %d message frames" % (f2 - f1))
        ok = g.alive() and f1 == f0 and f2 > f1 and len(seen) >= 4
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
