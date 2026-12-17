"""Remastered and Restored: 47's floor pick-up animation for the guards who pick up their gun (part of switch `disarm`;
tasks/notes/disarm-pickup.md "47's pick-up on the NPC skeletons").

47 (Skeleton_01, 29 bones) picks things off the floor with Pick_Up_RightHand. That clip holds four reaches one after
another (floor, low, waist, high: hand at the floor around frame 20, back to the start pose at frame 45, measured with
tools/scratch/pickup_timeline.py); the floor one is frames 0-45. It is copied onto every humanoid NPC set of the level's
Pack.ANM as "RR_PickUp_Gun" (rr_disarm.py's RRFetchGun plays it; c47menu disarm.rs refuses to disarm a character whose
set has no such clip - character vfunc 0x690(name) == 0):
  - the target set must be the 25-bone C47 NPC biped (Ground, Bip01, Pelvis, Spine, Spine1, Neck, Head, both arms with
    one finger, both legs): Skeleton 02, 03, 05, 07, 08, 09, 10, 11. Skeleton 15 (dog), 16 (jaguar), 17 (23 bones, C4_2
    jungle body, no fingers, walk / turn / die only), 18 (C0_1 training dummy torso, 14 bones) are not: no clip, no
    disarm (none of them holds a gun);
  - every bone's rotation as in 47's clip (both are 3ds Max Bipeds: same bone names and local axes); 47's extra fingers
    (Finger1 / Finger2) are dropped;
  - bone positions (= bone lengths) constant from the target's own rest clip, Bip01 (hips) and Ground scaled by the
    hip-height ratio (rr_frisk_anim's way);
  - tracks in the TARGET set's bone order (Skeleton 10 lists Head after the fingers);
  - record fields not understood (0x50, 0x5c, flags) from 47's own record.
Check (verify): every original clip decodes as before; on every new clip the right hand reaches within 25 cm of the
floor, in front of the hips (forward kinematics), with unit quaternions. Only appends; a PackRepeat-only level gets a
full Pack.ANM (anm_expand), like rr_frisk_anim / anm_crouch_port.
python tools/rr_pickup_anim.py <level zip> --check    (prints the per-set report, writes nothing)
"""
import os, struct, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import c47spk as S
import anm_decode as A
import anm_expand as E
import anm_crouch_port as P

NEW = "RR_PickUp_Gun"
SRC_CLIP = "Pick_Up_RightHand"
WINDOW = (0, 45)
BIPED = {"Ground", "Bip01", "Pelvis", "Spine", "Spine1", "Neck", "Head", "LClavicle", "LUpperArm", "LLowerArm", "LHand",
         "LFinger0", "RClavicle", "RUpperArm", "RLowerArm", "RHand", "RFinger0", "LThigh", "LCalf", "LFoot", "LToe",
         "RThigh", "RCalf", "RFoot", "RToe"}
RESTS = ("Stand_Relaxed", "Std_Pose")
PAR = {"Bip01": "Ground", "Pelvis": "Bip01", "Spine": "Pelvis", "Spine1": "Spine", "Neck": "Spine1", "Head": "Neck",
       "RClavicle": "Neck", "RUpperArm": "RClavicle", "RLowerArm": "RUpperArm", "RHand": "RLowerArm",
       "LClavicle": "Neck", "LUpperArm": "LClavicle", "LLowerArm": "LUpperArm", "LHand": "LLowerArm"}

def _sets(c):
    return {os.path.basename(c.set_name(i).replace("/", chr(92)))[:-4]: i for i in range(len(c.sets))
            if os.path.basename(c.set_name(i).replace("/", chr(92))).lower().startswith("skeleton_")}

def _rest(c, si):
    have = set(nm for nm, _ in c.records(si))
    for r in RESTS:
        if r in have: return P.clip(c, r, si)
    return None

def _bones(c, si):
    """Bone names of a set (from its first clip)."""
    nm = next(iter(c.records(si)))[0]
    return [c.name_at(b[0]) for b in P.clip(c, nm, si)[2]]

def hand_reach(cl, f):
    """Right hand height above Ground and its forward offset from the hips at frame f (FK)."""
    G = {}
    def g(b):
        if b not in G:
            r, p, _ = cl[b]
            if b == "Ground": G[b] = (r[f], p[f])
            else:
                pr, pp = g(PAR[b]); G[b] = (P.qmul(pr, r[f]), tuple(a + d for a, d in zip(pp, P.qrot(pr, p[f]))))
        return G[b]
    h = g("RHand")[1]; hip = g("Bip01")[1]
    return h[1] - cl["Ground"][1][f][1], h[2] - hip[2]

def port(pack):
    """Full Pack.ANM bytes -> (new bytes or None if nothing to add, report [(set, frames, ratio)], refused sets)."""
    c = A.Anm(pack)
    sets = _sets(c)
    if "Skeleton_01" not in sets: return None, [], []
    hi = sets["Skeleton_01"]
    sc, srec, _, sm = P.clip(c, SRC_CLIP, hi)
    a0, a1 = WINDOW; nfr = a1 - a0 + 1; last = nfr - 1
    src_rest = _rest(c, hi)[0]
    targets, refused = [], []
    for s, si in sorted(sets.items()):
        if s == "Skeleton_01": continue
        b = _bones(c, si)
        if set(b) != BIPED or _rest(c, si) is None: refused.append(s); continue
        if NEW in [nm for nm, _ in c.records(si)]: continue
        targets.append((s, si, b))
    if not targets: return None, [], refused
    T = c.T
    s5 = bytearray(T[5][0].maindata)
    s6, s7, s8 = (bytearray(b"".join(T[t][0].multidata)) for t in (6, 7, 8))
    old_len = {6: len(s6), 7: len(s7), 8: len(s8)}
    report = []
    same = lambda x, y: max(abs(p - q) for p, q in zip(x, y)) < 1e-6
    for s, si, order in targets:
        dst_rest, _, dst_bones, _ = _rest(c, si)
        ratio = dst_rest["Bip01"][1][0][1] / src_rest["Bip01"][1][0][1]
        name_off = {c.name_at(b[0]): b[0] for b in dst_bones}
        headers = []
        for b in order:
            rots, poss, _ = sc[b]
            rots = list(rots[a0:a1 + 1]); poss = list(poss[a0:a1 + 1])
            if b in ("Ground", "Bip01"): poss = [tuple(v * ratio for v in p) for p in poss]
            else: poss = [dst_rest[b][1][0]] * nfr
            fixed = [rots[0]]
            for q in rots[1:]: fixed.append(q if sum(x * y for x, y in zip(q, fixed[-1])) >= 0 else tuple(-x for x in q))
            rk, ra, rb = P.encode_track(fixed, same, P.enc_rot, last)
            pk, pa, pb = P.encode_track(poss, same, P.enc_pos, last)
            rko = len(s7); s7 += rk
            pko = len(s8); s8 += pk
            rao = len(s6); s6 += ra
            rbo = len(s6); s6 += rb
            pao = len(s6); s6 += pa
            pbo = len(s6); s6 += pb
            headers.append(struct.pack("<8I", name_off[b], rko, rao, rbo, pko, pao, pbo, last))
        hoffs = []
        for hd in headers: hoffs.append(len(s5)); s5 += hd
        table = len(s5)
        s5 += struct.pack("<I", len(order)) + struct.pack("<%dI" % len(order), *hoffs)
        rec = bytearray(sm[:132])
        rec[0:0x50] = NEW.encode("latin-1").ljust(0x50, b"\0")
        struct.pack_into("<4I", rec, 0x60, 0, last, len(order), 25)
        struct.pack_into("<3f", rec, 0x70, 0.0, 0.0, 0.0)                 # 47's floor reach ends where it started
        struct.pack_into("<I", rec, 0x80, table)
        dset = c.sets[si]; proto = dset.subchunks[0]
        kid = S.Chunk(); kid.tag = proto.tag; kid.has_sub = proto.has_sub; kid.has_multi = proto.has_multi
        kid.subchunks = []; kid.multidata = []; kid.maindata = bytes(rec)
        dset.subchunks.append(kid)
        report.append((s, nfr, ratio))
    T[5][0].maindata = bytes(s5)
    for t, buf in ((6, s6), (7, s7), (8, s8)):
        T[t][0].multidata[-1] = T[t][0].multidata[-1] + bytes(buf[old_len[t]:])
    return bytes(S.write_chunk(c.root, bytearray())), report, refused

def verify(old, new):
    """Original clips decode identically; every new clip: unit quaternions, the right hand within 25 cm of the floor and
    in front of the hips at its lowest frame. -> (ok, lines)"""
    a, b = A.Anm(old), A.Anm(new); ok = True; lines = []
    for si in range(len(a.sets)):
        ra = list(a.records(si)); rb = list(b.records(si))
        ok &= [m for _, m in rb[:len(ra)]] == [m for _, m in ra]
        for (nm, ma), (_, mb) in zip(ra, rb):
            da, db = A.decode(a, si, ma), A.decode(b, si, mb)
            if da[2] != db[2] or da[3] != db[3]: ok = False; lines.append("DIFFERENT %d %s" % (si, nm))
    for s, si in sorted(_sets(b).items()):
        if NEW not in [nm for nm, _ in b.records(si)]: continue
        cl, rec, _, _ = P.clip(b, NEW, si)
        n = rec["last_frame"] + 1
        err = max(abs(sum(x * x for x in q) ** 0.5 - 1) for r, _, _ in cl.values() for q in r)
        low = min(range(n), key=lambda f: hand_reach(cl, f)[0])
        hy, fwd = hand_reach(cl, low)
        good = err < 0.01 and hy < 25.0 and fwd < -15.0           # forward is -z
        ok &= good
        lines.append("%s %s: %d frames, |q| err %.4f, lowest hand %.1f cm at frame %d, %.0f cm in front of the hips%s"
                     % (s, NEW, n, err, hy, low, -fwd, "" if good else "  BAD"))
    return ok, lines

def apply_zip(zpath, repeat_dir):
    """Rewrite a level zip in place with RR_PickUp_Gun on its humanoid NPC sets. Returns a note or None."""
    zin = zipfile.ZipFile(zpath)
    full_m = E.member(zin, "Pack.ANM"); rep_m = E.member(zin, "PackRepeat.ANM")
    if full_m: src = zin.read(full_m)
    elif rep_m: src = E.expand_anm(zin.read(rep_m), open(os.path.join(repeat_dir, "Repeat.ANM"), "rb").read())
    else: zin.close(); return None
    out, report, refused = port(src)
    if out is None: zin.close(); return None
    ok, lines = verify(src, out)
    if not ok: zin.close(); raise SystemExit("rr_pickup_anim: check failed in %s:\n  %s" % (zpath, "\n  ".join(lines)))
    anchor = full_m or rep_m; tmp = zpath + ".pickup.tmp"
    with zipfile.ZipFile(tmp, "w") as zo:
        for info in zin.infolist():
            if info.filename == anchor:
                zi = zipfile.ZipInfo(full_m or "Pack.ANM", info.date_time); zi.external_attr = info.external_attr
                zo.writestr(zi, out, compress_type=zipfile.ZIP_DEFLATED)
            elif info.filename != rep_m:
                zo.writestr(info, zin.read(info.filename), compress_type=info.compress_type)
    zin.close(); os.replace(tmp, zpath)
    return "47's pick-up on %d NPC skeletons" % len(report)

def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if len(a) != 1 or "--check" not in sys.argv: raise SystemExit("usage: python tools/rr_pickup_anim.py <level zip> --check")
    zin = zipfile.ZipFile(a[0])
    full_m = E.member(zin, "Pack.ANM"); rep_m = E.member(zin, "PackRepeat.ANM")
    game = os.path.join(os.path.dirname(HERE), "Hitman Codename 47 GOG FRESH")
    src = zin.read(full_m) if full_m else E.expand_anm(zin.read(rep_m), open(os.path.join(game, "Repeat.ANM"), "rb").read())
    out, report, refused = port(src)
    for s, n, r in report: print("added %s to %s: %d frames, hip ratio %.3f" % (NEW, s, n, r))
    print("not humanoid (no clip, not disarmable):", refused)
    if out:
        ok, lines = verify(src, out)
        print("\n".join(lines)); print("CHECK", "PASS" if ok else "FAIL")

if __name__ == "__main__":
    main()
