"""Check plugins/c47gfx/src/png.rs against PIL, pixel for pixel, and time it (load-speed lane, 2026-12-08).

python re/png_bench.py <folder with PNGs> [--limit N] [--work DIR]
Builds re/png_bench/main.rs (host rustc, opt-level s like the plugin) into DIR, decodes the PNGs, compares every pixel
(0xAARRGGBB words; alpha 255 where the PNG has none) and the has-alpha flag with PIL. Prints MB/s and PASS / FAIL.
"""
import glob, os, shutil, subprocess, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))

def arg(n, d=None):
    return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d

def main():
    src = sys.argv[1]; limit = int(arg("--limit", "0")); work = os.path.abspath(arg("--work", os.path.join(HERE, "png_bench", "work")))
    os.makedirs(work, exist_ok=True)
    rustc = shutil.which("rustc") or os.path.join(os.path.expanduser("~"), ".cargo", "bin", "rustc.exe")
    exe = os.path.join(work, "png_bench.exe")
    subprocess.run([rustc, "-C", "opt-level=s", "--edition", "2021", "-o", exe, os.path.join(HERE, "png_bench", "main.rs")], check=True)
    files = sorted(glob.glob(os.path.join(src, "*.png")))
    if limit: files = files[::max(1, len(files) // limit)][:limit]
    lst = os.path.join(work, "list.txt"); open(lst, "w").write("\n".join(files))
    out = os.path.join(work, "bins"); shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
    print(subprocess.run([exe, lst, out], capture_output=True, text=True, check=True).stdout.strip())
    bad = 0
    for i, p in enumerate(files):
        b = os.path.join(out, "%d.bin" % i)
        if not os.path.exists(b): print("not decoded:", p); bad += 1; continue
        d = open(b, "rb").read(); w, h, al = int.from_bytes(d[0:4], "little"), int.from_bytes(d[4:8], "little"), d[8]
        got = np.frombuffer(d[9:], dtype="<u4").reshape(h, w)
        im = np.asarray(Image.open(p).convert("RGBA")).astype(np.uint32)
        want = (im[..., 3] << 24) | (im[..., 0] << 16) | (im[..., 1] << 8) | im[..., 2]
        if (w, h) != (im.shape[1], im.shape[0]) or not np.array_equal(got, want) or bool(al) != bool((im[..., 3] != 255).any()):
            print("MISMATCH:", p); bad += 1
        os.remove(b)
    print("%d of %d PNGs match PIL" % (len(files) - bad, len(files)))
    print("PASS" if bad == 0 else "FAIL"); sys.exit(1 if bad else 0)

if __name__ == "__main__":
    main()
