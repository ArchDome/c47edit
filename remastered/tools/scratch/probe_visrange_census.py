"""Scratch (Q33 T2, tasks/notes/q33-lod-fade.md): census of the scenery that carries a visibility range.

HitmanDlc 0x0fd6d450 draws an object with flag 0x200 in +0x78 only inside the depth slice
near + (far - near) x [min %, max %] of the camera (doubles +0x88 = min %, +0x90 = max %; setter 0x0fd6b1a0).
Per level: walks every object under the world root (as test_saves_drag.scene_flags), lists those with the flag, their
range in % and in cm (from MouseConCam's near +0x17e / Far +0x186), name, vtable and position, and pairs near / far
versions by overlapping ranges at the same spot. "far-only" = min > 0 with no partner whose range starts at 0: those
would vanish with LevelOfDetail 2 (unless flag 0x80). Writes test-results/visrange/<level>.json and prints a summary.

python scratch/probe_visrange_census.py [C2_2 C1_4 ...]   (default C2_2; c47menu loaded so the Far is the shipped one)
Game run: muted, hidden desktop, C47_LOW_PRIO=1, outside 04:30-08:00 (AGENTS / coordinator rules).
"""
import os, sys, struct, json, math
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless

ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
OUT = os.path.join(TOOLS, "test-results", "visrange"); os.makedirs(OUT, exist_ok=True)
LEVELS = {"C0_1": "C0_Training/C0_1.zip", "C1_1": "C1_HongKong/C1_1.zip", "C1_2": "C1_HongKong/C1_2.zip",
          "C1_3": "C1_HongKong/C1_3.zip", "C1_4": "C1_HongKong/C1_4.zip", "C2_1": "C2_RotterdamHarbor/C2_1.zip",
          "C2_2": "C2_RotterdamHarbor/C2_2.zip", "C3_1": "C3_BudapestHotel/C3_1.zip",
          "C4_1": "C4_ColombianRainForest/C4_1.zip", "C4_2": "C4_ColombianRainForest/C4_2.zip",
          "C4_3": "C4_ColombianRainForest/C4_3.zip", "C5_1": "C5_Sanitarium/C5_1.zip", "C5_2": "C5_Sanitarium/C5_2.zip"}
RANGE_FLAG = 0x200
GATE_FLAG = 0x80

def objects(g):
    """[(name, address)] for every object under the world root (children +0x70, next sibling +0x48)."""
    si = g.p.u32(g._globals()["?g_pSysInterface@@3PAVZSysInterface@@A"])
    root = g.p.u32(g.p.u32(si + 0x59) + 0x10a)
    out = []; seen = set(); stack = [root]
    while stack and len(seen) < 80000:
        o = stack.pop()
        if not o or o in seen: continue
        seen.add(o)
        try: nm = g.p.cstr(g.p.u32(o + 0x34), 48)
        except Exception: nm = "?"
        out.append((nm, o))
        try:
            c = g.p.u32(o + 0x70)
            while c and c not in seen and len(seen) < 80000: stack.append(c); c = g.p.u32(c + 0x48)
        except Exception: pass
    return out

def find_cam(g):
    for nm, o in objects(g):
        if nm == "MouseConCam": return o
    return 0

def census(level):
    g = headless.Game(LEVELS[level], lock=True, timeout=300, cmds=["god 1", "invisible 1"], plugins=[ASI])
    try:
        g.advance(3.0)
        cam = find_cam(g)
        near, far = struct.unpack("<2d", g.p.read(cam + 0x17e, 16)) if cam else (0.0, 0.0)
        hero = g.obj_pos(g.hero())
        dlc = g.p.modules()["hitmandlc.dlc"]
        rows = []; total = 0
        for nm, o in objects(g):
            total += 1
            try:
                f78 = g.p.u32(o + 0x78)
                if not f78 & RANGE_FLAG or f78 > 0xffff: continue       # other classes keep a pointer there (12-24: 62 false rows in C2_2)
                lo, hi = struct.unpack("<2d", g.p.read(o + 0x88, 16))
                if not (0.0 <= lo <= 1000.0 and 0.0 <= hi <= 1000.0) or hi < 0.01: continue
                pos = struct.unpack("<3f", g.p.read(o + 8, 12))
            except OSError: continue
            rows.append({"name": nm, "addr": o, "vt": g.p.u32(o) - dlc, "f3c": g.p.u32(o + 0x3c), "f78": f78,
                         "min_pct": lo, "max_pct": hi, "pos": pos,
                         "min_cm": near + (far - near) * lo / 100.0, "max_cm": near + (far - near) * hi / 100.0,
                         "dist_hero_cm": math.dist(pos, hero)})
        # partners: an object starting at 0 within 3 m whose max meets this one's min (the near twin of a far version)
        for r in rows:
            r["near_twin"] = None
            if r["min_pct"] > 0.0:
                for q in rows:
                    if q is not r and q["min_pct"] == 0.0 and abs(q["max_pct"] - r["min_pct"]) <= 1.5 \
                       and math.dist(q["pos"], r["pos"]) < 300.0:
                        r["near_twin"] = q["name"]; break
        # LevelOfDetail 2 drops a range that starts past 0 and ends at or under 100 % (a silhouette like 98-1000 % stays)
        far_only = [r for r in rows if r["min_pct"] > 0.0 and r["max_pct"] <= 100.0 and not r["near_twin"] and not r["f78"] & GATE_FLAG]
        rep = {"level": level, "objects": total, "camera_near": near, "camera_far": far, "hero": hero,
               "ranged": len(rows), "far_only_no_gate": len(far_only), "rows": rows}
        with open(os.path.join(OUT, level + ".json"), "w") as fh: json.dump(rep, fh, indent=1)
        print("%s: %d objects, %d with a vis range, camera near %.0f far %.0f cm" % (level, total, len(rows), near, far))
        for r in sorted(rows, key=lambda r: (r["min_pct"], r["name"]))[:60]:
            print("  %-32s %5.1f-%5.1f %%  %7.0f-%7.0f cm  f78 %#x  twin %s" % (r["name"][:32], r["min_pct"], r["max_pct"],
                  r["min_cm"], r["max_cm"], r["f78"], r["near_twin"]))
        print("  far-only (would vanish with LevelOfDetail 2):", len(far_only), [r["name"] for r in far_only][:20])
        return rep
    finally:
        g.close()

def main():
    want = [a for a in sys.argv[1:] if not a.startswith("-")] or ["C2_2"]
    for lv in want: census(lv)

if __name__ == "__main__":
    main()
