r"""Joke variant for a video (NOT for release): 47's skin light blue, on top of the smooth head ("chiselled cartoon squid", playtest 015).

python tools/c47_squid_head.py OUTDIR        # writes OUTDIR\Hitman_Head_01.png (1024x1024)
build feature: squid_head = yes (features.ini, default no) -> scripts/textures/Hitman_Head_01.png + c47gfx.ini [Render] TextureReplace=1.

47's face, scalp, ears and hands are one palette texture, Hitman_Head_01 (256x256; tools/c47_head_textures.py). This decodes it from the
clean C1_1, recolours the skin (warm pixels: red > green > blue) to light blue with the same shading, leaves the eyes, teeth and the barcode
alone, and scales it 4x (bicubic). c47gfx's texture hook (texrep.rs, OpenGL only) replaces the texture by name in every level, so the geometry
and the smooth_head look stay exactly as they are. With hd_textures on it overrides the upscaled head texture (same file name).
"""
import os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)

NAME = "Hitman_Head_01"
BLUE = np.array([0.55, 0.78, 1.0], np.float32)       # light blue, multiplied by the skin's own brightness

def head_texture():
    """The game's own Hitman_Head_01 as an RGBA PIL image (clean C1_1)."""
    import c47spk as S, c47_head_textures as HT
    tex = HT.pack_textures(HT.DEFAULT_LEVEL)
    ids = {t for path, sel in HT.head_faces(S.Level(HT.DEFAULT_LEVEL)) for t, uv in sel}
    for t in sorted(ids):
        name, im = HT.decode_paln(tex[t])
        if name.lower().startswith(NAME.lower()): return im
    raise ValueError("%s not found among the head textures %s" % (NAME, sorted(ids)))

def tint(im):
    a = np.asarray(im.convert("RGBA")).astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    skin = (r > g) & (g > b) & (r - b > 25)
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    out = a.copy()
    k = np.clip(lum * 1.35, 0, 255)[..., None] * BLUE                       # a little brighter: a pale, cartoon blue
    out[..., :3] = np.where(skin[..., None], np.clip(k, 0, 255), a[..., :3])
    return Image.fromarray(out.astype(np.uint8), "RGBA")

def write(outdir):
    os.makedirs(outdir, exist_ok=True)
    im = tint(head_texture())
    im = im.resize((im.width * 4, im.height * 4), Image.BICUBIC)
    p = os.path.join(outdir, NAME + ".png"); im.save(p)
    return p

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1].startswith("-"):
        print(__doc__); sys.exit(1)
    print(write(sys.argv[1]))
