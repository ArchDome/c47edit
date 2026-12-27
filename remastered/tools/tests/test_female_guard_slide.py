"""Female guard's pistol has a slide (owner playtest 013, FIXES: "The female guard (the one who shot at 47) has a pistol
with no slide"). Notes: tasks/notes/female-guard-slide.md.

C1_4's female bodyguards (Characters/AsianBodyguardF*, suit AsianBodyguard_Female) carry the engine's guard weapon from
their TLO's `Weapon` item group: the two pistol ones (AsianBodyguardF_sf_strg_Lobby2, ..._sf_brothel_Brothel2Ptrl) get
GunBeretta92, the lobby patrol an Uzi. A guard's gun is made from that group when she draws (PullWeapon) = the same
frame / <gun>_Slide / <gun>_Slide*Activate objects 47's Beretta has. Before the pistol-slide work the engine drew the
moving slide only after the first shot and the hand-made hi-res frame holds none: no slide on a gun she drew and only
slid while firing. pistol_slide_at_rest (build_mod, c47_transplant.slides_at_rest) gives the Activate slide the frame's
state mask (every state, NPC-held too) and keeps no baked copy in the frame.

static: for every female guard of the TEST install's C1_4: her Weapon group; when it is a pistol its frame / slide /
  Activate objects must pass the slides-at-rest checks of test_pistol_slides (the Activate slide has every state of the
  frame, <gun>_Slide is never drawn, no frame triangle on the slide, slide surface not doubled).
live (RUNS = 2 games, lockstep, hidden desktop): a private C1_4 where the lobby female's constructor calls
  TrackLinkObj.PullWeapon() (script patch, like test_glass_gravity), 47 placed 1.3 m from her, invisible. Her drawn
  gun (her geometry's "Item" child) must hold the frame and its Activate slide, the slide at the frame's own position
  (not displaced as the Silverballer SD's was). Crops of her (not judged): tools/test-results/female_guard_slide/.
--stock: expected FAIL: the static check on a private C1_4 made as before the fix (test_pistol_slides.stockify).
RUN_ALONE: no (invisible, no real input). Env C47_LOW_PRIO=1, muted.
"""
import os, shutil, struct, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import numpy as np
import c47spk as S, c47_transplant as TP
import test_pistol_slides as P

STOCK = "--stock" in sys.argv   # the static check on a private C1_4 made as before the fix; a const sabotage (expected FAIL)
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (batch 4 proofs: tasks/notes/test-audit-antigravity.md)
OUT = os.path.join(TOOLS, "test-results", "female_guard_slide")
RUNS = 2
LOBBY = "AsianBodyguardF_sf_strg_Lobby2"
SCRIPT = "Scripts/C1_HongKong/C1_4_BodyGuardGuard.sdl"
POST = np.array([193.3, 100.0, 1657.4])      # her post (GuardPoint, read live)
FRONT = 130.0            # cm in front of her post (she faces -x there)


def female_guns(lv):
    """[(guard name, weapon group name)] of C1_4's female guards (Characters/AsianBodyguardF*)."""
    out = []
    for o in lv.objects:
        if o.classname == "ZTRACKLNKOBJ" and o.path[:1] == ["Characters"] and len(o.path) == 2 and "BodyguardF" in o.path[1]:
            w = o.get("Weapon"); g = lv.byid.get(w)
            out.append((o.path[1], g.name if g else "?"))
    return out


def static_check(zpath):
    lv = S.Level(zpath); ok = True
    guns = female_guns(lv); print("  female guards: %s" % guns)
    ok &= len(guns) >= 3
    pairs = {p.split("/")[-2]: (fr, sl, act) for p, fr, sl, act in TP.pistol_pairs(lv)}
    for guard, gun in guns:
        if not (gun.startswith("Gun") and gun != "?"): print("  %-42s %s (not a pistol: no slide)" % (guard, gun)); continue
        if gun not in pairs: print("  %-42s %s: no frame + slide pair in the level   <-- FAIL" % (guard, gun)); ok = False; continue
        fr, sl, act = pairs[gun]
        on = TP.frame_slide_tris(lv, fr, sl); cover = TP.slide_cover(lv, fr, sl); main = TP.slide_at_rest_ok(fr, sl, act)
        good = on is not None and not on and cover <= P.MAX_COVER and main and len(act) > 0
        print("  %-42s %-12s frame tris on slide %s, doubled %.2f, slide drawn at rest %s, activate objects %d%s"
              % (guard, gun, None if on is None else len(on), cover, main, len(act), "" if good else "   <-- FAIL"))
        ok &= good
    return ok


def build_live(path):
    """Private C1_4: the lobby female draws her gun at once; 47 stands FRONT cm in front of her."""
    import headless, testcopy
    shutil.copy2(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), path)
    z = zipfile.ZipFile(path); t = z.read(SCRIPT).decode("latin-1"); z.close()
    nl = "\r\n" if "\r\n" in t else "\n"; t = t.replace("\r\n", "\n")
    k = "\t\tTrackLinkObj.SetAbsolutePosition(GuardPoint);\n"
    assert t.count(k) == 1, "BodyGuardGuard constructor changed"
    t = t.replace(k, k + "\t\tTrackLinkObj.PullWeapon();\n").replace("\n", nl)
    testcopy.make(path, path, drop=("",), scripts={SCRIPT: t.encode("latin-1")})
    gp = POST
    testcopy.place_hero(path, np.array([gp[0] - FRONT, gp[1] + 20.0, gp[2]]))


def live_run(n):
    import headless
    path, rel = headless.private_level("C1_HongKong")
    res = {}
    try:
        build_live(path)
        g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1"], sound=False)
        try:
            nm = lambda a: g.p.cstr(g.p.u32(a + 0x34), 48)
            g.advance(4.0)
            tlo = [t for t in g.characters() if nm(g.p.u32(t + 0x44)) == LOBBY]
            res["found her"] = bool(tlo)
            geo = g.p.u32(tlo[0] + 0x44)
            def child(o, name):
                c = g.p.u32(o + 0x70); k = 0
                while c and k < 16:
                    try:
                        if nm(c) == name: return c
                        c = g.p.u32(c + 0x48)
                    except OSError: return 0
                    k += 1
                return 0
            item = child(geo, "Item")
            res["she holds a gun (Item child)"] = bool(item)
            frame = child(item, "Beretta92") if item else 0
            slide = child(item, "Beretta92_SlideMatPos_Activate") if item else 0
            res["frame + Activate slide are on her gun"] = bool(frame and slide)
            if frame and slide:
                fp = struct.unpack("<3f", g.p.read(frame + 8, 12)); sp = struct.unpack("<3f", g.p.read(slide + 8, 12))
                d = float(np.abs(np.array(fp) - np.array(sp)).max())
                print("  run %d: frame pos %s, slide pos %s, delta %.4f; flags frame %#x slide %#x"
                      % (n, np.round(fp, 3), np.round(sp, 3), d, g.p.u32(frame + 0x3c), g.p.u32(slide + 0x3c)))
                res["slide sits on the frame (at rest)"] = d < 0.01
            os.makedirs(OUT, exist_ok=True)
            g.turn(-1875, steps=60); g.advance(1.0)
            g.shot(os.path.join(OUT, "run%d.png" % n))
            try:
                from PIL import Image
                im = Image.open(os.path.join(OUT, "run%d.png" % n)); im.crop((125, 255, 195, 340)).resize((280, 340)).save(os.path.join(OUT, "run%d_crop.png" % n))
            except Exception as e: print("  (no crop: %s)" % e)
            res["game alive"] = g.alive()
        finally:
            g.close()
    finally:
        try: os.remove(path)
        except OSError: pass
    return res


def main():
    import headless
    stock = STOCK
    z = os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")
    if stock:
        path, _ = headless.private_level("C1_HongKong")
        try: P.stockify(z, path); ok = static_check(path)
        finally:
            try: os.remove(path)
            except OSError: pass
        print("(--stock: expected FAIL)"); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
    ok = static_check(z); print("static %s" % ok)
    passed = 0
    for n in range(1, RUNS + 1):
        res = live_run(n)
        good = all(res.values()) and len(res) >= 5
        for k, v in res.items(): print("  run %d: %-40s %s" % (n, k, "ok" if v else "FAIL"))
        passed += good
    print("live: %d of %d runs passed" % (passed, RUNS))
    ok = ok and passed == RUNS
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
