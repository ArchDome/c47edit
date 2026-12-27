"""Skeleton GIFs + numbers for the walk / sneak / crouch comparison (tasks/notes/walk-compare.md).

python tools/walk_gifs.py [action ...] [--out DIR] [--list] [--rig]

Reads BVH files (tools/_tmp_bvh/walk/<clip>.bvh from tools/anm_bvh.py = a clip of the Contracts set as ported to
47's skeleton (RR_*) or C47's stock clip; tools/_tmp_bvh/capture/<scenario>.bvh from tools/capture_bvh.py = what the
game finally draws), cuts ONE cycle out of each and draws 47 as a stick figure, side / front / top view, phase-locked:
left Contracts clip | middle what the mod draws in game | right C47's stock clip (where one exists). Blue = 47's left
side, red = right. The floor ticks scroll with the root motion, so a planted foot stays on its tick and a sliding
foot visibly slides. Prints one table row per source: cycle time, speed, where hips / chest / feet point relative to
the travel direction, stride, arm swing and the stance foot's slide. Output tools/test-results/walk-gifs/ (git-ignored:
the images come from game data). --rig: the skeleton's bone names + hierarchy, turning, walking (skeleton_rig.gif).
Everything is read from local files; nothing is sent anywhere.
"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from PIL import Image, ImageDraw, ImageFont
import bvh_sheet as S

CLIPS = os.path.join(HERE, "_tmp_bvh", "walk"); CAP = os.path.join(HERE, "_tmp_bvh", "capture")
OUT = os.path.join(HERE, "test-results", "walk-gifs")
# action: (title, contracts clip, capture scenario, C47 stock clip or None)
ACTIONS = {
    "walk":       ("walk forward (W)", "Walk_Forward", "walk", "C47_Walk_Forward"),
    "walk_back":  ("walk back (S)", "RR_Walk_Backward", "back", "Run_Backward"),
    "strafe_l":   ("strafe left (A)", "RR_Walk_Strafe_Left", "strafe_l", "Walk_Left"),
    "strafe_r":   ("strafe right (D)", "RR_Walk_Strafe_Right", "strafe_r", "Walk_Right"),
    "diag_l":     ("walk forward-left (W+A)", "RR_Walk_Fwd45_Left", "diag_l", "C47_Walk_Forward"),
    "diag_r":     ("walk forward-right (W+D)", "RR_Walk_Fwd45_Right", "diag_r", "C47_Walk_Forward"),
    "sneak":      ("sneak forward (Space, W)", "RR_Sneak_Forward", "sneak", "Sneak_Forward"),
    "sneak_back": ("sneak back (Space, S)", "RR_Sneak_Backward", "sneak_back", "Sneak_Backward"),
    "sneak_l":    ("sneak left (Space, A)", "RR_Sneak_Left", "sneak_l", "Sneak_Left"),
    "sneak_r":    ("sneak right (Space, D)", "RR_Sneak_Right", "sneak_r", "Sneak_Right"),
    "sneak_dl":   ("sneak forward-left (Space, W+A)", "RR_Sneak_Fwd45_Left", "sneak_dl", "Sneak_Forward"),
    "sneak_dr":   ("sneak forward-right (Space, W+D)", "RR_Sneak_Fwd45_Right", "sneak_dr", "Sneak_Forward"),
    "crouch":     ("crouch-walk forward (Ctrl, W)", "RR_Crouch_Forward", "crouch", None),
    "crouch_back": ("crouch-walk back (Ctrl, S)", "RR_Crouch_Backwards", "crouch_back", None),
    "crouch_l":   ("crouch-walk left (Ctrl, A)", "RR_Crouch_Strafe_Left", "crouch_l", None),
    "crouch_r":   ("crouch-walk right (Ctrl, D)", "RR_Crouch_Strafe_Right", "crouch_r", None),
    "crouch_dl":  ("crouch-walk forward-left (Ctrl, W+A)", "RR_Crouch_Fwd45_Left", "crouch_dl", None),
    "crouch_dr":  ("crouch-walk forward-right (Ctrl, W+D)", "RR_Crouch_Fwd45_Right", "crouch_dr", None),
}
W_, H_ = 168, 156          # one view panel
NFR = 20                   # GIF frames a cycle
FPS = 15                   # GIF frame rate
# BVH frame: forward = -z (Walk_Forward root motion is (0, 0, -149)), 47's left = +x (Walk_Left moves +x)


class Seq:
    """Joint positions a frame (cm, BVH frame), one source."""
    def __init__(self, path):
        self.joints, frames, self.ft = S.parse(path)
        self.names = [j["name"] for j in self.joints]
        self.P = [S.fk(self.joints, f) for f in frames]
        self.n = len(self.P)
        self.path = path; self.dc = None; self.cyc = (0.0, float(self.n))
        ks = [self.names.index(n) for n in ('LToe', 'RToe')]
        self.floor = min(f[k][1] for f in self.P for k in ks)

    def idx(self, name): return self.names.index(name)

    def _pf(self, i):
        """frame i; a clip (self.dc set) continues past its end as a loop: frame n = frame 0 + the root motion of a cycle"""
        if i < self.n: return self.P[max(0, i)]
        if self.dc is None: return self.P[self.n - 1]
        k, j = divmod(i, self.n)
        return [[p[0] + k * self.dc[0], p[1], p[2] + k * self.dc[1]] for p in self.P[j]]

    def raw(self, t):
        a = math.floor(t); f = t - a
        p, q = self._pf(a), self._pf(a + 1)
        return [[x + (y - x) * f for x, y in zip(u, v)] for u, v in zip(p, q)]

    def at(self, t):
        """positions at fractional frame t, looping over the cycle self.cyc = (start, length) with the root travelling on"""
        t0, L = self.cyc
        k = math.floor((t - t0) / L); tt = t - k * L
        P = self.raw(tt)
        if not k: return P
        r0, r1 = self.raw(t0)[self.idx("Bip01")], self.raw(t0 + L)[self.idx("Bip01")]
        dx, dz = (r1[0] - r0[0]) * k, (r1[2] - r0[2]) * k
        return [[p[0] + dx, p[1], p[2] + dz] for p in P]

    def set_cycle(self, t0, L):
        self.cyc = (t0, L)


def clip_seq(path):
    s = Seq(path); r = s.idx("Bip01")
    s.dc = ((s.P[-1][r][0] - s.P[0][r][0]) * s.n / (s.n - 1), (s.P[-1][r][2] - s.P[0][r][2]) * s.n / (s.n - 1))
    return s


def cycle_clip(s):
    """(start, length in frames): the whole clip is one cycle"""
    return 0.0, float(s.n)


def cycle_capture(s, skip, expect=None):
    """One walking cycle of an in-game capture: the lag at which the hips-relative pose repeats best. expect = the cycle
    length (frames) to look near (clip root motion / the capture's own speed); without it the first good repeat."""
    hip = s.idx("Bip01"); keep = [s.idx(n) for n in ("LFoot", "RFoot", "LHand", "RHand", "LCalf", "RCalf", "Head")]
    t0 = min(skip, s.n // 3)
    R = [[[s.P[f][k][c] - s.P[f][hip][c] for c in range(3)] for k in keep] for f in range(s.n)]

    def D(L):
        tot = 0.0; cnt = 0
        for t in range(t0, s.n - L):
            tot += sum(math.dist(a, b) for a, b in zip(R[t], R[t + L])); cnt += 1
        return tot / max(1, cnt)
    if expect:                       # expect = the clip's nominal cycle in capture frames: look from 0.55 x to 1.5 x of it
        lo, hi = max(6, int(expect * 0.55)), min(s.n - t0 - 5, int(expect * 1.5) + 1)
        ds = {L: D(L) for L in range(lo, hi)}
        best = min(ds.values()); L = lo
        for L in range(lo, hi):      # the shortest lag that is a local minimum within 15 % of the best (not a 2-cycle repeat)
            if ds[L] <= best * 1.15 + 0.5 and (L == lo or ds[L] <= ds[L - 1]) and (L == hi - 1 or ds[L] <= ds[L + 1]): break
        if lo < L < hi - 1:
            a, b, c = ds[L - 1], ds[L], ds[L + 1]; den = a - 2 * b + c
            return float(t0), L + (0.5 * (a - c) / den if den > 1e-9 else 0.0), b
        return float(t0), float(L), ds[L]
    lo, hi = 10, min(s.n - t0 - 5, 110)
    ds = {L: D(L) for L in range(lo, hi)}
    best = min(ds.values())
    for L in range(lo + 1, hi - 1):
        if ds[L] <= ds[L - 1] and ds[L] <= ds[L + 1] and ds[L] <= best * 1.4 + 1.0:
            return float(t0), float(L), ds[L]
    return float(t0), 30.0, best


def capture_speed(s, skip):
    r = s.idx("Bip01"); a, b = s.P[min(skip, s.n - 2)][r], s.P[-1][r]
    return math.hypot(b[0] - a[0], b[2] - a[2]) / ((s.n - 1 - min(skip, s.n - 2)) * s.ft)


def align(ref, ref_t0, s, t0, L):
    """phase offset (in frames) into the cycle of s (start t0, length L) that best matches the pose ref at ref_t0"""
    keys = [ref.idx(n) for n in ("LFoot", "RFoot", "LHand", "RHand")]
    ks = [s.idx(n) for n in ("LFoot", "RFoot", "LHand", "RHand")]
    def rel(seq, P, ids): return [[P[k][c] - P[seq.idx("Bip01")][c] for c in (0, 2)] for k in ids]
    pr = rel(ref, ref.at(ref_t0), keys)
    best = (1e30, 0.0)
    for i in range(int(L * 4)):
        off = i / 4.0
        p = rel(s, s.at(t0 + off), ks)
        d = sum(math.dist(a, b) for a, b in zip(pr, p))
        if d < best[0]: best = (d, off)
    return best[1]


def yaw(v):
    """heading of a horizontal vector: 0 = forward (-z), negative = 47's left (+x)"""
    return math.degrees(math.atan2(-v[0], -v[2]))


def angdiff(a, b):
    return (a - b + 180.0) % 360.0 - 180.0


def measure(s, t0, L, T):
    """numbers for one cycle (start frame t0, L frames, T seconds)"""
    n = 24; I = {k: s.idx(k) for k in ("Bip01", "LThigh", "RThigh", "LUpperArm", "RUpperArm", "LFoot", "RFoot", "LToe", "RToe",
                                      "LHand", "RHand", "Head", "LCalf", "RCalf")}
    fr = [s.at(t0 + L * i / n) for i in range(n + 1)]
    root = [f[I["Bip01"]] for f in fr]
    d = [root[-1][c] - root[0][c] for c in (0, 2)]
    dist = math.hypot(*d); travel = yaw((d[0], 0, d[1]))
    sp = dist / T
    def circ_mean(xs):
        return math.degrees(math.atan2(sum(math.sin(math.radians(x)) for x in xs), sum(math.cos(math.radians(x)) for x in xs)))
    def body(l, r):         # heading of the body part whose left / right joints are l, r (the left one is on +x when facing forward)
        out = []
        for f in fr[:-1]:
            v = (f[l][0] - f[r][0], 0, f[l][2] - f[r][2])        # right -> left; forward is this turned by -90 deg about up
            out.append(yaw((v[2], 0, -v[0])))
        return circ_mean(out)
    hips = body(I["LThigh"], I["RThigh"]); chest = body(I["LUpperArm"], I["RUpperArm"])
    def foot(t, f):
        out = []
        for fm in fr[:-1]:
            v = (fm[t][0] - fm[f][0], 0, fm[t][2] - fm[f][2]); out.append(yaw(v))
        return circ_mean(out)
    # stride / swing along the body's own forward axis (hips heading)
    hr = math.radians(hips)
    fx, fz = -math.sin(hr), -math.cos(hr)              # forward unit (x, z)
    def rng(k):
        v = [(f[I[k]][0] - f[I["Bip01"]][0]) * fx + (f[I[k]][2] - f[I["Bip01"]][2]) * fz for f in fr]
        return max(v) - min(v)
    bob = max(f[I["Bip01"]][1] for f in fr) - min(f[I["Bip01"]][1] for f in fr)
    # hips over THAT frame's lowest toe / foot, averaged: world heights, so a kerb step inside the cycle (the floor
    # 20 cm lower half way) made crouch_r / crouch_dl read 9-12 cm "too high" against the cycle's single lowest toe (2026-12-21)
    hh = sum(f[I["Bip01"]][1] - min(f[I["LToe"]][1], f[I["RToe"]][1], f[I["LFoot"]][1], f[I["RFoot"]][1]) for f in fr) / len(fr)
    # slide: the lower foot joint (ankle) of each step, its horizontal speed in the world
    slide = []
    dt = T / n
    for a, b in zip(fr[:-1], fr[1:]):
        for k in ("LFoot", "RFoot"):
            o = "RFoot" if k == "LFoot" else "LFoot"
            if a[I[k]][1] < a[I[o]][1] and b[I[k]][1] < b[I[o]][1] and a[I[k]][1] < min(a[I[o]][1], 1e9) :
                v = math.hypot(b[I[k]][0] - a[I[k]][0], b[I[k]][2] - a[I[k]][2]) / dt
                slide.append(v)
    slide.sort(); sl = slide[len(slide) // 2] if slide else float("nan")
    return {"T": T, "dist": dist, "speed": sp, "travel": travel, "hips": hips, "chest": chest,
            "lfoot": foot(I["LToe"], I["LFoot"]), "rfoot": foot(I["RToe"], I["RFoot"]),
            "stride": max(rng("LFoot"), rng("RFoot")), "arm": max(rng("LHand"), rng("RHand")), "bob": bob, "hipsh": hh,
            "slide": sl}


COL = {"L": (70, 130, 255), "R": (255, 80, 70), "C": (235, 235, 235)}


def colour(name):
    n = name.lstrip("_")
    if n.startswith("L") and n[1:2].isupper(): return COL["L"]
    if n.startswith("R") and n[1:2].isupper(): return COL["R"]
    return COL["C"]


def font(sz=11):
    for f in ("arial.ttf", "consola.ttf", "segoeui.ttf"):
        try: return ImageFont.truetype(f, sz)
        except OSError: pass
    return ImageFont.load_default()


def draw_view(im, box, s, P, view, scroll, hipx0, hipz0, cx, cz):
    """one panel. view: side (forward -> right), front (47's left on the right of the picture), top (forward up)."""
    x0, y0 = box; d = ImageDraw.Draw(im)
    d.rectangle((x0, y0, x0 + W_ - 1, y0 + H_ - 1), fill=(24, 26, 30))
    hip = P[s.idx("Bip01")]
    sc = 0.78 if view != "top" else 1.05
    floor = 12

    fl = s.floor

    def proj(p):
        rx, ry, rz = p[0] - cx, p[1] - fl, p[2] - cz            # relative to the hips' x / z (centre of the panel)
        if view == "side": u, v = -rz, ry                      # forward (-z) to the right
        elif view == "front": u, v = rx, ry                    # his left (+x) on the right: he faces the viewer
        else: u, v = -rx, -rz                                  # from above, forward up, his left on the left
        if view == "top": return (x0 + W_ / 2 + u * sc, y0 + H_ / 2 - v * sc)
        return (x0 + W_ / 2 + u * sc, y0 + H_ - floor - v * sc)
    if view == "top":
        for i in range(-8, 9):                                   # floor dots every 25 cm in the world
            for j in range(-8, 9):
                px, py = proj((i * 25.0, fl, j * 25.0))
                if x0 < px < x0 + W_ and y0 < py < y0 + H_: d.point((px, py), fill=(80, 84, 90))
    else:
        ay = y0 + H_ - floor
        d.line((x0, ay, x0 + W_, ay), fill=(90, 94, 100))
        for i in range(-8, 9):                                   # ticks every 25 cm in the world: a planted foot stays on its tick
            px = proj((i * 25.0, fl, i * 25.0))[0]
            if x0 < px < x0 + W_: d.line((px, ay, px, ay + 4), fill=(140, 144, 150))
    for k, j in enumerate(s.joints):
        if j["parent"] is None: continue
        if j["end"] and "Head" not in j["name"]: continue
        p, q = proj(P[j["parent"]]), proj(P[k])
        nm = s.joints[j["parent"]]["name"] if j["end"] else j["name"]
        d.line((p[0], p[1], q[0], q[1]), fill=colour(nm), width=2)
    for nm in ("Head",):
        c = proj(P[s.idx(nm)]); d.ellipse((c[0] - 4, c[1] - 4, c[0] + 4, c[1] + 4), outline=COL["C"])
    if view == "top":
        d.text((x0 + 3, y0 + 2), "top (fwd = up)", fill=(150, 154, 160), font=font(9))
    else:
        d.text((x0 + 3, y0 + 2), "side (fwd = right)" if view == "side" else "front (his left = right)", fill=(150, 154, 160), font=font(9))


def render(act, out):
    title, clip, scen, stock = ACTIONS[act]
    srcs = []
    cp = os.path.join(CLIPS, clip + ".bvh")
    if os.path.exists(cp):
        s = clip_seq(cp); srcs.append(("Contracts clip (ported)", s, 0.0, float(s.n), s.n * s.ft, None))
    mp = os.path.join(CAP, scen + ".bvh")
    if os.path.exists(mp):
        s = Seq(mp)
        expect = None
        if srcs:                                   # the Contracts clip's root motion per cycle / the capture's speed
            c = srcs[0][1]; expect = c.n * c.ft / s.ft
        t0, L, _ = cycle_capture(s, 30, expect); s.set_cycle(t0, L)
        srcs.append(("mod in game", s, t0, L, L * s.ft, None))
    sp = os.path.join(CLIPS, stock + ".bvh") if stock else None
    if sp and os.path.exists(sp):
        s = clip_seq(sp); srcs.append(("C47 stock clip", s, 0.0, float(s.n), s.n * s.ft, None))
    if not srcs: print("%s: no data" % act); return []
    ref = srcs[0]
    rows = []
    # phase-lock to the first source (frame 0 of its cycle)
    prepared = []
    for lab, s, t0, L, T, _ in srcs:
        off = 0.0 if s is ref[1] else align(ref[1], ref[2], s, t0, L)
        prepared.append((lab, s, t0 + off, L, T))
        m = measure(s, t0, L, T); rows.append((lab, m))
    hdr = 22; w = len(prepared) * W_ + (len(prepared) - 1) * 3; h = hdr + 3 * H_ + 14
    frames = []
    for i in range(NFR):
        im = Image.new("RGB", (w, h), (0, 0, 0)); d = ImageDraw.Draw(im)
        d.text((4, 3), title, fill=(255, 255, 255), font=font(12))
        for ci, (lab, s, t0, L, T) in enumerate(prepared):
            m = [r for l2, r in rows if l2 == lab][0]
            ph = t0 + L * i / NFR
            P = s.at(ph)
            hipi = s.idx("Bip01")
            root0 = s.at(t0)[hipi]
            # root travel since the cycle start (world, in the panel's axes) scrolls the floor
            pr = s.at(ph)[hipi]
            scroll = (pr[0], pr[2])
            for vi, view in enumerate(("side", "front", "top")):
                draw_view(im, (ci * (W_ + 3), hdr + vi * H_), s, P, view, scroll, root0[0], root0[2], pr[0], pr[2])
            d.text((ci * (W_ + 3) + 3, h - 13), "%s  %.2fs %.0fcm/s" % (lab.split(" (")[0], m["T"], m["speed"]), fill=(200, 200, 120), font=font(9))
        frames.append(im)
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, act + ".gif")
    q = [f.convert("P", palette=Image.ADAPTIVE, colors=32) for f in frames]
    q[0].save(path, save_all=True, append_images=q[1:], duration=int(1000 / FPS), loop=0, optimize=True)
    print("%-11s %s  %d KB" % (act, title, os.path.getsize(path) // 1024))
    return rows


def rig(out):
    """skeleton_rig.gif: 47's bone tree drawn with the names, from a slowly turning 3/4 view, playing the walk."""
    s = clip_seq(os.path.join(CLIPS, "Walk_Forward.bvh"))
    d_names = {"Bip01": "Bip01 (hips)", "Pelvis": "Pelvis", "Spine": "Spine", "Spine1": "Spine1", "Neck": "Neck", "Head": "Head",
               "LUpperArm": "L upper arm", "LLowerArm": "L fore arm", "LHand": "L hand", "LThigh": "L thigh", "LCalf": "L calf",
               "LFoot": "L foot", "LToe": "L toe", "RUpperArm": "R upper arm", "RLowerArm": "R fore arm", "RHand": "R hand",
               "RThigh": "R thigh", "RCalf": "R calf", "RFoot": "R foot", "RToe": "R toe", "LClavicle": "L clavicle", "RClavicle": "R clavicle"}
    Wd, Hd = 360, 300; n = 40; frames = []
    for i in range(n):
        ph = 30.0 * i / n; P = s.at(ph)
        hipi = s.idx("Bip01"); hp = P[hipi]
        a = math.radians(360.0 * i / n * 0.5 + 30.0)       # half a turn a cycle
        im = Image.new("RGB", (Wd, Hd), (24, 26, 30)); d = ImageDraw.Draw(im)
        fl = min(q[1] for q in P)
        def proj(p):
            x, y, z = p[0] - hp[0], p[1] - fl, p[2] - hp[2]
            u = x * math.cos(a) + z * math.sin(a); dep = -x * math.sin(a) + z * math.cos(a)
            return (Wd / 2 + u * 1.45 + dep * 0.25, Hd - 22 - y * 1.45 - dep * 0.12)
        d.line((20, Hd - 22, Wd - 20, Hd - 22), fill=(80, 84, 90))
        for k, j in enumerate(s.joints):
            if j["parent"] is None or j["end"]: continue
            p, q = proj(P[j["parent"]]), proj(P[k])
            nm = j["name"]; d.line((p[0], p[1], q[0], q[1]), fill=colour(nm), width=2)
        for k, j in enumerate(s.joints):
            if j["end"] or j["name"] not in d_names: continue
            q = proj(P[k]); d.ellipse((q[0] - 2, q[1] - 2, q[0] + 2, q[1] + 2), fill=colour(j["name"]))
            if j["name"] in ("Bip01", "Spine1", "Head", "LHand", "RHand", "LCalf", "RCalf", "LToe", "RToe", "LUpperArm", "RUpperArm", "LThigh", "RThigh", "Neck"):
                d.text((q[0] + (5 if j["name"][0] != "R" else -62), q[1] - 5), d_names[j["name"]], fill=(210, 210, 210), font=font(9))
        d.text((6, 4), "47's skeleton (Skeleton_01, 3ds Max Biped): 29 bones, Bip01 = hips carries the root motion", fill=(255, 255, 255), font=font(9))
        d.text((6, 16), "Walk_Forward (Contracts, ported); blue = left, red = right; 1 key a frame, 25 fps", fill=(160, 164, 170), font=font(9))
        frames.append(im)
    os.makedirs(out, exist_ok=True); path = os.path.join(out, "skeleton_rig.gif")
    q = [f.convert("P", palette=Image.ADAPTIVE, colors=32) for f in frames]
    q[0].save(path, save_all=True, append_images=q[1:], duration=int(1000 / FPS), loop=0, optimize=True)
    print("skeleton_rig %d KB" % (os.path.getsize(path) // 1024))


POSE_JOINTS = ("LFoot", "RFoot", "LCalf", "RCalf", "LHand", "RHand", "LToe", "RToe")


def pose_error(cap_bvh, clip_bvh, skip=30):
    """(mean joint error cm, worst one-frame ankle step cm): every in-game frame (after `skip`) against the closest phase of the
    clip it plays (hips-relative joints), and the largest hips-relative ankle move between two game frames."""
    s = Seq(cap_bvh); c = clip_seq(clip_bvh); r = s.idx("Bip01"); cr = c.idx("Bip01")
    ks = [s.idx(k) for k in POSE_JOINTS]; kc = [c.idx(k) for k in POSE_JOINTS]
    rel = lambda P, rr, kk: [[P[k][a] - P[rr][a] for a in range(3)] for k in kk]
    cand = [rel(c.raw(q / 2), cr, kc) for q in range(c.n * 2)]
    tot = 0.0; n = 0
    for i in range(skip, s.n):
        p = rel(s.P[i], r, ks)
        tot += min(sum(math.dist(a, b) for a, b in zip(p, q)) / len(ks) for q in cand); n += 1
    worst = max(max(math.dist([s.P[i + 1][k][a] - s.P[i + 1][r][a] for a in range(3)], [s.P[i][k][a] - s.P[i][r][a] for a in range(3)])
                    for k in ks[:2]) for i in range(skip, s.n - 1))
    return tot / n, worst


def main():
    args = sys.argv[1:]; out = OUT
    if "--out" in args: i = args.index("--out"); out = args[i + 1]; del args[i:i + 2]
    if "--list" in args: print(" ".join(ACTIONS)); return
    if "--rig" in args: rig(out); args.remove("--rig")
    names = [a for a in args if not a.startswith("--")] or ([] if "--rig" in sys.argv else list(ACTIONS))
    print("%-11s %-26s %5s %6s %7s %6s %6s %6s %6s %6s %6s %5s %6s" % ("action", "source", "cycle", "cm/s", "travel", "hips", "chest",
          "Lfoot", "Rfoot", "stride", "armsw", "bob", "slide"))
    for a in names:
        for lab, m in render(a, out):
            print("%-11s %-26s %5.2f %6.0f %7.0f %6.0f %6.0f %6.0f %6.0f %6.0f %6.0f %5.1f %6.0f" % (a, lab, m["T"], m["speed"], m["travel"],
                  m["hips"], m["chest"], m["lfoot"], m["rfoot"], m["stride"], m["arm"], m["bob"], m["slide"]))


if __name__ == "__main__":
    main()
