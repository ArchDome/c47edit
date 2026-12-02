"""Port Hitman: Contracts' paired takedown animations (47 + victim) onto C47's skeletons and append them to a level's
Pack.ANM (tasks/notes/re-nonlethal.md stage 3; first pair: the syringe, Kill_Syringe).

python tools/anm_takedown_port.py <C47 level zip> <out zip> [--contracts ZIP] [--member NAME] [--game DIR]
        [--pairs syringe,...] [--root keep|zero] [--check-only]

Reads the player's own Contracts install in place (default Scenes/C02-1/C02-1_MAIN.ZIP) and writes NEW clips into the
C47 level's animation sets; every original byte and clip stays (only appended, as tools/anm_crouch_port.py does - its
retarget, encoders and checks are reused). Output only under tools/_tmp*/, tools/re/headless_runs/ or build/
(git-ignored, local): the result is game data and is never committed (AGENTS rule 2) - a build / install step makes it
from the player's own Contracts copy, like the crouch.

Per clip (PAIRS below): Contracts set + clip -> C47 set, new name, a C47 template record for the fields we don't
understand (0x50 vec3, 0x5c, flags), the frame WINDOWS kept and a blend at each splice:
  syringe, 47:     Hero/Kill_Syringe (281 frames) frames 0-56 (grab, jab, kneel with the body) + 248-280 (stand up),
                   6-frame blend at the splice -> ~90 frames, C47 Skeleton_01 "RR_Kill_Syringe" (template Poison)
  syringe, victim: Reg_Male/Kill_Syringe frames 0-64 (grabbed, falls, lies still from ~60) -> Skeleton_07 (guards)
                   "RR_Die_Syringe" (template Die_Poison). Other NPC skeletons: copy across later (rr_frisk_anim way).
Retarget (anm_crouch_port): Bip01 = PELVIS * inverse(C47 Pelvis rest), Pelvis = rest, Neck/Head constant
corrections measured on a shared reference clip (47: Walk_Forward / Walk_Forward; victim: Reg_Male Walk / Skeleton_07
Walk), limbs copied, bone lengths from the C47 reference frame 0. Root (Ground) motion: kept (the pair's geometry:
47 follows the falling victim ~75 cm) or zeroed (--root zero: 47 stays put, as C47's own Poison clip).

Playing them (not done here): the engine plays the hero handle +0x2e25 ("Poison") and the victim's "Die_Poison"
(hit chooser 0x0fd9c1f0); a feature either points those at the RR_ clips (the crouch's handle swap for 47; the
victim's name via a renamed record) and patches the strike's lock-out (40.0 frames, pushed in 0x0fde7db0's poison
branch) to the new length.

Checks (also --check-only, which writes nothing): original data preserved and every original clip decodes the same;
new clips: unit quaternions, frame counts = the windows, every non-blended frame within 1 deg of the Contracts source
(Bip01*Pelvis vs PELVIS, limbs), root continuous across the splice.
"""
import os, sys, struct, math, zipfile, argparse
HERE = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import c47spk as S
import anm_decode as A
import anm_expand as E
from anm_crouch_port import qmul, qinv, measure_correction, encode_track, enc_rot, enc_pos, clip, COPY, CORRECT

CONTRACTS = os.path.join(C47, "other ioi games", "Hitman Contracts", "Scenes", "C02-1", "C02-1_MAIN.ZIP")
if not os.path.exists(CONTRACTS):        # a worktree: the owner's other-games folder lives in the main checkout
    CONTRACTS = os.path.join(os.path.dirname(C47), "..", "C47", "other ioi games", "Hitman Contracts", "Scenes", "C02-1",
                             "C02-1_MAIN.ZIP")
MEMBER = "SCENES/C02-1/C02-1_MAIN.ANM"
OUT_DIRS = [os.path.join(HERE, "_tmp_takedown"), os.path.join(HERE, "re", "headless_runs"), os.path.join(C47, "build")]

# pair -> list of (new name, Contracts set tail, Contracts clip, C47 set tail, C47 ref clip, Contracts ref clip,
#                  C47 template clip, windows [(first, last)], blend frames)
PAIRS = {
    "syringe": [
        ("RR_Kill_Syringe", "Hero\\Hero.anm", "Kill_Syringe", "Skeleton 01\\Skeleton_01.anm", "Walk_Forward", "Walk_Forward",
         "Poison", [(0, 56), (248, 280)], 6),
        ("RR_Die_Syringe", "Reg_Male\\Reg_Male.anm", "Kill_Syringe", "Skeleton 07\\Skeleton_07.anm", "Walk", "Walk",
         "Die_Poison", [(0, 64)], 0),
    ],
    # whole clips for now (windows None); lengths / trims decided when they are seen in game
    "wire": [
        ("RR_Carrot", "Hero\\Hero.anm", "Carrot", "Skeleton 01\\Skeleton_01.anm", "Walk_Forward", "Walk_Forward", "Carrot", None, 0),
        ("RR_Die_Carrot", "Reg_Male\\Reg_Male.anm", "Die_Carrot", "Skeleton 07\\Skeleton_07.anm", "Walk", "Walk", "Die_Carrot", None, 0),
        ("RR_Carrot_Quick", "Hero\\Hero.anm", "Carrot_Quick", "Skeleton 01\\Skeleton_01.anm", "Walk_Forward", "Walk_Forward", "Carrot", None, 0),
        ("RR_Die_Carrot_Quick", "Reg_Male\\Reg_Male.anm", "Carrot_Quick", "Skeleton 07\\Skeleton_07.anm", "Walk", "Walk", "Die_Carrot", None, 0),
        ("RR_Carrot_Alt_01", "Hero\\Hero.anm", "Carrot_Regmale_Alternative_01", "Skeleton 01\\Skeleton_01.anm", "Walk_Forward", "Walk_Forward", "Carrot", None, 0),
        ("RR_Die_Carrot_Alt_01", "Reg_Male\\Reg_Male.anm", "Carrot_Regmale_Alternative_01", "Skeleton 07\\Skeleton_07.anm", "Walk", "Walk", "Die_Carrot", None, 0),
        ("RR_Carrot_Alt_02", "Hero\\Hero.anm", "Carrot_Regmale_Alternative_02", "Skeleton 01\\Skeleton_01.anm", "Walk_Forward", "Walk_Forward", "Carrot", None, 0),
        ("RR_Die_Carrot_Alt_02", "Reg_Male\\Reg_Male.anm", "Carrot_Regmale_Alternative_02", "Skeleton 07\\Skeleton_07.anm", "Walk", "Walk", "Die_Carrot", None, 0),
        ("RR_Carrot_Alt_03", "Hero\\Hero.anm", "Carrot_Regmale_Alternative_03", "Skeleton 01\\Skeleton_01.anm", "Walk_Forward", "Walk_Forward", "Carrot", None, 0),
        ("RR_Die_Carrot_Alt_03", "Reg_Male\\Reg_Male.anm", "Carrot_Regmale_Alternative_03", "Skeleton 07\\Skeleton_07.anm", "Walk", "Walk", "Die_Carrot", None, 0),
    ],
    "knife": [
        ("RR_Knife_Alt_01", "Hero\\Hero.anm", "Knife_Regmale_Alt_01", "Skeleton 01\\Skeleton_01.anm", "Walk_Forward", "Walk_Forward", "Cut_Throat", None, 0),
        ("RR_Die_Knife_Alt_01", "Reg_Male\\Reg_Male.anm", "Knife_Alt_01", "Skeleton 07\\Skeleton_07.anm", "Walk", "Walk", "Die_Throat_Cut", None, 0),
        ("RR_Knife_Alt_02", "Hero\\Hero.anm", "Knife_Regmale_Alt_02", "Skeleton 01\\Skeleton_01.anm", "Walk_Forward", "Walk_Forward", "Cut_Throat", None, 0),
        ("RR_Die_Knife_Alt_02", "Reg_Male\\Reg_Male.anm", "Knife_Alt_02", "Skeleton 07\\Skeleton_07.anm", "Walk", "Walk", "Die_Throat_Cut", None, 0),
        ("RR_Knife_Alt_03", "Hero\\Hero.anm", "Knife_Regmale_Alt_03", "Skeleton 01\\Skeleton_01.anm", "Walk_Forward", "Walk_Forward", "Cut_Throat", None, 0),
        ("RR_Die_Knife_Alt_03", "Reg_Male\\Reg_Male.anm", "Knife_Alt_03", "Skeleton 07\\Skeleton_07.anm", "Walk", "Walk", "Die_Throat_Cut", None, 0),
    ],
    "cleaver": [
        ("RR_Cleaver_Behind", "Hero\\Hero.anm", "Meatcleaver_Behind", "Skeleton 01\\Skeleton_01.anm", "Walk_Forward", "Walk_Forward", "Cut_Throat", None, 0),
        ("RR_Die_Cleaver", "Reg_Male\\Reg_Male.anm", "Meatcleaver_behind", "Skeleton 07\\Skeleton_07.anm", "Walk", "Walk", "Die_Throat_Cut", None, 0),
    ],
}


def set_index(anm, tail):
    for i in range(len(anm.sets)):
        if anm.set_name(i).lower().endswith(tail.lower()): return i
    raise SystemExit("no animation set ending in %s" % tail)


def slerp(a, b, t):
    d = sum(x * y for x, y in zip(a, b))
    if d < 0: b = tuple(-x for x in b); d = -d
    if d > 0.9995:
        r = tuple(x + (y - x) * t for x, y in zip(a, b))
    else:
        th = math.acos(max(-1.0, min(1.0, d))); s = math.sin(th)
        r = tuple(x * math.sin((1 - t) * th) / s + y * math.sin(t * th) / s for x, y in zip(a, b))
    n = math.sqrt(sum(x * x for x in r)); return tuple(x / n for x in r)


def windowed(vals, windows, blend, is_pos=False, root=False):
    """Frames of `vals` kept by `windows`, spliced; each later window's first `blend` frames blend from the previous
    window's last frame. Root positions are made continuous (later windows shifted to start where the last ended).
    Returns (frames, source frame per output frame or None for blended)."""
    out = []; src = []
    for wi, (a, b) in enumerate(windows):
        seg = list(vals[a:b + 1])
        if root and out:
            d = tuple(o - s for o, s in zip(out[-1], seg[0]))
            seg = [tuple(v + dd for v, dd in zip(p, d)) for p in seg]
        if out and blend:
            prev = out[-1]
            for i in range(min(blend, len(seg))):
                t = (i + 1) / (blend + 1)
                seg[i] = tuple(p + (q - p) * t for p, q in zip(prev, seg[i])) if is_pos else slerp(prev, seg[i], t)
                src_i = None
                out.append(seg[i]); src.append(src_i)
            seg = seg[min(blend, len(seg)):]; first = a + min(blend, b - a + 1)
        else:
            first = a
        for k, v in enumerate(seg): out.append(v); src.append(first + k)
    return out, src


_SCENES = {}
def contracts_with(h, hset, names, contracts_zip):
    """The Contracts Anm that has all `names` in set `hset`: `h` (the default scene) or another scene's *_MAIN.ZIP next
    to it (clips differ per scene: Meatcleaver_Behind is not in C02-1). None = no scene has them."""
    def has(anm):
        try: i = set_index(anm, hset)
        except SystemExit: return False
        got = {nm for nm, _ in anm.records(i)}
        return all(n in got for n in names)
    if has(h): return h
    scenes = os.path.dirname(os.path.dirname(os.path.abspath(contracts_zip)))
    for d in sorted(os.listdir(scenes)) if os.path.isdir(scenes) else []:
        for f in os.listdir(os.path.join(scenes, d)) if os.path.isdir(os.path.join(scenes, d)) else []:
            if not f.upper().endswith("_MAIN.ZIP"): continue
            path = os.path.join(scenes, d, f)
            if path not in _SCENES:
                zf = zipfile.ZipFile(path); m = [n for n in zf.namelist() if n.upper().endswith("_MAIN.ANM")]
                _SCENES[path] = A.Anm(zf.read(m[0])) if m else None
            if _SCENES[path] is not None and has(_SCENES[path]):
                print("  (%s from %s)" % (", ".join(names), d)); return _SCENES[path]
    return None


def port_clips(c, h0, specs, root_mode, contracts_zip=CONTRACTS):
    """Append the clips of `specs` to C47 Anm `c` (in place). Returns a report list for verify()."""
    T = c.T
    s5 = bytearray(T[5][0].maindata)
    s6, s7, s8 = (bytearray(b"".join(T[t][0].multidata)) for t in (6, 7, 8))
    old_len = {6: len(s6), 7: len(s7), 8: len(s8)}
    report = []
    for new, hset, hname, cset, cref, href, tmpl, windows, blend in specs:
        h = contracts_with(h0, hset, [hname, href], contracts_zip)
        if h is None: print("skip %s: %s not in any Contracts scene" % (new, hname)); continue
        try: ci = set_index(c, cset)
        except SystemExit: print("skip %s: this level has no %s set" % (new, cset)); continue
        hi = set_index(h, hset)
        if new in [nm for nm, _ in c.records(ci)]: raise SystemExit("%s already in %s (input already ported?)" % (new, cset))
        cw, _, cw_bones, _ = clip(c, cref, ci)
        hw, _, _, _ = clip(h, href, hi)
        hc, hrec, _, _ = clip(h, hname, hi)
        nsrc = hrec["last_frame"] - hrec["first_frame"] + 1
        if windows is None: windows = [(0, nsrc - 1)]
        if max(b for _, b in windows) >= nsrc: raise SystemExit("%s: window past its %d frames" % (hname, nsrc))
        pelvis_rest = cw["Pelvis"][0][0]
        rest_rot = {b: v[0][0] for b, v in cw.items()}; rest_pos = {b: v[1][0] for b, v in cw.items()}
        corr = {cb: measure_correction(cw[cb][0], hw[hb][0]) for cb, hb in CORRECT.items() if cb in cw and hb in hw}
        order = [c.name_at(b[0]) for b in cw_bones]
        name_off = {c.name_at(b[0]): b[0] for b in cw_bones}
        tracks = {}; srcmap = None
        for b in order:
            if b == "Bip01":
                pr, pp, _ = hc["PELVIS"]; rots = [qmul(q, qinv(pelvis_rest)) for q in pr]; poss = list(pp)
            elif b == "Pelvis":
                rots = [pelvis_rest] * nsrc; poss = [rest_pos[b]] * nsrc
            elif b in corr:
                side, q, _ = corr[b]; hr = hc[CORRECT[b]][0]
                rots = [qmul(x, q) if side == "R" else qmul(q, x) for x in hr]; poss = [rest_pos[b]] * nsrc
            elif b in COPY and COPY[b] in hc and hc[COPY[b]][2]:
                rots = list(hc[COPY[b]][0]); poss = list(hc[COPY[b]][1]) if b == "Ground" else [rest_pos[b]] * nsrc
            else:
                rots = [rest_rot[b]] * nsrc; poss = list(hc["GROUND"][1]) if b == "Ground" else [rest_pos[b]] * nsrc
            if b == "Ground" and root_mode == "zero": poss = [(0.0, 0.0, 0.0)] * nsrc
            fixed = [rots[0]]
            for q in rots[1:]: fixed.append(q if sum(x * y for x, y in zip(q, fixed[-1])) >= 0 else tuple(-x for x in q))
            r2, srcmap = windowed(fixed, windows, blend)
            p2, _ = windowed(poss, windows, blend, is_pos=True, root=(b in ("Ground", "Bip01")))
            fixed2 = [r2[0]]
            for q in r2[1:]: fixed2.append(q if sum(x * y for x, y in zip(q, fixed2[-1])) >= 0 else tuple(-x for x in q))
            tracks[b] = (fixed2, p2)
        nfr = len(tracks[order[0]][0]); last = nfr - 1
        headers = []
        same = lambda a, b_: max(abs(x - y) for x, y in zip(a, b_)) < 1e-6
        for b in order:
            rots, poss = tracks[b]
            rk, ra, rb = encode_track(rots, same, enc_rot, last)
            pk, pa, pb = encode_track(poss, same, enc_pos, last)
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
        templates = {nm: m for nm, m in c.records(ci)}
        if tmpl not in templates: raise SystemExit("template %s not in %s" % (tmpl, cset))
        rec = bytearray(templates[tmpl][:132])
        rec[0:0x50] = new.encode("latin-1").ljust(0x50, b"\0")
        struct.pack_into("<4I", rec, 0x60, 0, last, len(order), 25)
        struct.pack_into("<3f", rec, 0x70, *tracks["Ground"][1][-1])
        struct.pack_into("<I", rec, 0x80, table)
        cs = c.sets[ci]; proto = cs.subchunks[0]
        kid = S.Chunk(); kid.tag = proto.tag; kid.has_sub = proto.has_sub; kid.has_multi = proto.has_multi
        kid.subchunks = []; kid.multidata = []; kid.maindata = bytes(rec)
        cs.subchunks.append(kid)
        report.append((new, ci, hname, hi, nfr, srcmap, h))
    T[5][0].maindata = bytes(s5)
    for t, buf in ((6, s6), (7, s7), (8, s8)):
        T[t][0].multidata[-1] = T[t][0].multidata[-1] + bytes(buf[old_len[t]:])
    return report


def verify(src_bytes, out_bytes, report):
    a = A.Anm(src_bytes); b = A.Anm(out_bytes); ok = True
    for t in a.T:
        for ca, cb in zip(a.T[t], b.T[t]):
            if ca.multidata:
                same = len(ca.multidata) == len(cb.multidata) and all(nb.startswith(oa) for oa, nb in zip(ca.multidata, cb.multidata))
            else:
                same = cb.maindata.startswith(ca.maindata)
            if t not in (5, 6, 7, 8, 10): same = same and ca.maindata == cb.maindata and ca.multidata == cb.multidata
            ok &= same
            if not same: print("CHANGED tag", t)
    n = 0
    for si in range(len(a.sets)):
        ra = list(a.records(si)); rb = list(b.records(si))
        ok &= [m for _, m in rb[:len(ra)]] == [m for _, m in ra]
        for (nm, ma), (_, mb) in zip(ra, rb):
            da = A.decode(a, si, ma); db = A.decode(b, si, mb)
            if da[2] != db[2] or da[3] != db[3]: ok = False; print("DIFFERENT decode:", si, nm)
            n += 1
    print("original bytes preserved + %d original clips decode identically: %s" % (n, ok))
    for new, ci, hname, hi, nfr, srcmap, h in report:
        bc, brec, _, _ = clip(b, new, ci)
        hc, _, _, _ = clip(h, hname, hi)
        qerr = max(abs(math.sqrt(sum(x * x for x in q)) - 1) for r, _, _ in bc.values() for q in r)
        fid = 0.0
        for f, s in enumerate(srcmap):
            if s is None: continue
            fid = max(fid, A.qdist(qmul(bc["Bip01"][0][f], bc["Pelvis"][0][f]), hc["PELVIS"][0][s]))
            for cb, hb in COPY.items():
                if cb in bc and hb in hc and hc[hb][2] and cb != "Ground":
                    fid = max(fid, A.qdist(bc[cb][0][f], hc[hb][0][s]))
        g = bc["Ground"][1]
        jump = max(math.dist(g[i], g[i + 1]) for i in range(len(g) - 1)) if len(g) > 1 else 0.0
        okc = qerr < 1e-3 and len(bc["Bip01"][0]) == nfr and fid < 1.0 and jump < 15.0
        ok &= okc
        print("%-16s set %-2d %3d frames  |q|err %.4f  fidelity %.2f deg  max root step %.1f cm  root end (%.1f %.1f %.1f) %s" % (
            new, ci, nfr, qerr, fid, jump, *g[-1], "" if okc else "FAIL"))
    print("ALL CHECKS:", "PASS" if ok else "FAIL")
    return ok


def run(c47_zip, out_zip, contracts_zip, member, game, pairs, root_mode, check_only):
    zin = zipfile.ZipFile(c47_zip)
    full_m = E.member(zin, "Pack.ANM"); rep_m = E.member(zin, "PackRepeat.ANM")
    if full_m: src = zin.read(full_m)
    elif rep_m: src = E.expand_anm(zin.read(rep_m), open(os.path.join(game, "Repeat.ANM"), "rb").read())
    else: raise SystemExit("%s has neither Pack.ANM nor PackRepeat.ANM" % c47_zip)
    c = A.Anm(src)
    if c.contracts: raise SystemExit("input Pack.ANM is not in C47 format")
    h = A.Anm(zipfile.ZipFile(contracts_zip).read(member))
    specs = [s for p in pairs for s in PAIRS[p]]
    report = port_clips(c, h, specs, root_mode, contracts_zip)
    out = bytes(S.write_chunk(c.root, bytearray()))
    ok = verify(src, out, report)
    if check_only or not ok: return ok
    os.makedirs(os.path.dirname(os.path.abspath(out_zip)), exist_ok=True)
    anchor = full_m or rep_m
    with zipfile.ZipFile(out_zip, "w") as zo:
        for info in zin.infolist():
            if info.filename == anchor:
                zi = zipfile.ZipInfo(full_m or "Pack.ANM", info.date_time); zi.external_attr = info.external_attr
                zo.writestr(zi, out, compress_type=zipfile.ZIP_DEFLATED)
            elif info.filename == rep_m:
                continue
            else:
                zo.writestr(info, zin.read(info.filename), compress_type=info.compress_type)
    print("wrote", out_zip)
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("c47_zip"); ap.add_argument("out_zip")
    ap.add_argument("--contracts", default=CONTRACTS); ap.add_argument("--member", default=MEMBER)
    ap.add_argument("--game", default=E.TEST_GAME, help="folder with Repeat.ANM (for PackRepeat-only levels)")
    ap.add_argument("--pairs", default="syringe"); ap.add_argument("--root", choices=("keep", "zero"), default="keep")
    ap.add_argument("--check-only", action="store_true")
    a = ap.parse_args()
    out = os.path.abspath(a.out_zip)
    if not a.check_only and not any(out.lower().startswith(os.path.abspath(d).lower() + os.sep) for d in OUT_DIRS):
        raise SystemExit("output must go under one of %s (local only; it contains game data)" % OUT_DIRS)
    pairs = [p for p in a.pairs.split(",") if p]
    for p in pairs:
        if p not in PAIRS: raise SystemExit("unknown pair %s (have %s)" % (p, ", ".join(PAIRS)))
    sys.exit(0 if run(a.c47_zip, out, a.contracts, a.member, a.game, pairs, a.root, a.check_only) else 1)


if __name__ == "__main__":
    main()
