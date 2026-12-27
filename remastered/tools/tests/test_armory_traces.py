"""Playtest 042 (C1_4): "I have my minigun out ... it shoots invisible bullets". The armory (rr_armory_groups,
build_mod armory_zip) brings the minigun to C1_4 from C2_2. Its PosBox_MuzzleExit refers to the bullet trace
Items.zip/WeaponBulletTrace_06/MiniGunFire01 and stock C1_4 has no WeaponBulletTrace_06 group: the old import logged
"no parent ... skipped" and left the ref NULL (no trace for the muzzle). Same hole: the minigun's flash / trace in
C1_1 and C2_1, the Blowpipe's DartTrace_01 in C1_1 and C2_2. Fix: a dep whose parent group the target lacks brings
the whole group (rr_armory_groups.WHOLE_DEP_GROUPS).

Static (clean C1_4, C1_1, C2_1, C2_2 through rr_armory_groups.apply_zip, ~2 min):
  - no "no parent" / "refs left null" line from the import
  - C1_4: RifleMinigun/PosBox_MuzzleExit -> .../WeaponBulletTrace_06/MiniGunFire01, which refers to Impacts and
    BulletHoles (the trace group came whole)
  - C1_1: RifleMinigun/PosBox_MuzzleFlash -> WeaponFlash_06 -Minigun/Flame and MuzzleExit -> the trace;
    RifleBlowgun's dart trace resolves (C1_1, C2_2)
Game (the built C1_4, god + invisible + giveall, c47menu): the level loads, 47 takes the minigun from the item menu,
holds the trigger ~1 s, the ammo goes down and the game is still running. And the gun stays visible while it fires:
the engine takes the weapon's aim vector (weapon +0x103) from the muzzle part that refers to a bullet trace
(HitmanDlc 0x0fdaee90); without one it stays (0, 0, 0), and the aim pose (0x0fda3480) then turns the right hand's
matrix, and the gun on it, into all zeros: both vanish (tasks/notes/minigun-jade-1224.md). Checked: the vector is
not zero, and the right hand's bone matrix is a rotation in every sampled firing frame.
MUTATE: const FIX = False (the old import) -> red.
python tools/tests/test_armory_traces.py [--no-game]     exit 0 = pass
"""
import os, sys, shutil, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import c47lvl as L
import rr_armory_groups as RA

FIX = True
MUTATE = [("const", "FIX", False)]
RUN_ALONE = False
FRESH = os.path.join(C47, "Hitman Codename 47 GOG FRESH")
LEVELS = {"C1_4": "C1_HongKong", "C1_1": "C1_HongKong", "C2_1": "C2_RotterdamHarbor", "C2_2": "C2_RotterdamHarbor"}
OUT = os.path.join(TOOLS, "test-results", "armory_traces")
RA.WHOLE_DEP_GROUPS = FIX
results = []

def check(name, ok, info=""):
    results.append(ok); print("%s  %s %s" % ("PASS" if ok else "FAIL", name, info), flush=True); return ok

def refs_of(lv, path_end):
    o = [x for x in lv.objects if L.path_of(x).endswith(path_end)]
    if len(o) != 1: return None
    return [L.path_of(lv.byid[v]) if v in lv.byid else "NULL" for v in L._refs_in(o[0].dbl)]

def build(tag, out, donors, log):
    src = os.path.join(FRESH, LEVELS[tag], tag + ".zip")
    RA.apply_zip(src, out, donors, log=log)

def main():
    os.makedirs(OUT, exist_ok=True)
    donors = RA.donor_map(FRESH)
    built = {}
    for tag in LEVELS:
        bad = []
        out = os.path.join(OUT, tag + ".zip")
        build(tag, out, donors, lambda m: bad.append(m.strip()) if ("no parent" in m or "left null" in m) else None)
        built[tag] = out
        check("%s: the armory import leaves no ref null" % tag, not bad, ("(%d: %s)" % (len(bad), bad[0][:160])) if bad else "")
    lv = L.open_level(built["C1_4"])
    r = refs_of(lv, "Items/RifleMinigun/PosBox_MuzzleExit") or []
    check("C1_4: the minigun's muzzle exit -> WeaponBulletTrace_06/MiniGunFire01",
          any(p.endswith("WeaponBulletTrace_06/MiniGunFire01") for p in r), str([p.split("/")[-1] for p in r]))
    t = refs_of(lv, "WeaponBulletTrace_06/MiniGunFire01") or []
    check("C1_4: the trace came whole (refers to Impacts, BulletHoles)",
          any(p.endswith("/Impacts") for p in t) and any(p.endswith("/BulletHoles") for p in t), str([p.split("/")[-1] for p in t]))
    lv = L.open_level(built["C1_1"])
    f = refs_of(lv, "Items/RifleMinigun/PosBox_MuzzleFlash") or []
    check("C1_1: the minigun's muzzle flash -> WeaponFlash_06 -Minigun/Flame",
          any(p.endswith("WeaponFlash_06 -Minigun/Flame") for p in f), str([p.split("/")[-1] for p in f]))
    for tag in ("C1_1", "C2_2"):
        lv = L.open_level(built[tag])
        darts = [L.path_of(lv.byid[v]) for o in lv.objects if "Items/RifleBlowgun" in L.path_of(o)
                 for v in L._refs_in(o.dbl) if v in lv.byid and "DartTrace" in L.path_of(lv.byid[v])]
        check("%s: the Blowpipe's dart trace resolves" % tag, bool(darts))
    if "--no-game" not in sys.argv:
        fired, vec, hand = game(built["C1_4"])
        check("game: C1_4 loads, 47 fires the minigun", fired)
        check("game: the minigun has an aim vector (weapon +0x103)", vec > 1.0, "(length %.2f)" % vec)
        check("game: 47's gun hand keeps its matrix while firing (the gun stays visible)", min(hand) > 0.9,
              "(row lengths, lowest per frame: %s)" % " ".join("%.2f" % v for v in hand))
    ok = all(results)
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

def hand_scale(g, h):
    """Shortest row of the right hand's bone matrix: 1 = a rotation, 0 = collapsed (hand and held gun not drawn)."""
    m = g.p.u32(g.p.u32(h + 0x1f6) + 0x18) + 0x30 * struct.unpack("<i", g.p.read(h + 0x73d, 4))[0]
    f = struct.unpack("<12f", g.p.read(m, 48))
    return min(sum(v * v for v in f[i:i + 3]) ** 0.5 for i in (3, 6, 9))

def aim_vector(g, MENU, h):
    """Length of the held weapon's cached aim vector (weapon = hand item vfunc 0x464, +0x103)."""
    it = g.plugin_call(MENU, "c47menu_disarm_handitem", (h,)) or 0
    w = g.remote.call(g.p.u32(g.p.u32(it) + 0x464), (), this=it) if it else 0
    return sum(v * v for v in struct.unpack("<3f", g.p.read(w + 0x103, 12))) ** 0.5 if w else 0.0

def game(level_zip):
    """(fired and alive, aim vector length, [hand_scale of each sampled firing frame])"""
    import headless
    import test_checkpoint as tc
    from test_quick_items import bar_row
    u32 = headless.u32
    MENU = os.path.join(C47, "mod", "assets", "plugins", "c47menu.asi")
    _, rel = headless.cached_level("C1_HongKong", lambda q: shutil.copy2(level_zip, q), key=("armory_traces", FIX),
                                   depends=[level_zip])
    g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[MENU])
    try:
        g.advance(2); g.press("esc"); g.advance(1)
        got = None
        for _ in range(60):
            g.press("pagedown"); g.step(3)
            if "minigun" in bar_row(g)[1].lower(): got = True; break
        u32.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(2); u32.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320)
        g.advance(2.0)
        def ammo():
            return sum(a for w, n, a in tc.inventory(g) if "inigun" in n)
        a0 = ammo()
        r = headless.wintypes.RECT(); u32.GetClientRect(g.hwnd, headless.ctypes.byref(r)); c = ((r.bottom // 2) << 16) | (r.right // 2)
        u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(2)
        u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(2); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(1.5)
        u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(12)
        h = g.hero(); hand = []
        for _ in range(4): hand.append(hand_scale(g, h)); g.step(4)
        vec = aim_vector(g, MENU, h); g.shot(os.path.join(OUT, "c1_4_firing.png"))
        g.step(12); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(0.5)
        a1 = ammo(); alive = g.alive()
        g.shot(os.path.join(OUT, "c1_4_after.png"))
        print("     minigun taken %s, ammo %s -> %s, alive %s" % (bool(got), a0, a1, alive))
        return bool(got) and alive and a1 < a0, vec, hand
    finally:
        g.close()

if __name__ == "__main__":
    main()
