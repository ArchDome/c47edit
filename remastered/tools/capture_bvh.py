"""Record 47 IN THE GAME to BVH: the pose the engine finally draws every frame (after the walk blends, the foot IK, the
mod's head turn), for Blender or tools/bvh_sheet.py - next to the clip it came from (tools/anm_bvh.py), so it shows
WHERE a movement falls apart: in the clip itself, or in what the engine does with it.

python tools/capture_bvh.py [scenario ...] [--stock] [--plain] [--fps N] [--out DIR] [--sheet]

  scenario  walk, back, strafe_l, strafe_r, diag_l, diag_r, crouch, crouch_d, turn (standing, the camera turned at
            150 deg/s: the head and the body turn), look (standing, the camera turned slowly 60 deg/s)
            default: all of them
  --stock   no mod plugins (the game's own behaviour)          --plain  the TEST C1_4 (C47's stock clips only)
  --fps N   game frames a second, lockstep (default 30); the BVH plays at the same rate
  --out DIR default tools/_tmp_bvh/capture/ (git-ignored: game data)
  --sheet   also draw each one with tools/bvh_sheet.py (12 frames from the middle second)
Default level: the crouch-ported C1_4 street (Contracts' RR_* clips, as the playtest builds have them), plugins:
the worktree's c47turn + c47menu with the test install's inis. One test game; muted; the mouse is posted to the
game window only (the real mouse never moves). Runs about 1 minute.
"""
import math, os, struct, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "re")); sys.path.insert(0, os.path.join(HERE, "tests"))
import headless
import anm_bvh as B

OUT = os.path.join(HERE, "_tmp_bvh", "capture")
BONES = ["Ground", "Bip01", "Pelvis", "Spine", "Spine1", "Neck", "Head", "LClavicle", "LUpperArm", "LLowerArm", "LHand",
         "LFinger0", "LFinger1", "LFinger2", "RClavicle", "RUpperArm", "RLowerArm", "RHand", "RFinger0", "RFinger1",
         "RFinger2", "LThigh", "LCalf", "LFoot", "LToe", "RThigh", "RCalf", "RFoot", "RToe"]   # 47's pose array order
SCEN = {  # name: (keys held, seconds, camera deg/s)
    "walk": (("forward",), 3.0, 0), "back": (("turn180", "back"), 3.0, 0), "strafe_l": (("left",), 3.0, 0),
    "strafe_r": (("right",), 3.0, 0), "diag_l": (("forward", "left"), 3.0, 0), "diag_r": (("forward", "right"), 3.0, 0),
    "crouch": (("ctrl", "forward"), 4.0, 0), "crouch_d": (("ctrl", "right"), 4.0, 0),
    # (walk-compare) every direction of the crouch (hold Ctrl) and the sneak ("sneak" = Space toggled first)
    "crouch_back": (("turn180", "ctrl", "back"), 4.0, 0), "crouch_l": (("ctrl", "left"), 4.0, 0),
    "crouch_r": (("ctrl", "right"), 4.0, 0), "crouch_dl": (("ctrl", "forward", "left"), 4.0, 0),
    "crouch_dr": (("ctrl", "forward", "right"), 4.0, 0),
    "sneak": (("sneak", "forward"), 4.0, 0), "sneak_back": (("turn180", "sneak", "back"), 4.0, 0),
    "sneak_l": (("sneak", "left"), 4.0, 0), "sneak_r": (("sneak", "right"), 4.0, 0),
    "sneak_dl": (("sneak", "forward", "left"), 4.0, 0), "sneak_dr": (("sneak", "forward", "right"), 4.0, 0),
    "turn": ((), 3.0, 150), "look": ((), 4.0, 60)}


def T(m):
    return [[m[j][i] for j in range(3)] for i in range(3)]


def main():
    args = sys.argv[1:]
    def opt(k, d=None):
        if k in args:
            i = args.index(k); v = args[i + 1]; del args[i:i + 2]; return v
        return d
    fps = int(opt("--fps", "30")); out = opt("--out", OUT)
    sets = []                                   # --set Section.Key=value (c47turn.ini of this run), repeatable; adds _<value> to the file names
    while "--set" in args: sets.append(opt("--set"))
    flags = {a for a in args if a.startswith("--")}; names = [a for a in args if not a.startswith("--")] or list(SCEN)
    bad = [n for n in names if n not in SCEN]
    if bad: sys.exit("unknown scenario %s; known: %s" % (bad, ", ".join(SCEN)))
    os.makedirs(out, exist_ok=True)
    import test_walk_feet as W
    plugins, tmp = ([], None) if "--stock" in flags else W.plugin_set(None)
    for kv in sets:
        sec, rest = kv.split(".", 1); key, val = rest.split("=", 1)
        ini = os.path.join(tmp, "c47turn.ini"); lines = open(ini).read().splitlines() if os.path.exists(ini) else []
        if "[%s]" % sec not in lines: lines.append("[%s]" % sec)
        lines = [l for l in lines if not l.startswith(key + "=")]; lines.insert(lines.index("[%s]" % sec) + 1, "%s=%s" % (key, val))
        open(ini, "w").write("\n".join(lines) + "\n")
    level = "C1_HongKong/C1_4.zip" if "--plain" in flags else W.ported_level()
    g = headless.Game(level, lock=True, deterministic=1.0 / fps, cmds=["god 1", "invisible 1"], plugins=plugins)
    written = []
    try:
        g.advance(2); g.press("esc"); g.advance(1)
        r = headless.wintypes.RECT(); headless.u32.GetClientRect(g.hwnd, headless.ctypes.byref(r)); cx, cy = r.right // 2, r.bottom // 2
        headless.u32.PostMessageW(g.hwnd, 0x001C, 1, 0); headless.u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(2)
        h = g.hero(); m0 = g.p.read(h + 0x8c4, 36); p0 = g.hero_pos()
        def home(flip=False):                    # flip: turned round (47's start has a wall behind him)
            m = struct.pack("<9f", *[-v if i % 3 != 1 else v for i, v in enumerate(struct.unpack("<9f", m0))]) if flip else m0
            bm = g.remote.alloc(m + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", p0[0], p0[1] + 10.0, p0[2]) + bytes(4))
            g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (bm, bp), this=h); g.step(20)
        def grab():
            skin = g.p.u32(h + 0x1f6); arr = g.p.u32(skin + 0x18); n = g.p.u32(skin)
            pz = struct.unpack("<%df" % (12 * n), g.p.read(arr, 0x30 * n))
            # 12 floats a bone: model-space translation, then the 3 columns of its rotation (input column j at 9-3j)
            bones = [((pz[12 * b], pz[12 * b + 1], pz[12 * b + 2]),
                      [[pz[12 * b + 9 - 3 * j + i] for j in range(3)] for i in range(3)]) for b in range(min(n, len(BONES)))]
            w = struct.unpack("<9f", g.p.read(h + 0x8c4, 36)); wp = g.hero_pos()
            Mw = T([list(w[0:3]), list(w[3:6]), list(w[6:9])])        # rows -> columns: world = Mw * model + pos
            return bones, Mw, wp
        for name in names:
            keys, secs, dps = SCEN[name]
            home("turn180" in keys); g.advance(0.5)
            for k in keys:
                if k == "turn180": pass
                elif k == "sneak": g.press("sneak"); g.advance(0.5)          # Space toggles the sneak
                else: g.key_down(k)
            g.advance(0.3)
            caps = []; acc = 0.0; clips = set()
            for i in range(round(secs * fps)):
                if dps:
                    acc += dps / fps / 0.03125; px = int(acc); acc -= px       # 0.03125 deg a mouse pixel
                    headless.u32.PostMessageW(g.hwnd, 0x0200, 0, ((cy & 0xffff) << 16) | ((cx + px) & 0xffff))
                g.step(1); caps.append(grab())
                slot = g.p.u32(h + 0x945)                       # the clip in 47's main slot (walk-compare notes)
                if slot:
                    try: clips.add(g.p.read(g.p.u32(slot), 48).split(b"\0")[0].decode("latin-1"))
                    except Exception: pass
            for k in keys:
                if k not in ("sneak", "turn180"): g.key_up(k)
            if "sneak" in keys: g.press("sneak")
            g.advance(0.5)
            print("%s: clips in +0x945: %s" % (name, sorted(clips)))
            # BVH: root Bip01 (moved and turned as in the world, seen from his facing at the first frame - like a clip),
            # the rest local to the parent; bone offsets from the first frame
            b0 = caps[0][0]; idx = {n: i for i, n in enumerate(BONES)}
            order = ["Bip01"]
            while True:
                add = [n for n in BONES if n not in order and n in B.PARENT and B.PARENT[n] in order and idx[n] < len(b0)]
                if not add: break
                order += add
            def local(bones, n):
                (tp, Rp), (tc, Rc) = bones[idx[B.PARENT[n]]], bones[idx[n]]
                return T(Rp), tp, tc, Rc
            offsets = {}
            for n in order[1:]:
                Rpt, tp, tc, _ = local(b0, n)
                offsets[n] = tuple(sum(Rpt[i][k] * (tc[k] - tp[k]) for k in range(3)) for i in range(3))
            frames = []
            mm = lambda a, b: [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
            mv = lambda a, v: [sum(a[i][k] * v[k] for k in range(3)) for i in range(3)]
            M0t = T(caps[0][1]); w0 = caps[0][2]                  # in his facing at the first frame (as the clips)
            for bones, Mw, wp in caps:
                tb, Rb = bones[idx["Bip01"]]
                # the world step came out with x and z swapped (travel heading = 90 deg - the true one: measured on W / A / D /
                # W+A / W+D, tools/walk_gifs.py), so swap them; the hips' own offset (model space) is right as it was
                hm = mv(M0t, mv(Mw, tb)); dw = mv(M0t, [b - c for b, c in zip(wp, w0)])
                pos = (hm[0] + dw[2], hm[1] + dw[1], hm[2] + dw[0])
                fr = {"Bip01": (pos, mm(M0t, mm(Mw, Rb)))}
                for n in order[1:]:
                    Rpt, _, _, Rc = local(bones, n)
                    fr[n] = [[sum(Rpt[i][k] * Rc[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
                frames.append(fr)
            path = os.path.join(out, "%s%s%s.bvh" % (name, "_stock" if "--stock" in flags else "", "".join("_" + kv.replace(".", "_").replace("=", "") for kv in sets)))
            B.write_bvh(path, order, B.PARENT, offsets, frames, fps)
            written.append(path); print("%s: %d frames -> %s" % (name, len(frames), path))
    finally:
        g.close()
    if "--sheet" in flags:
        for p in written:
            n = len(open(p).read().split("MOTION")[1].splitlines()) - 3
            a = max(0, n // 2 - fps // 2)
            subprocess.run([sys.executable, os.path.join(HERE, "bvh_sheet.py"), p, "--frames", "%d-%d" % (a, a + fps - 1)])

if __name__ == "__main__":
    main()
