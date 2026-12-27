"""A clip for the owner's tablet: 47 opens Lei Ling's gate from the street, crosses the yard, climbs the fire ladder and goes over the
roof (H.264 mp4, 1280x720, game speed, only the game's own picture: no caption, no readout; game pictures stay local).

  python re/clip_lei_gate.py              runs tests/test_lei_gate.py data + way first (one hidden game), films (a second one) only if it passes
  python re/clip_lei_gate.py --film-only  when the test has just passed
  python re/clip_lei_gate.py --sneak      no test first: the gate, past the backyard guard (he can see 47), up, over the roof, down the other side -> lei_sneak.mp4 (95 s; with our plugin)

The film is the test's own drive with real keys; the guard does not see him ("invisible"). Writes test-results/clips/lei_gate.mp4 and
..._sheet.jpg (look at it before sending). Exit 0 = he got there, no picture missed, under 25 MB (the tablet takes 30)."""
import os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
for p in (TOOLS, HERE, os.path.join(TOOLS, "tests")): sys.path.insert(0, p)
import playrec
from PIL import Image

OUT = os.path.join(TOOLS, "test-results", "clips", "lei_gate.mp4"); SIZE = (1280, 720); MAX_MB = 25.0

class Film(playrec.Recorder):
    """playrec's Recorder without the caption strip, encoded with libx264 (as clip_fp_guns.py / clip_garden_route.py)."""
    def compose(self, img, lines): return img.convert("RGB").resize(self.size) if img.size != self.size else img.convert("RGB")
    def sheet(self, path, cols=5, rows=6):
        w, h = 320, 180; im = Image.new("RGB", (w * cols, h * rows)); k = cols * rows
        for i in range(k):
            with Image.open(os.path.join(self.frames_dir, "%06d.jpg" % (1 + i * (self.n - 1) // (k - 1)))) as f: im.paste(f.resize((w, h)), (i % cols * w, i // cols * h))
        im.save(path, quality=88)
    def finish(self, keep_frames=False):
        self.stop()
        if not self.n or not playrec.FFMPEG: print("no pictures or no ffmpeg"); return None
        self.sheet(os.path.splitext(self.out)[0] + "_sheet.jpg"); secs = self.n / self.fps; kbit = int(min(6000, (MAX_MB - 4) * 8000 / secs))
        r = subprocess.run([playrec.FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-framerate", "%g" % self.fps, "-i", os.path.join(self.frames_dir, "%06d.jpg"),
                            "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-maxrate", "%dk" % kbit, "-bufsize", "%dk" % kbit, "-pix_fmt", "yuv420p",
                            "-movflags", "+faststart", self.out], capture_output=True, text=True)
        if r.returncode or not os.path.exists(self.out): print("ffmpeg failed, pictures kept in %s: %s" % (self.frames_dir, r.stderr[-300:])); return None
        mb = os.path.getsize(self.out) / 1e6; print("%s  %.0f s, %.1f MB, %d pictures missed" % (self.out, secs, mb, self.fails), flush=True)
        if mb >= MAX_MB: print("too big for the tablet, pictures kept in %s" % self.frames_dir); return None
        if not keep_frames: shutil.rmtree(self.frames_dir, ignore_errors=True)
        return self.out

def main():
    if "--film-only" not in sys.argv and "--sneak" not in sys.argv:
        r = subprocess.run([sys.executable, os.path.join(TOOLS, "tests", "test_lei_gate.py"), "data", "way"], cwd=TOOLS)
        if r.returncode: print("FAIL: the test does not pass, nothing filmed"); sys.exit(1)
    import test_lei_gate as T
    os.makedirs(os.path.dirname(OUT), exist_ok=True); out = OUT.replace("lei_gate", "lei_sneak") if "--sneak" in sys.argv else OUT
    res = (T.sneak if "--sneak" in sys.argv else T.way)(lambda g: Film(g, out, every=1, fps=30, size=SIZE)); ok = bool(res) and all(res.values())
    for k, v in res.items(): print("  %-60s %s" % (k, "ok" if v else "FAIL"))
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__": main()
