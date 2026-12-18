"""Static test (no game): the top-down level map tool (tools/levelmap.py, tasks/notes/levelmap.md).

  - C4_1: the map renders (PNG written, ground under most of the level, walls and bush cover found), the 5 waypoint
    routes are read (Patrol_01/02/03 with 4 walkers each, the Delegation with 6, the river helicopter), the pathfinder
    cells sit on the ground (median height error < 50 cm: checks the room-instance placement), the zone file loads,
    zone_at() names known spots (HeroStartPos01 = zone 1 Bridge, 47 = zone 9, the U'wa chief = zone 4 village) and every soldier's start
    lies in a zone (the jungle radio needs a zone for wherever 47 is seen).
  - C1_2 and C2_2 render too (the tool is not C4_1-only): C1_2 has the Red Dragon patrol route, C2_2 the harbour
    patrol lists and its two ship views.
Prints the numbers it judges by.
"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS)
import levelmap as LM

ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra))

OUT = os.path.join(TOOLS, "test-results", "levelmap_test")
LM.OUT = OUT

# ---- C4_1
m, png = LM.save_static("C4_1", {})
check("C4_1 PNG written", os.path.isfile(png) and os.path.getsize(png) > 100000, png)
ground = np.mean(~np.isnan(m.G))
check("C4_1 ground under most of the map", ground > 0.4, "%.0f %%" % (ground * 100))
check("C4_1 walls and bush cover found", m.walls.mean() > 0.005 and m.cover.mean() > 0.02,
      "walls %.1f %%, cover %.1f %%" % (m.walls.mean() * 100, m.cover.mean() * 100))
routes = {r["name"]: r for r in m.routes if r["guard"]}
print("     routes:", ", ".join("%s %d pts %d walkers" % (n, len(r["points"]), len(r["group"])) for n, r in sorted(routes.items())))
check("C4_1 has 5 guard routes", len(routes) == 5, str(sorted(routes)))
check("C4_1 patrols 01-03: 4 walkers each", all(len(routes.get("Patrol_0%d" % i, {"group": []})["group"]) == 4 for i in (1, 2, 3)))
check("C4_1 delegation: 6 walkers", len(routes.get("Delegation", {"group": []})["group"]) == 6)
cells = m.cells
px = m.view.pxa(cells[:, [0, 2]]).astype(int)
inb = (px[:, 0] >= 0) & (px[:, 0] < m.view.w) & (px[:, 1] >= 0) & (px[:, 1] < m.view.h)
err = cells[inb, 1] - m.G[px[inb, 1], px[inb, 0]]
med = float(np.nanmedian(np.abs(err)))
check("C4_1 pathfinder cells on the ground", len(cells) > 40000 and med < 50, "%d cells, median |dy| %.0f cm" % (len(cells), med))
zones = LM.load_zones("C4_1")
check("C4_1 zone file loads", zones and len(zones["zones"]) >= 8, "%d zones" % len(zones["zones"]) if zones else "")
hero = [o for o in m.lev.lv.objects if o.name == "HeroStartPos01"][0]
hp = m.lev.pos(hero.id); z1 = LM.zone_at(zones, hp[0], hp[2])
check("HeroStartPos01 is in zone 1 (Bridge)", z1 and z1["id"] == 1, "%s at %s, grid %s" % (z1 and z1["name"], [round(v) for v in hp], LM.grid_cell(zones, hp[0], hp[2])))
z9 = LM.zone_at(zones, m.hero_start[0][0], m.hero_start[0][2]) if m.hero_start else None
check("47 (the ZT1OBJ) starts in zone 9 (West cliffs)", z9 and z9["id"] == 9, "%s at %s" % (z9 and z9["name"], m.hero_start and [round(v) for v in m.hero_start[0]]))
chief = [c for c in m.chars if "Chief" in c["name"]][0]
z4 = LM.zone_at(zones, chief["pos"][0], chief["pos"][2])
check("the U'wa chief is in zone 4 (village)", z4 and z4["id"] == 4, z4 and z4["name"])
soldiers = [c for c in m.chars if "Columbian" in c["script"]]
miss = [c["name"] for c in soldiers if not LM.zone_at(zones, c["pos"][0], c["pos"][2])]
check("every soldier's start is in a zone", not miss, "%d soldiers, outside: %s" % (len(soldiers), miss[:5]))
cov = {}
for c in soldiers:
    zn = LM.zone_at(zones, c["pos"][0], c["pos"][2])
    if zn: cov[zn["id"]] = cov.get(zn["id"], 0) + 1
print("     soldiers per zone:", ", ".join("%d: %d" % kv for kv in sorted(cov.items())))

# ---- C1_2, C2_2
m2, png2 = LM.save_static("C1_2", {})
r2 = [r for r in m2.routes if r["guard"]]
check("C1_2 renders, has the Red Dragon patrol route", os.path.isfile(png2) and any("RedDragon" in r["script"] for r in r2),
      ", ".join("%s (%s)" % (r["name"], r["script"]) for r in r2))
m3, png3 = LM.save_static("C2_2", {})
r3 = [r for r in m3.routes if r["guard"] and r["name"].startswith("Patrol")]
views = [os.path.join(OUT, "C2_2_%s.png" % v) for v in ("ship_deck", "ship_below")]
check("C2_2 renders with its harbour patrols and ship views", os.path.isfile(png3) and len(r3) >= 10 and all(map(os.path.isfile, views)),
      "%d Patrol* routes" % len(r3))
placed = sum(1 for c in m3.chars if c["placed"] == "GuardPoint")
check("C2_2 characters parked at the origin are drawn at their GuardPoint", placed >= 30, "%d" % placed)

print("PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
