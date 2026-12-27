"""Port Hitman: Contracts' crouch animations for 47 onto C47's 47 (Skeleton_01) and append them to a level's Pack.ANM.

python tools/anm_crouch_port.py <C47 level zip> <out zip> [--contracts ZIP] [--member NAME] [--game DIR]

The level may carry a full Pack.ANM or only PackRepeat.ANM (stock/build levels: expanded with tools/anm_expand.py
against DIR/Repeat.ANM, default the TEST install). The output always has a full Pack.ANM and NO PackRepeat.ANM.

Reads the owner's Contracts install in place (default Scenes/C02-1/C02-1_MAIN.ZIP, Hero set = 47) and writes
NEW clips "RR_Crouch_*" into animation set 0 (Skeleton_01) of the C47 Pack.ANM. Every other zip member is copied
unchanged, and so is every byte of the original Pack.ANM data (new data is only appended). Output must live under
tools/_tmp_crouch/ (git-ignored): the result contains game data.

Codec and both file layouts: tools/scratch/anm_decode.py (decoder used here) and tasks/OTHER_TITLES.md
"Keyframe codec". Retarget (measured with tools/scratch/anm_walk_cmp.py on both games' Walk_Forward):
  - Contracts has no Bip01: its PELVIS = C47 Bip01 * Pelvis. So Bip01 = PELVIS * inverse(Pelvis rest),
    Bip01 position = PELVIS position, Pelvis = its rest rotation (C47 Walk_Forward frame 0).
  - Ground = Contracts GROUND (root motion). Spine/Spine1/clavicles/arms/hands/legs/toes: copied as they are
    (same rest frames, 0.1-2 deg mean difference on the walk).
  - Neck/Head: a constant correction measured per bone from the two Walk_Forward clips (side - left or right
    multiply - picked by the smaller spread).
  - Bones without a Contracts track in a clip (fingers, often Neck) and all non-root bone positions (bone lengths):
    constant, from C47 Walk_Forward frame 0.
Encoding: one key per frame (2 keys for constant tracks), C47 6-byte rotation keys / 8-byte position keys,
bit arrays with the smallest width. Record fields not understood (0x50 vec3, 0x5c, flags) come from a C47
template clip of the same kind (idle / walk / turn).
"""
import argparse, math, os, struct, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "scratch"))
import c47spk as S
import anm_decode as A
import anm_expand as E
import anm_sidestep as SS
import anm_mirror as MR

def _contracts_default():
    # the owner's folder was "other hitman titles", now "other ioi games": take whichever exists, in this checkout or
    # (from a git worktree, which has no untracked folders) in the main checkout
    roots = [C47]
    try:
        gd = open(os.path.join(C47, ".git")).read().split("gitdir:", 1)[1].strip()   # worktree: ".git" is a file
        roots.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.normpath(gd)))))
    except (OSError, IndexError):
        pass
    for root in roots:
        for top in ("other ioi games", "other hitman titles"):
            p = os.path.join(root, top, "Hitman Contracts", "Scenes", "C02-1", "C02-1_MAIN.ZIP")
            if os.path.exists(p):
                return p
    return os.path.join(C47, "other ioi games", "Hitman Contracts", "Scenes", "C02-1", "C02-1_MAIN.ZIP")


CONTRACTS = _contracts_default()
OUT_DIR = os.path.join(HERE, "_tmp_crouch")

# new name, Contracts name, C47 template clip (record fields we don't understand are copied from it)
CLIPS = [
    ("RR_Crouch_Ambient", "Crouch_Ambient", "Stand_Relaxed"),
    ("RR_Crouch_Forward", "Crouch_Forward", "Sneak_Forward"),
    ("RR_Crouch_Backwards", "Crouch_Backwards", "Sneak_Backward"),
    ("RR_Crouch_Strafe_Left", "Crouch_Strafe_Left", "Sneak_Left"),
    ("RR_Crouch_Strafe_Right", "Crouch_Strafe_Right", "Sneak_Right"),
    ("RR_Crouch_Turn90_Left", "Crouch_Turn90_Left", "Turn_90_Left"),
    ("RR_Crouch_Turn90_Right", "Crouch_Turn90_Right", "Turn_90_Right"),
    # diagonals; names kept <= 27 chars (the longest stock C47 animation name)
    ("RR_Crouch_Fwd45_Left", "Crouch_Forward_45Deg_Left", "Sneak_Forward"),
    ("RR_Crouch_Fwd45_Right", "Crouch_Forward_45deg_Right", "Sneak_Forward"),
    ("RR_Crouch_Back45_Left", "Crouch_Backward_45deg_Left", "Sneak_Backward"),
    ("RR_Crouch_Back45_Right", "Crouch_Backward_45deg_Right", "Sneak_Backward"),
    # sneak turn on the spot (c47turn SteadyHead puts them in the turn slots while sneaking: no pop-up to standing)
    ("RR_Sneak_Turn90_Left", "Sneak_Turn90_Left", "Turn_90_Left"),
    ("RR_Sneak_Turn90_Right", "Sneak_Turn90_Right", "Turn_90_Right"),
    # omnidirectional sprint (c47turn Sprint): a real backward run, back diagonals and straight run strafes
    # (C47's own Run_Backward is the 141 cm/s back-pedal, its Run_Strafe_* run 45 deg forward)
    ("RR_Run_Backward", "Run_Backward", "Run_Backward"),
    ("RR_Run_Back45_Left", "Run_Backward_45Deg_Left", "Run_Backward"),
    ("RR_Run_Back45_Right", "Run_Backward_45Deg_Right", "Run_Backward"),
    ("RR_Run_Strafe_Left", "Run_Strafe_Left", "Run_Strafe_Left"),
    ("RR_Run_Strafe_Right", "Run_Strafe_Right", "Run_Strafe_Right"),
    # walk in 8 directions (c47turn [Move] WalkDirections, tasks/notes/contracts-walk.md): Contracts' 45-degree and
    # backward walks turn the hips into the move (C47 plays Walk_Forward sliding sideways for W+A); its walk-back slot
    # holds C47's Run_Backward back-pedal, so that is the template there
    ("RR_Walk_Fwd45_Left", "Walk_Forward_45Deg_Left", "Walk_Forward"),
    ("RR_Walk_Fwd45_Right", "Walk_Forward_45Deg_Right", "Walk_Forward"),
    ("RR_Walk_Backward", "Walk_Backward", "Run_Backward"),
    ("RR_Walk_Back45_Left", "Walk_Backward_45Deg_Left", "Run_Backward"),
    ("RR_Walk_Back45_Right", "Walk_Backward_45Deg_Right", "Run_Backward"),
    ("RR_Walk_Strafe_Left", "Walk_Left", "Walk_Left"),
    ("RR_Walk_Strafe_Right", "Walk_Right", "Walk_Right"),
    # Contracts' sneak walk in 8 directions (c47turn [Move] ContractsSneak: Space's sneak, off by default - the
    # owner's design keeps C47's own sneak on Space; the crouch on Ctrl uses the RR_Crouch_* clips above)
    ("RR_Sneak_Forward", "Sneak_Forward", "Sneak_Forward"),
    ("RR_Sneak_Backward", "Sneak_Backward", "Sneak_Backward"),
    ("RR_Sneak_Left", "Sneak_Left", "Sneak_Left"),
    ("RR_Sneak_Right", "Sneak_Right", "Sneak_Right"),
    ("RR_Sneak_Fwd45_Left", "Sneak_Forward_45Deg_Left", "Sneak_Forward"),
    ("RR_Sneak_Fwd45_Right", "Sneak_Forward_45Deg_Right", "Sneak_Forward"),
    ("RR_Sneak_Back45_Left", "Sneak_Backward_45Deg_Left", "Sneak_Backward"),
    ("RR_Sneak_Back45_Right", "Sneak_Backward_45Deg_Right", "Sneak_Backward"),
]
# generated clips (tools/anm_sidestep.py): new name, side, C47 template record
GENERATED = [("RR_SideStep_Right", "Right", "Walk_Right"), ("RR_SideStep_Left", "Left", "Walk_Left")]
# mirrored: (new clip, the ported clip it mirrors, C47 template record). Owner 023: "the strafe left animation is
# already looking pretty good. So when it comes to strafe right, use that as a baseline" (tools/anm_mirror.py)
MIRRORED = [("RR_Walk_Strafe_Right_Mir", "RR_Walk_Strafe_Left", "Walk_Right", True),
            ("RR_Sneak_Fwd45_Right_Mir", "RR_Sneak_Fwd45_Left", "Sneak_Forward", False)]   # owner 023: the sneak W+D the same way
# C47's own clips mirrored (no Contracts data): (new name, source). The reload clips are chosen per weapon type (hero
# +0x2dc.. slots, FUN_0fda0060); c47menu dual_reload.rs swaps a queued LEFT-gun reload to "RR_Mir_" + its clip's name.
OWN_MIRRORED = [("RR_Mir_UB_Reload_Gun", "UB_Reload_Gun"), ("RR_Mir_Ub_Reload_Gun02", "Ub_Reload_Gun02")]
# C47's own looping clips started k frames later (no Contracts data, no mirror; anm_mirror.shift): (new name, source, k).
# C47's Walk_Right is Walk_Left mirrored frame for frame (best_shift 0). Where its loop starts decides how the engine's
# step analysis (vfunc 0x80c) plans the steps: as shipped the leading right foot is held ~15 frames (165 fps) late and
# dragged back at ~2x the ground speed meanwhile (test_walk_feet --ported strafe_r 95 % 0.93 cm a frame; 0.91 with no
# plugins at all). Scanned 2026-12-21 (StrafeRightPace=107; strafe_r slide 95 % cm a frame / test_strafe_pose mean error
# cm / worst ankle step cm): k 4 0.14/4.1/17.1, 8 0.19/9.1/11.8, 11 0.18/9.4/16.6, 15 (= Walk_Left's foot order)
# 0.14/8.6/19.2 (feet held ~6 frames too long, then they snap), 19 0.12/10.6/19.5, 21 0.20/6.1/18.1, 22 0.33/3.8/16.5,
# 23 0.38/3.1/15.3, 24 1.40/8.3/13.4, 25-26 ~2.0/9+/14. Only 23 passes both (limits 0.6 / 5 / 16). Same stock animation,
# its loop started 23 of 29 frames on. c47turn plays it in the walk-right slot with [Move] StrafeRightClip=3.
OWN_SHIFTED = [("RR_Walk_Right_Shift", "Walk_Right", 23)]
# C47's own full-body clips cut down to an upper-body layer (no Contracts data, same keys): (new name, source, bones).
# Knife stab while walking (owner 12-23, c47menu knife_aim.rs): "Stabbing" animates all 29 bones, so the engine plays it
# full-body and locks 47; the same frames on the bones of C47's own Ub_Stab_Injektion (spine, neck, head, both arms)
# play as a layer over the walk, like the reloads. Frame numbers are kept (0..217): the stab's frame windows still fit.
UB_BONES = ["Spine", "Spine1", "Neck", "Head", "LClavicle", "LUpperArm", "LLowerArm", "LHand", "LFinger0", "LFinger1",
            "LFinger2", "RClavicle", "RUpperArm", "RLowerArm", "RHand", "RFinger0", "RFinger1", "RFinger2"]
OWN_UPPER = [("RR_Stab_UB", "Stabbing", UB_BONES)]
REF = "Walk_Forward"  # exists in both games with identical root motion: used to measure the retarget
# Contracts clips that leave bones out are layers over a base pose (Crouch_Ambient animates only the pelvis, spine 1,
# head and arms: in Contracts the legs come from the crouch base). A bone with no track in such a clip takes the base
# pose's frame instead of C47's standing rest (which buried the idle crouch's feet 50-65 cm under the floor: standing
# legs under a pelvis 27 cm high). Pick_Up_Crouch starts and ends on that base (pelvis 27.1 cm = Crouch_Ambient's).
FILL = {"Crouch_Ambient": ("Pick_Up_Crouch", 0)}

COPY = {"Ground": "GROUND", "Spine": "SPINE", "Spine1": "SPINE_1",
        "LClavicle": "LEFT_CLAVICLE", "LUpperArm": "LEFT_UPPER_ARM", "LLowerArm": "LEFT_FOREARM", "LHand": "LEFT_HAND",
        "RClavicle": "RIGHT_CLAVICLE", "RUpperArm": "RIGHT_UPPER_ARM", "RLowerArm": "RIGHT_FOREARM", "RHand": "RIGHT_HAND",
        "LFinger0": "LEFT_FINGER_0", "LFinger1": "LEFT_FINGER_1", "LFinger2": "LEFT_FINGER_2",
        "RFinger0": "RIGHT_FINGER_0", "RFinger1": "RIGHT_FINGER_1", "RFinger2": "RIGHT_FINGER_2",
        "LThigh": "LEFT_THIGH", "LCalf": "LEFT_CALF", "LFoot": "LEFT_FOOT", "LToe": "LEFT_TOE",
        "RThigh": "RIGHT_THIGH", "RCalf": "RIGHT_CALF", "RFoot": "RIGHT_FOOT", "RToe": "RIGHT_TOE"}
CORRECT = {"Neck": "NECK", "Head": "HEAD"}


# ------------------------------------------------------------------ quaternions (x, y, z, w)
def qmul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)


def qinv(q):
    return (-q[0], -q[1], -q[2], q[3])


def qrot(q, v):
    x, y, z, w = q
    return qmul(qmul(q, (v[0], v[1], v[2], 0.0)), (-x, -y, -z, w))[:3]


# C47 Skeleton_01 leg chain (bone positions are offsets from the parent; global = parent global * local)
PARENT = {"Bip01": "Ground", "Pelvis": "Bip01", "LThigh": "Pelvis", "LCalf": "LThigh", "LFoot": "LCalf",
          "LToe": "LFoot", "RThigh": "Pelvis", "RCalf": "RThigh", "RFoot": "RCalf", "RToe": "RFoot"}


def toe_heights(c, f):
    """Height of both toe joints (ball of the foot) above Ground at frame f (forward kinematics)."""
    G = {}

    def g(b):
        if b not in G:
            r, p, _ = c[b]
            if b == "Ground":
                G[b] = (r[f], p[f])
            else:
                pr, pp = g(PARENT[b])
                G[b] = (qmul(pr, r[f]), tuple(a + d for a, d in zip(pp, qrot(pr, p[f]))))
        return G[b]
    gy = c["Ground"][1][f][1]
    return g("LToe")[1][1] - gy, g("RToe")[1][1] - gy


def qavg(qs):
    ref = qs[0]; acc = [0.0] * 4
    for q in qs:
        s = 1 if sum(a * b for a, b in zip(q, ref)) >= 0 else -1
        acc = [x + s * c for x, c in zip(acc, q)]
    n = math.sqrt(sum(c * c for c in acc))
    return tuple(c / n for c in acc)


# ------------------------------------------------------------------ decode helpers
def clip(anm, name, si=0):
    """{bone name: (rots, poss, has_rot_track)}, record, bone headers"""
    si, m = anm.find(name, si)
    rec, bones, rots, poss, nk = A.decode(anm, si, m)
    out = {anm.name_at(b[0]): (r, p, b[1] is not None) for b, r, p in zip(bones, rots, poss)}
    return out, rec, bones, m


def measure_correction(c_rots, h_rots):
    """Constant q with C = H*q (side 'R') or C = q*H (side 'L'); returns (side, q, spread deg)."""
    best = None
    for side in "RL":
        per = [qmul(qinv(h), c) if side == "R" else qmul(c, qinv(h)) for c, h in zip(c_rots, h_rots)]
        q = qavg(per)
        spread = max(A.qdist(p, q) for p in per)
        if best is None or spread < best[2]:
            best = (side, q, spread)
    return best


# ------------------------------------------------------------------ encoders (inverse of anm_decode)
def enc_rot(q):
    x, y, z, w = q
    u0 = max(0, min(0x7fff, int(round(x * 16128 + 16383)))) | (0x8000 if z < 0 else 0)
    u1 = max(0, min(0xffff, int(round(y * 32512 + 32767))))
    u2 = max(0, min(0xffff, int(round(w * 32512 + 32767))))
    return struct.pack("<3H", u0, u1, u2)


def fbits(v):
    return struct.unpack("<I", struct.pack("<f", v))[0]


def enc_pos(p):
    xb, yb, zb = (fbits(v) for v in p)
    a = (xb & 0xfffff000) | ((zb >> 8) & 0xfff)
    b = (yb & 0xfffff000) | ((zb >> 20) & 0xfff)
    return struct.pack("<2I", a, b)


def bitarray(vals):
    w = max(1, max([v.bit_length() for v in vals] or [1]))
    assert w <= 16
    acc = 0
    for v in vals:
        acc = (acc << w) | v
    nbits = w * len(vals)
    pad = (-nbits) % 8
    body = (acc << pad).to_bytes((nbits + pad) // 8, "big") if vals else b""
    return bytes([w]) + body + b"\0\0"  # 2 spare bytes: the engine reads a 24-bit window


def key_times(vals, same):
    """Keys at every frame, or frame 0 + last frame for a constant track."""
    n = len(vals)
    if all(same(vals[0], v) for v in vals):
        return [0, n - 1]
    return list(range(n))


def encode_track(vals, same, enc, last):
    times = key_times(vals, same)
    keys = b"".join(enc(vals[t]) for t in times)
    # frame f (1..last) -> index of the key at or before f; key i (1..) -> its frame
    frmkey = []; k = 0
    for f in range(1, last + 1):
        while k + 1 < len(times) and times[k + 1] <= f:
            k += 1
        frmkey.append(k)
    return keys, bitarray(frmkey), bitarray(times[1:])


# ------------------------------------------------------------------ main work
def port(c47_zip, out_zip, contracts_zip, member, game=E.TEST_GAME):
    zin = zipfile.ZipFile(c47_zip)
    full_m = E.member(zin, "Pack.ANM"); rep_m = E.member(zin, "PackRepeat.ANM")
    if full_m:
        src = zin.read(full_m)
    elif rep_m:  # stock / build levels: expand the index into the global Repeat.ANM first
        src = E.expand_anm(zin.read(rep_m), open(os.path.join(game, "Repeat.ANM"), "rb").read())
        print("expanded %s with %s" % (rep_m, os.path.join(game, "Repeat.ANM")))
    else:
        raise SystemExit("%s has neither Pack.ANM nor PackRepeat.ANM" % c47_zip)
    c = A.Anm(src)
    if c.contracts:
        raise SystemExit("input Pack.ANM is not in C47 format")
    if "Skeleton_01" not in c.set_name(0):
        raise SystemExit("set 0 is %s, not Skeleton_01" % c.set_name(0))
    h = A.Anm(zipfile.ZipFile(contracts_zip).read(member)) if contracts_zip else None   # None: only C47's own mirrored clips
    print("C47 set 0:", c.set_name(0), "| Contracts set 0:", h.set_name(0) if h else "(none: own clips only)")

    # reference clips: rest values and corrections
    cw, cw_rec, cw_bones, _ = clip(c, REF)
    hw = clip(h, REF)[0] if h else None
    pelvis_rest = cw["Pelvis"][0][0]
    rest_rot = {b: v[0][0] for b, v in cw.items()}
    rest_pos = {b: v[1][0] for b, v in cw.items()}
    corr = {}
    for cb, hb in (CORRECT.items() if h else ()):
        corr[cb] = measure_correction(cw[cb][0], hw[hb][0])
        print("correction %-5s side %s spread %.2f deg" % (cb, corr[cb][0], corr[cb][2]))
    order = [c.name_at(b[0]) for b in cw_bones]   # C47 bone order (29 links)
    order_all = order
    name_off = {c.name_at(b[0]): b[0] for b in cw_bones}

    T = c.T
    s5 = bytearray(T[5][0].maindata)
    # header offsets index the concatenation of the 7 multidata entries: new data goes after the LAST entry
    s6, s7, s8 = (bytearray(b"".join(T[t][0].multidata)) for t in (6, 7, 8))
    old_len = {6: len(s6), 7: len(s7), 8: len(s8)}
    templates = {nm: m for nm, m in c.records(0)}
    existing = set(templates)
    set0 = c.sets[0]
    kid_proto = set0.subchunks[0]
    def append(new, tmpl, tracks, nfr, bones=None):
        """bones: the clip's own bone list (a layer clip such as a reload animates only some); default all of `order`"""
        nonlocal s5, s6, s7, s8
        last = nfr - 1
        order = bones or order_all
        # append keys + bit arrays + bone headers
        headers = []
        for b in order:
            rots, poss = tracks[b]
            rk, ra, rb = encode_track(rots, lambda a, b_: max(abs(x - y) for x, y in zip(a, b_)) < 1e-6, enc_rot, last)
            pk, pa, pb = encode_track(poss, lambda a, b_: max(abs(x - y) for x, y in zip(a, b_)) < 1e-6, enc_pos, last)
            rko = len(s7); s7 += rk
            pko = len(s8); s8 += pk
            rao = len(s6); s6 += ra
            rbo = len(s6); s6 += rb
            pao = len(s6); s6 += pa
            pbo = len(s6); s6 += pb
            headers.append(struct.pack("<8I", name_off[b], rko, rao, rbo, pko, pao, pbo, last))
        hoffs = []
        for hd in headers:
            hoffs.append(len(s5)); s5 += hd
        table = len(s5)
        s5 += struct.pack("<I", len(order)) + struct.pack("<%dI" % len(order), *hoffs)
        # record: template copy, patched
        rec = bytearray(templates[tmpl][:132])
        rec[0:0x50] = new.encode("latin-1").ljust(0x50, b"\0")
        root = tracks["Ground"][1][-1] if "Ground" in tracks else (0.0, 0.0, 0.0)
        struct.pack_into("<4I", rec, 0x60, 0, last, len(order), 25)
        struct.pack_into("<3f", rec, 0x70, *root)
        struct.pack_into("<I", rec, 0x80, table)
        kid = S.Chunk(); kid.tag = kid_proto.tag; kid.has_sub = kid_proto.has_sub; kid.has_multi = kid_proto.has_multi
        kid.subchunks = []; kid.multidata = []; kid.maindata = bytes(rec)
        set0.subchunks.append(kid)
        return root
    report = []; built = {}
    for new, hname, tmpl in (CLIPS if h else ()):
        if new in existing:
            raise SystemExit("%s already in set 0 (input already ported?)" % new)
        try:
            hc, hrec, _, _ = clip(h, hname)
        except SystemExit:
            print("skip %s: not in this Contracts file" % hname); continue
        nfr = hrec["last_frame"] - hrec["first_frame"] + 1; last = nfr - 1
        fill = None
        if hname in FILL:
            fc, _, _, _ = clip(h, FILL[hname][0]); fill = (fc, FILL[hname][1])
        tracks = {}
        for b in order:
            if b == "Bip01":
                pr, pp, _ = hc["PELVIS"]
                rots = [qmul(q, qinv(pelvis_rest)) for q in pr]; poss = list(pp)
            elif b == "Pelvis":
                rots = [pelvis_rest] * nfr; poss = [rest_pos[b]] * nfr
            elif b in CORRECT and (hc[CORRECT[b]][2] or (fill and fill[0][CORRECT[b]][2])):
                side, q, _ = corr[b]
                hr = hc[CORRECT[b]][0] if hc[CORRECT[b]][2] else [fill[0][CORRECT[b]][0][fill[1]]] * nfr
                rots = [qmul(x, q) if side == "R" else qmul(q, x) for x in hr]; poss = [rest_pos[b]] * nfr
            elif b in COPY and COPY[b] in hc and hc[COPY[b]][2]:
                rots = list(hc[COPY[b]][0])
                poss = list(hc[COPY[b]][1]) if b == "Ground" else [rest_pos[b]] * nfr
            elif b in COPY and b != "Ground" and fill and COPY[b] in fill[0] and fill[0][COPY[b]][2]:
                rots = [fill[0][COPY[b]][0][fill[1]]] * nfr; poss = [rest_pos[b]] * nfr   # base pose (FILL)
            else:  # no Contracts track in this clip: C47 constant
                rots = [rest_rot[b]] * nfr
                poss = list(hc["GROUND"][1]) if b == "Ground" else [rest_pos[b]] * nfr
            # keep neighbouring keys in one hemisphere (shortest slerp)
            fixed = [rots[0]]
            for q in rots[1:]:
                fixed.append(q if sum(a * b for a, b in zip(q, fixed[-1])) >= 0 else tuple(-x for x in q))
            tracks[b] = (fixed, poss)
        root = append(new, tmpl, tracks, nfr)
        report.append((new, hname, nfr, root, hrec["root_motion"]))
        built[new] = (tracks, nfr)
    # mirrored (tools/anm_mirror.py): left <-> right of a clip ported above; the axis corrections from C47's standing pose
    mir = []
    st, _, _, _ = clip(c, "Stand_Relaxed")
    rest = ({b: st[b][0][0] for b in order}, {b: st[b][1][0] for b in order})
    for new, srcname, tmpl, shifted in MIRRORED:
        # first: the walk port comes after the crouch port (installer walk_step) and does not build the source. With the checks the other way
        # round contracts_walk failed on all 13 levels, a line in the install's output that nobody read (2026-12-25)
        if srcname not in built: print("skip %s: %s not ported" % (new, srcname)); continue
        if new in existing: raise SystemExit("%s already in set 0 (input already ported?)" % new)
        tracks, nfr = built[srcname]
        mt = MR.mirror(tracks, order, rest)
        k = MR.best_shift(tracks, mt, order) if shifted else 0
        if os.environ.get("C47_MIR_SHIFT") and shifted: k = int(os.environ["C47_MIR_SHIFT"])   # experiments only (walk-compare.md 4b)
        if k: mt = MR.shift(mt, k)   # same foot down first as the source (see shift)
        root = append(new, tmpl, mt, nfr)
        mir.append((new, srcname, nfr, root, tracks["Ground"][1][-1], k))
    # C47's own reload clips mirrored (owner 040: the LEFT gun of dual pistols needs its own reload, "just flip the
    # animation from the right hand"): same bones as the source clip (a layer over the walk), left <-> right swapped
    own = []
    for new, srcname, k in [(n, s_, None) for n, s_ in OWN_MIRRORED] + OWN_SHIFTED:
        # C47's own clips (and the generated side steps below) are already in build_mod's levels since Q23: kept as
        # they are, the installer's crouch step and the tests' Contracts ports add only what is missing
        if new in existing: print("kept %s: already in this level" % new); continue
        try: sc, srec, sbones, _ = clip(c, srcname)
        except SystemExit: print("skip %s: not in this level" % srcname); continue
        nfr = srec["last_frame"] - srec["first_frame"] + 1
        have = [b for b in order if b in sc]
        full = {}
        for b in order:                                       # bones the clip leaves out: C47's standing pose (feeds the mirror's FK only)
            if b in sc: full[b] = (list(sc[b][0]), list(sc[b][1]))
            else: full[b] = ([rest_rot[b]] * nfr, [rest_pos[b]] * nfr)
        if k is None: mt = MR.mirror(full, order, rest)
        else:                                                 # OWN_SHIFTED: the same clip, its loop started k frames on
            if os.environ.get("C47_OWN_SHIFT"): k = int(os.environ["C47_OWN_SHIFT"])   # experiments only
            mt = MR.shift(full, k)
        root = append(new, srcname, mt, nfr, [b for b in have if b != "Ground"] + (["Ground"] if "Ground" in have else []))
        own.append((new, srcname, nfr, have, mt))
    for new, srcname, ub in OWN_UPPER:                       # upper-body layers of C47's own clips (OWN_UPPER)
        if new in existing: print("kept %s: already in this level" % new); continue
        try: sc, srec, _, _ = clip(c, srcname)
        except SystemExit: print("skip %s: not in this level" % srcname); continue
        nfr = srec["last_frame"] - srec["first_frame"] + 1
        have = [b for b in ub if b in sc]
        tracks = {b: (list(sc[b][0]), list(sc[b][1])) for b in have}
        append(new, srcname, tracks, nfr, have)
        own.append((new, srcname, nfr, have, tracks))
    # generated: a real side-step (tools/anm_sidestep.py; C47's own standing pose, no Contracts data)
    gen = []
    for new, side, tmpl in GENERATED:
        if new in existing: print("kept %s: already in this level" % new); continue
        tracks, gorder, nfr = SS.build(c, side, clip)
        if set(gorder) != set(order): raise SystemExit("bones differ: %s" % new)
        root = append(new, tmpl, tracks, nfr)
        gen.append((new, nfr, root, SS.feet_report(tracks, order)))
    T[5][0].maindata = bytes(s5)
    for t, buf in ((6, s6), (7, s7), (8, s8)):
        T[t][0].multidata[-1] = T[t][0].multidata[-1] + bytes(buf[old_len[t]:])
    out = bytes(S.write_chunk(c.root, bytearray()))

    os.makedirs(os.path.dirname(os.path.abspath(out_zip)), exist_ok=True)
    # output carries exactly one animation pack: the full Pack.ANM (written where the input had Pack.ANM, else where
    # it had PackRepeat.ANM); PackRepeat.ANM is always dropped so the level can't be ambiguous
    anchor = full_m or rep_m
    with zipfile.ZipFile(out_zip, "w") as zo:
        for info in zin.infolist():
            if info.filename == anchor:
                zi = zipfile.ZipInfo(full_m or "Pack.ANM", info.date_time); zi.external_attr = info.external_attr
                zo.writestr(zi, out, compress_type=zipfile.ZIP_DEFLATED)
            elif info.filename == rep_m:
                print("dropped", rep_m)
            else:
                zo.writestr(info, zin.read(info.filename), compress_type=info.compress_type)
    print("wrote", out_zip)
    verify(src, out, h, report, gen, mir)
    ok = True
    b = A.Anm(out)
    for new, srcname, nfr, have, mt in own:                  # own mirrored clips: the same bones as the source, unit quats, mirror of the source's pose
        bc, brec, _, _ = clip(b, new); sc, srec, _, _ = clip(b, srcname)
        qerr = max(abs(math.sqrt(sum(x * x for x in q)) - 1) for r, _, _ in bc.values() for q in r)
        okc = set(bc) == set(have) and qerr < 1e-3 and brec["last_frame"] - brec["first_frame"] == srec["last_frame"] - srec["first_frame"]
        ok &= okc
        print("%-26s %4d frames, bones %d (source %d), from %s, |q|err %.4f %s" % (new, nfr, len(bc), len(sc), srcname, qerr, "" if okc else "FAIL"))
    if not ok: raise SystemExit("own mirrored clips FAILED")


def verify(src, out, h, report, gen=(), mir=()):
    a = A.Anm(src); b = A.Anm(out)
    ok = True
    # 1. original data untouched: every tag's old bytes are a prefix of the new, other chunks identical
    for t in a.T:
        for ca, cb in zip(a.T[t], b.T[t]):
            if ca.multidata:
                same = all(nb.startswith(oa) for oa, nb in zip(ca.multidata, cb.multidata)) and len(ca.multidata) == len(cb.multidata)
            else:
                same = cb.maindata.startswith(ca.maindata)
            if t not in (5, 6, 7, 8, 10):
                same = same and ca.maindata == cb.maindata and ca.multidata == cb.multidata
            ok &= same
            if not same: print("CHANGED tag", t)
    for si in range(len(a.sets)):
        ra = [m for _, m in a.records(si)]; rb = [m for _, m in b.records(si)]
        ok &= rb[:len(ra)] == ra and (si == 0 or len(rb) == len(ra))
    print("original bytes preserved:", ok)
    # 2. every original clip of every set decodes identically
    n = 0
    for si in range(len(a.sets)):
        for (nm, ma), (_, mb) in zip(a.records(si), b.records(si)):
            da = A.decode(a, si, ma); db = A.decode(b, si, mb)
            if da[2] != db[2] or da[3] != db[3]:
                ok = False; print("DIFFERENT decode:", si, nm)
            n += 1
    print("original clips decoding identically: %d" % n)
    # 3. new clips: unit quats, loop, root motion, fidelity vs Contracts (Bip01*Pelvis vs PELVIS, legs)
    print("%-24s %6s  %-26s %-26s %6s %6s %6s %6s" % ("clip", "frames", "root motion (port)", "Contracts record",
                                                       "|q|err", "loop", "fidel", "floor"))
    for new, hname, nfr, root, hroot in report:
        bc, brec, _, _ = clip(b, new)
        hc, _, _, _ = clip(h, hname)
        qerr = max(abs(math.sqrt(sum(x * x for x in q)) - 1) for r, _, _ in bc.values() for q in r)
        loop = max(A.qdist(r[0], r[-1]) for nm, (r, _, _) in bc.items() if nm not in ("Ground",))
        hloop = max(A.qdist(r[0], r[-1]) for nm, (r, _, _) in hc.items() if nm != "GROUND")
        fid = max(A.qdist(qmul(x, y), z) for x, y, z in zip(bc["Bip01"][0], bc["Pelvis"][0], hc["PELVIS"][0]))
        for cb, hb in COPY.items():
            if hb in hc and hc[hb][2]:          # some Contracts clips have no finger bones at all (idles)
                fid = max(fid, max(A.qdist(x, z) for x, z in zip(bc[cb][0], hc[hb][0])))
        rm = bc["Ground"][1][-1]
        # feet: the lowest toe over the clip must touch the floor (C47 walk / sneak: 0-1 cm); -5..+8 cm allowed
        floor = min(min(toe_heights(bc, f)) for f in range(nfr))
        okc = (qerr < 1e-3 and len(bc["Bip01"][0]) == nfr and max(abs(x - y) for x, y in zip(rm, hroot)) < 0.1
               and fid < 1.0 and -5.0 < floor < 8.0)
        ok &= okc
        print("%-24s %6d  (%7.2f %6.2f %7.2f)  (%7.2f %6.2f %7.2f) %6.4f %5.1f/%-5.1f %5.2f %6.1f %s" % (
            new, nfr, *rm, *hroot, qerr, loop, hloop, fid, floor, "" if okc else "FAIL"))
    print("(loop = max bone first-vs-last angle, port / Contracts source; fidel = max angle vs Contracts, deg;"
          " floor = lowest toe joint over the clip, cm)")
    # 4. generated side-steps: unit quats, loop, feet never closer than the standing stance less 3 cm (never cross; not
    #    for the motion carrier, anm_sidestep.CARRIER: its feet leapfrog, c47turn draws the legs),
    #    a planted foot on the floor every frame, the root motion as built
    for new, nfr, root, feet in gen:
        bc, brec, _, _ = clip(b, new)
        qerr = max(abs(math.sqrt(sum(x * x for x in q)) - 1) for r, _, _ in bc.values() for q in r)
        loop = max(A.qdist(r[0], r[-1]) for nm, (r, _, _) in bc.items() if nm != "Ground")
        gap = min(abs(f[0]) for f in feet); floor = max(min(f[3], f[4]) for f in feet)
        okc = qerr < 1e-3 and loop < 0.5 and (SS.CARRIER or gap > feet[0][0] * 0.85 * (1 if feet[0][0] > 0 else -1)) and floor < 1.0 and abs(abs(brec["root_motion"][0]) - abs(root[0])) < 0.1
        ok &= okc
        print("%-24s %6d  root %7.2f  |q|err %.4f  loop %.2f  closest feet %.1f cm  highest planted toe %.1f cm %s"
              % (new, nfr, brec["root_motion"][0], qerr, loop, gap, floor, "" if okc else "FAIL"))
    # 5. mirrored clips: unit quats, loop as good as the source's, root motion = the source's with x negated
    for new, srcname, nfr, root, sroot, k in mir:
        bc, brec, _, _ = clip(b, new); sc, _, _, _ = clip(b, srcname)
        qerr = max(abs(math.sqrt(sum(x * x for x in q)) - 1) for r, _, _ in bc.values() for q in r)
        loop = max(A.qdist(r[0], r[-1]) for nm, (r, _, _) in bc.items() if nm != "Ground")
        sloop = max(A.qdist(r[0], r[-1]) for nm, (r, _, _) in sc.items() if nm != "Ground")
        rm = brec["root_motion"]
        okc = qerr < 1e-3 and loop < sloop + 0.5 and abs(rm[0] + sroot[0]) < 0.1 and abs(rm[2] - sroot[2]) < 0.1
        ok &= okc
        print("%-24s %6d  mirror of %s, from frame %d  root %7.2f (source %7.2f)  |q|err %.4f  loop %.2f/%.2f %s"
              % (new, nfr, srcname, k, rm[0], sroot[0], qerr, loop, sloop, "" if okc else "FAIL"))
    print("ALL CHECKS:", "PASS" if ok else "FAIL")
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("c47_zip"); ap.add_argument("out_zip")
    ap.add_argument("--contracts", default=CONTRACTS)
    ap.add_argument("--own-only", action="store_true", help="no Contracts: only C47's own mirrored / shifted clips (reloads, Walk_Right)")
    ap.add_argument("--member", default="SCENES/C02-1/C02-1_MAIN.ANM")
    ap.add_argument("--game", default=E.TEST_GAME, help="folder with Repeat.ANM (for PackRepeat-only levels)")
    a = ap.parse_args()
    out = os.path.abspath(a.out_zip)
    # local-only places (git-ignored, never backed up): our scratch folder, the headless test-level cache, the game
    # installs under build/ (the owner's own playtest builds)
    allowed = [OUT_DIR, os.path.join(HERE, "re", "headless_runs"), os.path.join(C47, "build")]
    if not any(out.lower().startswith(os.path.abspath(d).lower() + os.sep) for d in allowed):
        raise SystemExit("output must go under one of %s (local only; it contains game data)" % allowed)
    port(a.c47_zip, out, None if a.own_only else a.contracts, a.member, a.game)


if __name__ == "__main__":
    main()
