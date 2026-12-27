"""Q48 check: every object with water / river / sea in its name (or its texture group) that can still hold a dropped gun
(Background 1 or BlockSight 1) in the built levels. python water_hold_survey.py [release dir]"""
import collections, glob, os, sys
T = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, T)
import c47spk as S
rel = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(T), "build", "release")
for z in sorted(glob.glob(os.path.join(rel, "**", "C?_?.zip"), recursive=True)):
    c = collections.Counter()
    for o in S.Level(z).objects:
        if o.classname != "ZSTDOBJ": continue
        if not any(w in o.name.lower() for w in ("water", "river", "ocean", "sea", "stream", "wave", "pool")): continue
        bg, bs = o.get("Background"), o.get("BlockSight")
        if bg == 1 or bs == 1: c[(o.name.rstrip("0123456789"), (o.path[-1] if o.path else "").rstrip("0123456789"), "Bg%s BS%s" % (bg, bs))] += 1
    print(os.path.basename(z), sum(c.values()))
    for k, n in c.most_common(25): print("   ", n, k)
