"""Put a BVH (tools/anm_bvh.py's export of one of 47's clips, edited in Blender) back into a level's Pack.ANM - the
way back of the Blender round trip (tasks/notes/animation-pipeline.md section 8).

python tools/bvh_anm.py <level zip> <edited.bvh> <out zip> [--clip NAME] [--as NEW_NAME] [--game DIR]

  <level zip>   the level to change (its Pack.ANM; a stock level's PackRepeat.ANM is expanded with the game's
                Repeat.ANM first, as tools/anm_crouch_port.py does)
  edited.bvh    the BVH; the clip it replaces is --clip, default the file name (Walk_Forward.bvh -> Walk_Forward)
  --clip NAME   the clip to replace (or, with --as, the template the new clip copies its settings from)
  --as NAME     add the motion as a NEW clip with this name (must start with OWN_ or RR_) instead of replacing
  out zip       written under tools/_tmp_bvh/ or the TEST install only (game data: local, never shared)

What comes from the BVH: every bone's rotation, every frame, and the hips' (Bip01) position - so rotate any bone,
and move Bip01 (the hips: drop, sway, bob). What stays as in the original clip: the bone lengths (moving any bone
other than Bip01 does nothing), the root motion (C47's Ground track: how far the engine moves 47 - the BVH root
carries it, so it is taken back out), the clip's settings (record flags, fps 25). The frame count may change (the
root motion is then spread over the new length).
Blender 5.2 exports in its own axes and scale (Z up, metres if imported with Scale 0.01): both are detected from the
bone offsets and undone. A loop must still have first frame = last frame (checked, warned).
"""
import math, os, re, struct, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "scratch"))
import c47spk as S
import anm_decode as A
import anm_expand as E
from anm_crouch_port import encode_track, enc_rot, enc_pos
from anm_sidestep import matq, qmat, qmul, qinv, qrot

OUT = os.path.join(HERE, "_tmp_bvh")


# ------------------------------------------------------------------ BVH reader
def parse_bvh(path):
    """-> joints [(name, parent, offset, channels)], frames [[floats]], frame time."""
    tok = open(path).read().split()
    i = 0; joints = []; stack = []; end = False
    while tok[i] != "MOTION":
        t = tok[i]
        if t in ("ROOT", "JOINT"):
            joints.append([tok[i + 1], stack[-1] if stack else None, None, []]); i += 2; end = False; continue
        if t == "End":
            end = True; i += 2; continue
        if t == "{":
            stack.append(None if end else joints[-1][0]); i += 1; continue
        if t == "}":
            stack.pop(); i += 1
            continue
        if t == "OFFSET":
            if not end: joints[-1][2] = tuple(float(x) for x in tok[i + 1:i + 4])
            i += 4; continue
        if t == "CHANNELS":
            n = int(tok[i + 1]); joints[-1][3] = tok[i + 2:i + 2 + n]; i += 2 + n; continue
        i += 1
    # parents: the nearest enclosing JOINT (End Site braces push None)
    for j in joints:
        if j[1] is None and j is not joints[0]: raise SystemExit("bad hierarchy at " + j[0])
    nfr = int(tok[i + 2]); ft = float(tok[i + 5]); vals = [float(x) for x in tok[i + 6:]]
    nch = sum(len(j[3]) for j in joints)
    if len(vals) < nfr * nch: raise SystemExit("%s: %d values, expected %d frames x %d" % (path, len(vals), nfr, nch))
    frames = [vals[f * nch:(f + 1) * nch] for f in range(nfr)]
    return [tuple(j) for j in joints], frames, ft


def rot_axis(ax, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    return {"X": [[1, 0, 0], [0, c, -s], [0, s, c]], "Y": [[c, 0, s], [0, 1, 0], [-s, 0, c]],
            "Z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[ax]


def qang(a, b):
    """Degrees between two rotations (quaternions, not necessarily unit)."""
    na = math.sqrt(sum(x * x for x in a)); nb = math.sqrt(sum(x * x for x in b))
    d = min(1.0, abs(sum(x * y for x, y in zip(a, b))) / (na * nb))
    return 2 * math.degrees(math.atan2(math.sqrt(max(0.0, 1 - d * d)), d))


def mm(a, b): return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
def tr(a): return [[a[j][i] for j in range(3)] for i in range(3)]
def mv(a, v): return tuple(sum(a[i][k] * v[k] for k in range(3)) for i in range(3))


def bvh_poses(path):
    """-> {joint: offset}, [ {joint: (pos or None, 3x3 local)} a frame ], fps."""
    joints, frames, ft = parse_bvh(path)
    offs = {j[0]: j[2] for j in joints}
    out = []
    for fr in frames:
        k = 0; pose = {}
        for name, _, _, ch in joints:
            pos = [0.0, 0.0, 0.0]; m = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]; have = False
            for c in ch:
                v = fr[k]; k += 1
                if c.endswith("position"): pos["XYZ".index(c[0])] = v; have = True
                else: m = mm(m, rot_axis(c[0], v))
            pose[name] = (tuple(pos) if have else None, m)
        out.append(pose)
    return offs, out, (1.0 / ft if ft > 0 else 25.0)


# Axis conversions a BVH may come back in (applied as C: theirs -> ours). Blender writes its own Z-up axes.
AXES = {"as written (Y up)": [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
        "Blender Z up": [[1, 0, 0], [0, 0, 1], [0, -1, 0]],
        "Z up, flipped": [[1, 0, 0], [0, 0, -1], [0, 1, 0]]}


def fit_axes(offs, ref):
    """Pick the axis conversion and scale that map the BVH's bone offsets onto the clip's bone lengths."""
    best = None
    for nm, C in AXES.items():
        ratios = []; err = 0.0; n = 0
        for b, o in offs.items():
            r = ref.get(b)
            if r is None or o is None: continue
            lr = math.sqrt(sum(x * x for x in r)); lo = math.sqrt(sum(x * x for x in o))
            if lr < 2.0 or lo < 1e-6: continue
            co = mv(C, o)
            ratios.append(lo / lr)
            err += 1.0 - sum(a * b for a, b in zip(co, r)) / (lo * lr); n += 1
        if not n: continue
        ratios.sort(); s = ratios[len(ratios) // 2]
        if best is None or err / n < best[2]: best = (nm, C, err / n, s)
    if best is None: raise SystemExit("no bone of the BVH matches the clip's skeleton (wrong file?)")
    return best


# ------------------------------------------------------------------ level / pack
def load_pack(level_zip, game):
    zin = zipfile.ZipFile(level_zip)
    full_m = E.member(zin, "Pack.ANM"); rep_m = E.member(zin, "PackRepeat.ANM")
    if full_m: src = zin.read(full_m)
    elif rep_m: src = E.expand_anm(zin.read(rep_m), open(os.path.join(game, "Repeat.ANM"), "rb").read())
    else: raise SystemExit("%s has neither Pack.ANM nor PackRepeat.ANM" % level_zip)
    return zin, full_m, rep_m, src


def write_level(zin, full_m, rep_m, pack, out_zip, skip=()):
    """Same zip with the new full Pack.ANM (PackRepeat.ANM dropped, as tools/anm_crouch_port.py)."""
    anchor = full_m or rep_m
    tmp = out_zip + ".tmp"
    with zipfile.ZipFile(tmp, "w") as zo:
        for info in zin.infolist():
            if info.filename == anchor:
                zi = zipfile.ZipInfo(full_m or "Pack.ANM", info.date_time); zi.external_attr = info.external_attr
                zo.writestr(zi, pack, compress_type=zipfile.ZIP_DEFLATED)
            elif info.filename != rep_m and info.filename not in skip:
                zo.writestr(info, zin.read(info.filename), compress_type=info.compress_type)
    os.replace(tmp, out_zip)


def clip_tracks(anm, si, m):
    rec, bones, rots, poss, _ = A.decode(anm, si, m)
    return rec, bones, {anm.name_at(b[0]): (list(r), list(p)) for b, r, p in zip(bones, rots, poss)}


def resample(vals, n, rot):
    """A track of len(vals) frames spread over n frames (slerp / lerp)."""
    if len(vals) == n: return list(vals)
    out = []
    for f in range(n):
        t = f * (len(vals) - 1) / float(max(1, n - 1)); i = min(int(t), len(vals) - 2); u = t - i
        out.append(A.slerp(vals[i], vals[i + 1], u) if rot else A.lerp(vals[i], vals[i + 1], u))
    return out


def tracks_from_bvh(bvh, tmpl, order, log=print):
    """tmpl: {bone: (rots, poss)} of the original / template clip. -> ({bone: (rots, poss)}, nfr)."""
    offs, poses, fps = bvh_poses(bvh)
    if abs(fps - 25.0) > 0.5: log("  note: the BVH runs at %.1f fps; C47 plays 25 - frames are taken one for one" % fps)
    ref = {b: tmpl[b][1][0] for b in tmpl}
    axname, C, err, scale = fit_axes(offs, ref)
    if err > 0.01: raise SystemExit("the BVH's bones don't match the clip's (axis error %.3f): was it exported from "
                                    "this clip?" % err)
    if abs(scale - 1.0) > 0.02: log("  axes: %s, scale %.4g (undone)" % (axname, scale))
    elif axname != "as written (Y up)": log("  axes: %s (undone)" % axname)
    for b, o in offs.items():                                   # bone lengths can't change (only Bip01 moves)
        if b in ref and b != "Bip01" and o is not None:
            lo = math.sqrt(sum(x * x for x in o)) / scale; lr = math.sqrt(sum(x * x for x in ref[b]))
            if abs(lo - lr) > 0.5: log("  note: %s is %.1f cm long in the BVH, %.1f in the clip - lengths are kept" % (b, lo, lr))
    # Blender exports the scene's frame range (250 by default): frames past the clip that only hold its last pose
    # are dropped
    n0 = len(tmpl["Bip01"][0]) if "Bip01" in tmpl else len(poses)
    def same_pose(p, q):
        return all((a[0] is None or max(abs(x - y) for x, y in zip(a[0], b[0])) < 1e-3)
                   and max(abs(x - y) for r1, r2 in zip(a[1], b[1]) for x, y in zip(r1, r2)) < 1e-5
                   for a, b in zip((p[k] for k in sorted(p)), (q[k] for k in sorted(q))))
    if len(poses) > n0 and all(same_pose(poses[f], poses[n0 - 1]) for f in range(n0, len(poses))):
        log("  %d frames past the clip's %d only hold its last pose (Blender's scene range): dropped" % (len(poses) - n0, n0))
        poses = poses[:n0]
    nfr = len(poses)
    if nfr < 2: raise SystemExit("the BVH has %d frame(s)" % nfr)
    Ct = tr(C)
    conv = lambda m: mm(mm(C, m), Ct)
    g_r = resample(tmpl["Ground"][0], nfr, True) if "Ground" in tmpl else [(0.0, 0.0, 0.0, 1.0)] * nfr
    g_p = resample(tmpl["Ground"][1], nfr, False) if "Ground" in tmpl else [(0.0, 0.0, 0.0)] * nfr
    out = {}
    for b in order:
        tr_r, tr_p = tmpl[b]
        if b == "Ground":
            out[b] = (g_r, g_p) if len(tmpl[b][0]) != nfr else (tmpl[b][0], tmpl[b][1]); continue
        if b not in poses[0]:
            out[b] = (tr_r, tr_p) if len(tr_r) == nfr else (resample(tr_r, nfr, True), resample(tr_p, nfr, False)); continue
        rots = []; poss = []
        for f, pose in enumerate(poses):
            pos, m = pose[b]
            q = matq(conv(m))
            if b == "Bip01":                                     # BVH root = Ground * Bip01 (anm_bvh.export_tracks)
                gi = qinv(g_r[f]); wp = tuple(x / scale for x in mv(C, pos))
                q = qmul(gi, q)
                p = qrot(gi, tuple(a - c for a, c in zip(wp, g_p[f])))
            else:
                p = tr_p[min(f, len(tr_p) - 1)] if len(tr_p) == nfr else tr_p[0]
            # untouched: the original's own values (the codec rebuilds a small z from x, y, w: re-quantising a 1e-5
            # difference moved it up to 0.5 deg), so an unedited bone is stored bit for bit as it was
            if len(tr_r) == nfr and qang(q, tr_r[f]) < 0.02: q = tr_r[f]
            if b == "Bip01" and len(tr_p) == nfr and max(abs(a - c) for a, c in zip(p, tr_p[f])) < 0.01: p = tr_p[f]
            ref_q = rots[-1] if rots else tr_r[0]
            if q is not tr_r[min(f, len(tr_r) - 1)] and sum(a * c for a, c in zip(q, ref_q)) < 0: q = tuple(-x for x in q)   # one hemisphere
            rots.append(q); poss.append(p)
        out[b] = (rots, poss)
    same = {b for b in order if len(tmpl[b][0]) == nfr
            and all(x is y for x, y in zip(out[b][0], tmpl[b][0])) and all(x is y or x == y for x, y in zip(out[b][1], tmpl[b][1]))}
    out["__same__"] = same
    loop = max(qang(out[b][0][0], out[b][0][-1]) for b in order if b != "Ground")
    if loop > 1.0 and max(qang(tmpl[b][0][0], tmpl[b][0][-1]) for b in order if b != "Ground") < 1.0:
        log("  WARNING: the original clip loops (first frame = last frame) but the edit doesn't: up to %.1f deg apart "
            "- it will jump once a cycle" % loop)
    return out, nfr


def put_clip(anm, si, name, tracks, order, nfr, replace=None, template=None, keep=None):
    """Append the tracks; replace=the record bytes of the clip to re-point (its old data stays, unused), or
    template=a record to copy for a new clip called name. keep: {bone: original header (name, rot ref, pos ref, last)}
    for bones left as they were - their keys are used as they are (re-keying every frame re-quantises the
    interpolated frames). Changes anm's chunks in place."""
    T = anm.T
    s5 = bytearray(T[5][0].maindata)
    s6, s7, s8 = (bytearray(b"".join(T[t][0].multidata)) for t in (6, 7, 8))
    old = {6: len(s6), 7: len(s7), 8: len(s8)}
    names4 = {}
    for nm_, m_ in anm.records(si):
        rec_ = anm.parse_record(m_)
        for b in anm.bone_headers(rec_): names4.setdefault(anm.name_at(b[0]), b[0])
    last = nfr - 1; hdrs = []
    same = lambda a, b_: max(abs(x - y) for x, y in zip(a, b_)) < 1e-6
    for b in order:
        if keep and b in keep and keep[b][1] is not None and keep[b][2] is not None:
            h = keep[b]; hdrs.append(struct.pack("<8I", h[0], *h[1], *h[2], h[3])); continue
        rots, poss = tracks[b]
        rk, ra, rb = encode_track(rots, same, enc_rot, last)
        pk, pa, pb = encode_track(poss, same, enc_pos, last)
        rko = len(s7); s7 += rk
        pko = len(s8); s8 += pk
        rao = len(s6); s6 += ra
        rbo = len(s6); s6 += rb
        pao = len(s6); s6 += pa
        pbo = len(s6); s6 += pb
        hdrs.append(struct.pack("<8I", names4[b], rko, rao, rbo, pko, pao, pbo, last))
    hoffs = []
    for hd in hdrs: hoffs.append(len(s5)); s5 += hd
    table = len(s5)
    s5 += struct.pack("<I", len(order)) + struct.pack("<%dI" % len(order), *hoffs)
    kids = anm.sets[si].subchunks
    if replace is not None:
        kid = next(k for k in kids if k.maindata == replace)
        rec = bytearray(kid.maindata)
    else:
        rec = bytearray(template[:132]); rec[0:0x50] = name.encode("latin-1").ljust(0x50, b"\0")
        proto = kids[0]; kid = S.Chunk(); kid.tag = proto.tag; kid.has_sub = proto.has_sub; kid.has_multi = proto.has_multi
        kid.subchunks = []; kid.multidata = []; kids.append(kid)
    struct.pack_into("<4I", rec, 0x60, 0, last, len(order), 25)
    struct.pack_into("<3f", rec, 0x70, *tracks["Ground"][1][-1])
    struct.pack_into("<I", rec, 0x80, table)
    kid.maindata = bytes(rec)
    T[5][0].maindata = bytes(s5)
    for t, buf in ((6, s6), (7, s7), (8, s8)):
        T[t][0].multidata[-1] = T[t][0].multidata[-1] + bytes(buf[old[t]:])
    anm.blob = T[5][0].maindata                                  # (Anm caches tag 5 for its decoder)


def apply(src, edits, si=0, log=print):
    """src: Pack.ANM bytes. edits: [(clip, bvh path, new name or None)]. -> new Pack.ANM bytes."""
    anm = A.Anm(src)
    if anm.contracts: raise SystemExit("not a C47 Pack.ANM")
    for clip, bvh, new in edits:
        si_, m = anm.find(clip, si)
        rec, bones, tmpl = clip_tracks(anm, si_, m)
        order = [anm.name_at(b[0]) for b in bones]
        if new:
            if not (new.startswith("OWN_") or new.startswith("RR_")): raise SystemExit("--as: new clip names start with OWN_ or RR_")
            if any(nm.lower() == new.lower() for nm, _ in anm.records(si_)): raise SystemExit("%s is already in the level" % new)
        tracks, nfr = tracks_from_bvh(bvh, tmpl, order, log)
        same = tracks.pop("__same__")
        keep = {anm.name_at(h[0]): h for h in bones if anm.name_at(h[0]) in same}
        put_clip(anm, si_, new or clip, tracks, order, nfr, replace=None if new else m, template=m if new else None, keep=keep)
        log("  %s %s: %d frames from %s" % ("added" if new else "replaced", new or clip, nfr, os.path.basename(bvh)))
    return bytes(S.write_chunk(anm.root, bytearray()))


def main():
    args = sys.argv[1:]
    def opt(k, d=None):
        if k in args:
            i = args.index(k); v = args[i + 1]; del args[i:i + 2]; return v
        return d
    clip = opt("--clip"); new = opt("--as"); game = opt("--game", E.TEST_GAME)
    if len(args) != 3: sys.exit(__doc__)
    level, bvh, out = args
    clip = clip or os.path.splitext(os.path.basename(bvh))[0]
    allowed = [OUT, game]
    if not any(os.path.abspath(out).lower().startswith(os.path.abspath(d).lower() + os.sep) for d in allowed):
        sys.exit("out zip must be under %s (game data stays local)" % " or ".join(allowed))
    zin, full_m, rep_m, src = load_pack(level, game)
    pack = apply(src, [(clip, bvh, new)])
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    write_level(zin, full_m, rep_m, pack, out)
    print("wrote", out)


if __name__ == "__main__":
    main()
