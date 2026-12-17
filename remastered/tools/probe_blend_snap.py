"""Throwaway probe (research re-anim-blend): how big is the pose change from one drawn frame to the next when the player
changes direction / speed? For every bone: the angle between its parent-relative rotation in frame i-1 and frame i
(the engine's final pose array [[hero+0x1f6]+0x18], 12 floats a bone), max over the 29 bones, per frame, around a key
change at frame SWITCH. A steady walk gives the baseline (the clip's own fastest bone); a hard snap is a frame far
above it, a cross-fade spreads the change over ~8 frames.

python tools/probe_blend_snap.py [--stock] [--only W>WA,W>S] [--fps 30] [--from rows.pkl]

Also logs per frame: slot pointer hero+0x945, its clip handle (dword at the slot), hero+0x2e45 (the engine's "current
clip" identity for its pose fade, written by the 0xfde2cf0 path) and the slot's clip name. Lockstep, muted, one test
game, mouse posted to the game window only (headless.Game). No screenshots (they cost real time: see contracts-walk 5c).
"""
import math, os, pickle, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "re")); sys.path.insert(0, os.path.join(HERE, "tests"))
import headless
import anm_bvh as B
from test_fp_jitter import arg, plugin_set

BONES = ["Ground", "Bip01", "Pelvis", "Spine", "Spine1", "Neck", "Head", "LClavicle", "LUpperArm", "LLowerArm", "LHand",
         "LFinger0", "LFinger1", "LFinger2", "RClavicle", "RUpperArm", "RLowerArm", "RHand", "RFinger0", "RFinger1",
         "RFinger2", "LThigh", "LCalf", "LFoot", "LToe", "RThigh", "RCalf", "RFoot", "RToe"]
# tag: (keys held first, keys pressed at SWITCH, keys released at SWITCH, turned round first)
PH = {"W": (("forward",), (), (), False),
      "W>WA": (("forward",), ("left",), (), False), "W>WD": (("forward",), ("right",), (), False),
      "WA>W": (("forward", "left"), (), ("left",), False), "W>A": (("forward",), ("left",), ("forward",), False),
      "W>S": (("forward",), ("back",), ("forward",), False), "W>stop": (("forward",), (), ("forward",), False),
      "stop>W": ((), ("forward",), (), False), "W>RW": (("forward",), ("run",), (), False),
      "W>cW": (("forward",), ("ctrl",), (), False), "cW>cWA": (("ctrl", "forward"), ("left",), (), False)}
SWITCH = 45
PAR = [None if n == "Ground" else B.PARENT.get(n) for n in BONES]


def rot(pose, b):                                   # 3x3 stored as columns
    r = pose[12 * b + 3:12 * b + 12]
    return [[r[3 * j + i] for j in range(3)] for i in range(3)]


def mul(a, b): return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
def tr(a): return [[a[j][i] for j in range(3)] for i in range(3)]


def local(pose, b):
    p = PAR[b]
    return rot(pose, b) if p is None else mul(tr(rot(pose, BONES.index(p))), rot(pose, b))


def ang(a, b):                                      # angle between two rotations, degrees
    m = mul(tr(a), b); c = (m[0][0] + m[1][1] + m[2][2] - 1) / 2
    return math.degrees(math.acos(max(-1.0, min(1.0, c))))


def cstr(g, a):
    try: return g.p.read(a, 48).split(b"\0")[0].decode("latin-1")
    except Exception: return "?"


def run(names, stock, fps):
    plugins, tmp = ([], None) if stock else plugin_set(None)
    import test_walk_feet as W
    level = W.ported_level()
    res = {}
    g = headless.Game(level, lock=True, deterministic=1.0 / fps, cmds=["god 1", "invisible 1"], plugins=plugins)
    try:
        g.advance(2); g.press("esc"); g.advance(1)
        h = g.hero(); m0 = g.p.read(h + 0x8c4, 36); p0 = g.hero_pos()
        m180 = struct.pack("<9f", *[(-v if k % 3 != 1 else v) for k, v in enumerate(struct.unpack("<9f", m0))])
        def home(flip):
            bm = g.remote.alloc((m180 if flip else m0) + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", p0[0], p0[1] + 10.0, p0[2]) + bytes(4))
            g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (bm, bp), this=h); g.step(20)
        def frame():
            g.step(1)
            skin = g.p.u32(h + 0x1f6); arr = g.p.u32(skin + 0x18); n = g.p.u32(skin)
            pose = struct.unpack("<%df" % (12 * n), g.p.read(arr, 0x30 * n))
            slot = g.p.u32(h + 0x945); hd = g.p.u32(slot) if slot else 0
            return pose, g.time(), slot, hd, g.p.u32(h + 0x2e45), (cstr(g, hd) if hd else "-")
        for tag in names:
            keys, press, rel, flip = PH[tag]
            home(tag.startswith("W>S")); g.advance(0.5)
            for k in keys: g.key_down(k)
            g.advance(0.8)
            rows = []
            for i in range(90):
                if i == SWITCH:
                    for k in press: g.key_down(k)
                    for k in rel: g.key_up(k)
                rows.append(frame())
            for k in keys + press:
                if k not in rel: g.key_up(k)
            g.advance(0.8)
            res[tag] = rows
    finally:
        g.close()
        if tmp:
            import shutil; shutil.rmtree(tmp, ignore_errors=True)
    return res


def report(res):
    for tag, rows in res.items():
        d = []; dt = []
        for i in range(1, len(rows)):
            a, b = rows[i - 1][0], rows[i][0]
            per = [(ang(local(a, k), local(b, k)), k) for k in range(len(BONES))]
            m = max(per)
            hips = math.dist(a[12 * 1:12 * 1 + 3], b[12 * 1:12 * 1 + 3])
            d.append((m[0], BONES[m[1]], hips)); dt.append(rows[i][1] - rows[i - 1][1])
        base = [x[0] for x in d[10:40]]            # steady state before the switch
        print("== %s   steady frame-to-frame max (30 frames before): mean %.1f max %.1f deg" % (tag, sum(base) / len(base), max(base)))
        print("   frame dt(ms) maxdeg bone      hipsmove(cm) slot_ptr clip(+0x945)                 +0x2e45")
        for i in range(SWITCH - 3, SWITCH + 14):
            r = rows[i + 1]
            print("   %3d  %5.1f  %6.1f  %-9s %7.2f   %x %-28s %x" % (i, dt[i] * 1000, d[i][0], d[i][1], d[i][2], r[2], r[5][:28], r[4]))
        post = [x[0] for x in d[SWITCH:SWITCH + 14]]
        print("   after the switch: max %.1f deg in one frame (%.1fx the steady max), sum of per-frame max over 14 frames %.0f deg"
              % (max(post), max(post) / max(base), sum(post)))


def main():
    stock = "--stock" in sys.argv; fps = int(arg("--fps", "30"))
    only = arg("--only"); names = only.split(",") if only else list(PH)
    out = os.path.join(HERE, "test-results", "probe_blend_snap" + ("_stock" if stock else ""))
    os.makedirs(out, exist_ok=True)
    src = arg("--from")
    res = pickle.load(open(src, "rb")) if src else run(names, stock, fps)
    if not src: pickle.dump(res, open(os.path.join(out, "rows.pkl"), "wb"))
    report(res)


if __name__ == "__main__":
    main()
