"""Clip for the owner (about 25 s, game speed, no captions): blood on the wall behind a man who is shot (c47menu wall_blood.rs).
Runs tests/test_wall_blood.py near first and makes no clip unless it passes. C1_2: the door guard is shot with the silenced
Beretta; then he is out of the way and the view stays on the wall, then a look at it from closer.
python tools/re/clip_wall_blood.py [size percent]   -> tools/test-results/clips/wall_blood.mp4   (two games; last of all)"""
import os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import numpy as np
import playrec
from playrec import Recorder
OUT = os.path.join(TOOLS, "test-results", "clips", "wall_blood.mp4"); LIMIT = 25e6

class Plain(Recorder):
    def compose(self, img, lines): return img.convert("RGB").resize(self.size)     # only the game's picture
    def finish(self, keep_frames=False):
        self.stop()
        if not self.n: return None
        for crf in ("20", "26", "32"):                                             # smaller until it is under 25 MB
            r = subprocess.run([playrec.FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-framerate", str(self.fps), "-i",
                                os.path.join(self.frames_dir, "%06d.jpg"), "-c:v", "libx264", "-crf", crf, "-pix_fmt", "yuv420p",
                                "-movflags", "+faststart", self.out], capture_output=True, text=True)
            if r.returncode: print("ffmpeg failed, frames kept in %s: %s" % (self.frames_dir, r.stderr[-300:])); return None
            if os.path.getsize(self.out) < LIMIT: break
        else: print("still over 25 MB"); return None
        shutil.rmtree(self.frames_dir, ignore_errors=True)
        print("%s  %.0f s, %.1f MB, %d frames missed" % (self.out, self.n / self.fps, os.path.getsize(self.out) / 1e6, self.fails)); return self.out

def main():
    size = int(sys.argv[1]) if len(sys.argv) > 1 else 100
    if subprocess.run([sys.executable, os.path.join(TOOLS, "tests", "test_wall_blood.py"), "near"]).returncode:
        print("the test did not pass: no clip"); sys.exit(1)
    import test_wall_blood as W, test_lure as L
    os.makedirs(os.path.dirname(OUT), exist_ok=True); os.environ["LURE_DY"] = "0"
    path, rel = W.build_level(*W.NEAR); r = W.Rig("clip", {"Max": 96, "Size": size}, rel.replace("\\", "/"), res="1280x720"); g = r.g; rec = out = None
    try:
        man, fire = L.aim(g)
        rec = Plain(g, OUT, every=1, size=(1280, 720)); g.advance(1.5)             # 30 game frames a second, all of them
        for _ in range(3): fire(); g.advance(1.2)
        g.advance(2.0); rec.on = False
        W.put_char(g, man, np.array(g.char_pos(man)) + [0, 0, -3000.0]); g.advance(0.3); rec.on = True
        g.advance(4.0); g.hold("forward", 1.0); g.advance(4.0)
        for dx, n in ((3, 30), (-3, 60), (3, 30)):                                 # a slow look round the wall
            for _ in range(n): g.turn(dx, 0); g.step(1)
            g.advance(1.0)
        print("counters", r.dbg())
        good = r.dbg()[8] >= 1
    finally:
        if rec: out = rec.finish()
        g.close()
    sys.exit(0 if out and good else 1)

if __name__ == "__main__":
    main()
