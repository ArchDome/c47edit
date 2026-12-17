"""Scratch (a2, Armory stage 1): what copying a weapon's item group into a level that lacks it drags along.

For every mission / laptop zip in the GOG FRESH install and every weapon group (ZITEMGROUPWEAPON) some mission has:
if the level lacks it, import it from the first level that has it (c47lvl.import_subtree, missing='null') under the
same parent path and print the problems (refs to outside objects, sounds, messages the target doesn't have).
Static only, nothing is written. python scratch/armory_survey.py [LEVEL_SUBSTRING ...] [--weapon NAME]
"""
import os, sys, glob, re, collections
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS)
import c47lvl as L

FRESH = os.path.join(os.path.dirname(os.path.dirname(TOOLS)), "C47", "Hitman Codename 47 GOG FRESH")
if not os.path.isdir(FRESH): FRESH = r"J:\GameDev\C47\Hitman Codename 47 GOG FRESH"

def zips():
    out = []
    for z in sorted(glob.glob(os.path.join(FRESH, "C*", "*.zip"))):
        if re.match(r"^C\d_\d(_Laptop)?\.zip$", os.path.basename(z), re.I): out.append(z)
    return out

def groups(lv):
    return {o.name: o for o in lv.objects if o.classname == "ZITEMGROUPWEAPON"}

def tail_resolver(dst):
    """Same object under another path prefix: the longest path tail (>= 2 parts) that matches exactly one dst object
    of the same class."""
    by_name = {}
    for o in dst.objects: by_name.setdefault(o.name, []).append(o)
    def resolve(t):
        tp = L.path_of(t).split("/"); cand = [o for o in by_name.get(t.name, []) if o.classname == t.classname]
        for k in range(len(tp), 1, -1):
            hit = [o for o in cand if L.path_of(o).split("/")[-k:] == tp[-k:]]
            if len(hit) == 1: return hit[0].id
        return 0
    return resolve

def main():
    a = sys.argv[1:]; only_w = None
    if "--weapon" in a: i = a.index("--weapon"); only_w = a[i + 1]; del a[i:i + 2]
    zs = zips(); lv = {}; gr = {}
    for z in zs:
        try: lv[z] = L.open_level(z); gr[z] = groups(lv[z])
        except Exception as e: print("skip", os.path.basename(z), e)
    missions = [z for z in lv if "_laptop" not in z.lower()]
    allw = sorted(set(n for z in missions for n in gr[z]))
    donor = {w: next(z for z in missions if w in gr[z]) for w in allw}
    print("%d weapon groups over %d missions:" % (len(allw), len(missions)), ", ".join(allw))
    summary = collections.Counter()
    for z in lv:
        if a and not any(s.lower() in os.path.basename(z).lower() for s in a): continue
        for w in allw:
            if only_w and w != only_w: continue
            if w in gr[z]: continue
            src = lv[donor[w]]; so = gr[donor[w]][w]
            par_path = L.path_of(src.byid[so.chunk.parent_id]) if hasattr(so.chunk, "parent_id") else None
            dst = L.open_level(z)                         # fresh copy per import (imports change it)
            parent = None
            sp = [o for o in src.objects if any(c is so.chunk for c in o.chunk.subchunks)]
            if sp:
                hit = [o for o in dst.objects if L.path_of(o) == L.path_of(sp[0])]
                if len(hit) != 1:                         # laptops nest Items elsewhere: same name + class, longest common tail
                    cand = [o for o in dst.objects if o.name == sp[0].name and o.classname == sp[0].classname]
                    tail = lambda o: next((k for k in range(1, 20) if L.path_of(o).split("/")[-k:] != L.path_of(sp[0]).split("/")[-k:]), 20)
                    cand.sort(key=tail, reverse=True)
                    hit = cand[:1]
                parent = hit[0] if hit else None
            if parent is None: print("  %-14s %-24s no parent %s" % (os.path.basename(z), w, sp and L.path_of(sp[0]))); continue
            try:
                L.import_subtree(dst, src, so, parent, missing="null", resolve=tail_resolver(dst))
                probs = dst.lvl_warnings
            except Exception as e:
                probs = ["ERROR %s" % e]
            for p in probs: summary[re.sub(r"\d+", "N", p)[:70]] += 1
            print("  %-14s %-24s from %-10s %d problems%s" % (os.path.basename(z), w, os.path.basename(donor[w]), len(probs),
                  (": " + "; ".join(probs[:4])) if probs else ""))
    print("\nproblem kinds:")
    for k, n in summary.most_common(30): print("  %4d  %s" % (n, k))

if __name__ == "__main__":
    main()
