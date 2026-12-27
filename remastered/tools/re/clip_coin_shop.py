"""Clip for the owner (about 45 s, game speed, no captions): the coin. Bought in C1_2's laptop shop (its row, its picture page),
then in the mission: a short throw, a long one, one against a wall if there is one near, and one near a guard who walks over to look.
python tools/re/clip_coin_shop.py   -> tools/test-results/clips/coin_shop.mp4   (one game; run it after test_coin_shop has passed)"""
import math, os, shutil, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, playrec
from playrec import Recorder
import test_checkpoint as tc, test_coin_shop as T
from test_syringe_c1_4 import place_live
OUT = os.path.join(TOOLS, "test-results", "clips", "coin_shop.mp4")

class Plain(Recorder):
    def compose(self, img, lines): return img.convert("RGB").resize(self.size)     # only the game's picture
    def finish(self, keep_frames=False):
        self.stop()
        if not self.n: return None
        r = subprocess.run([playrec.FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-framerate", str(self.fps), "-i",
                            os.path.join(self.frames_dir, "%06d.jpg"), "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p",
                            "-movflags", "+faststart", self.out], capture_output=True, text=True)
        if r.returncode: print("ffmpeg failed, frames kept in %s: %s" % (self.frames_dir, r.stderr[-300:])); return None
        shutil.rmtree(self.frames_dir, ignore_errors=True); mb = os.path.getsize(self.out) / 1e6
        print("%s  %.0f s, %.1f MB, %d frames missed%s" % (self.out, self.n / self.fps, mb, self.fails, "" if mb < 25 else "  TOO BIG (25 MB)"))
        return self.out if mb < 25 else None

def near_guard(g, dist=1000):
    """A guard on his post and a place `dist` cm from him with an open way between: (guard, place, heading)."""
    for who in sorted((t for t in g.characters() if t != g.hero()), key=lambda t: "door0" not in name(g, t)):
        if "RedDragon" not in name(g, who): continue
        gp = np.array(g.char_pos(who)); chest = gp + [0, 130, 0]
        for a in range(0, 360, 20):
            d = np.array([math.cos(math.radians(a)), 0, math.sin(math.radians(a))]); at = gp - d * dist
            hit, down = T.rays(g, [(chest, -d * (dist + 60)), (at + [0, 130, 0], np.array([0, -200.0, 0]))])
            if hit is None and down is not None and abs(down[1] - gp[1]) < 40: return who, at * [1, 0, 1] + [0, down[1] + 5, 0], a
    return None

def name(g, t):
    try: return g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60)
    except OSError: return ""

def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True); T.plugin()
    sav = os.path.join(headless.GAME, "Hitman.sav"); bak = sav + ".rrcoinclip"; shutil.copy2(sav, bak)
    g = headless.Game(None, lock=True, timeout=180, own_profile=True, plugins=[T.ASI]); rec = out = None
    def hold(secs): g.key_down("y"); g.advance(secs); g.key_up("y")
    try:
        g.capture_log(); c = T.Coin(g); g.menu_start_level("C1_2", laptop_pages=4); g.advance(2)
        y = T.shop_row(g, c); assert y, "no coin row"
        if c.row()[1]: g.menu_click(T.CHECKBOX_X, y); g.advance(1.0)
        rec = Plain(g, OUT, every=2); g.advance(1.0)
        g.menu_click(T.CHECKBOX_X + 26, y); g.advance(3.5)                          # (i): its picture and text
        g.menu_click(T.CHECKBOX_X, y); g.advance(2.0); rec.on = False
        assert c.row() and c.row()[1] == 1, "the coin was not bought"
        g.press("enter"); g.advance(10); tc.wait_limo(g); g.cmd("god 1"); g.cmd("invisible 1")
        spot = near_guard(g); assert spot, "no guard with an open way"
        who, at, deg = spot; place_live(g, tuple(float(x) for x in at), deg); g.advance(2.0); rec.on = True
        g.advance(1.0); g0 = np.array(g.char_pos(who)); hold(0.1); g.advance(9.0)   # a tap: 5 m, half way to him
        print("the guard walked %.0f cm" % np.linalg.norm(np.array(g.char_pos(who)) - g0))
        rec.on = False; g.advance(12.0); rec.on = True
        for deg2, secs in ((deg + 90, 1.0), (deg + 180, 1.0)):
            place_live(g, tuple(float(x) for x in at), deg2); g.advance(1.5); hold(secs); g.advance(3.0)
        print("throws %d, landings %d, walls hit %d" % (c.main()[0], c.main()[1], c.shop()[6]))
    finally:
        if rec: out = rec.finish()
        g.close(); shutil.copy2(bak, sav); os.remove(bak)
    sys.exit(0 if out else 1)

if __name__ == "__main__":
    main()
