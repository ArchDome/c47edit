r"""One-off probe: render the same spot with different c47gfx settings to find what makes 47's face look faceted.
python tools/c47_faceting_probe.py [LEVEL e.g. C3_1]  [VARIANTS e.g. stock,preset,soft0,soft25 [TAG]] -> tasks/notes/img/<TAG>_<variant>.png + <TAG>_all.png (default TAG faceting)
softN = CharLight=3, CharAmbient 15, CharGain 100, CharSoften N
Variants: stock (no c47gfx at all), preset (tools/presets/graphics.ini), no_ao (AmbientOcclusion=0), no_post (every [Post] effect off, Preset=0),
no_charlight (CharLight=0), no_light (whole [Light] CharLight / ShadowSoft off + no_post),
smooth (preset + [Light] CharSmooth=1: smooth.rs averages the face colours per shared vertex), smooth_raw (CharSmooth=1 with CharLight / ShadowSoft off),
smoothNN (preset + CharSmooth=1, CharSmoothAngle=NN). Extra argument 4: camera dolly in frames to step forward (0 = the start shot)."""
import os, re, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); WT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, "re")); sys.path.insert(0, os.path.join(HERE, "tests"))
import headless
from gfx_common import GFX, start_early, SCRIPTS
from PIL import Image
CRLF = chr(13) + chr(10); LF = chr(10)
DIRS = {"C0": "C0_Training", "C1": "C1_HongKong", "C2": "C2_RotterdamHarbor", "C3": "C3_BudapestHotel", "C4": "C4_ColombianRainForest", "C5": "C5_Sanitarium"}
OUT = os.path.join(WT, "tasks", "notes", "img")

def setkey(txt, section, key, val):
    out = []; cur = None
    for l in txt.split(LF):
        m = re.match(r"\[(\w+)\]", l)
        if m: cur = m.group(1)
        if cur == section and re.match(r"%s=" % key, l): l = "%s=%s" % (key, val)
        out.append(l)
    return LF.join(out)

POST_OFF = ["ColorGrade", "FilmGrain", "Bloom", "Antialias", "AmbientOcclusion", "Sharpen", "Vignette", "LevelGrade", "DepthHaze", "Tonemap"]
def variant(base, name):
    t = base.replace("TextureReplace=1", "TextureReplace=0")             # same (original) textures everywhere
    if name == "no_ao": t = setkey(t, "Post", "AmbientOcclusion", "0")
    if name in ("no_post", "no_light"):
        for k in POST_OFF: t = setkey(t, "Post", k, "0")
        t = setkey(t, "Post", "Preset", "0")
    if name in ("no_charlight", "no_light"): t = setkey(t, "Light", "CharLight", "0"); t = setkey(t, "Light", "ShadowSoft", "0")
    if name.startswith("smooth"):
        if name == "smooth_raw": t = setkey(t, "Light", "CharLight", "0"); t = setkey(t, "Light", "ShadowSoft", "0")
        ang = re.match(r"smooth(\d+)$", name)
        t = t.replace("[Light]" + LF, "[Light]" + LF + "CharSmooth=1" + LF + ("CharSmoothAngle=%s" % ang.group(1) + LF if ang else ""))
    m = re.match(r"soft(\d+)$", name)
    if m:      # CharLight=3 (custom) with the same ambient floor as mode 1 (0.15) and gain 1.0; only CharSoften (toward the polygon mean) varies
        t = setkey(t, "Light", "CharLight", "3"); t = setkey(t, "Light", "CharAmbient", "15"); t = setkey(t, "Light", "CharGain", "100")
        t = setkey(t, "Light", "CharSoften", m.group(1))
    return t

def main():
    level = sys.argv[1] if len(sys.argv) > 1 else "C3_1"
    NAMES = sys.argv[2].split(",") if len(sys.argv) > 2 else ["stock", "preset", "no_ao", "no_post", "no_charlight", "no_light"]
    TAG = sys.argv[3] if len(sys.argv) > 3 else "faceting"
    ini = os.path.join(SCRIPTS, "c47gfx.ini"); bak = ini + ".facet_bak"; shutil.copy2(ini, bak)
    base = open(os.path.join(HERE, "presets", "graphics.ini"), newline="").read().replace(CRLF, LF)
    os.makedirs(OUT, exist_ok=True); shots = []
    try:
        for name in NAMES:
            with open(ini, "w", newline="") as f: f.write(variant(base, name).replace(LF, CRLF))
            g = start_early("%s/%s.zip" % (DIRS[level[:2]], level), GFX, name == "stock", lock=True, cmds=["god 1", "invisible 1"], timeout=240, res="1280x720")
            try:
                g.step(30); g.advance(1.4)
                a = g.sysinterface() + 0xa75; old = g.p.read(a, 4); g.p.write(a, bytes(4)); g.step(2)
                p = os.path.join(OUT, "%s_%s.png" % (TAG, name))
                try: g.shot(p)
                finally: g.p.write(a, old)
                st = [g.plugin_call(GFX, "c47gfx_rast", (910 + i,)) for i in range(10)] if name != "stock" else []
                shots.append((name, p)); print(name, "ok", "smooth stats (polys, flushes, verts, split, changed, dsum, shared, -, blendflush, mvflush):", st, flush=True)
            finally: g.close()
    finally:
        shutil.copy2(bak, ini); os.remove(bak)
    W = Image.new("RGB", (1280 * 2, 720 * 3))
    for k, (n, p) in enumerate(shots): W.paste(Image.open(p).convert("RGB"), ((k % 2) * 1280, (k // 2) * 720))
    W.thumbnail((2000, 2000)); W.save(os.path.join(OUT, "%s_all.png" % TAG))

if __name__ == "__main__":
    main()
