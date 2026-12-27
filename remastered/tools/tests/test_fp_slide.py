"""Automated headless test: the hand-made Beretta's slide is there before the first shot (owner playtest 017: "The
Beretta first drawn in first person has no slide until the first shot").

Cause (tasks/notes/fp-re.md, "Beretta slide"): the engine draws the separate <gun>_Slide object only once the gun has
fired; at rest the slide is part of the FRAME mesh (the stock frame carries it). The hand-made hi-res frame has none,
so nothing showed a slide until the first shot. Fix: c47_transplant(bake_slide=True) merges the donor's slide mesh into
the Beretta92 / Beretta92Silenced frames (c47_handmade_split and build_mod's pistol set).

1. data: in every built mission level of the test install (C1_* .. C5_*), every Items/Gun* frame mesh with a
   <name>_Slide mesh (Berettas, Hardballer, Desert Eagle, Silverballers, the 2nd copies) either holds ALL its slide's
   vertices (same positions) with more vertices and triangles than the slide, or has its moving slide drawn at rest
   (transplant slide_at_rest_ok). The stock low-res Desert Eagle (uv2 / quad faces) is skipped: the engine draws it fine;
2. game: C1_4, giveall, every pistol (Hardballer, Beretta, Beretta SD, Desert Eagle, Silverballer, Silverballer SD)
   drawn from the item menu: third + first person shots before any shot, one after (test-results/fp_slide/): the game
   runs and every pistol is found. (Pixel comparison is not reliable - look at the pictures.)
"""
import ctypes, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import numpy as np
import c47spk as S, c47mesh as M, c47_transplant as TP

ROOT = os.path.dirname(TOOLS)
ASI = os.path.join(ROOT, "mod", "assets", "plugins", "c47menu.asi")
OUT = os.path.join(TOOLS, "test-results", "fp_slide")
RUN_ALONE = True        # mouse messages to the game window
# the data check on copies of the built C1_2 / C1_4 put back as before the fixes (unfix: the moving slide filed under its stock
# states only, no slide baked into the frame = playtest 017's slide-less Beretta); no game. A const sabotage (expected FAIL)
STOCK = "--stock" in sys.argv
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (batch 4 proofs: tasks/notes/test-audit-antigravity.md)


def unfix(src, dst):
    """dst = src with the slide fixes undone: <frame>_Slide not bIsMain and the Activate slides under their stock states
    (as test_pistol_slides.stockify, but WITHOUT baking the slide into the frame - before bake_pistol_slides)."""
    import shutil
    shutil.copy2(src, dst)
    lv = S.Level(dst)
    for p, fr, sl, act in TP.pistol_pairs(lv):
        i = TP.item_state_main(sl)
        if i is not None: sl.dbl.entries[i][2] = 0
        TP._set_item_state_mask(sl, 0x1FDF if "Hardballer" in sl.name else 0xDF)
        for a in act:
            if (TP.item_state_mask(a) or 0) & 0x20: TP._set_item_state_mask(a, 0x20); lv.dirty.add(a)
        lv.dirty.add(sl)
    lv.dirty.add(lv.objects[0]); tmp = dst + ".tmp.zip"; lv.save(tmp); os.replace(tmp, dst)


def data_check(zs=None):
    """Every gun frame under Items/Gun* with a sibling <name>_Slide mesh (Beretta, Beretta SD, Hardballer, Desert Eagle, the
    Silverballer / SD clones, the hidden 2nd copies...) holds ALL of its slide's vertices, in every built mission and
    in the armory's groups: no pistol is slide-less before the first shot, in hand, on the ground or held by an NPC."""
    import glob, headless
    zs = zs or sorted(glob.glob(os.path.join(headless.GAME, "C[1-5]_*", "C*_[0-9].zip")))
    ok = True; n = 0; pairs = set()
    for z in zs:
        lv = S.Level(z); byp = {}
        for o in lv.objects: byp.setdefault("/".join(o.path + [o.name]), o)
        for path, o in byp.items():
            if "Items/Gun" not in path or path.endswith("_Slide") or not M.has_mesh(lv, o): continue
            sl = byp.get(path + "_Slide")
            if sl is None or not M.has_mesh(lv, sl): continue
            f, s = M.mesh_raw(lv, o), M.mesh_raw(lv, sl)
            if f["uv2"] or f["quads"]: continue          # the stock low-res Desert Eagle (lit faces, own slide geometry): the engine draws it fine
            fv = np.frombuffer(f["verts"], "<f4").reshape(-1, 3); sv = np.frombuffer(s["verts"], "<f4").reshape(-1, 3)
            have = {tuple(v) for v in fv.round(4)}
            missing = sum(1 for v in sv.round(4) if tuple(v) not in have)
            act = [byp[q] for q in byp if q.startswith(path + "_Slide") and q != path + "_Slide"]
            main = TP.slide_at_rest_ok(o, sl, act)
            # baked (bake_pistol_slides) or the moving slide drawn from the start (pistol_slide_at_rest, playtest 035;
            # test_pistol_slides checks that frame then holds no copy of the slide)
            good = main or (missing == 0 and f["p"][12] > s["p"][12] and f["p"][10] > s["p"][10])
            key = (os.path.basename(z)[:4], "/".join(path.split("/")[-2:]))
            if key not in pairs:
                pairs.add(key)
                print("%s %s: frame %d verts, slide %d, slide verts missing from the frame: %d, moving slide drawn at rest %s%s"
                      % (key[0], o.name, f["p"][10], s["p"][10], missing, main, "" if good else "   <-- FAIL"))
            ok &= good; n += 1
    return ok and n >= 1


# item-menu row names per pistol (the menu lists the object names; the 2nd copies of the dual_pistols feature end in 2)
PISTOLS = (("GunHardBaller",), ("GunBeretta92", "GunBeretta92_2"), ("GunBeretta92Silenced", "GunBeretta92_Silenced", "GunBeretta92_Silenced2"),
           ("GunDeserteagle", "GunDeserteagle2"), ("GunSilverballer",), ("GunSilverballerSD",))


def silverballers_on():
    """The Silverballer / SD items exist only when the build has [silverballer] silverballer and new_silverballers on
    (the ship's mod/features.ini has both off; the playtest preset turns them on) - like test_silverballer_sd_model."""
    import configparser
    cp = configparser.ConfigParser(inline_comment_prefixes=(";",))
    cp.read(os.path.join(os.path.dirname(TOOLS), "mod", "features.ini"))
    on = lambda k: any(cp.has_option(sec, k) and cp.getboolean(sec, k) for sec in cp.sections())
    return on("silverballer") and on("new_silverballers")


def game_check():
    """C1_4 (hi-res Desert Eagle), giveall, each pistol taken from the item menu: a shot in third person and one in
    first person BEFORE any shot (test-results/fp_slide/<item>_third.png / _first.png - look at the pictures: the slide
    must be on the gun), then 2 shots and a first-person shot after (_after.png). Passes when every pistol was found
    in the menu, drawn, and the game stayed alive."""
    import headless
    from test_quick_items import bar_row
    u32 = headless.u32
    os.makedirs(OUT, exist_ok=True)
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[ASI])
    ok = True
    try:
        g.advance(2)
        pistols = PISTOLS if silverballers_on() else [n for n in PISTOLS if not n[0].startswith("GunSilverballer")]
        if pistols is not PISTOLS: print("  silverballer / new_silverballers off in mod/features.ini: Silverballers not checked")
        for names in pistols:
            item = names[0]
            got = None; seen = []
            for _ in range(120):
                g.press("pagedown"); g.step(3)
                seen.append(bar_row(g)[1].strip())
                if seen[-1].lower() in [n.lower() for n in names]: got = item; break
            if not got: print("  %s: not in the item menu; rows seen: %s" % (item, seen)); ok = False; continue
            u32.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(2); u32.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320)
            g.advance(1.5)
            g.shot(os.path.join(OUT, item + "_third.png"))
            g.press("f1"); g.advance(1.5)
            g.shot(os.path.join(OUT, item + "_first.png"))
            r = headless.wintypes.RECT(); u32.GetClientRect(g.hwnd, headless.ctypes.byref(r)); c = ((r.bottom // 2) << 16) | (r.right // 2)
            for _ in range(2):
                u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(2); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(0.6)
            g.shot(os.path.join(OUT, item + "_after.png"))
            g.press("f1"); g.advance(1)
            print("  %s: drawn, shots saved" % item)
        ok = ok and g.alive()
    finally:
        g.close()
    return ok


def main():
    if STOCK:
        import headless, shutil
        d = os.path.join(OUT, "stock"); os.makedirs(d, exist_ok=True); zs = []
        try:
            for lvl in ("C1_2", "C1_4"):
                zs.append(os.path.join(d, lvl + ".zip")); unfix(os.path.join(headless.GAME, "C1_HongKong", lvl + ".zip"), zs[-1])
            a = data_check(zs)
        finally: shutil.rmtree(d, ignore_errors=True)
        print("STOCK (fixes undone): data %s, no game run" % a); print("PASS" if a else "FAIL"); sys.exit(0 if a else 1)
    a = data_check(); b = game_check()
    print("data %s, game %s" % (a, b))
    ok = a and b
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
