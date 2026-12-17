"""Test: the Silverballer SD (feature new_silverballers, tools/rr_new_pistols.py) is the owner's Silverballer WITH its
silencer everywhere - not the Beretta 92SD (playtest 030: "In the shop and in game the Silverballer SD used the
Beretta SD model. Make sure audio and models are consistent everywhere.").

Static, on every built mission and laptop zip that has the new items (default build/release; --dir DIR):
  - missions: GunSilverballerSD's frame mesh = Silverballer.glb with the silencer (its vertex count, optionally + the
    slide baked in by bake_pistol_slides, and every vertex of
    the loud GunSilverballer's frame is in it), its slide / slide-MatPos meshes = the loud ones, the parts sit in the
    loud pistol's frame (same position / rotation entries); not the GunBeretta92_Silenced mesh
  - laptops: the SilverballerSD_Hires preview model has the GLB's vertex count (frame + slide), not the Beretta's
  - the inventory button's picture of the SD is its own (Weapons_Monitor_SilverballerSD) and differs from the Beretta's
  - audio, per gun and state (shot = PosBox_MuzzleExit, clip in, chamber, empty): GunSilverballerSD = the owner's SD
    set (RR_SD_*), GunSilverballer's shot = RR_SB_Shot and its reloads / empty = the Hardballer's, the stock
    Hardballer / Beretta / Beretta SD = no RR_ sound; every hidden second copy (<item>2) = its first copy, model too
In the game (unless --no-game): C1_1 from that dir, giveall, the item menu: take GunSilverballerSD (menu shot =
the inventory icon), third person, F1 first person, fire 3 shots; then the same for GunSilverballer; C2_1's laptop
shop: the (i) previews of the Silverballer SD and the Silverballer (models with their slides).
Screenshots: test-results/silverballer_sd/. The old build (SD = C1_3's Beretta 92SD) FAILS the mesh checks.

python test_silverballer_sd_model.py [--dir BUILT_LEVELS_DIR] [--no-game]
"""
import glob, os, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import c47spk as S, c47mesh as M, c47_glb as G, rr_sd_sounds as R, rr_second_pistols as SP

RUN_ALONE = True      # laptop menu clicks
DIR = sys.argv[sys.argv.index("--dir") + 1] if "--dir" in sys.argv else os.path.join(C47, "build", "release")
OUT = os.path.join(TOOLS, "test-results", "silverballer_sd")
MODELS = os.path.join(C47, "mod", "assets", "models")
def glb_nv(name, excl=None):
    return len(G.build_mesh(G.load_parts(os.path.join(MODELS, name), excl), lambda p: None)["verts"]) // 12
NV_SD, NV_LOUD, NV_SLIDE = glb_nv("Silverballer.glb"), glb_nv("Silverballer.glb", "Silencer"), glb_nv("Silverballer Slide.glb")

ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond)
    if not cond or "--verbose" in sys.argv: print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra))
    return cond

def kids(lv, g): return {o.name: o for o in lv.objects if o.path == g.path + [g.name]}
def group(lv, name):
    g = [o for o in lv.objects if o.name == name and o.classname == "ZITEMGROUPWEAPON"]
    return g[0] if len(g) == 1 else None
def verts(lv, o): return np.frombuffer(M.mesh_raw(lv, o)["verts"], "<f4").reshape(-1, 3)

STATES = {"shot": ("PosBox_MuzzleExit",), "clip in": ("_ReloadClipIn",), "chamber": ("_ReloadChamber",), "empty": ("_Empty",)}
def sounds(lv, g, names):
    """{state kind: sound name} of item group g."""
    out = {}
    for n, o in kids(lv, g).items():
        kind = next((k for k, ends in STATES.items() if any(n.endswith(e) for e in ends)), None)
        if kind is None: continue
        pr = o.props(); i = next((k for k, p in enumerate(pr) if p[0] == "<end ZGEOM_ItemState>"), None)
        if i is None or len(pr) <= i + 1 + R.SOUND_IDX: continue
        out[kind] = names.get(pr[i + 1 + R.SOUND_IDX][2], "?%s" % pr[i + 1 + R.SOUND_IDX][2])
    return out

def mission(path):
    lv = S.Level(path); tag = os.path.basename(path)
    sd, loud, hb, ber = (group(lv, n) for n in ("GunSilverballerSD", "GunSilverballer", "GunHardBaller", "GunBeretta92_Silenced"))
    HAS[path] = {n for n, g in (("GunSilverballer", loud), ("GunSilverballerSD", sd)) if g is not None}
    if sd is None and loud is None: return 0
    if sd is not None and loud is not None:
        ks, kl = kids(lv, sd), kids(lv, loud)
        f, lf = ks["Beretta92Silenced"], kl["Hardballer"]
        v, lvv = verts(lv, f), verts(lv, lf)
        check(tag + ": SD frame = Silverballer + silencer", len(v) in (NV_SD, NV_SD + NV_SLIDE), "(%d verts, GLB %d, + the baked slide %d)" % (len(v), NV_SD, NV_SLIDE))
        check(tag + ": SD frame holds the loud frame", len(lvv) in (NV_LOUD, NV_LOUD + NV_SLIDE) and
              not (set(map(tuple, lvv.round(4))) - set(map(tuple, v.round(4)))), "(loud %d verts)" % len(lvv))
        if ber is not None and "Beretta92Silenced" in kids(lv, ber):
            bv = verts(lv, kids(lv, ber)["Beretta92Silenced"])
            check(tag + ": SD frame is not the Beretta SD", bv.shape != v.shape or not np.array_equal(bv, v))
        for a, b in (("Beretta92Silenced_Slide", "Hardballer_Slide"),
                     ("Beretta92Silenced_SlideMatPos_Activate", "Hardballer_Slide_MatPos_Activate")):
            check(tag + ": SD %s = the loud slide" % a, M.mesh_raw(lv, ks[a])["verts"] == M.mesh_raw(lv, kl[b])["verts"])
        sop, xtm = lv.root.find("SOPP").maindata, lv.root.find("XTMP").maindata
        def place(o):                                 # (position, rotation words): clones get their own entries
            h = lv.header(o.hoff)
            return struct.unpack_from("<3f", sop, h[4]), xtm[h[3] * 16: h[3] * 16 + 16]
        for a, b in (("Beretta92Silenced", "Hardballer"), ("Beretta92Silenced_Slide", "Hardballer_Slide"),
                     ("Beretta92Silenced_SlideMatPos_Activate", "Hardballer_Slide_MatPos_Activate")):
            check(tag + ": SD %s in the loud frame" % a, place(ks[a]) == place(kl[b]),
                  "(%s vs %s)" % (place(ks[a])[0], place(kl[b])[0]))
        me, le = place(ks["PosBox_MuzzleExit"])[0], place(kl["PosBox_MuzzleExit"])[0]
        check(tag + ": SD muzzle at the silencer's end", abs(np.linalg.norm(np.subtract(me, le)) - 16.0) < 0.05,
              "(%s, loud %s)" % (np.round(me, 2).tolist(), np.round(le, 2).tolist()))
    # audio
    _, _, sndr = R.audio(lv)                          # every audio object's (id, name), any type (SNDC, SETC, ...)
    names = {struct.unpack("<I", sndr.multidata[k])[0]: sndr.multidata[k + 1].split(b"\0")[0].decode("latin-1")
             for k in range(0, len(sndr.multidata), 2)}
    snd = {g.name: sounds(lv, g, names) for g in lv.objects if g.classname == "ZITEMGROUPWEAPON"}
    if sd is not None:
        s = snd["GunSilverballerSD"]
        check(tag + ": SD sounds", s == {"shot": "RR_SD_Shot", "clip in": "RR_SD_ClipIn", "chamber": "RR_SD_Chamber",
                                         "empty": "RR_SD_Empty"}, str(s))
    if loud is not None:
        s = snd["GunSilverballer"]; h = snd.get("GunHardBaller", {})
        check(tag + ": Silverballer sounds", s.get("shot") == "RR_SB_Shot" and
              all(s.get(k) == h.get(k) for k in ("clip in", "chamber", "empty")), "%s (Hardballer %s)" % (s, h))
    for n in ("GunHardBaller", "GunBeretta92", "GunBeretta92_Silenced"):
        if n in snd: check(tag + ": %s keeps the game's sounds" % n, not any(v.startswith("RR_") for v in snd[n].values()), str(snd[n]))
    for first, second, _, _ in SP.SECOND:
        if second not in snd: continue
        check(tag + ": %s sounds = %s" % (second, first), snd[second] == snd[first], "%s vs %s" % (snd[second], snd[first]))
        a, b = kids(lv, group(lv, second)), kids(lv, group(lv, first))
        same = all(lv.header(a[n].hoff)[6:13] == lv.header(b[n].hoff)[6:13] for n in b if n in a and M.has_mesh(lv, b[n]))
        check(tag + ": %s meshes = %s" % (second, first), same and set(a) == set(b))
    # inventory picture
    pics = {o.name: o for o in lv.objects if o.classname in ("ZPICOBJ", "ZWINOBJ")}
    if sd is not None and "Weapons_Monitor_SilverballerSD" in pics and "Weapons_Monitor_Beretta92Silenced" in pics:
        check(tag + ": SD inventory picture differs from the Beretta's",
              pics["Weapons_Monitor_SilverballerSD"].get("Squares") != pics["Weapons_Monitor_Beretta92Silenced"].get("Squares"))
        btn = [o for o in lv.objects if o.classname == "ZBUTTON" and o.name == "GunSilverballerSD"]
        check(tag + ": SD button shows its picture", btn and pics["Weapons_Monitor_SilverballerSD"].id in
              [e[2] for e in btn[0].dbl.entries])
    return 1

HAS = {}                                              # zip -> which new pistols it has (shop vs mission check)
def laptop(path):
    lv = S.Level(path); tag = os.path.basename(path)
    HAS[path] = {n for n in ("GunSilverballer", "GunSilverballerSD") if group(lv, n) is not None}
    hi = [o for o in lv.objects if o.path[-2:] == ["SilverballerSD_Hires", "Beretta92_Silenced_Hires01"] and M.has_mesh(lv, o)]
    if "GunSilverballerSD" in HAS[path]: check(tag + ": the shop's SD has its (i) preview", hi)
    o, k = SP.pistol_mask(lv)                         # the shop lists an item only with its bit (C5_1_LapTop had none)
    want = sum(b for _, n, b in __import__("rr_new_pistols").CLONES if n in HAS[path])
    if o is not None and want: check(tag + ": shop bits for the new pistols", o.dbl.entries[k][2] & want == want,
                                     "(mask %#x, want %#x)" % (o.dbl.entries[k][2], want))
    if not hi: return 0
    n = {o.name: len(verts(lv, o)) for o in hi}
    check(tag + ": SD preview = Silverballer + silencer",
          n.get("BerettaSilencedHires") == NV_SD and n.get("BerettaSilencedHires_Slide") == NV_SLIDE, str(n))
    return 1

def plugin():
    """c47menu with [Menu] ShopSilverballers=1 (the shop's new rows, shop_rows.rs) from a folder of its own."""
    import shutil, headless
    d = os.path.join(OUT, "plugin"); os.makedirs(d, exist_ok=True)
    asi = os.path.join(d, "c47menu.asi")
    shutil.copy2(os.path.join(C47, "mod", "assets", "plugins", "c47menu.asi"), asi)
    base = open(os.path.join(headless.GAME, "scripts", "c47menu.ini"), encoding="latin-1").read()
    open(os.path.join(d, "c47menu.ini"), "w", encoding="latin-1").write(headless.ini_set(base, "Menu", {"ShopSilverballers": "1"}))
    return asi

def shop(lap_zip):
    """The laptop shop's (i) preview of the Silverballer SD and of the Silverballer (test_laptop_silverballer's
    preview, with the plugin): the shown model's meshes + screenshots shop_SD.png / shop_loud.png (+ _preview crops)."""
    import headless, test_laptop_silverballer as TL
    asi, orig = plugin(), headless.Game
    headless.Game = lambda *a, **k: orig(*a, plugins=[asi], **k)
    TL.OUT = OUT; res = True
    try:
        for tag, label, prefix in (("shop_SD", "silverballer sd", "berettasilencedhires"),
                                   ("shop_loud", "silverballer", "hardballer_hires")):
            names, crop = TL.preview(lap_zip, tag, labels=(label,), prefix=prefix)
            print("  %s: preview meshes %s" % (tag, names))
            res &= bool(names) and any(n.lower().endswith("_slide") for n in names)
    finally:
        headless.Game = orig
    return res

def game(level_zip):
    """In the game: take each new pistol from the item menu (shot = the icon), third person, first person, 3 shots."""
    import shutil, headless
    from test_quick_items import bar_row, in_hand
    u32 = headless.u32
    os.makedirs(OUT, exist_ok=True)
    path, rel = headless.cached_level("C1_HongKong", lambda p: shutil.copy2(level_zip, p), key=("sbsd",), depends=[level_zip])
    g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[plugin()])
    res = True
    try:
        g.advance(2); hero = g.hero()
        for item in ("GunSilverballerSD", "GunSilverballer"):
            got = None; seen = []
            for _ in range(60):                      # menu rows are the item objects' names
                g.press("pagedown"); g.step(3)
                _, name = bar_row(g); seen.append(name)
                if name.strip().lower() == item.lower(): got = name; break
            if not got: print("item menu rows seen:", seen); res = False; continue
            g.shot(os.path.join(OUT, item + "_menu.png"))
            u32.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(2); u32.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320)
            g.advance(1.5); hand = in_hand(g, hero)
            g.shot(os.path.join(OUT, item + "_third_person.png"))
            g.press("f1"); g.advance(1.5)
            g.shot(os.path.join(OUT, item + "_first_person.png"))
            r = headless.wintypes.RECT(); u32.GetClientRect(g.hwnd, headless.ctypes.byref(r)); c = ((r.bottom // 2) << 16) | (r.right // 2)
            for k in range(3):
                u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(2)
                if k == 0: g.shot(os.path.join(OUT, item + "_fire.png"))
                u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(0.6)
            g.press("f1"); g.advance(1)
            print("  %s: taken (row %r), in hand %r" % (item, got, hand))
        res = res and g.alive()
    finally:
        g.close()
    return res

def is_level(p):
    import zipfile
    try: return any(n.lower() == "pack.spk" for n in zipfile.ZipFile(p).namelist())
    except (OSError, zipfile.BadZipFile): return False

def main():
    nm = sum(mission(p) for p in sorted(glob.glob(os.path.join(DIR, "C*", "*.zip"))) if "_lap" not in p.lower()
             and is_level(p))     # not Cutscenes\*.zip or C5's script-only / movie zips
    nl = sum(laptop(p) for p in sorted(glob.glob(os.path.join(DIR, "C*", "*_Lap[tT]op.zip"))))
    print("static: %d missions, %d laptops with the new pistols (GLB: SD %d verts, loud %d, slide %d)" % (nm, nl, NV_SD, NV_LOUD, NV_SLIDE))
    if not (nm or nl) and "--dir" not in sys.argv:   # ship builds mod/features.ini (new_silverballers = no); the
        print("feature new_silverballers is off in this build - nothing to check (run with --dir on a preset build)")
        print("PASS"); sys.exit(0)                     # playtest preset turns it on: make_playtest copy, --dir
    check("some levels have the new pistols", nm and nl)
    for p, sold in HAS.items():                       # a pistol the shop sells must be in its mission (the purchase
        if "_lap" not in p.lower(): continue           # is handed over by the mission's item group)
        m = p[: p.lower().index("_lap")] + ".zip"
        if m in HAS: check(os.path.basename(p) + ": its mission has every new pistol it sells", sold <= HAS[m],
                           "(shop %s, mission %s)" % (sorted(sold), sorted(HAS[m])))
    if "--no-game" not in sys.argv and ok:
        check("in game: both pistols taken, drawn and fired", game(os.path.join(DIR, "C1_HongKong", "C1_1.zip")))
        check("in game: the shop previews show both models with their slides",
              shop(os.path.join(DIR, "C2_RotterdamHarbor", "C2_1_Laptop.zip")))
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
