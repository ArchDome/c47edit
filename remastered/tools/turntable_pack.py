"""Pack turntable frames (tools/blender_turntable.py's frame_NNN.png) into one .c47tt file for the load screen's spinning
object (c47menu loadscreen.rs reads every *.c47tt in the game's LoadScreen folder and shows one at random).

python turntable_pack.py FRAMES_DIR OUT.c47tt

Format (little endian): "C47T", u16 width, u16 height, u16 frames, u16 0, then per frame u32 byte length + the frame:
rows top to bottom, RGBA (straight alpha), as runs - u16 n: bit 15 set = (n & 0x7fff) fully transparent pixels,
else n literal pixels follow (4 bytes each). Width and height are powers of two (an OpenGL 1.1 texture as they are).
"""
import os, struct, sys
import numpy as np
from PIL import Image

def pack_frame(a):
    px = a.reshape(-1, 4); out = bytearray(); i = 0; n = len(px)
    clear = px[:, 3] == 0
    while i < n:
        j = i
        if clear[i]:
            while j < n and clear[j] and j - i < 0x7fff: j += 1
            out += struct.pack("<H", 0x8000 | (j - i))
        else:
            while j < n and not clear[j] and j - i < 0x7fff: j += 1
            out += struct.pack("<H", j - i) + px[i:j].tobytes()
        i = j
    return bytes(out)

def unpack_frame(b, w, h):
    out = np.zeros((w * h, 4), np.uint8); i = 0; p = 0
    while p < len(b):
        (k,) = struct.unpack_from("<H", b, p); p += 2
        if k & 0x8000: i += k & 0x7fff
        else: out[i:i + k] = np.frombuffer(b, np.uint8, k * 4, p).reshape(-1, 4); i += k; p += 4 * k
    return out.reshape(h, w, 4)

def main():
    src, dst = sys.argv[1], sys.argv[2]
    names = sorted(f for f in os.listdir(src) if f.startswith("frame_") and f.endswith(".png"))
    frames = [np.asarray(Image.open(os.path.join(src, f)).convert("RGBA")) for f in names]
    h, w = frames[0].shape[:2]
    assert w & (w - 1) == 0 and h & (h - 1) == 0, "width / height must be powers of two"
    body = bytearray(b"C47T" + struct.pack("<4H", w, h, len(frames), 0))
    for a in frames:
        a = a.copy(); a[a[..., 3] == 0] = 0                 # (fully transparent = one kind of pixel)
        f = pack_frame(a); assert (unpack_frame(f, w, h) == a).all()
        body += struct.pack("<I", len(f)) + f
    os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
    open(dst, "wb").write(body)
    print("%s: %d frames %dx%d, %.2f MB (raw %.2f MB)" % (dst, len(frames), w, h, len(body) / 1e6, w * h * 4 * len(frames) / 1e6))

if __name__ == "__main__":
    main()
