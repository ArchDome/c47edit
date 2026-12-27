"""In-game GIFs of 47 for the owner (stills were hard to read): real game, headless, lockstep, one screenshot a frame.

python tools/capture_gif.py strafe [--fps 25] [--out DIR]
python tools/capture_gif.py mirror [--fps 25] [--out DIR]
python tools/capture_gif.py head [--fps 25] [--out DIR]
python tools/capture_gif.py unlocked [--fps 25] [--out DIR]
python tools/capture_gif.py sneak [--fps 25] [--out DIR]
python tools/capture_gif.py walk [action ...] [--fps 24] [--out DIR]

  strafe  D held 3 s, then A 3 s; twice: camera IN FRONT of 47 (c47turn's test export c47turn_cam_test: the follow
          camera turned 180 deg round him and pulled back so his whole body shows), then the usual camera behind him. Two games side by side: left [Move] SideStep=0 (022: Contracts' strafe), right SideStep=1 (new).
          -> strafe_front.gif, strafe_behind.gif, and strafe_behind_far.gif (behind, pulled back: the legs show)
  mirror  (023) three panels: 022's strafe left (A) | 022's strafe right (D: Contracts' own, [Move] StrafeRight=0) |
          the new strafe right (StrafeRight=1: the strafe left mirrored, tools/anm_mirror.py); camera in front and
          behind pulled back -> mirror_front.gif, mirror_behind_far.gif
  unlocked (023) the unlocked camera pulled back, orbited round to 47's front by the mouse, then W, S, A, D 2 s each
          (camera-relative movement) -> unlocked_camera.gif
  sneak   (023) three panels, sneaking (Space): 022's forward-left (W+A) | 022's forward-right (W+D: Contracts' own,
          [Move] SneakFwdRight=0) | the new W+D (SneakFwdRight=1: W+A mirrored) -> sneak_mirror_front.gif, _behind_far.gif
  walk    (031) 47 in game as the mod plays him now (shipped inis): walk, back, strafes, diagonals, sneak (Space), crouch-walk
          (Ctrl), 2 s each, camera pulled back from the front (left panel) and from his side (right panel) -> walk_<action>.gif
          (12 fps, every 2nd frame of a 24 fps lockstep run; tasks/notes/walk-compare.md; to test: --yaws 90,180 chooses views)
  head    standing, the mouse swept one way slowly (30 deg/s, 3 s), a pause, then fast (150 deg/s, 1.5 s), new build,
          camera behind, pulled back (legs and body turn visible) -> head_follow.gif
Level: the crouch-ported C1_4 street (as test_side_step), the worktree's c47turn + c47menu with the test install's
inis. Muted; the mouse is posted to the game window only; the game runs lockstep at --fps (<= 60), so the GIF plays at
real-time speed. Output (git-ignored, game imagery): tools/test-results/gifs/. Runs a few minutes.
"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "re")); sys.path.insert(0, os.path.join(HERE, "tests"))
import headless
from pe_util import Bin
from test_fp_jitter import plugin_set
from test_walk_feet import ported_level
from PIL import Image, ImageDraw

OUT = os.path.join(HERE, "test-results", "gifs")
HEIGHT = 300            # px a panel (two side by side)
CROP = 0.5              # of the screen's width kept, in the middle (size: the GIFs stay under ~15 MB)


def arg(k, d):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d


def ini_set(tmp, sec, key, val):
    ini = os.path.join(tmp, "c47turn.ini")
    lines = open(ini).read().splitlines() if os.path.exists(ini) else []
    if "[%s]" % sec not in lines: lines.append("[%s]" % sec)
    lines = [l for l in lines if not l.startswith(key + "=")]
    lines.insert(lines.index("[%s]" % sec) + 1, "%s=%s" % (key, val))
    open(ini, "w").write("\n".join(lines) + "\n")


class Run:
    def __init__(self, fps, side_step=True, ini=()):
        plugins, tmp = plugin_set(None)
        ini_set(tmp, "Move", "SideStep", "1" if side_step else "0")
        for sec, key, val in ini: ini_set(tmp, sec, key, val)
        self.fps = fps
        self.g = g = headless.Game(ported_level(), lock=True, deterministic=1.0 / fps, cmds=["god 1", "invisible 1"],
                                   plugins=plugins)
        g.advance(2); g.press("esc"); g.advance(1)
        cb = Bin(g.plugins[0]); self.cam = g.p.modules()["c47turn.asi"] - cb.base + cb.exports["c47turn_cam_test"]
        self.h = g.hero(); self.m0 = g.p.read(self.h + 0x8c4, 36); self.p0 = g.hero_pos()
        headless.u32.PostMessageW(g.hwnd, 0x001C, 1, 0); headless.u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(2)

    def home(self):
        g, h = self.g, self.h
        bm = g.remote.alloc(self.m0 + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", self.p0[0], self.p0[1] + 10.0, self.p0[2]) + bytes(4))
        g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (bm, bp), this=h); g.step(20)

    def view(self, yaw, scale):
        """Camera yaw round 47 (180 = in front) and distance (x the game's own offset: c47turn_cam_test[1] = the follow
        camera, its +0x2d / +0x31 / +0x35 = offset from 47 sideways / up / back)."""
        self.g.p.write(self.cam, struct.pack("<f", yaw)); self.g.p.write(self.cam + 8, struct.pack("<f", scale))
        self.g.step(5)

    def frame(self):
        self.g.step(1); im = self.g.shot()
        cw = round(im.width * CROP); x0 = (im.width - cw) // 2          # the middle of the screen: 47 and around him
        im = im.crop((x0, 0, x0 + cw, im.height))
        return im.resize((round(im.width * HEIGHT / im.height), HEIGHT), Image.LANCZOS)

    def hold(self, key, secs, frames):
        keys = key if isinstance(key, tuple) else (key,)
        for kk in keys: self.g.key_down(kk)
        for k in range(round(secs * self.fps)):
            frames.append(self.frame())
            if k % 3 == 2:
                for kk in keys:
                    vk, sc = headless.Game.KEYS[kk]
                    headless.u32.PostMessageW(self.g.hwnd, 0x0100, vk, 1 | (sc << 16) | (1 << 30))
        for kk in keys: self.g.key_up(kk)

    def close(self): self.g.close()


def strafe_frames(fps, side_step, yaw, scale):
    r = Run(fps, side_step); fr = []
    try:
        r.home(); r.view(yaw, scale); r.g.advance(0.5)
        for _ in range(round(0.3 * fps)): fr.append(r.frame())
        r.hold("right", 3.0, fr)
        for _ in range(round(0.4 * fps)): fr.append(r.frame())
        r.hold("left", 3.0, fr)
        for _ in range(round(0.4 * fps)): fr.append(r.frame())
    finally:
        r.close()
    return fr


def mirror_frames(fps, strafe_right, yaw, scale):
    """{"right": frames, "left": frames}: right from his start, left back from there; 0.3 s still, the key held 3 s, 0.4 s after.
    [Move] StrafeRight=strafe_right ("0" = 022: Contracts' own strafe right; "1" = the mirrored strafe left)."""
    r = Run(fps, False, [("Move", "StrafeRightClip", "1" if strafe_right == "0" else "2")]); out = {}   # 2026-12-20 keys
    try:
        for key in ("right", "left"):
            fr = []
            if key == "right": r.home(); r.view(yaw, scale)
            r.g.advance(0.5)          # left: back from where the right walk ended (the street; from his start: a fence)
            for _ in range(round(0.3 * fps)): fr.append(r.frame())
            r.hold(key, 3.0, fr)
            for _ in range(round(0.4 * fps)): fr.append(r.frame())
            out[key] = fr
    finally:
        r.close()
    return out


def sneak_frames(fps, mirror, yaw, scale):
    """{"right": W+D frames, "left": W+A frames} sneaking (Space toggled), each from his start: 0.3 s still, the keys
    held 2.5 s (W+D reaches a kerb at ~2.8 s), 0.4 s after. [Move] SneakFwdRight=mirror ("0" = 022: Contracts' own
    W+D; "1" = the W+A one mirrored)."""
    r = Run(fps, False, [("Move", "SneakFwdRightClip", "1" if mirror == "0" else "2")]); out = {}   # 2026-12-20 keys
    try:
        for tag, keys in (("right", ("forward", "right")), ("left", ("forward", "left"))):
            fr = []
            r.home(); r.view(yaw, scale); r.g.press("sneak"); r.g.advance(0.5)
            for _ in range(round(0.3 * fps)): fr.append(r.frame())
            r.hold(keys, 2.0, fr)
            for _ in range(round(0.4 * fps)): fr.append(r.frame())
            r.g.press("sneak"); r.g.advance(0.5)
            out[tag] = fr
    finally:
        r.close()
    return out


def label(im, text):
    d = ImageDraw.Draw(im); d.rectangle((0, 0, 8 + d.textlength(text), 18), fill=(0, 0, 0)); d.text((4, 3), text, fill=(255, 255, 0))
    return im


def save_gif(frames, path, fps, colors=80):
    # one palette for all frames (from a few spread out), no dithering: unchanged pixels stay identical frame to
    # frame, which the GIF's compression needs
    probe = Image.new("RGB", (frames[0].width, frames[0].height * 4))
    for i in range(4): probe.paste(frames[len(frames) * i // 4], (0, frames[0].height * i))
    pal = probe.quantize(colors=colors, method=Image.MEDIANCUT)
    frames = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=round(1000 / fps), loop=0, optimize=True)
    print("%s  %d frames  %.1f MB" % (path, len(frames), os.path.getsize(path) / 1e6))


WALK_ACTIONS = {                      # name: (keys, sneak toggled first, turned round first, title)
    "walk": (("forward",), False, False, "walk W"), "back": (("back",), False, True, "walk back S"),
    "strafe_l": (("left",), False, False, "strafe A"), "strafe_r": (("right",), False, False, "strafe D"),
    "diag_l": (("forward", "left"), False, False, "W+A"), "diag_r": (("forward", "right"), False, False, "W+D"),
    "sneak": (("forward",), True, False, "sneak (Space) W"), "sneak_l": (("left",), True, False, "sneak A"),
    "sneak_r": (("right",), True, False, "sneak D"), "sneak_dl": (("forward", "left"), True, False, "sneak W+A"),
    "sneak_dr": (("forward", "right"), True, False, "sneak W+D"),
    "crouch": (("ctrl", "forward"), False, False, "crouch (Ctrl) W"), "crouch_back": (("ctrl", "back"), False, True, "crouch S"),
    "crouch_l": (("ctrl", "left"), False, False, "crouch A"), "crouch_r": (("ctrl", "right"), False, False, "crouch D"),
    "crouch_dl": (("ctrl", "forward", "left"), False, False, "crouch W+A"), "crouch_dr": (("ctrl", "forward", "right"), False, False, "crouch W+D"),
}


def walk_gifs(fps, names, out, yaws):
    """one game (the shipped plugin inis), every action seen from each yaw (180 = in front of 47, 90 = from his side)"""
    global HEIGHT
    HEIGHT = 250; r = Run(fps, False)
    try:
        for name in names:
            keys, sneak, flip, title = WALK_ACTIONS[name]; panels = []
            for yaw in yaws:
                r.home()
                if flip:                                  # 47's start has a wall behind him: turn him round
                    m = struct.pack("<9f", *[-v if i % 3 != 1 else v for i, v in enumerate(struct.unpack("<9f", r.m0))])
                    bm = r.g.remote.alloc(m + bytes(16)); bp = r.g.remote.alloc(struct.pack("<3f", r.p0[0], r.p0[1] + 10.0, r.p0[2]) + bytes(4))
                    r.g.remote.call(r.g.p.u32(r.g.p.u32(r.h) + 0x5a0), (bm, bp), this=r.h); r.g.step(20)
                r.view(yaw, 2.2); r.g.advance(0.4)
                if sneak: r.g.press("sneak"); r.g.advance(0.4)
                fr = []
                for _ in range(round(0.3 * fps)): fr.append(r.frame())
                r.hold(keys, 2.0, fr)
                for _ in range(round(0.3 * fps)): fr.append(r.frame())
                if sneak: r.g.press("sneak")
                panels.append(fr)
            n = min(len(p) for p in panels); w = panels[0][0].width; frames = []
            for i in range(0, n, max(1, fps // 12)):
                im = Image.new("RGB", (len(panels) * w + 2 * (len(panels) - 1), HEIGHT), (0, 0, 0))
                for j, p in enumerate(panels):
                    im.paste(label(p[i].copy(), title + (" - front" if yaws[j] == 180.0 else " - side")), (j * (w + 2), 0))
                frames.append(im)
            save_gif(frames, os.path.join(out, "walk_%s.gif" % name), 12, 40)
    finally:
        r.close()


def main():
    what = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else sys.exit(__doc__)
    fps = int(arg("--fps", "24" if sys.argv[1:2] == ["walk"] else "25")); out = arg("--out", OUT)
    if fps > 60: sys.exit("--fps at most 60")
    os.makedirs(out, exist_ok=True)
    if what == "strafe":
        for name, yaw, scale in (("front", 180.0, 2.9), ("behind", 0.0, 0.0), ("behind_far", 0.0, 2.9)):
            old = strafe_frames(fps, False, yaw, scale); new = strafe_frames(fps, True, yaw, scale)
            n = min(len(old), len(new)); w = old[0].width
            frames = []
            for a, b in zip(old[:n], new[:n]):
                im = Image.new("RGB", (2 * w + 4, HEIGHT), (0, 0, 0))
                im.paste(label(a.copy(), "022: SideStep=0 (Contracts strafe)"), (0, 0))
                im.paste(label(b.copy(), "NEW: SideStep=1 (side-step)"), (w + 4, 0))
                frames.append(im)
            save_gif(frames, os.path.join(out, "strafe_%s.gif" % name), fps)
    elif what == "mirror":
        for name, yaw, scale in (("front", 180.0, 2.9), ("behind_far", 0.0, 2.9)):
            old = mirror_frames(fps, "0", yaw, scale); new = mirror_frames(fps, "1", yaw, scale)
            cols = ((old["left"], "022: strafe left (A)"), (old["right"], "022: strafe right (D)"),
                    (new["right"], "NEW: right = left mirrored"))
            n = min(len(c) for c, _ in cols); w = cols[0][0][0].width
            frames = []
            for i in range(n):
                im = Image.new("RGB", (3 * w + 8, HEIGHT), (0, 0, 0))
                for j, (c, t) in enumerate(cols): im.paste(label(c[i].copy(), t), (j * (w + 4), 0))
                frames.append(im)
            save_gif(frames, os.path.join(out, "mirror_%s.gif" % name), fps)
    elif what == "sneak":
        for name, yaw, scale in (("front", 180.0, 2.9), ("behind_far", 0.0, 2.9)):
            old = sneak_frames(fps, "0", yaw, scale); new = sneak_frames(fps, "1", yaw, scale)
            cols = ((old["left"], "022: sneak fwd-left (W+A)"), (old["right"], "022: sneak fwd-right (W+D)"),
                    (new["right"], "NEW: W+D = W+A mirrored"))
            n = min(len(c) for c, _ in cols); w = cols[0][0][0].width
            frames = []
            for i in range(n):
                im = Image.new("RGB", (3 * w + 8, HEIGHT), (0, 0, 0))
                for j, (c, t) in enumerate(cols): im.paste(label(c[i].copy(), t), (j * (w + 4), 0))
                frames.append(im)
            save_gif(frames, os.path.join(out, "sneak_mirror_%s.gif" % name), fps)
    elif what == "unlocked":
        # (023) the unlocked camera (c47menu_cam[0] = 1, as CameraMode=1), pulled back; the mouse orbits it round to 47's
        # front, then W, S, A, D 2 s each (camera-relative: [Camera] UnlockedMove=1)
        r = Run(fps); fr = []
        try:
            g = r.g; mb = Bin(g.plugins[1]); mc = g.p.modules()["c47menu.asi"] + mb.exports["c47menu_cam"] - mb.base
            tb = Bin(g.plugins[0]); cam = g.p.modules()["c47turn.asi"] - tb.base + tb.exports["c47turn_cam"]
            r.home(); r.view(0.0, 2.6); g.p.write(mc, struct.pack("<I", 1)); g.step(10)
            rect = headless.wintypes.RECT(); headless.u32.GetClientRect(g.hwnd, headless.ctypes.byref(rect))
            cx, cy = rect.right // 2, rect.bottom // 2
            for _ in range(round(0.5 * fps)): fr.append(label(r.frame(), "unlocked camera"))
            for _ in range(round(4 * fps)):                                   # orbit to his front (ORB ~180)
                orb = struct.unpack("<f", g.p.read(cam + 8, 4))[0]
                if abs((orb - 180.0 + 180.0) % 360.0 - 180.0) < 8.0: break
                headless.u32.PostMessageW(g.hwnd, 0x0200, 0, (cy << 16) | ((cx + 12) & 0xffff))
                fr.append(label(r.frame(), "mouse: camera round to his front"))
            for _ in range(round(0.6 * fps)): fr.append(label(r.frame(), "camera in front of 47"))
            for key, tag in (("forward", "W: away from the camera"), ("back", "S: towards the camera"),
                             ("left", "A: to the camera's left"), ("right", "D: to the camera's right")):
                seg = []; r.hold(key, 2.0, seg); fr += [label(f, tag) for f in seg]
                for _ in range(round(0.6 * fps)): fr.append(label(r.frame(), "(keys up)"))
        finally:
            r.close()
        save_gif(fr, os.path.join(out, "unlocked_camera.gif"), fps)
    elif what == "walk":
        names = [a for a in sys.argv[2:] if a in WALK_ACTIONS] or list(WALK_ACTIONS)
        yaws = tuple(float(v) for v in arg("--yaws", "180,90").split(","))
        walk_gifs(fps, names, out, yaws)
    elif what == "head":
        r = Run(fps, True); fr = []
        try:
            r.home(); r.view(0.0, 2.0); r.g.advance(0.5)
            rect = headless.wintypes.RECT(); headless.u32.GetClientRect(r.g.hwnd, headless.ctypes.byref(rect))
            cx, cy = rect.right // 2, rect.bottom // 2
            def sweep(dps, secs, tag):
                acc = 0.0
                for i in range(round(secs * fps)):
                    if dps:
                        acc += dps / fps / 0.03125; n = int(acc); acc -= n            # 0.03125 deg a mouse pixel
                        headless.u32.PostMessageW(r.g.hwnd, 0x0200, 0, ((cy & 0xffff) << 16) | ((cx + n) & 0xffff))
                    fr.append(label(r.frame(), tag))
            sweep(0, 0.5, "standing")
            sweep(30, 3.0, "mouse slow: 30 deg/s")
            sweep(0, 1.5, "mouse still")
            sweep(150, 1.5, "mouse fast: 150 deg/s")
            sweep(0, 1.5, "mouse still")
        finally:
            r.close()
        save_gif(fr, os.path.join(out, "head_follow.gif"), fps)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
