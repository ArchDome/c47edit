r"""Texture policy for the v3 pack (owner playtest 016): consistency before style.

  plan(man, cls, done, votes) -> dict(exclude=set(names), force={name: method key}, groups={key: method}, notes=[...])
Rules, in this order (first match wins):
  exclude   textures used only by the intro / flashback cutscene packs (EIDOS filter, IOI logo, fades, caustics ...): no file, the
            game's own texture (an upscaled effect texture changes the intro's look; the owner wants the originals back)
  text      sign / poster / newspaper / label / banner ... textures: nearest x4 (pixel exact, no invented letters)
  ground    small (<= 128 px) opaque dirt / soil / grass / gravel / bush ... textures: two Real-ESRGAN passes ("x4plus2", 16x, capped at 1024)
            so close-up ground is not a blur
  (BOOST: the 32 px walls / floor / ceiling of the C5_1 operating theatre, owner playtest 038. Not part of the plan: features.ini sharp_theatre_walls
            puts them over the pack at build time, tools/c47_tex_options.py. An explicit list: a <= 32 px rule would also catch UI / decals / effects)
  material  everything else: one method per material group. Group = the name without its trailing variant number / letter
            (Wall_05, Wall_10c -> "wall"; C1_Floor_03a -> "c1_floor"). Method = the majority of the owner's explicit candidate picks in the
            group, else the majority of the group's current methods (Real-ESRGAN photo / anime / animevideo). Effect frames ('#') and
            lightmaps are left alone; a member already using the group's method is not re-run.
"""
import collections, re

INTRO_ONLY = {"Intro", "FlashBack1_4", "FlashBack2_2", "FlashBack3_1", "FlashBack5_1"}
TEXT_RE = re.compile(r"sign|poster|newspaper|label|billboard|banner|plaque|notice|ticket", re.I)
GROUND_RE = re.compile(r"dirt|soil|mud|grass|gravel|sand|ground|bush|hedge|moss|foliage|earth|rubble|path", re.I)
SKIP_RE = re.compile(r"#\d+$|lightmap|^lm_|shadowmap", re.I)
BOOST = {"Wall_56", "Wall_57a", "Ceiling_15", "Floor_53"}
NORM = {"realesrgan-x4plus": "x4plus", "realesrgan-x4plus-anime": "anime", "realesr-animevideov3": "animevideo", "lanczos": "lanczos", "nearest": "nearest",
        "x4plus2": "x4plus2", "boost": "boost", "gentle": "gentle"}

def key(n):
    return re.sub(r"(_?\d+[a-z]?\d*)+$", "", n.lower())

def plan(man, cls, done, votes):
    """votes: {name: method key} the owner's explicit candidate picks (x4plus / anime / animevideo / lanczos)."""
    exclude, force, notes = set(), {}, []
    for n, m in man.items():
        if set(m["levels"]) <= INTRO_ONLY: exclude.add(n)
    cur = {}
    for n in man:
        r = done.get(n, {})
        cur[n] = NORM.get(r.get("method", ""), "") if r.get("status") == "ok" else ""
    groups = collections.defaultdict(list)
    for n in man:
        if n in exclude or SKIP_RE.search(n) or cls.get(n, {}).get("cls") == "keep": continue
        groups[key(n)].append(n)
    gm = {}
    for k, ns in groups.items():
        v = collections.Counter(votes[n] for n in ns if n in votes)
        if v: gm[k] = v.most_common(1)[0][0]
        else:
            c = collections.Counter(cur[n] for n in ns if cur[n] in ("x4plus", "anime", "animevideo"))
            if c: gm[k] = c.most_common(1)[0][0]
    for k, ns in groups.items():
        for n in ns:
            m = man[n]
            if TEXT_RE.search(n) and not m["alpha"] or TEXT_RE.search(n) and m["w"] * m["h"] <= 128 * 128:
                if cur[n] != "nearest": force[n] = "nearest"
            elif GROUND_RE.search(n) and not m["alpha"] and max(m["w"], m["h"]) <= 128 and cls[n]["cls"] in ("tiling", "photo", "flat"):
                force[n] = "x4plus2"
            elif k in gm and cur[n] and cur[n] != gm[k] and cur[n] != "nearest" and cls[n]["cls"] != "ui":
                force[n] = gm[k]
    return dict(exclude=exclude, force=force, groups=gm, notes=notes)
