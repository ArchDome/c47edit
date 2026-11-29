"""Capture 47 turning on the spot in slow motion and measure how smooth it is.

python re/turn_capture.py [--level C1_4] [--how key|mouse] [--speed 0.25] [--secs 1.5] [--side left|right]

Holds the turn key (headless KEYS turnleft/turnright = the test install's Hitman.cfg TurnLeft/TurnRight) or posts steady mouse moves, with game time slowed
down (speed) so screenshots land every few game milliseconds. For each frame: game time and the horizontal image
shift of the upper half of the screen against the previous frame (phase correlation) -> turn rate. Smooth turning
= even rate; jitter = rate spikes / stalls. Saves test-results/turn_<how>_sheet.png and turn_<how>.gif.
"""
import argparse, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import headless

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "test-results")

def shift(a, b):
    """Horizontal shift (pixels) that best maps grayscale image a onto b (phase correlation, sub-pixel)."""
    fa = np.fft.fft2(a); fb = np.fft.fft2(b)
    r = fa * np.conj(fb); r /= np.abs(r) + 1e-9
    c = np.fft.ifft2(r).real
    y, x = np.unravel_index(np.argmax(c), c.shape)
    w = c.shape[1]
    # parabola fit around the peak in x
    l, m, rr = c[y, (x - 1) % w], c[y, x], c[y, (x + 1) % w]
    d = 0.5 * (l - rr) / (l - 2 * m + rr) if (l - 2 * m + rr) != 0 else 0.0
    sx = x + d
    if sx > w / 2: sx -= w
    return sx

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--level", default="C1_4"); ap.add_argument("--how", default="key", choices=["key", "mouse"])
    ap.add_argument("--speed", type=float, default=0.25); ap.add_argument("--secs", type=float, default=1.5)
    ap.add_argument("--side", default="left", choices=["left", "right"]); ap.add_argument("--res", default="800x600")
    a = ap.parse_args()
    g = headless.Game(a.level, cmds=["god 1"], res=a.res)
    frames = []
    try:
        time.sleep(1.0)
        g.speed(a.speed)
        name = "turn" + a.side
        t_end = None
        if a.how == "key": g.key_down(name)
        t0 = g.time()
        while g.time() - t0 < a.secs:
            if a.how == "mouse": g.turn(-30 if a.side == "left" else 30, 0, steps=1)
            frames.append((g.time() - t0, g.shot()))
        if a.how == "key": g.key_up(name)
        g.speed(1.0)
    finally:
        g.close()
    from PIL import Image
    gray = [np.asarray(im.convert("L").crop((0, 0, im.width, im.height // 2)), dtype=np.float32) for _, im in frames]
    rows = []
    for i in range(1, len(frames)):
        dt = frames[i][0] - frames[i - 1][0]
        if dt <= 0: continue
        s = shift(gray[i - 1], gray[i])
        rows.append((frames[i][0], dt, s, s / dt))
    print("%d frames, %.2f s game time" % (len(frames), frames[-1][0]))
    print("   t(s)   dt(ms)  shift(px)  rate(px/s)")
    for t, dt, s, r in rows:
        print("%7.3f  %6.1f  %8.2f  %9.1f" % (t, dt * 1000, s, r))
    rates = np.array([r for t, dt, s, r in rows if t > 0.3])          # skip the start-up
    if len(rates):
        print("rate after 0.3 s: mean %.1f px/s, std %.1f (%.0f%%), min %.1f, max %.1f" %
              (rates.mean(), rates.std(), 100 * rates.std() / max(1e-6, abs(rates.mean())), rates.min(), rates.max()))
    os.makedirs(OUT, exist_ok=True)
    tag = "%s_%s" % (a.how, a.side)
    sel = frames[:: max(1, len(frames) // 16)][:16]
    w, h = sel[0][1].size; tw, th = w // 3, h // 3
    sheet = Image.new("RGB", (tw * 4, th * ((len(sel) + 3) // 4)))
    for i, (t, im) in enumerate(sel): sheet.paste(im.resize((tw, th)), ((i % 4) * tw, (i // 4) * th))
    sheet.save(os.path.join(OUT, "turn_%s_sheet.png" % tag))
    frames[0][1].save(os.path.join(OUT, "turn_%s.gif" % tag), save_all=True,
                      append_images=[im for _, im in frames[1::2]], duration=40, loop=0)
    print("saved test-results/turn_%s_sheet.png, turn_%s.gif" % (tag, tag))

if __name__ == "__main__":
    main()
