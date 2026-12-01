"""Remastered and Restored: give C1_4's pimp the patdown animations (part of switch `brothel_patdown`).

The patdown clips Frisk_Search (151 frames) / Frisk_Search_Ok (76) exist only for Skeleton 07 (the guards; set
"Worlds\\Characters\\Anims\\Skeleton 07\\Skeleton_07.anm" of the level's Pack.ANM). PimpDaddy is Skeleton 03, whose set
has no frisk clips, so TrackLinkObj.PlayAnim("Frisk_Search") returned 0 for him (measured, test_patdown).
Both are the same 25-bone biped (Ground, Bip01, Pelvis, Spine ... RToe); only the bone lengths differ (Bip01 rest
height 87.6 vs 76.6 cm). So the clips are copied onto Skeleton 03 within the same Pack.ANM:
  - every bone's rotation track as it is,
  - bone positions (= bone lengths) constant from Skeleton 03's Stand_Relaxed frame 0,
  - Bip01 (hips) position and Ground (root motion) scaled by the hip-height ratio.
Record fields not understood (0x50, 0x5c, flags) come from the Skeleton 07 frisk record; encoders from
anm_crouch_port.py (one key per frame, 2 keys for constant tracks). Only appends: every original byte and clip stays.
A level with only PackRepeat.ANM is expanded against the global Repeat.ANM first (anm_expand) and gets a full
Pack.ANM (like anm_crouch_port, which still works on the result).
"""
import os, struct, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import c47spk as S
import anm_decode as A
import anm_expand as E
import anm_crouch_port as P

SRC_SET = "Skeleton 07\\Skeleton_07.anm"
DST_SET = "Skeleton 03\\Skeleton_03.anm"
CLIPS = ["Frisk_Search", "Frisk_Search_Ok"]
REST = "Stand_Relaxed"

def _set(anm, tail):
    hit = [i for i in range(len(anm.sets)) if anm.set_name(i).endswith(tail)]
    if len(hit) != 1: raise SystemExit("rr_frisk_anim: set %s found %d times" % (tail, len(hit)))
    return hit[0]

def port(pack):
    """Full Pack.ANM bytes -> (new bytes, report) with the frisk clips added to Skeleton 03 (None if already there)."""
    c = A.Anm(pack)
    si, di = _set(c, SRC_SET), _set(c, DST_SET)
    have = set(nm for nm, _ in c.records(di))
    if all(n in have for n in CLIPS): return None, []
    src_rest, _, _, _ = P.clip(c, REST, si); dst_rest, _, dst_bones, _ = P.clip(c, REST, di)
    ratio = dst_rest["Bip01"][1][0][1] / src_rest["Bip01"][1][0][1]
    name_off = {c.name_at(b[0]): b[0] for b in dst_bones}
    T = c.T
    s5 = bytearray(T[5][0].maindata)
    s6, s7, s8 = (bytearray(b"".join(T[t][0].multidata)) for t in (6, 7, 8))
    old_len = {6: len(s6), 7: len(s7), 8: len(s8)}
    dset = c.sets[di]; kid_proto = dset.subchunks[0]
    report = []
    for name in CLIPS:
        sc, srec, sbones, sm = P.clip(c, name, si)
        order = [c.name_at(b[0]) for b in sbones]
        if set(order) - set(name_off): raise SystemExit("rr_frisk_anim: bones missing on Skeleton 03: %s" % (set(order) - set(name_off)))
        nfr = srec["last_frame"] - srec["first_frame"] + 1; last = nfr - 1
        headers = []
        for b in order:
            rots, poss, _ = sc[b]
            if b in ("Ground", "Bip01"): poss = [tuple(v * ratio for v in p) for p in poss]
            else: poss = [dst_rest[b][1][0]] * nfr
            fixed = [rots[0]]
            for q in rots[1:]:
                fixed.append(q if sum(x * y for x, y in zip(q, fixed[-1])) >= 0 else tuple(-x for x in q))
            same = lambda a, b_: max(abs(x - y) for x, y in zip(a, b_)) < 1e-6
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
        for hd in headers:
            hoffs.append(len(s5)); s5 += hd
        table = len(s5)
        s5 += struct.pack("<I", len(order)) + struct.pack("<%dI" % len(order), *hoffs)
        rec = bytearray(sm[:132])
        struct.pack_into("<4I", rec, 0x60, 0, last, len(order), 25)
        struct.pack_into("<3f", rec, 0x70, *[v * ratio for v in srec["root_motion"]])
        struct.pack_into("<I", rec, 0x80, table)
        kid = S.Chunk(); kid.tag = kid_proto.tag; kid.has_sub = kid_proto.has_sub; kid.has_multi = kid_proto.has_multi
        kid.subchunks = []; kid.multidata = []; kid.maindata = bytes(rec)
        dset.subchunks.append(kid)
        report.append((name, nfr, ratio))
    T[5][0].maindata = bytes(s5)
    for t, buf in ((6, s6), (7, s7), (8, s8)):
        T[t][0].multidata[-1] = T[t][0].multidata[-1] + bytes(buf[old_len[t]:])
    return bytes(S.write_chunk(c.root, bytearray())), report

def apply_zip(zpath, repeat_dir):
    """Rewrite a level zip in place with the frisk clips on Skeleton 03. Returns a note or None."""
    zin = zipfile.ZipFile(zpath)
    full_m = E.member(zin, "Pack.ANM"); rep_m = E.member(zin, "PackRepeat.ANM")
    if full_m: src = zin.read(full_m)
    elif rep_m: src = E.expand_anm(zin.read(rep_m), open(os.path.join(repeat_dir, "Repeat.ANM"), "rb").read())
    else: zin.close(); return None
    out, report = port(src)
    if out is None: zin.close(); return None
    anchor = full_m or rep_m; tmp = zpath + ".frisk.tmp"
    with zipfile.ZipFile(tmp, "w") as zo:
        for info in zin.infolist():
            if info.filename == anchor:
                zi = zipfile.ZipInfo(full_m or "Pack.ANM", info.date_time); zi.external_attr = info.external_attr
                zo.writestr(zi, out, compress_type=zipfile.ZIP_DEFLATED)
            elif info.filename != rep_m:
                zo.writestr(info, zin.read(info.filename), compress_type=info.compress_type)
    zin.close(); os.replace(tmp, zpath)
    return "pimp frisk clips x%d" % len(report)

def verify(old, new):
    """Original clips decode identically; the new ones decode with unit quaternions. -> (ok, lines)"""
    a, b = A.Anm(old), A.Anm(new); ok = True; lines = []
    for si in range(len(a.sets)):
        ra = list(a.records(si)); rb = list(b.records(si))
        ok &= [m for _, m in rb[:len(ra)]] == [m for _, m in ra]
        for (nm, ma), (_, mb) in zip(ra, rb):
            da, db = A.decode(a, si, ma), A.decode(b, si, mb)
            if da[2] != db[2] or da[3] != db[3]: ok = False; lines.append("DIFFERENT %d %s" % (si, nm))
    di = _set(b, DST_SET)
    for n in CLIPS:
        c, rec, _, _ = P.clip(b, n, di)
        err = max(abs(sum(x * x for x in q) ** 0.5 - 1) for r, _, _ in c.values() for q in r)
        lines.append("%s on Skeleton 03: %d frames, %d bones, |q| err %.4f" % (n, rec["last_frame"] + 1, len(c), err))
        ok &= err < 0.01
    return ok, lines
