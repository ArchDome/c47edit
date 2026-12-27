"""Clip for the owner (20 to 40 s, game speed, no text): the change of guard at Agent Smith's door, the coin past both men, and 47
sneaking in behind their backs. Runs the test's coin case first and makes no film if that fails.
python tools/re/clip_basement_shift.py   -> tools/test-results/clips/basement_shift.mp4   (two games with sound, C1_4; run it last)"""
import os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, playrec
import test_basement_shift as T
OUT = os.path.join(TOOLS, "test-results", "clips", "basement_shift.mp4"); MAX_MB = 25.0


class Plain(playrec.Recorder):
    def compose(self, img, lines): return img.convert("RGB").resize(self.size)     # only the game's picture
    def finish(self, keep_frames=False):
        self.stop()
        if not self.n: return None
        for crf in ("20", "24", "28", "32"):
            r = subprocess.run([playrec.FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-framerate", str(self.fps), "-i", os.path.join(self.frames_dir, "%06d.jpg"),
                                "-c:v", "libx264", "-crf", crf, "-pix_fmt", "yuv420p", "-movflags", "+faststart", self.out], capture_output=True, text=True)
            if r.returncode: print("ffmpeg failed, frames kept in %s: %s" % (self.frames_dir, r.stderr[-300:])); return None
            if os.path.getsize(self.out) < MAX_MB * 1e6: break
        else: print("still over %g MB" % MAX_MB); return None
        shutil.rmtree(self.frames_dir, ignore_errors=True); print("%s  %.0f s, %.1f MB" % (self.out, self.n / self.fps, os.path.getsize(self.out) / 1e6)); return self.out


def main():
    if subprocess.run([sys.executable, os.path.join(TOOLS, "tests", "test_basement_shift.py"), "coin", "--sound"]).returncode: print("the test failed: no clip"); sys.exit(1)
    os.makedirs(os.path.dirname(OUT), exist_ok=True); T.plugin(); turn = os.path.join(T.PLUG, "c47turn.asi"); rec = out = None; ok = False
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, timeout=240, sound=True, cmds=["god 1"], plugins=[T.ASI] + ([turn] if os.path.exists(turn) else []))
    try:
        g.advance(3.0); b = T.Basement(g); phase = b.phase
        def start(want, secs):                       # the camera runs from the moment the new man sets off
            nonlocal rec
            if want == 4 and rec: g.advance(5.0); rec.stop()      # the door is shut: 5 s more, the rest is not filmed
            r = phase(want, secs)
            if want == 1 and r and rec is None: rec = Plain(g, OUT, every=2, size=(960, 540))
            return r
        b.phase = start; res = T.case_door(b, "coin"); ok = all(res.values()); print(res)
    finally:
        if rec: out = rec.finish()
        g.close()
    if out and not ok: os.remove(out); print("not the wanted scene: clip removed")
    sys.exit(0 if out and ok else 1)


if __name__ == "__main__": main()
