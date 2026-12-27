"""A clip for the owner's tablet: 47 goes over C1_4's rocks under Lee Hong's mansion (H.264 mp4, 1280x720, game speed, only the game's
own picture: no caption, no readout; game pictures stay local).

  C47_ALONE=0 C47_LOW_PRIO=1 C47_REMOTE=0 python re/clip_garden_route.py [right | drain | right4]     (from tools/; one hidden game)
  python re/clip_garden_route.py --selftest      the encoder alone, on made-up pictures; no game

It is the drive of tests/test_garden_route.py with the walk, run, mouse and jump keys, recorded from the last steps on the sand to
the end; the camera turns slower than in the test. Guards do not see him ("invisible"). The way there and any wait for the dock
guard's round are cut. Writes test-results/clips/garden_route_<route>.mp4 and ..._sheet.jpg (look at it before sending).
Exit 0 = he got there, every picture was taken, and the file is under 25 MB (the tablet takes 30).
"""
import os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
for p in (TOOLS, HERE, os.path.join(TOOLS, "tests")): sys.path.insert(0, p)
import playrec
from PIL import Image, ImageDraw

OUT = os.path.join(TOOLS, "test-results", "clips"); SIZE = (1280, 720); MAX_MB = 25.0

class Film(playrec.Recorder):
    """playrec's Recorder without the caption strip, encoded with libx264 (the ffmpeg first on this PC's PATH has no libopenh264)."""
    def compose(self, img, lines): return img.convert("RGB") if img.size == self.size else img.convert("RGB").resize(self.size)
    def sheet(self, path, cols=5, rows=6):
        """Pictures spread evenly over the clip, to judge it without playing it."""
        w, h = 320, 180; im = Image.new("RGB", (w * cols, h * rows)); k = cols * rows
        for i in range(k):
            f = Image.open(os.path.join(self.frames_dir, "%06d.jpg" % (1 + i * (self.n - 1) // (k - 1)))); im.paste(f.resize((w, h)), (i % cols * w, i // cols * h))
        im.save(path, quality=88)
    def finish(self, keep_frames=False):
        self.stop()
        if not self.n or not playrec.FFMPEG: print("no pictures or no ffmpeg (%d pictures in %s)" % (self.n, self.frames_dir)); return None
        self.sheet(os.path.splitext(self.out)[0] + "_sheet.jpg"); secs = self.n / self.fps
        kbit = int(min(6000, (MAX_MB - 4) * 8000 / secs))      # the bit rate's cap follows from the length
        r = subprocess.run([playrec.FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-framerate", "%g" % self.fps, "-i",
                            os.path.join(self.frames_dir, "%06d.jpg"), "-vf", "scale=out_range=tv,format=yuv420p", "-color_range", "tv",
                            "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-maxrate", "%dk" % kbit, "-bufsize", "%dk" % kbit,
                            "-movflags", "+faststart", self.out], capture_output=True, text=True)
        if r.returncode or not os.path.exists(self.out): print("ffmpeg failed, pictures kept in %s: %s" % (self.frames_dir, r.stderr[-300:])); return None
        mb = os.path.getsize(self.out) / 1e6; print("%s  %.0f s, %.1f MB, %d pictures missed" % (self.out, secs, mb, self.fails), flush=True)
        if mb >= MAX_MB: print("too big for the tablet, pictures kept in %s" % self.frames_dir); return None
        if not keep_frames: shutil.rmtree(self.frames_dir, ignore_errors=True)
        return self.out

QUIET = 0.003                                             # -50 dB: nobody in the room hears it; the recording is made that much louder again

def quiet(pid, level=QUIET, mute=False):
    """The sound sessions of exactly this process to `level`, then un-muted (or muted first, then to `level`). -> how many"""
    import concurrent.futures                                # (a thread of its own: procloop's comtypes has set this one's COM mode)
    with concurrent.futures.ThreadPoolExecutor(1) as ex: return ex.submit(_quiet, pid, level, mute).result()

def _quiet(pid, level, mute):
    import ctypes, ctypes.wintypes, muteaudio as M
    n = 0
    with M._Com():
        for p, vol in M._sessions(pid):
            try:
                if p != pid: continue
                volume = lambda: M._check(M._fn(vol, 3, ctypes.c_float, ctypes.c_void_p)(vol, level, None), "SetMasterVolume")
                if not mute: volume()
                M._check(M._fn(vol, 5, ctypes.wintypes.BOOL, ctypes.c_void_p)(vol, mute, None), "SetMute")
                if mute: volume()
                n += 1
            finally: M._release(vol)
    return n

def follow(pcm, where, n, rate):
    """n samples of `pcm` played so that sample t of the result is what was heard at where(t): overlapping grains of 50 ms, each moved by up
    to 8 ms to where it best continues the one before (WSOLA), so the pitch stays and nothing flutters."""
    import numpy as np
    G = int(0.05 * rate) // 2 * 2; H = G // 2; S = int(0.008 * rate); w = np.hanning(G + 1)[:G, None]; out = np.zeros((n + 2 * G, 2)); pad = np.concatenate([np.zeros((G, 2), pcm.dtype), pcm, np.zeros((2 * G + S, 2), pcm.dtype)]); mono = pad.sum(1); last = None
    for k in range(0, n + H, H):
        a = int(np.clip(where(k) - H + G, S, len(pcm) + G - 1))
        if last is not None:
            want = mono[last + H:last + H + G:4]                # what would come next without a jump
            if len(want) == G // 4 and abs(last + H - a) > 24:
                a = min(range(a - S, a + S + 1, 8), key=lambda x: float(((mono[x:x + G:4] - want) ** 2).sum()) if x + G <= len(mono) else 1e30)
            elif abs(last + H - a) <= 24: a = last + H
        g = pad[a:a + G]; out[k:k + len(g)] += g * w[:len(g)]; last = a
    return out[H:H + n]

class LiveFilm(Film):
    """A Film with the game's own sound: the game runs at normal speed (a step takes as long as it shows), pictures are packed in
    another thread, the sound of this one process is recorded beside it (procloop), turned down to QUIET for the room."""
    def __init__(self, g, out, **kw):
        import procloop, queue, struct, threading, muteaudio
        super().__init__(g, out, **kw); self.dt = struct.unpack("<d", g.p.read(g._vdt, 8))[0]; self.marks = []; self.late = 0.0; self.due = 0.0; self.shape = None; self.q = queue.Queue(120)
        for _ in range(40):                                    # the session is there with the first sound
            if quiet(g.pid): break
            g.step(3)
        else: raise RuntimeError("the game has no sound session (DSOAL in the install?)")
        muteaudio.hold(g.pid); quiet(g.pid); self.loop = procloop.ProcLoop(g.pid, unmute=False).start()
        self.th = threading.Thread(target=self._pack, daemon=True); self.th.start()
    def _ask(self):
        """The next frame the game draws anyway is kept (headless's SwapBuffers hook); a grab as in Film costs one more frame each."""
        if not self.shape: self.shape = self.g._locked_shot(None).size       # (the first one the usual way: it sets the hook and its buffer up)
        self.g.p.write(self.g._glcap[0], (1).to_bytes(4, "little"))
    def _take(self):
        import time
        t = time.time()
        while self.g.p.u32(self.g._glcap[0]) != 0:
            if time.time() - t > 5: return None
            time.sleep(0.0005)
        return self.g.p.read(self.g._glbuf, self.shape[0] * self.shape[1] * 4)
    def _pack(self):
        while True:
            x = self.q.get()
            if x is None: return
            self.compose(Image.frombuffer("RGBA", self.shape, x[1], "raw", "BGRA", 0, -1).convert("RGB"), []).save(os.path.join(self.frames_dir, "%06d.jpg" % x[0]), quality=90)
    def _step(self, frames=1, timeout=60):
        import time
        for _ in range(max(1, int(frames)) if self.on else 0):
            now = time.time()
            if now - self.due > 0.25: self.late += min(now - self.due, 9.0) if self.marks and self.marks[-1][0] == self.count else 0.0; self.due = now
            want = (self.count + 1) % self.every == 0
            if want: self._ask()
            self._orig(1, timeout); self.count += 1; self.due += self.dt
            if want:
                at = time.time(); raw = self._take()
                if raw is None: self.fails += 1
                else: self.n += 1; self.marks.append((self.count, at)); self.q.put((self.n, raw))
            time.sleep(max(0.0, self.due - time.time()))
        if not self.on: self._orig(frames, timeout); self.count += max(1, int(frames))
    def sound(self, path):
        """The recording laid along the pictures: stretches without a break, short fades between. While the PC was too slow for the game's
        speed, the recording is longer than the pictures: follow() squeezes it without touching the pitch."""
        import numpy as np, procloop
        R = procloop.RATE; pcm = self.pcm / QUIET; m = np.array(self.marks); np.savez(path + ".npz", pcm=self.pcm, marks=m, t0=self.loop.t0, fps=self.fps, every=self.every); out = []; i = 0
        while i < len(m):
            j = i
            while j + 1 < len(m) and m[j + 1][0] - m[j][0] == self.every: j += 1
            n = int(round((j - i + 1) / self.fps * R)); pic = np.arange(j - i + 2) / self.fps * R; at = (np.r_[m[i:j + 1, 1], m[j, 1] + 1 / self.fps] - self.loop.t0) * R
            y = follow(pcm, lambda t: np.interp(t, pic, at), n, R); e = min(int(0.05 * R), n // 2); ramp = np.linspace(0, 1, e)[:, None]; y[:e] *= ramp; y[n - e:] *= ramp[::-1]; out.append(y); i = j + 1
        y = np.concatenate(out); peak = float(np.abs(y).max()); wall = float(np.minimum(np.diff(m[:, 1]), 0.5)[np.diff(m[:, 0]) == self.every].sum()); show = len(m) / self.fps
        print("  sound: %d stretches, peak %.2f, the game ran at %.0f %% of its speed" % (len(out), peak, 100 * show / max(wall, 1e-6)), flush=True)
        procloop.write_wav(path, (y * min(0.7 / max(peak, 1e-6), 12.0)).astype(np.float32)); return peak > 0.01      # (as loud as a clip should be)
    def finish(self, keep_frames=False):
        import muteaudio
        self.pcm = self.loop.stop(); self.q.put(None); self.th.join()
        try: quiet(self.g.pid, 1.0, mute=True)
        finally: muteaudio.hold(self.g.pid, False)
        out = super().finish(True)
        if not out: return None
        wav = out + ".wav"; ok = self.sound(wav); tmp = out + ".tmp.mp4"
        r = subprocess.run([playrec.FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-i", out, "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", tmp], capture_output=True, text=True)
        if r.returncode or not ok: print("the sound is missing: %s" % r.stderr[-300:]); return None
        os.replace(tmp, out); os.remove(wav); os.remove(wav + ".npz"); shutil.rmtree(self.frames_dir, ignore_errors=True); return out

def dsoal(on):
    """DSOAL in this worktree's install for a run with sound to be recorded (the system's dsound plays nothing on a hidden desktop)."""
    import headless
    sys.path.insert(0, os.path.join(TOOLS, "installer")); import c47rr_install as I
    class Sw:
        def on(self, k): return True
    I.DATA = os.path.join(os.path.dirname(TOOLS), "mod"); I.eax_reverb(headless.GAME, Sw() if on else None, uninstall=not on)

def film(name, live=False):
    """What drive() calls with its game: a recorder that is not running yet."""
    def make(g):
        os.makedirs(OUT, exist_ok=True); rec = (LiveFilm if live else Film)(g, os.path.join(OUT, "garden_route_%s.mp4" % name), every=1, fps=30, size=SIZE); rec.on = False; return rec
    return make

def selftest():
    """100 s of noise over a moving picture (far harder to pack than the game): the file must still fit."""
    import numpy as np
    class NoGame:
        def step(self, frames=1, timeout=60): pass
        def _locked_shot(self, path):
            self.k = getattr(self, "k", 0) + 1; im = Image.fromarray(rnd.integers(0, 256, (90, 160, 3), "uint8")).resize((800, 600))
            ImageDraw.Draw(im).rectangle((self.k % 700, 200, self.k % 700 + 90, 400), fill=(200, 60, 40)); return im
    rnd = np.random.default_rng(1); g = NoGame(); rec = film("selftest")(g); g.step(50); assert rec.n == 0, "records while off"
    rec.on = True
    for _ in range(300): g.step(10)
    assert rec.n == 3000 and rec.fails == 0, (rec.n, rec.fails)
    out = rec.finish(); assert out and not os.path.exists(rec.frames_dir) and "step" in NoGame.__dict__ and g.step == rec._orig
    q = subprocess.run([os.path.join(os.path.dirname(playrec.FFMPEG), "ffprobe"), "-v", "error", "-show_entries", "stream=codec_name,pix_fmt,width,height,nb_frames,avg_frame_rate",
                        "-of", "csv=p=0", out], capture_output=True, text=True); print("ffprobe:", q.stdout.strip() or q.stderr.strip())
    ok = q.stdout.strip().split(",") == ["h264", "1280", "720", "yuv420p", "30/1", "3000"]
    for f in (out, os.path.splitext(out)[0] + "_sheet.jpg"): os.remove(f)
    return ok

def main():
    if "--selftest" in sys.argv: ok = selftest()
    else:
        name = ([a for a in sys.argv[1:] if a in ("right", "drain", "right4")] or ["right"])[0]
        import test_garden_route as T
        res = T.drive(name, film(name)); ok = bool(res) and all(res.values())
        for k, v in res.items(): print("  %-62s %s" % (k, "ok" if v else "FAIL"))
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__": main()
