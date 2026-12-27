"""Pistol slides: one slide, drawn from the start, sitting on the frame (owner playtest 035: "a couple of pistol models
still have their slide loaded in the main model so when the slide pulls back during a shot you see two slides. With
the silverballer SD the slide height position is too high").

Cause and fix: tasks/notes/pistol-slides.md. The engine draws <gun>_Slide only once the item changed state (first
shot); bake_pistol_slides (playtest 031) had merged a copy of the slide into every frame instead, so the moving slide
ran back over the static copy. pistol_slide_at_rest (build_mod, c47_transplant.slides_at_rest) shows the moving slide
from the start, never draws <gun>_Slide and keeps every slide copy out of the frame.

static (default, instant): every Items/Gun* pistol (frame + <frame>_Slide mesh, triangle-only frame) in every built
  mission and laptop of the test install (build\\Hitman Codename 47 TEST):
  - the frame holds no triangle on the slide's vertices and doubles at most MAX_COVER of the slide's surface
    (c47_transplant.slide_cover: baked frames give ~0.9, the hand-made ones 0.02 - 0.19);
  - one slide, drawn from the start: the moving <frame>_Slide*Activate slide's state mask has every state of the
    frame's (with IS_ACTION2 0x1000 it draws at rest) and <frame>_Slide has mask 0 (never drawn: it stayed on beside
    the moving one while firing);
  - GunSilverballerSD's slide sits on its frame as on GunSilverballer (same placement relative to the frame, same
    slide mesh; the SD's slide offset is printed).
  Stock low-res frames (quads / lit faces, their own slide modelled in) are listed and skipped, except the Desert Eagle:
  with armory_hires_deagle (build_mod.armory_pistol_models) a low-res GunDeserteagle left in any mission (the armory
  brought it into C1_1 / C2_1 / C2_2) fails: it showed two slides on a shot.
--game: C1_4 + giveall, each pistol from the item menu in first person: at rest before any shot, mid-shot (2 frames
  after the click) and after; PNGs in tools/test-results/pistol_slides/<item>_{rest,mid,after}.png - look at them
  (a slide on the gun at rest, ONE slide while it is back). Passes when every pistol was drawn and the game lived.
--stock: expected FAIL: the same checks on a private C1_4 made as the build was before the fix (stockify: slides
  baked into the frames, the stock state masks, the SD slide with the Beretta SD's animation keys); --game PNGs end in _stock.
"""
import glob, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import numpy as np
import c47spk as S, c47mesh as M, c47_transplant as TP

ROOT = os.path.dirname(TOOLS)
ASI = os.path.join(ROOT, "mod", "assets", "plugins", "c47menu.asi")
OUT = os.path.join(TOOLS, "test-results", "pistol_slides")
MAX_COVER = 0.5
RUN_ALONE = "--game" in sys.argv        # mouse messages to the game window
STOCK = "--stock" in sys.argv           # a private C1_4 as the build was before the fix (stockify); a module switch for mutate.py
MUTATE = [("const", "STOCK", True)]     # PC only (scipy; remote.py keeps it off the laptop)


def level_zips():
    import headless
    return sorted(glob.glob(os.path.join(headless.GAME, "C[0-5]_*", "C*_[0-9]*.zip")))


def placement(lv, o):
    """(position, matrix entry) of an object: header words 4 (SOPP offset) and 3 (XTMP index)."""
    h = lv.header(o.hoff)
    pos = struct.unpack_from("<3f", lv.root.find("SOPP").maindata, h[4])
    mtx = lv.root.find("XTMP").maindata[h[3] * 16: h[3] * 16 + 16]
    return np.array(pos), mtx


def keys_chunk(lv, o):
    """The object's PEXC extra chunk (header word 1, 1-based offset into CXEP): on a pistol slide the ZGEOM_MatPosAnim
    keys, which hold the slide's position in the item group. b"" if none."""
    off = lv.header(o.hoff)[1]
    if not off: return b""
    d = lv.root.find("CXEP").maindata
    return d[off - 1: off - 1 + (struct.unpack_from("<I", d, off + 3)[0] & 0x3FFFFFFF)]


def keys_pos(chunk):
    """The slide position in a MatPosAnim keys chunk (the 3 floats after ff ff ff ff 00 00 00 00), or None."""
    i = chunk.find(b"\xff\xff\xff\xff\x00\x00\x00\x00")
    return np.array(struct.unpack_from("<3f", chunk, i + 8)) if i >= 0 and i + 20 <= len(chunk) else None


def sd_offset(lv, pairs):
    """GunSilverballerSD's slide against GunSilverballer's: (rest position delta relative to the frame, same rotation,
    same slide mesh, MatPosAnim key position delta per slide part) or None when the level has not both."""
    by = {p.split("/")[-2]: (fr, sl, act) for p, fr, sl, act in pairs}
    if "GunSilverballer" not in by or "GunSilverballerSD" not in by: return None
    (lf, ls, la), (sf, ss, sa) = by["GunSilverballer"], by["GunSilverballerSD"]
    (lfp, lfm), (lsp, lsm), (sfp, sfm), (ssp, ssm) = (placement(lv, o) for o in (lf, ls, sf, ss))
    sv = lambda o: M.mesh_raw(lv, o)["verts"]
    keys = []
    for a, b in [(ls, ss)] + list(zip(la, sa)):
        ka, kb = keys_pos(keys_chunk(lv, a)), keys_pos(keys_chunk(lv, b))
        keys.append(np.zeros(3) if ka is None and kb is None else (kb - ka) if ka is not None and kb is not None else np.full(3, 99.0))
    return (ssp - sfp) - (lsp - lfp), (sfm == lfm and ssm == lsm), sv(ss) == sv(ls), keys


def stockify(src, dst):
    """dst = src as the build was before this fix (playtest 035): every slide baked into its frame
    (c47_transplant.bake_all_slides), <frame>_Slide not bIsMain, GunSilverballerSD's slide parts with the Beretta SD's
    MatPosAnim keys (header word 1 of GunBeretta92_Silenced's twins)."""
    import shutil
    shutil.copy2(src, dst)
    TP.BAKE = True; TP.bake_all_slides(dst, log=lambda m: None)
    lv = S.Level(dst); heads = bytearray(lv.phea.maindata)
    pairs = TP.pistol_pairs(lv)
    for p, fr, sl, act in pairs:
        i = TP.item_state_main(sl)
        if i is not None: sl.dbl.entries[i][2] = 0
        TP._set_item_state_mask(sl, 0x1FDF if "Hardballer" in sl.name else 0xDF)    # the stock masks
        for a in act:
            if (TP.item_state_mask(a) or 0) & 0x20: TP._set_item_state_mask(a, 0x20); lv.dirty.add(a)
        lv.dirty.add(sl)
    by = {p.split("/")[-2]: (sl, act) for p, fr, sl, act in pairs}
    if "GunSilverballerSD" in by and "GunBeretta92_Silenced" in by:
        for a, b in [(by["GunSilverballerSD"][0], by["GunBeretta92_Silenced"][0])] + list(zip(by["GunSilverballerSD"][1], by["GunBeretta92_Silenced"][1])):
            struct.pack_into("<I", heads, a.hoff + 4, lv.header(b.hoff)[1])
    lv.phea.maindata = bytes(heads); lv.dirty.add(lv.objects[0])
    tmp = dst + ".tmp.zip"; lv.save(tmp); os.replace(tmp, dst)


def feature_on(name, default=True):
    """A switch of mod/features.ini (any section)."""
    import configparser
    cp = configparser.ConfigParser(inline_comment_prefixes=(";",)); cp.read(os.path.join(ROOT, "mod", "features.ini"))
    for sec in cp.sections():
        if cp.has_option(sec, name): return cp.getboolean(sec, name)
    return default


def static_check(zips=None):
    ok = True; n = 0; seen = set(); skipped = set()
    for z in zips or level_zips():
        try: lv = S.Level(z)
        except IndexError: continue                    # no Pack.SPK (not a scene)
        tag = os.path.basename(z)[:-4]
        pairs = TP.pistol_pairs(lv)
        for p, fr, sl, act in pairs:
            item = p.split("/")[-2]
            on = TP.frame_slide_tris(lv, fr, sl)
            if on is None: skipped.add("%s %s" % (tag, item)); continue
            cover = TP.slide_cover(lv, fr, sl)
            main = TP.slide_at_rest_ok(fr, sl, act)
            good = not on and cover <= MAX_COVER and main
            key = (item, len(on), round(cover, 2), main)
            if not good or key not in seen:
                seen.add(key)
                print("  %-10s %-24s frame tris on the slide %4d, slide surface doubled %.2f, slide drawn at rest %s%s"
                      % (tag, item, len(on), cover, main, "" if good else "   <-- FAIL"))
            ok &= good; n += 1
        d = sd_offset(lv, pairs)
        if d is not None:
            delta, same_rot, same_mesh, keys = d
            kmax = max(float(np.abs(k).max()) for k in keys)
            good = float(np.abs(delta).max()) < 0.01 and same_rot and same_mesh and kmax < 0.01
            if not good or ("sd", tag[:2]) not in seen:
                seen.add(("sd", tag[:2]))
                print("  %-10s Silverballer SD slide minus the loud one's: at rest %s, slide animation keys %s (same rotation %s, same slide mesh %s)%s"
                      % (tag, delta.round(3).tolist(), [k.round(3).tolist() for k in keys], same_rot, same_mesh, "" if good else "   <-- FAIL"))
            ok &= good
    if skipped: print("  stock low-res frames skipped: %s" % ", ".join(sorted(skipped)))
    low = sorted(k for k in skipped if k.endswith("GunDeserteagle"))
    if low and feature_on("armory_hires_deagle"):
        print("  low-res Desert Eagle still in: %s   <-- FAIL (two slides on a shot; armory_hires_deagle)" % ", ".join(low)); ok = False
    print("static: %d pistol frames checked" % n)
    return ok and n > 0


PISTOLS = (("GunHardBaller",), ("GunBeretta92", "GunBeretta92_2"), ("GunBeretta92Silenced", "GunBeretta92_Silenced", "GunBeretta92_Silenced2"),
           ("GunDeserteagle", "GunDeserteagle2"), ("GunSilverballer",), ("GunSilverballerSD",))


def new_silverballers_on():
    """GunSilverballer / GunSilverballerSD are items when mod/features.ini has new_silverballers (playtest preset)."""
    import configparser
    cp = configparser.ConfigParser(inline_comment_prefixes=(";",)); cp.read(os.path.join(ROOT, "mod", "features.ini"))
    return any(cp.has_option(sec, "new_silverballers") and cp.getboolean(sec, "new_silverballers") for sec in cp.sections())


def game_check(level="C1_HongKong/C1_4.zip", suffix=""):
    """C1_4, giveall: every pistol in first person at rest (before any shot), mid-shot and after."""
    import headless
    from test_quick_items import bar_row
    u32 = headless.u32
    os.makedirs(OUT, exist_ok=True)
    g = headless.Game(level, lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[ASI], res="1024x768")
    ok = True
    try:
        g.advance(2)
        pistols = PISTOLS if new_silverballers_on() else [x for x in PISTOLS if not x[0].startswith("GunSilverballer")]
        for names in pistols:
            item = names[0]; got = False; seen = []
            for _ in range(120):
                g.press("pagedown"); g.step(3)
                seen.append(bar_row(g)[1].strip())
                if seen[-1].lower() in [x.lower() for x in names]: got = True; break
            if not got: print("  %s: not in the item menu; rows seen: %s" % (item, seen[-12:])); ok = False; continue
            r = headless.wintypes.RECT(); u32.GetClientRect(g.hwnd, headless.ctypes.byref(r)); c = ((r.bottom // 2) << 16) | (r.right // 2)
            u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(2); u32.PostMessageW(g.hwnd, 0x0202, 0, c)
            g.advance(1.5); g.press("f1"); g.advance(1.5)            # first person (c47menu)
            g.shot(os.path.join(OUT, item + suffix + "_rest.png"))
            u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(2); u32.PostMessageW(g.hwnd, 0x0202, 0, c)
            g.step(1); g.shot(os.path.join(OUT, item + suffix + "_mid.png"))
            g.advance(1.0); g.shot(os.path.join(OUT, item + suffix + "_after.png"))
            g.press("f1"); g.advance(1)
            print("  %s: drawn, shots saved" % item)
        ok = ok and g.alive()
    finally:
        g.close()
    return ok


def main():
    stock = STOCK
    if stock:                                          # a private C1_4 as the build was before the fix
        import headless
        path, rel = headless.private_level("C1_HongKong")
        try:
            stockify(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), path)
            a = static_check([path])
            b = game_check(rel.replace("\\", "/"), "_stock") if "--game" in sys.argv else True
        finally:
            try: os.remove(path)
            except OSError: pass
    else:
        a = static_check()
        b = game_check() if "--game" in sys.argv else True
    print("static %s, game %s" % (a, b if "--game" in sys.argv else "not run"))
    ok = a and b
    if stock: print("(--stock: expected FAIL)")
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
