"""Clip for the owner (about 25 s, game speed, no captions): the laptop shop's [2x] box. The Equipment page, 2x clicked on the
first pistol, [FILL], the mission starts, 47 takes one in each hand and fires.
python tools/re/clip_dual_buy.py   -> tools/test-results/clips/dual_buy.mp4   (one game, C1_2). Runs only when the whole
tests/test_shop_dual.py has passed with this very c47menu.asi (its passed.txt)."""
import os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, playrec
import test_shop_dual as T, test_checkpoint as tc
OUT = os.path.join(TOOLS, "test-results", "clips", "dual_buy.mp4")

class Plain(playrec.Recorder):
    def compose(self, img, lines): return img.convert("RGB").resize(self.size)     # only the game's picture
    def finish(self, keep_frames=False):
        """As Recorder.finish, but with libx264 (the ffmpeg on the PATH has no libopenh264), and under 25 MB."""
        self.g.step = self._orig
        if not self.n: return None
        for crf in ("20", "26", "32"):
            r = subprocess.run([playrec.FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-framerate", str(self.fps), "-i",
                                os.path.join(self.frames_dir, "%06d.jpg"), "-c:v", "libx264", "-crf", crf, "-pix_fmt", "yuv420p",
                                "-movflags", "+faststart", self.out], capture_output=True, text=True)
            if r.returncode: print("ffmpeg failed, frames kept in %s: %s" % (self.frames_dir, r.stderr[-300:])); return None
            if os.path.getsize(self.out) < 25e6: break
        else: print("still over 25 MB"); return None
        shutil.rmtree(self.frames_dir, ignore_errors=True)
        print("%s  %.0f s, %.1f MB, %d frames missed" % (self.out, self.n / self.fps, os.path.getsize(self.out) / 1e6, self.fails)); return self.out

def main():
    if not os.path.exists(T.PASSED) or open(T.PASSED).read() != T.asi_hash():
        sys.exit("no clip: tests/test_shop_dual.py has not passed with this c47menu.asi")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    s = T.Shop("wide_hud", cmds=["god 1", "invisible 1"]); g = s.g; rec = None; out = None
    try:
        s.to_page(); s.money(50000)
        for b in T.BITS:
            if s.row(b)["ticked"]: s.tick(b)
        gun = next(b for b in T.BITS if s.row(b)["can"] and s.call("c47menu_dual_box", b))
        rec = Plain(g, OUT, every=1, size=(1280, 720)); g.advance(1.5)
        s.click_box(gun); g.advance(1.5)
        f = s.call("c47menu_ammo_label"); s.at(f & 0xffff, f >> 16); g.advance(2.0)
        rec.on = False                                                             # (the loading screen is left out)
        while T.rects(g, s.asi): g.press("enter"); g.advance(3)
        for _ in range(60):
            g._hero = 0
            try: g.hero(); break
            except RuntimeError: g.press("esc"); tc.run(g, 1.0)
        g.advance(3); rec.on = True; g.advance(1.0)
        h = T.take_both(g); assert h and h[0] == h[1], "not one in each hand: %s" % (h,)
        g.advance(1.5); c = (240 << 16) | 320
        for _ in range(8):
            headless.u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); headless.u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(0.6)
        g.advance(2.0)
    finally:
        try:
            if rec: out = rec.finish()
        finally: g.close()
    sys.exit(0 if out else 1)

if __name__ == "__main__":
    main()
