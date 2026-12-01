"""Scratch (playtest 004: invisible walls that stop bodies): list a level's blocker objects - names starting NoWalk /
Stop_ / containing Invisible / Collision / Block, and any ZBoxPrimitive - with class, world position and parent path.
usage: python list_blockers.py C1_HongKong/C1_4.zip [filter-substring]   (reads the clean GOG copy)"""
import os, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re"))
import c47spk as S, testcopy
rel = sys.argv[1]; filt = sys.argv[2].lower() if len(sys.argv) > 2 else None
lv = S.Level(os.path.join(C47, "Hitman Codename 47 GOG FRESH", rel)); W = testcopy.world_positions(lv)
cls = collections.Counter(o.classname for o in lv.objects)
print("classes:", ", ".join("%s %d" % kv for kv in cls.most_common(40)))
for o in lv.objects:
    n = o.name; nl = n.lower()
    hit = nl.startswith(("nowalk", "stop_")) or any(k in nl for k in ("invisible", "collision", "block", "nohero", "wall_inv"))
    if filt: hit = filt in nl or filt in "/".join(o.path).lower()
    if not hit: continue
    p = W[o.id][3, :3] if o.id in W else None
    print("%-14s %-40s %-60s %s" % (o.classname, n, "/".join(o.path)[-60:], None if p is None else [round(float(v)) for v in p]))
