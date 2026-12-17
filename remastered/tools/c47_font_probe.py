r"""Probe: subtitle text with [Render] FontNearest 0 vs 1 (the vertical streak left of glyphs). python tools/c47_font_probe.py -> tasks/notes/img/tex016/font_{0,1}.png
(+ font_crop_{0,1}.png 4x of the subtitle strip, font_pair.png). Starts C1_4 muted, hidden; writes a line to the HUD like the dialog does (see tests/test_subtitle_hold.py)."""
import os, re, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); WT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, "tests")); sys.path.insert(0, os.path.join(HERE, "re")); sys.path.insert(0, HERE)
import headless, mem
import numpy as np
from PIL import Image
from gfx_common import GFX, start_early, SCRIPTS
import test_checkpoint as tc
from test_subtitle_clear import subtitle_window
OUT = os.path.join(WT, "tasks", "notes", "img", "tex016")
LINE = b"Yes - unfortunately, I have to settle an account, so there will be no sight seeing! AVA Yay"

def setkey(t, k, v): return re.sub(r"(?m)^%s=.*$" % k, "%s=%s" % (k, v), t)

def shoot(v):
    g = start_early("C1_HongKong/C1_4.zip", GFX, False, lock=True, timeout=240, cmds=["god 1"])
    try:
        g.advance(3)
        mid, a1, a2 = tc._msg(g, "MSG_WRITESUBTITLE"), tc._msg(g, "MSG_OSDADDOWNER"), tc._msg(g, "MSG_OSDREMOWNER"); osd = 0
        for base, size, typ in mem.regions(g.p):
            if osd or typ != 0x20000 or size > 64 << 20: continue
            try: buf = np.frombuffer(g.p.read(base, size), dtype="<u4")
            except OSError: continue
            for i in np.nonzero(buf == a1)[0]:
                if i + 5 < len(buf) and buf[i + 1] == a2 and buf[i + 5] == mid: osd = base + 4 * int(i) - 0x150; break
        g.remote.call(g.p.u32(g.p.u32(osd) + 0x64), (g.remote.alloc(LINE + b"\0"),), this=osd)
        tc.run(g, 1.0)
        p = os.path.join(OUT, "font_%s.png" % v); g.shot(p); return p
    finally: g.close()

def main():
    os.makedirs(OUT, exist_ok=True)
    ini = os.path.join(SCRIPTS, "c47gfx.ini"); bak = ini + ".font_bak"
    if os.path.exists(bak): shutil.copy2(bak, ini)
    shutil.copy2(ini, bak)
    base = open(os.path.join(HERE, "presets", "graphics.ini"), newline="").read().replace("\r\n", "\n")
    ps = []
    try:
        for v in ("0", "1"):
            t = setkey(setkey(base, "FontNearest", v), "TextureLog", "1")
            with open(ini, "w", newline="") as f: f.write(t.replace("\n", "\r\n"))
            ps.append(shoot(v)); print(v, "ok", flush=True)
    finally:
        shutil.copy2(bak, ini); os.remove(bak)
    ims = [Image.open(p).convert("RGB") for p in ps]; w, h = ims[0].size
    box = (0, int(h * 0.88), int(w * 0.6), h)
    cr = [i.crop(box).resize(((box[2] - box[0]) * 3, (box[3] - box[1]) * 3), Image.NEAREST) for i in ims]
    pair = Image.new("RGB", (cr[0].width, cr[0].height * 2)); pair.paste(cr[0], (0, 0)); pair.paste(cr[1], (0, cr[0].height)); pair.save(os.path.join(OUT, "font_pair.png"))
    print(w, h, np.abs(np.asarray(ims[0], int) - np.asarray(ims[1], int)).mean())

if __name__ == "__main__":
    main()
