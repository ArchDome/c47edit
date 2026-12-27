"""The movement card as small MP4s for watching on a phone or tablet, one per group (walk, sneak, crouch, turn).
Per movement state: a title card, then Hitman: Contracts (top left) next to the mod from behind, the side and the
front, once at real speed and once at half speed.

python tools/movement_reel.py [state ...]      reads tools/test-results/cards/movement/ (movement_card.py's output)
  --to DIR     default: <card folder>/reel/ (git-ignored game imagery: never commit or upload it)

OpenCV writes the frames (H.264, fourcc avc1, very large); an ffmpeg already on the machine (PATH, or Krita's) then
re-encodes them with OpenH264 at 1.5 Mbit/s (about 8 MB a minute). Without one the large files are kept.
"""
import os, shutil, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageSequence
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import movement_card as M

FPS = 30; PW, PH = 576, 432; BAR = 48; W, H = 2 * PW, 2 * PH + BAR
GROUPS = (("1_walk", ("walk", "walk_back", "strafe_l", "strafe_r", "diag_l", "diag_r", "run")),
          ("2_sneak", ("sneak", "sneak_back", "sneak_l", "sneak_r", "sneak_dl", "sneak_dr")),
          ("3_crouch", ("crouch", "crouch_back", "crouch_l", "crouch_r", "crouch_dl", "crouch_dr")),
          ("4_turn", ("turn", "crouch_turn")))
FFMPEG = shutil.which("ffmpeg") or next((p for p in (r"C:\Program Files\Krita (x64)\bin\ffmpeg.exe",) if os.path.exists(p)), None)


def font(n):
    try: return ImageFont.truetype("arial.ttf", n)
    except OSError: return ImageFont.load_default()


def timeline(path):
    """frames of an animated GIF / WebP resampled to FPS by their own durations"""
    im = Image.open(path); frames, t = [], []
    for f in ImageSequence.Iterator(im):
        frames.append(f.convert("RGB")); t.append(f.info.get("duration", 1000 / FPS) or 1000 / FPS)
    total = sum(t); out = []; acc = 0; i = 0
    for k in range(max(1, round(total * FPS / 1000))):
        ms = k * 1000 / FPS
        while i < len(frames) - 1 and acc + t[i] <= ms: acc += t[i]; i += 1
        out.append(frames[i])
    return out


def fit(im, w, h):
    s = min(w / im.width, h / im.height); im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    c = Image.new("RGB", (w, h), (0, 0, 0)); c.paste(im, ((w - im.width) // 2, (h - im.height) // 2)); return c


def reel(card, names, path):
    import cv2
    raw = path + ".raw.mp4"
    vw = cv2.VideoWriter(raw, cv2.VideoWriter_fourcc(*"avc1"), FPS, (W, H))
    if not vw.isOpened(): sys.exit("OpenCV cannot write H.264 here")
    put = lambda im: vw.write(cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2BGR))
    t = 0.0; index = []
    for n, name in enumerate(names, 1):
        title = M.STATES[name][0]
        cp, mp = os.path.join(card, "contracts", name + ".gif"), os.path.join(card, "mod", name + ".webp")
        if not (os.path.exists(cp) and os.path.exists(mp)): print("  skip %s (missing clip)" % name); continue
        con = timeline(cp); mod = timeline(mp)
        mw = mod[0].width // 3                         # movement_card: 3 labelled views side by side, 2 px gaps
        views = [[f.crop((j * (mw + 1), 0, j * (mw + 1) + mw - 2, f.height)) for f in mod] for j in range(3)]
        index.append("%d:%02d  %s" % (int(t) // 60, int(t) % 60, title))
        card_im = Image.new("RGB", (W, H), (16, 16, 16)); d = ImageDraw.Draw(card_im)
        d.text((W // 2, H // 2 - 30), "%d / %d" % (n, len(names)), fill=(160, 160, 160), font=font(28), anchor="mm")
        d.text((W // 2, H // 2 + 20), title, fill=(255, 255, 255), font=font(44), anchor="mm")
        d.text((W // 2, H // 2 + 80), "top left: Hitman: Contracts   -   other three: the mod (behind, side, front)",
               fill=(200, 200, 120), font=font(22), anchor="mm")
        for _ in range(round(1.5 * FPS)): put(card_im)
        t += 1.5
        L = max(len(con), len(mod))
        for speed, label in ((1, "real speed"), (2, "half speed")):
            for k in range(L * speed):
                i = k // speed
                frame = Image.new("RGB", (W, H), (0, 0, 0)); d = ImageDraw.Draw(frame)
                d.text((12, BAR // 2), "%s  -  %s" % (title, label), fill=(255, 255, 255), font=font(26), anchor="lm")
                panes = [fit(con[min(i, len(con) - 1)], PW, PH)] + [fit(v[min(i, len(v) - 1)], PW, PH) for v in views]
                for j, p in enumerate(panes): frame.paste(p, ((j % 2) * PW, BAR + (j // 2) * PH))
                put(frame)
            t += L * speed / FPS
    vw.release()
    if not index: os.remove(raw); return None
    if FFMPEG:
        subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-i", raw, "-c:v", "libopenh264",
                        "-b:v", "1500k", "-pix_fmt", "yuv420p", "-movflags", "+faststart", path], check=True)
        os.remove(raw)
    else: os.replace(raw, path)
    print("%s  %.1f MB  %d:%02d" % (os.path.basename(path), os.path.getsize(path) / 1e6, int(t) // 60, int(t) % 60))
    print("  " + "\n  ".join(index), flush=True)
    return index


def main():
    card = os.path.join(M.main_checkout(), "tools", "test-results", "cards", "movement")   # not M.OUT: it reads --out
    to = M.arg("--to") or os.path.join(card, "reel"); os.makedirs(to, exist_ok=True)
    want = [a for a in sys.argv[1:] if a in M.STATES] or list(M.STATES)
    lines = []
    for gname, members in GROUPS:
        names = [n for n in members if n in want]
        if not names: continue
        idx = reel(card, names, os.path.join(to, "movement_%s.mp4" % gname))
        if idx: lines += ["movement_%s.mp4" % gname] + ["  " + s for s in idx]
    open(os.path.join(to, "index.txt"), "w").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
