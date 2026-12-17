r"""Probe: do the clouds move with game time or with frames? python tools/c47_cloud_fps_probe.py [LEVEL=C1_HongKong/C1_4.zip] [T=10]
Runs the level twice, lockstep dt = 1/30 and 1/120 (headless deterministic), shoots the sky strip at game time 3 s and 3+T s, and measures the cloud shift
(phase correlation, px) between the two shots per run. Same shift = time based; 4x different = per frame. Muted, hidden; prints a table."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "tests")); sys.path.insert(0, os.path.join(HERE, "re"))
import numpy as np, headless
from PIL import Image
OUT = os.path.join(os.path.dirname(HERE), "tasks", "notes", "img", "tex017")

def shift(a, b):
    A = np.fft.fft2(a - a.mean()); B = np.fft.fft2(b - b.mean()); R = A * np.conj(B); R /= np.abs(R) + 1e-9
    r = np.fft.ifft2(R).real; y, x = np.unravel_index(np.argmax(r), r.shape)
    h, w = a.shape; return (x if x < w // 2 else x - w), (y if y < h // 2 else y - h), float(r.max())

def run(level, dt, T, *_):
    import test_checkpoint as tc
    from headless import u32, wintypes, ctypes
    g = headless.Game(level, lock=True, deterministic=dt, cmds=["god 1", "invisible 1"], timeout=240, plugins=[tc.ASI])
    try:
        g.advance(2)
        r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); cx, cy = r.right // 2, r.bottom // 2
        g.press("f1"); g.advance(2)                                    # first person (c47menu): the mouse look reaches the sky
        for _ in range(80):
            u32.PostMessageW(g.hwnd, 0x0200, 0, ((cy - 30) << 16) | cx); g.step(2)
        g.advance(1.0); p1 = os.path.join(OUT, "cloud_%d_a.png" % round(1 / dt)); g.shot(p1)
        g.advance(T); p2 = os.path.join(OUT, "cloud_%d_b.png" % round(1 / dt)); g.shot(p2)
        return p1, p2, None
    finally: g.close()

def main():
    level = sys.argv[1] if len(sys.argv) > 1 else "C1_HongKong/C1_4.zip"; T = float(sys.argv[2]) if len(sys.argv) > 2 else 10.0
    os.makedirs(OUT, exist_ok=True)
    info = k = None
    for fps in (30, 120):
        p1, p2, k = run(level, 1.0 / fps, T, info, k)
        a, b = [np.asarray(Image.open(p).convert("L"), np.float32) for p in (p1, p2)]
        h = a.shape[0] // 2
        print("fps %3d: sky strip shift over %.0f s = (%d, %d) px, peak %.2f" % (fps, T, *shift(a[:h], b[:h])), flush=True)
if __name__ == "__main__": main()
