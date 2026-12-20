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
    """Spot = the biggest face group of Wall_56 in C5_1 (c47_tex_context.locate), 47 about 3.5 m from it; the stand that gave a picture for the first
    variant is reused for the others. (A direct teleport to the snapshot's hero position gave only the level's iron-gate intro view.)"""
    variants = (sys.argv[1] if len(sys.argv) > 1 else "stock,old,new").split(",")
    info = X.locate("C5_1", "Wall_56"); print("spot", info, flush=True)
    only = None
    for v in variants:
        ini = os.path.join(SCRIPTS, "c47gfx.ini")
        def edit(base, v=v):
            if v == "stock": return base.replace("TextureReplace=1", "TextureReplace=0")
            return base.replace("TextureFolder=textures", "TextureFolder=" + os.path.join(BW, v))
        out = os.path.join(BW, "spot_%s.png" % v)
        only = shoot_late("C5_1", info, out, edit=edit, stock=(v == "stock"), only=only); print(v, "stand", only, flush=True)
if __name__ == "__main__": main()
