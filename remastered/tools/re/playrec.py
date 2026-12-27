"""Video of a headless play-through from the game's own frames, with a caption strip saying what the bot does and why.

Recorder(g, out_mp4, every=2, info=callable) wraps g.step (lockstep): after every `every` game frames it grabs the frame
(headless Game._locked_shot: the in-game glReadPixels on the hidden desktop; frames run with dt = 0 meanwhile, so game
time does not move - tasks memory: a grab makes one lockstep step ~87 ms of WALL time, never measure motion across it),
adds a caption strip from info() (a list of text lines) and saves it as a numbered JPEG. finish() encodes the JPEGs to
an MP4 with an ffmpeg already on the machine (Krita's, read-only use; libopenh264, 2000 kb/s, yuv420p) and deletes them.
At the default lockstep dt 1/30 s, every = 2 gives 15 frames per second of GAME time: the video plays at game speed.
Frames are written to disk as they come, so a crashed or failed run still leaves a video (finish() in a finally).
Game imagery stays local: write only under a git-ignored test-results folder.
"""
import os, shutil, subprocess, time
from PIL import Image, ImageDraw, ImageFont

FFMPEG = shutil.which("ffmpeg") or next((p for p in (r"C:\Program Files\Krita (x64)\bin\ffmpeg.exe",) if os.path.exists(p)), None)
STRIP = 92                      # caption strip height (px) under the 640x480 game frame


def _font(n, bold=False):
    for f in (("arialbd.ttf" if bold else "arial.ttf"), "DejaVuSans.ttf"):
        try: return ImageFont.truetype(f, n)
        except OSError: pass
    return ImageFont.load_default()


class Recorder:
    def __init__(self, g, out_mp4, every=2, info=None, fps=None, size=(640, 480)):
        self.g = g; self.out = out_mp4; self.every = max(1, int(every)); self.info = info or (lambda: [])
        self.frames_dir = out_mp4 + ".frames"; os.makedirs(self.frames_dir, exist_ok=True)
        for f in os.listdir(self.frames_dir): os.remove(os.path.join(self.frames_dir, f))
        dt = 1.0 / 30
        try:
            import struct; dt = struct.unpack("<d", g.p.read(g._vdt, 8))[0] or dt
        except Exception: pass
        self.fps = fps or round(1.0 / (dt * self.every), 3)
        self.size = size; self.n = 0; self.count = 0; self.on = True; self.grab_secs = 0.0; self.fails = 0
        self.f1 = _font(17, True); self.f2 = _font(15)
        self._orig = g.step
        g.step = self._step                              # instance attribute: wraps every step / advance / hold / press

    def _step(self, frames=1, timeout=60):
        left = max(1, int(frames))
        while left > 0:
            k = min(left, self.every - (self.count % self.every)) if self.on else left
            self._orig(k, timeout); left -= k; self.count += k
            if self.on and self.count % self.every == 0: self.grab()

    def grab(self, hold=1):
        """One video frame now (hold = write it this many times: a still, e.g. a title card)."""
        t0 = time.time()
        try:
            img = self.g._locked_shot(None)
        except Exception as e:
            self.fails += 1
            if self.fails in (1, 10, 100): print("playrec: grab failed (%s; %d so far)" % (e, self.fails), flush=True)
            return
        try: lines = list(self.info())
        except Exception as e: lines = ["(caption error: %s)" % e]
        self.write(self.compose(img, lines), hold)
        self.grab_secs += time.time() - t0

    def compose(self, img, lines):
        w, h = self.size
        if img.size != (w, h): img = img.resize((w, h))
        out = Image.new("RGB", (w, h + STRIP), (12, 12, 12)); out.paste(img, (0, 0))
        d = ImageDraw.Draw(out); y = h + 4
        for i, line in enumerate(lines[:5]):
            d.text((8, y), str(line)[:96], fill=(255, 235, 140) if i == 0 else (225, 225, 225), font=self.f1 if i == 0 else self.f2)
            y += 21 if i == 0 else 17
        return out

    def card(self, lines, secs=2.0):
        """A title / result card (black frame, centred text) of `secs` video seconds."""
        w, h = self.size; im = Image.new("RGB", (w, h + STRIP), (0, 0, 0)); d = ImageDraw.Draw(im)
        y = (h + STRIP) // 2 - 16 * len(lines)
        for i, line in enumerate(lines):
            d.text((w // 2, y), line, fill=(255, 255, 255) if i == 0 else (200, 200, 160), font=_font(26 if i == 0 else 18, i == 0), anchor="mm")
            y += 40 if i == 0 else 28
        self.write(im, int(secs * self.fps))

    def write(self, im, hold=1):
        for _ in range(max(1, hold)):
            self.n += 1; im.save(os.path.join(self.frames_dir, "%06d.jpg" % self.n), quality=88)

    def stop(self):
        self.g.step = self._orig

    def finish(self, keep_frames=False):
        """Encode the frames to self.out (MP4). Returns the path or None."""
        self.stop()
        if self.n == 0: return None
        if not FFMPEG: print("playrec: no ffmpeg; frames kept in %s" % self.frames_dir); return None
        r = subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-framerate", str(self.fps),
                            "-i", os.path.join(self.frames_dir, "%06d.jpg"), "-c:v", "libopenh264", "-b:v", "2000k",
                            "-pix_fmt", "yuv420p", "-movflags", "+faststart", self.out], capture_output=True, text=True)
        if r.returncode != 0 or not os.path.exists(self.out):
            print("playrec: ffmpeg failed (%s); frames kept in %s" % (r.stderr.strip()[-300:], self.frames_dir)); return None
        if not keep_frames: shutil.rmtree(self.frames_dir, ignore_errors=True)
        print("playrec: %s  %d frames, %.0f s at %.1f fps, %.1f MB (grabs took %.0f s wall)" % (
            self.out, self.n, self.n / self.fps, self.fps, os.path.getsize(self.out) / 1e6, self.grab_secs), flush=True)
        return self.out


def encode_leftovers(folder, fps=15.0):
    """Frames of runs that were killed before finish() (a timeout): encode each <name>.mp4.frames to <name>.mp4."""
    for d in sorted(os.listdir(folder)):
        if not d.endswith(".mp4.frames"): continue
        src = os.path.join(folder, d); out = src[:-len(".frames")]
        if not os.listdir(src): shutil.rmtree(src, ignore_errors=True); continue
        r = subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-framerate", str(fps), "-i",
                            os.path.join(src, "%06d.jpg"), "-c:v", "libopenh264", "-b:v", "2000k", "-pix_fmt", "yuv420p",
                            "-movflags", "+faststart", out], capture_output=True, text=True)
        if r.returncode == 0 and os.path.exists(out): shutil.rmtree(src, ignore_errors=True); print("encoded", out)
        else: print("failed", src, r.stderr[-200:])


if __name__ == "__main__":
    # python re/playrec.py --encode FOLDER   (only this; anything else prints this line)
    import sys
    if len(sys.argv) == 3 and sys.argv[1] == "--encode": encode_leftovers(sys.argv[2])
    else: print("python re/playrec.py --encode FOLDER")
