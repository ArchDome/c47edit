"""Replace 47's stock walk cycle with Hitman: Contracts' Walk_Forward (prototype, default OFF: features.ini
contracts_walk). Owner feedback: C47's stock walk clips look janky; Contracts re-touched the same cycle.

python tools/anm_walk_port.py <C47 level zip> <out zip> [--contracts ZIP] [--member NAME] [--game DIR] [--clips a,b]

How (tasks/notes/re-contracts-animations.md):
  1. tools/anm_crouch_port.py's converter (same codec, same retarget: Bip01 = Contracts PELVIS x inverse(C47 Pelvis
     rest), Neck / Head constant corrections, C47 bone lengths) appends the Contracts clip under a temporary name
     ("RR_Walk_Forward"), from a template record of the same kind (C47's own Walk_Forward: flags 0xc0010003).
  2. Then the records swap names: the stock clip becomes "C47_Walk_Forward" (kept, playable by name), the converted
     one becomes "Walk_Forward". Records hold their name inline (0x50-byte field at +0), so this is a rename in place.
  3. The engine itself then picks the new clip: 47's set-up (HitmanDlc 0x0fdddc60, hero vfunc 0x690) looks up
     "Walk_Forward*" into the walk slot hero+0x1cd1, and hero vfunc 0x80c measures root motion + foot timing from
     the clip it was given - no plugin, no slot patching (the crouch's handle swap needed CrouchSlotData for that).
     "C47_Walk_Forward" does not match the "Walk_Forward*" pattern, so only the new clip is found.
Both Walk_Forward clips are 30 frames (28-57) at 25 fps with root motion (0, 0, -149.4): walking speed, step length
and the loop length stay as they were; only the bone poses change.

Output must live under tools/_tmp_crouch/ or a test cache (git-ignored): the result contains game data. Contracts'
data is never shipped - the installer converts from the player's own copy (c47rr_install.py walk_step).
"""
import argparse, contextlib, io, os, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import c47spk as S
import anm_decode as A
import anm_expand as E
import anm_crouch_port as P

# (Contracts clip, C47 clip it replaces) = what the installer ships behind features.ini contracts_walk (round 4,
# tasks/notes/re-contracts-animations.md section 7): all speed-neutral, all looked up by these names in 47's set-up
# (HitmanDlc strings "Walk_Forward*", "Run", "Stand_Rel*", "Stand_Do_Nothing", "Stand_Do_Nothing_L*" / "_R*").
# Not here (owner's call, they change speeds): Sneak_*, Walk_Left / Right, Run_Strafe_*, Run_Backward.
CLIPS = {"Walk_Forward": "Walk_Forward", "Run": "Run",
         "Stand_Relaxed": "Stand_Relaxed",                     # 47's idle (241 frames in both)
         "Stand_Do_Nothing": "Stand_Do_Nothing", "Stand_Do_Nothing_Left": "Stand_Do_Nothing_Left",
         "Stand_Do_Nothing_Right": "Stand_Do_Nothing_Right"}    # idle fidgets (101 frames in both)
PREFIX = "C47_"
# Clips found by a wildcard that matches several stock records: swap the clip DATA in place instead of the names.
# 47's set-up looks "Stand_Rel*" up twice: 1st match -> idle slot +0xe15 (stock Stand_Relaxed, record 0 in every
# mission level), 2nd match -> idle variant slot +0xeb9 (Stand_Relaxed_Stamp, record 23). The converted clip is
# appended last, so a plain rename would put Stamp first and leave +0xeb9 empty (measured, round 4). Swapping record
# bytes 0x60..0x84 (frame range, bone count, fps, root motion, flags, bone table) between the stock record and the
# converted one keeps every record's position and name: record 0 "Stand_Relaxed" now plays Contracts' idle, the
# appended record becomes "C47_Stand_Relaxed" with the stock data, Stamp stays the 2nd match.
SWAP_IN_PLACE = {"Stand_Relaxed"}

def swap_payload(data, a_name, b_name):
    """Pack.ANM bytes -> bytes with set-0 records a and b exchanging bytes 0x60..0x84 (their clip data), names kept."""
    c = A.Anm(data); kids = {}
    for kid in c.sets[0].subchunks:
        kids.setdefault(kid.maindata[:0x50].split(b"\0")[0].decode("latin-1"), kid)
    ka, kb = kids[a_name], kids[b_name]
    a, b = bytes(ka.maindata), bytes(kb.maindata)
    ka.maindata = a[:0x60] + b[0x60:0x84] + a[0x84:]
    kb.maindata = b[:0x60] + a[0x60:0x84] + b[0x84:]
    return bytes(S.write_chunk(c.root, bytearray()))
# Contracts clips stretched to C47's own length before the retarget (same root motion per cycle, so the cycle time and
# with it 47's speed stay stock). Run: Contracts 17 frames, C47 19 frames, root motion -342.4 / -341.8 cm: unstretched,
# running is 19/17 = 12.5 % faster in game (measured 619 vs 550 cm/s, test_contracts_walk_compare --run).
RESAMPLE = {"Run": 19}

def _slerp(a, b, u):
    import math
    d = sum(x * y for x, y in zip(a, b))
    if d < 0: b = tuple(-x for x in b); d = -d
    if d > 0.9995:
        q = [x + (y - x) * u for x, y in zip(a, b)]
    else:
        th = math.acos(d); s = math.sin(th)
        wa, wb = math.sin((1 - u) * th) / s, math.sin(u * th) / s
        q = [wa * x + wb * y for x, y in zip(a, b)]
    n = sum(x * x for x in q) ** 0.5
    return tuple(x / n for x in q)

def _lerp(a, b, u): return tuple(x + (y - x) * u for x, y in zip(a, b))

def _resampling_clip(orig, lengths):
    """anm_crouch_port.clip wrapper: a Contracts clip named in `lengths` comes back with every track resampled to that
    many frames (first and last frame kept, so the loop closes as before; rotations slerped, positions lerped)."""
    def clip(anm, name, si=0):
        out, rec, bones, m = orig(anm, name, si)
        n = lengths.get(name)
        old = rec["last_frame"] - rec["first_frame"] + 1
        if not n or not getattr(anm, "contracts", False) or n == old: return out, rec, bones, m
        def rs(seq, f):
            if len(seq) != old: return seq
            res = []
            for i in range(n):
                t = i * (old - 1) / (n - 1); a = int(t); b = min(a + 1, old - 1)
                res.append(f(seq[a], seq[b], t - a))
            return res
        out = {k: (rs(r, _slerp), rs(p, _lerp), has) for k, (r, p, has) in out.items()}
        rec = dict(rec); rec["last_frame"] = rec["first_frame"] + n - 1
        return out, rec, bones, m
    return clip

def rename_records(data, renames):
    """Pack.ANM bytes -> bytes with set-0 records renamed {old: new} (inline 0x50-byte name field)."""
    c = A.Anm(data)
    done = {}
    for kid in c.sets[0].subchunks:
        rec = kid.maindata
        nm = rec[:0x50].split(b"\0")[0].decode("latin-1")
        if nm in renames:
            new = renames[nm].encode("latin-1")
            if len(new) >= 0x50: raise SystemExit("name too long: %s" % renames[nm])
            kid.maindata = new + b"\0" * (0x50 - len(new)) + bytes(rec[0x50:])
            done[nm] = renames[nm]
    missing = set(renames) - set(done)
    if missing: raise SystemExit("records not found in set 0: %s" % sorted(missing))
    return bytes(S.write_chunk(c.root, bytearray()))

def port(c47_zip, out_zip, contracts_zip, member, game=E.TEST_GAME, clips=CLIPS, quiet=False):
    tmp_names = {c47: "RR_" + c47 for c47 in clips.values()}
    P_CLIPS, P_CLIP = P.CLIPS, P.clip
    P.CLIPS = [(tmp_names[c47], hc, c47) for hc, c47 in clips.items()]   # (new name, Contracts clip, C47 template)
    P.clip = _resampling_clip(P_CLIP, {hc: RESAMPLE[hc] for hc in clips if hc in RESAMPLE})
    try:
        log = io.StringIO()
        with (contextlib.redirect_stdout(log) if quiet else contextlib.nullcontext()):
            P.port(c47_zip, out_zip, contracts_zip, member, game)
    finally:
        P.CLIPS, P.clip = P_CLIPS, P_CLIP
    # swap names inside the written zip's Pack.ANM
    zin = zipfile.ZipFile(out_zip); infos = zin.infolist(); blobs = {i.filename: zin.read(i.filename) for i in infos}; zin.close()
    anm = E.member(zipfile.ZipFile(out_zip), "Pack.ANM")
    ren = {}
    for c47 in clips.values():
        if c47 in SWAP_IN_PLACE:      # data swap: stock position + name get the new clip; RR_ record -> C47_ (stock data)
            blobs[anm] = swap_payload(blobs[anm], c47, tmp_names[c47])
            ren[tmp_names[c47]] = PREFIX + c47
        else:
            ren[c47] = PREFIX + c47
            ren[tmp_names[c47]] = c47
    blobs[anm] = rename_records(blobs[anm], ren)
    with zipfile.ZipFile(out_zip, "w") as zo:
        for i in infos:
            zo.writestr(i, blobs[i.filename], compress_type=zipfile.ZIP_DEFLATED)
    # check: exactly one record per new name, the converted clip carries the Contracts frame count
    c = A.Anm(blobs[anm])
    names = [nm for nm, _ in c.records(0)]
    for c47 in clips.values():
        if names.count(c47) != 1 or names.count(PREFIX + c47) != 1:
            raise SystemExit("rename check failed for %s" % c47)
    if not quiet:
        print("renamed:", ", ".join("%s -> %s" % kv for kv in ren.items()))

def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("level"); ap.add_argument("out")
    ap.add_argument("--contracts", default=P.CONTRACTS); ap.add_argument("--member", default="SCENES/C02-1/C02-1_MAIN.ANM")
    ap.add_argument("--game", default=E.TEST_GAME)
    ap.add_argument("--clips", default=",".join(CLIPS), help="Contracts clips to port under the same C47 name, "
                    "e.g. Walk_Forward,Run (Run: an exact-name lookup in 47's set-up, same root motion; section 6)")
    a = ap.parse_args()
    port(a.level, a.out, a.contracts, a.member, a.game, clips={n: n for n in a.clips.split(",") if n})

if __name__ == "__main__":
    main()
