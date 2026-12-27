r"""Before / after shots of the C5_1 theatre wall (owner snapshot 009 of playtest 038) for the low-res texture boost, headless on the hidden desktop.
  python tools/c47_tex_theatre_shots.py [VARIANT,...] [YAW,...]        variants: stock (original textures) | old (the pack's 4x files) | new (c47_tex_lowres_boost output)
Reads folders tools/test-results/bw/{old,new} (4 PNGs each, partial packs: every other texture stays original), writes tools/test-results/bw/shot_<variant>_<yawIdx>.png.
47 is placed at the snapshot position (293.5, 514, 551.4) facing each YAW (degrees; the engine's yaw sign is not known, so several are shot in one boot).
Run only with the owner's game off the GPU: C47_LOW_PRIO=1, sound off, hidden desktop."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); WT = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(HERE, "re"), os.path.join(HERE, "tests")]
import c47_tex_context as X
from gfx_common import GFX, start_early, SCRIPTS
import numpy as np
BW = os.path.join(WT, "tools", "test-results", "bw")
POS = (293.5, 514.0, 551.4)
def shoot_late(*a, **k):
    """c47_tex_context.shoot with the level's opening cutscene played out first (the gate intro owns the camera for ~a minute; placing 47 earlier shows only the gate)."""
    import inspect
    src = inspect.getsource(X.shoot).replace("g.step(30);", "g.step(30); g.advance(TIME);")
    ns = dict(X.__dict__); ns["TIME"] = float(os.environ.get("C47_INTRO_S", "70")); exec(src, ns)
    return ns["shoot"](*a, **k)

def main():
    """47 at the snapshot-009 hero position after the opening gate cutscene has played out (game time 75 s, as in the snapshot), facing each of
    4 candidate directions derived from the snapshot yaw (154.3 deg; the engine's yaw convention is not known, so all are shot in one boot).
    One boot per variant; writes shot_<variant>_<k>.png (k = 0..3)."""
    import math, shutil, headless, c47_tex_context as X
    from gfx_common import GFX, start_early, SCRIPTS
    from PIL import Image
    variants = (sys.argv[1] if len(sys.argv) > 1 else "stock,old,new").split(",")
    yaw = math.radians(154.3); s, c = math.sin(yaw), math.cos(yaw)
    dirs = [(s, c), (-s, -c), (c, s), (-c, -s)]
    ini = os.path.join(SCRIPTS, "c47gfx.ini")
    for v in variants:
        bak = ini + ".shot_bak"; shutil.copy2(ini, bak)
        try:
            base = open(os.path.join(HERE, "presets", "graphics.ini"), newline="").read().replace("\r\n", "\n")
            base = base.replace("TextureReplace=1", "TextureReplace=0") if v == "stock" else base.replace("TextureFolder=textures", "TextureFolder=" + os.path.join(BW, v))
            with open(ini, "w", newline="") as f: f.write(base.replace("\n", "\r\n"))
            g = start_early("%s/C5_1.zip" % X.DIRS["C5"], GFX, v == "stock", lock=True, cmds=["god 1", "invisible 1"], timeout=240, res="1280x720")
            try:
                g.step(30); g.advance(float(os.environ.get("C47_INTRO_S", "75")))
                for k, d in enumerate(dirs):
                    for _ in range(2): X.hero_place(g, POS, d); g.advance(0.6)
                    a = g.sysinterface() + 0xa75; old = g.p.read(a, 4); g.p.write(a, bytes(4)); g.step(2)
                    try: g.shot(os.path.join(BW, "shot_%s_%d.png" % (v, k)))
                    finally: g.p.write(a, old)
                    print(v, k, "done", flush=True)
            finally: g.close()
        finally:
            shutil.copy2(bak, ini); os.remove(bak)
if __name__ == "__main__": main()
