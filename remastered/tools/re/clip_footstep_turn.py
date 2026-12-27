"""Gameplay clip for the owner's iPad: footsteps turn a guard round (feature `footstep_turn`, tasks/notes/footstep-turn.md).

python tools/re/clip_footstep_turn.py      -> tools/test-results/clips/footstep_turn.mp4 (git-ignored; game imagery stays local)
       ... --encode-test                   -> only the encoder, on made-up frames, no game (clips/encode_test.mp4, deleted again)

C1_4, Lee Hong's lobby, the owner's sneak (test_footstep_turn.Rig, owner=True), the mod's far camera, 47 moved with the real keys:
  1. he walks up behind a guard: the guard turns and faces him
  2. the same way sneaking, up to about 1 m, and he stays there: the guard does nothing
Picture only, no text, no sound; 30 frames a second of game time = normal speed; H.264, yuv420p, faststart, 20-40 s, under
25 MB. Part 2 is recorded first (after part 1 the guard fights) and put second in the clip. The others in the lobby are put
upstairs, 47 has god 1. If a part does not show what it should, there is no clip: exit 1.
"""
import os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path[:0] = [HERE, TOOLS, os.path.join(TOOLS, "tests")]
import playrec

OUT = os.path.join(TOOLS, "test-results", "clips", "footstep_turn.mp4")
SIZE, FPS, MAX_MB = (1024, 768), 30, 25
STARTS = (480, 400, 330, 260)                            # cm behind him: the first with free floor up to him
SNEAK_SECS = 14.0                                        # length of part 2 (47 waits at his back)

class Clip(playrec.Recorder):
    """the game's picture alone (no caption strip); parts can be recorded in another order than they are shown"""
    def __init__(self, g, out):
        super().__init__(g, out, every=1, fps=FPS, size=SIZE); self.on = False; self.parts = {}; self.now = None
    def compose(self, img, lines): return img.convert("RGB").resize(self.size) if img.size != self.size else img.convert("RGB")
    def part(self, name):
        for f in self.parts.get(name, []): os.remove(f)
        self.parts[name] = []; self.now = name; self.on = True
    def write(self, im, hold=1):
        t = self.parts[self.now]
        for _ in range(max(1, hold)):
            f = os.path.join(self.frames_dir, "%s_%06d.jpg" % (self.now, len(t))); im.save(f, quality=93); t.append(f)
    def secs(self, name=None): return sum(len(v) for k, v in self.parts.items() if name in (None, k)) / self.fps
    def join(self, order):
        """The parts in this order -> self.out. libx264, not playrec's libopenh264: the first ffmpeg on this PC's PATH has none."""
        self.stop(); n = 0
        for name in order:
            for f in self.parts[name]: n += 1; os.replace(f, os.path.join(self.frames_dir, "%06d.jpg" % n))
        r = subprocess.run([playrec.FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-framerate", str(self.fps), "-i",
                            os.path.join(self.frames_dir, "%06d.jpg"), "-c:v", "libx264", "-crf", "20", "-maxrate", "4500k", "-bufsize", "9000k",
                            "-vf", "scale=in_range=full:out_range=tv,format=yuv420p", "-color_range", "tv",   # (JPEGs are full range: else yuvj420p)
                            "-movflags", "+faststart", self.out], capture_output=True, text=True)
        mb = os.path.getsize(self.out) / 1e6 if os.path.exists(self.out) else 0.0
        if r.returncode or not mb: print("ffmpeg failed: " + r.stderr[-300:]); return False
        print("%s  %.1f s, %.1f MB" % (self.out, n / self.fps, mb)); return mb < MAX_MB

def encode_test():
    """40 s of noisy moving pictures in two parts, recorded in the wrong order"""
    from PIL import Image
    class G:
        def step(self, frames=1, timeout=60): pass
        def _locked_shot(self, path): i = self.i = getattr(self, "i", 0) + 1; return noise.crop((i % 200, i % 100, i % 200 + SIZE[0], i % 100 + SIZE[1]))
    noise = Image.effect_noise((SIZE[0] + 200, SIZE[1] + 100), 60); out = os.path.join(os.path.dirname(OUT), "encode_test.mp4")
    rec = Clip(G(), out)
    for name in ("sneak", "walk"): rec.part(name); rec.g.step(20 * FPS)
    good = rec.join(("walk", "sneak")); shutil.rmtree(rec.frames_dir, ignore_errors=True); return good

def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    if "--encode-test" in sys.argv: sys.exit(0 if encode_test() else 1)
    import detection_rig as R
    import test_footstep_turn as F
    if os.path.exists(OUT): os.remove(OUT)               # an old clip must not pass for this run's
    r = F.Rig("CameraDistance=2\n", owner=True, res="%dx%d" % SIZE); g = r.g; rec = None; good = False
    try:
        r.start(); r.settle(); t = r.by[F.STANDS]; spot = g.char_pos(t); fresh = F.fresher(r, t, spot)
        rec = Clip(g, OUT)
        def ready(d, sneak):
            p, f = fresh(); r.sneak(False); R.place(g, F.off(p, f + 180, d), f); r.sneak(sneak); g.advance(1.5); r.watch(t); return p, f
        # ---- part 2 first: sneaking
        d = 999.0; quiet = False
        for start in STARTS:
            p, f = ready(start, True); phases = set()
            if abs(R.hdist(p, r.body()) - start) > 60: print("no room %d cm behind him" % start); continue
            def near(): phases.add(r.phase(t)); return R.hdist(p, r.body()) < 110
            rec.part("sneak"); g.step(FPS); r.go(["forward"], 8 * FPS, near); g.step(10); d = R.hdist(p, r.body())
            while rec.secs("sneak") < SNEAK_SECS and not rec.fails: g.step(1); phases.add(r.phase(t))
            rec.on = False; turned = abs(F.wrap(r.face(t) - f)); quiet = phases == {0} and r.seen() == 0 and turned < 20 and r.sneaking()
            print("sneak: from %d to %.0f cm behind him; phases %s, seen %d, %.0f deg off his facing, %.1f s" % (start, d, phases, r.seen(), turned, rec.secs("sneak")))
            if d < 125 or rec.fails: break
        # ---- part 1: walking
        p, f = ready(start, False); rec.part("walk"); g.step(int(1.5 * FPS))
        r.go(["forward"], 5 * FPS, lambda: R.hdist(p, r.body()) < 170)
        for _ in range(8 * FPS):
            if r.phase(t) == 3: break
            g.step(1)
        faced = r.phase(t) == 3; swing = abs(F.wrap(r.face(t) - f)); err = abs(F.wrap(F.to(p, r.body()) - r.face(t)))
        g.step(int(2.5 * FPS)); rec.on = False
        print("walk: he has turned: %s, %.0f deg, 47 is %.0f deg off his facing, %.1f s" % (faced, swing, err, rec.secs("walk")))
        good = d < 125 and quiet and faced and swing > 120 and err < 25 and not rec.fails and 20 <= rec.secs() <= 40
        if good: good = rec.join(("walk", "sneak"))
        else: print("not what it should show, or not 20-40 s: %.1f s, %d frames missed" % (rec.secs(), rec.fails))
    finally:
        if rec: rec.stop(); shutil.rmtree(rec.frames_dir, ignore_errors=True)
        g.close(); shutil.rmtree(F.PLUG, ignore_errors=True)
        if not good and os.path.exists(OUT): os.remove(OUT)
    print("CLIP " + OUT if good else "NO CLIP"); sys.exit(0 if good else 1)

if __name__ == "__main__":
    main()
