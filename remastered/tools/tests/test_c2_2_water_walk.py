"""Headless test: 47 must not walk on the Rotterdam harbour water (owner, playtest 030 snapshot 014: "walks on water where he
should fall in and die"; the scene was C2_2 - the pier at x -8500, z -4700..4900 - although the F12 snapshot names it C2_1).
Cause: C2_2's water sheets (WaterTop_NN / WaterBottom_NN) are solid (Background 1) unless switch water_splash opens them
(tools/rr_water_walls.open_floor); 47 stood on them (measured: on the lower sheet, y 376, 40 cm under the surface at 415), like a body or an item. C2_1's water was never solid.
Water tiles start streaming their collision in a moment after a placement, so 47 is hold-placed (every 0.2 s for 3 s)
above the water at the owner's x/z, released, and watched for 8 s.
  PASS: he sinks through the surface (> 100 cm below it) and drowns (health 0, c47menu drown count up).
  `--stock` = the water kept solid (expected FAIL: he stands on it, alive - measured y 376 after 8 s).
usage: python test_c2_2_water_walk.py [--stock]"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, rr_water_walls
import c47spk as S

ROOT = os.path.dirname(TOOLS)
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (batch 1 proofs: tasks/notes/test-audit-antigravity.md)
STOCK = "--stock" in sys.argv
CH, TAG = "C2_RotterdamHarbor", "C2_2"
START = (-7945.9, 470.0, 4579.5)           # snapshot 014 (47 stood there at y 436.7); the water surface is y 415
SURFACE = 415.0

def asi_path():
    rel = os.path.join("mod", "assets", "plugins", "c47menu.asi")
    if os.path.exists(os.path.join(ROOT, rel)): return os.path.join(ROOT, rel)
    import worktree_setup                                    # a worktree without its own plugin build: the main checkout's
    return os.path.join(worktree_setup.main_checkout(), rel)
ASI = asi_path()
FRESH = os.path.join(ROOT, "Hitman Codename 47 GOG FRESH")

def place(g, pos, deg):
    # a placed matrix's yaw t walks 47 towards world angle 180 + t (x/z plane)
    yaw = math.radians(deg - 180.0); h = g.hero(); c, s = math.cos(yaw), math.sin(yaw)
    m = struct.pack("<9f", c, 0, s, 0, 1, 0, s, 0, -c)
    g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (g.remote.alloc(m + bytes(16)), g.remote.alloc(struct.pack("<3f", *pos) + bytes(4))), this=h)

def main():
    src = os.path.join(FRESH, CH, TAG + ".zip")
    def build(p):
        lv = S.Level(src)
        rr_water_walls.apply(lv, TAG)                         # the quay walls, as the mod's build does (water_walls = yes)
        if not STOCK: rr_water_walls.open_floor(lv, TAG)      # water_splash
        lv.dirty.add(lv.objects[0]); lv.save(p)
    path, rel = headless.cached_level(CH, build, key=("test_c2_2_water_walk", STOCK),
                                      depends=[src, os.path.join(TOOLS, "rr_water_walls.py")])
    try:
        g = headless.Game(rel.replace("\\", "/"), cmds=["invisible 1"], lock=True, plugins=[ASI], timeout=180)
        try:
            g.advance(3.0)
            hp = lambda: struct.unpack("<i", g.p.read(g.hero() + 0x3024, 4))[0]
            drowned = lambda: g.plugin_call(ASI, "c47menu_drown") & 0xff
            d0 = drowned(); low = 1e9
            for i in range(15):                               # hold-place until the area has loaded
                place(g, START, -160.0); g.advance(0.2)
            placed_y = g.hero_pos()[1]
            for i in range(32):                               # released: 8 s
                g.advance(0.25); low = min(low, g.hero_pos()[1])
            end = g.hero_pos(); dead = hp() <= 0; d1 = drowned()
            sank = low < SURFACE - 100
            ok = sank and dead and d1 > d0
            print("  %s water (%s): held at y %.0f, end %s, lowest y %.0f (surface %.0f), alive %s, drowned x%d%s" % (
                TAG, "stock: solid" if STOCK else "opened", placed_y, [round(v) for v in end], low, SURFACE, not dead, d1 - d0,
                "" if ok else "   <- FAIL"))
            print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)

if __name__ == "__main__":
    main()
