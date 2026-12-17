r"""Probe: does TextureFilterAll / TextureFilter blur the main-menu logo and the font? Shoots the main menu with the graphics preset's filters
on and off. python tools/c47_menu_filter_probe.py [VARIANTS=on,off] -> tasks/notes/img/menufilter_<variant>.png (+ texture log text)
Variants: on (preset) | off (TextureFilter=0, TextureFilterAll=0). Game is muted (no sound), hidden window."""
import os, re, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); WT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, "tests")); sys.path.insert(0, os.path.join(HERE, "re"))
import headless
from gfx_common import GFX, start_early, SCRIPTS
OUT = os.path.join(WT, "tasks", "notes", "img")

def setkey(t, k, v):
    return re.sub(r"(?m)^%s=.*$" % k, "%s=%s" % (k, v), t)

def main():
    names = (sys.argv[1] if len(sys.argv) > 1 else "on,off").split(",")
    ini = os.path.join(SCRIPTS, "c47gfx.ini"); bak = ini + ".menu_bak"
    if os.path.exists(bak): shutil.copy2(bak, ini)
    shutil.copy2(ini, bak)
    base = open(os.path.join(HERE, "presets", "graphics.ini"), newline="").read().replace("\r\n", "\n")
    try:
        for n in names:
            t = setkey(base, "TextureLog", "1")
            if n == "post0": t = setkey(t, "Preset", "0")
            if n == "msaa0": t = setkey(t, "MSAA", "0")
            if n == "off": t = setkey(setkey(t, "TextureFilter", "0"), "TextureFilterAll", "0")
            with open(ini, "w", newline="") as f: f.write(t.replace("\n", "\r\n"))
            g = start_early(None, GFX, False, lock=True, timeout=120, res=os.environ.get("C47_PROBE_RES", "640x480"))
            try:
                for i, st in enumerate(g.MENU_TO_LEVEL_LIST.split(",")):
                    if st.startswith("w"): g.advance(float(st[1:]))
                    else: g.press(st); g.advance(0.4)
                    if i in (8, 12):
                        p = os.path.join(OUT, "menufilter_%s_%d.png" % (n, i)); g.shot(p); print(n, i, "ok", flush=True)
            finally:
                g.close()
    finally:
        shutil.copy2(bak, ini); os.remove(bak)

if __name__ == "__main__":
    main()
