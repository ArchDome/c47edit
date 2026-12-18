"""Remastered and Restored: every weapon makes its sounds in every mission (feature `weapon_sounds`; owner playtest 035:
"weapons that weren't natively in a mission dont have shooting audio").

Cause: a weapon group brought into a mission that never had it (the armory, rr_armory_groups.py -> c47lvl.import_subtree)
gets its sound refs mapped BY NAME through the level's SNDR. SNDR is the chapter-wide name list (C1_1 lists "Desert
Eagle - Shot" = 1105 like C1_3 does), but the level's SDNA only holds SNDC / WAVC objects (and Pack.WAV waves) for the
sounds the level itself uses. So the imported Deagle's PosBox_MuzzleExit points at 1105, a name with no sound object:
the shot is silent (playtest 035 audit: Deagle in C1_1 / C2_x / C5_x, Beretta SD + Luger in C0_1 / C1_1 / C4_x / C5_x,
R93 in C2_x / C5_1, Blowgun everywhere but C4_1/2; reload / empty states the same way).

Fix (runs after every step that adds weapons): for each sound ref inside a ZITEMGROUPWEAPON subtree that is not a live
SNDC / SETC object, copy the sound object of that name (+ its wave, unless the level has a wave of that name) from the
first clean-install mission that has it, under new ids at the end (the pattern rr_extra_sounds.apply_hero uses: the stale
SNDR row of that name is dropped, a new row added), and repoint the refs.

python rr_weapon_sounds.py LEVEL.zip [FRESH_DIR]   (rewrites the zip in place)
"""
import glob, os, re, struct, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import c47spk as S
import rr_sd_sounds as R
import rr_extra_sounds as X

GROUP_CLASS = "ZITEMGROUPWEAPON"

def sndr_names(sndr):
    md = sndr.multidata
    return {struct.unpack("<I", md[k][:4])[0]: md[k + 1].split(b"\0")[0].decode("latin-1") for k in range(0, len(md) - 1, 2)}

def live_ids(types):
    """Ids of the sound objects a level really has (SNDC sounds and SETC sets)."""
    ids = {i for i, n, m in R.parse(types["SNDC"], 5)}
    if "SETC" in types: ids |= {i for o, i, n, p in X.sets_of(types["SETC"])}
    return ids

def weapon_objects(lv):
    """[(group name, Obj)] of every object inside a weapon group (the group itself included)."""
    by_chunk = {id(o.chunk): o for o in lv.objects}; out = []
    def walk(c, g):
        o = by_chunk.get(id(c))
        if o is not None: out.append((g, o))
        for sc in c.subchunks: walk(sc, g)
    for o in lv.objects:
        if o.classname == GROUP_CLASS: walk(o.chunk, o.name)
    return out

def snd_entries(dbl):
    """[(entry list, index)] of every non-zero sound ref in a DBL (nested script DBLs too)."""
    out = []
    for k, e in enumerate(dbl.entries):
        if e[0] == S.T_SND and e[2]: out.append((dbl.entries, k))
        elif e[0] == S.T_SCRIPT: out += snd_entries(e[2])
    return out

def missing_refs(lv, types, sndr):
    """[(group, object, sound id, sound name)] of weapon sound refs with no live object."""
    live = live_ids(types); names = sndr_names(sndr); out = []
    for g, o in weapon_objects(lv):
        try: dbl = o.dbl
        except Exception: continue
        for ents, k in snd_entries(dbl):
            v = ents[k][2]
            if v not in live: out.append((g, o, v, names.get(v)))
    return out

# ---------------------------------------------------------------- donors (the clean install's missions)
_BANKS = {}

def _bank(zpath, repeat_dir):
    """{sound name: (members after the wave ref, wave name, wave bytes)} of one level (cached)."""
    if zpath in _BANKS: return _BANKS[zpath]
    lv, types, sndr, wav, snds, nid, names = X._open(zpath, repeat_dir)
    out = {}
    if wav is not None:
        waves = R.parse(types["WAVC"], 0); widx = {i: k for k, (i, n, m) in enumerate(waves)}
        wname = {i: n for i, n, m in waves}
        for i, n, m in snds:
            w = struct.unpack("<I", m[0])[0]
            if w in widx and n not in out: out[n] = (list(m[1:]), wname[w], wav.subchunks[widx[w]].maindata)
    _BANKS[zpath] = out
    return out

def donors(fresh):
    return [z for z in sorted(glob.glob(os.path.join(fresh, "C*", "*.zip"))) if re.match(r"^C\d_\d\.zip$", os.path.basename(z), re.I)]

def find_sound(name, fresh, repeat_dir):
    for z in donors(fresh):
        b = _bank(z, repeat_dir)
        if name in b: return b[name]
    return None

# ---------------------------------------------------------------- the fix
def apply_zip(zpath, repeat_dir, fresh=None, log=print):
    """Give every weapon sound ref of level `zpath` a live sound object (rewritten in place). Returns a note or ''."""
    fresh = fresh or repeat_dir
    lv, types, sndr, wav, snds, nid, names = X._open(zpath, repeat_dir)
    if wav is None: return ""
    miss = missing_refs(lv, types, sndr)
    if not miss: return ""
    tw = {n: i for i, n, m in R.parse(types["WAVC"], 0)}
    state = {"nid": nid}
    def new_id(): state["nid"] += 1; return state["nid"] - 1
    def row(i, n):                                      # SNDR row for a new object; drop the stale row of that name
        q = sndr.multidata; keep = []
        for k in range(0, len(q), 2):
            if q[k + 1].split(b"\0")[0].decode("latin-1") != n: keep += [q[k], q[k + 1]]
        sndr.multidata[:] = keep + [struct.pack("<I", i), n.encode("latin-1") + b"\0"]
    remap = {}; lost = set()
    for g, o, v, n in miss:
        if v in remap or v in lost: continue
        d = find_sound(n, fresh, repeat_dir) if n else None
        if d is None: lost.add(v); continue
        params, wn, data = d
        if wn in tw: wid = tw[wn]
        else:
            wid = new_id(); R.add(types["WAVC"], wid, wn, [])
            w = S.Chunk(); w.tag = S.tag("WPCM"); w.has_sub = w.has_multi = False; w.subchunks = []; w.multidata = []
            w.maindata = data; wav.subchunks.append(w); tw[wn] = wid; row(wid, wn)
        sid = new_id(); R.add(types["SNDC"], sid, n, [struct.pack("<I", wid)] + list(params)); row(sid, n)
        remap[v] = sid
    fixed = set()
    for g, o, v, n in miss:
        if v not in remap: continue
        lv.unshare(o)                                   # stock levels share ItemState DBLs between objects
        for ents, k in snd_entries(o.dbl):
            if ents[k][2] in remap: ents[k][2] = remap[ents[k][2]]
        lv.dirty.add(o); fixed.add(g)
    if lost: log("  %s: weapon sounds with no donor: %s" % (os.path.basename(zpath), ", ".join(sorted(str(x) for x in lost))))
    if not remap: return ""
    X._write(zpath, lv, wav, names)
    return "weapon sounds: %d imported for %s" % (len(remap), ", ".join(sorted(fixed)))

if __name__ == "__main__":
    fresh = sys.argv[2] if len(sys.argv) > 2 else os.path.join(C47, "Hitman Codename 47 GOG FRESH")
    print(apply_zip(sys.argv[1], fresh, fresh))
