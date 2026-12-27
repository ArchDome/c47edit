"""Automated headless test: the main menu shows the mod's version text bottom left as a REAL engine text object
(ZCHAROBJ made through the game's own window factory, c47menu native_ui.rs; tasks/notes/ui-native.md), not an OpenGL
overlay. [Menu] NativeVersionText=1 is the default; the text is [Menu] VersionText (build_mod: "Remastered and Restored
v<mod/VERSION>").

Game(None) to the main menu (two intros + the cinematic skipped with Esc). Checks:
- the plugin made exactly one object: a ZCHAROBJ (vtable 0xfeb4b48) "RRVersion", child of the StateIntro window, with
  the ini's text at [+0x10b], a font at [+0x20f], shown (+0x3c & 0x100000);
- its box (640x480 layout) is inside the page, at the bottom left, and overlaps no stock button of StateIntro;
- the screenshot has text pixels in that box (mapped to screen pixels: the widescreen fix centres the page);
- Enter (-> the profile list, another page of the same scene): the object is hidden and the pixels are gone;
  Esc back: shown and drawn again;
- Options and Esc back (Intro.zip loaded again, no new StartState - playtest 015's missing text): a second object in
  the new StateIntro window, all checks again, and drawn (pixels in the label's grey, not the white debug stats line).
`--res WxH`: run with the widescreen fix (h1w, h47.ini Width/Height = WxH); default 640x480 without it (4:3).
`--stock` = without the plugin (expected FAIL).   exit 0 = pass
"""
import os, sys, shutil, struct, uuid
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless

ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
RUN_ALONE = True                               # menu keys
MUTATE = [("ini", "c47menu", "Menu", "NativeVersionText", "0")]   # native_ui.rs:146
PREF = 0x0fcc0000

def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default

def expected_text():
    p = os.path.join(os.path.dirname(TOOLS), "mod", "VERSION")
    v = open(p).read().strip() if os.path.exists(p) else ""
    return "Remastered and Restored v" + v if v else "Remastered and Restored"

def plugin_copy(text):
    """The plugin with the test install's c47menu.ini, VersionText as build_mod writes it (the test install may be
    older than mod/VERSION); NativeVersionText left at the ini's / plugin's default."""
    d = os.path.join(TOOLS, "test-results", "native_version_plugin"); os.makedirs(d, exist_ok=True)
    shutil.copy2(ASI, os.path.join(d, "c47menu.asi"))
    lines = [l for l in open(os.path.join(headless.GAME, "scripts", "c47menu.ini"), encoding="latin-1").read().split("\n")
             if not l.startswith(("VersionText=", "NativeVersionText="))]
    ini = "\n".join(lines).replace("[Menu]\n", "[Menu]\nVersionText=%s\n" % text, 1)
    open(os.path.join(d, "c47menu.ini"), "w", encoding="latin-1").write(ini)
    return os.path.join(d, "c47menu.asi")

def wide_copy(w, h):
    d = os.path.join(headless.RUNS, "wide_nv_" + uuid.uuid4().hex[:6]); os.makedirs(d, exist_ok=True)
    src = os.path.join(os.path.dirname(TOOLS), "mod", "setup", "scripts")
    shutil.copy2(os.path.join(src, "h1w.asi"), d)
    ini = open(os.path.join(src, "h47.ini"), encoding="latin-1").read()
    ini = ini.replace("Width = 1280", "Width = %d" % w).replace("Height = 720", "Height = %d" % h)
    open(os.path.join(d, "h47.ini"), "w", encoding="latin-1").write(ini)
    return os.path.join(d, "h1w.asi")

def main():
    stock = "--stock" in sys.argv
    res = arg("--res", "640x480"); w, h = map(int, res.split("x"))
    wide = abs(w / h - 4 / 3) > 0.05
    text = expected_text()
    plugins = [] if stock else [plugin_copy(text)]
    if wide:
        os.environ["C47_WIDE"] = "1"                         # menu_px: the page sits centred in the wider screen
        plugins = [wide_copy(w, h)] + plugins
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, plugins=plugins, res=res)
    tag = res
    ok = False
    try:
        for s in "w3,esc,w3,esc,w4,esc,w4,esc,w4".split(","):          # boot -> main menu
            if s.startswith("w"): g.advance(float(s[1:]))
            else: g.press(s)
        p = g.p; dlc = p.modules()["hitmandlc.dlc"]
        def keys(seq):
            for s in seq.split(","):
                if s.startswith("w"): g.advance(float(s[1:]))
                else: g.press(s); g.advance(0.4)
        def lit_in_box(img, box):
            # the label's grey-blue (0xa0b1b8, anti-aliased): 110..235; pure white = the engine's debug stats line,
            # which some installs draw over the bottom band
            a = np.asarray(img.convert("L"), dtype=int)
            x0, y0 = g.menu_px(box[0], box[1], img.size); x1, y1 = g.menu_px(box[2], box[3], img.size)
            c = a[y0:y1, x0:x1]
            return int(((c > 110) & (c < 235)).sum()), (x0, y0, x1, y1)
        box = (2, 464, 290, 478)                                      # where the text sits (stock: dark band only)
        def shot(name):
            img = g.shot(os.path.join(TOOLS, "test-results", "native_version_text_%s%s.png" % (tag, name)))
            lit, px = lit_in_box(img, box)
            print("screen %dx%d, text box %s px: %d text pixels" % (img.size[0], img.size[1], px, lit))
            return lit
        def check(made_want):
            """The plugin's last object: right class, name, text, font, window, shown, placement."""
            buf = g.remote.alloc(b"\0" * 16)
            obj = g.plugin_call(plugins[-1], "c47menu_nv_text", (buf,))
            made, calls, win, font = struct.unpack("<4I", p.read(buf, 16))
            print("object %#x made %d StartState calls %d Activate calls %d window %#x font %#x"
                  % (obj, made, calls & 0xffff, calls >> 16, win, font))
            if not obj: return False, 0
            vt = p.u32(obj) - dlc + PREF
            nm = p.read(p.u32(obj + 0x34), 16).split(b"\0")[0]
            txt = p.read(p.u32(obj + 0x10b), 96).split(b"\0")[0].decode("latin-1")
            fl = p.u32(obj + 0x3c); par = p.u32(obj + 0x44)
            pn = p.read(p.u32(par + 0x34), 16).split(b"\0")[0]
            x, y = struct.unpack("<2f", p.read(obj + 8, 8)); hx, hy = struct.unpack("<2f", p.read(obj + 0x20, 8))
            print("vtable %#x name %r text %r flags %#x parent %r box (%.0f,%.0f)-(%.0f,%.0f)"
                  % (vt, nm, txt, fl, pn, x, y, x + 2 * hx, y + 2 * hy))
            # stock buttons of StateIntro (ZBUTTON vtable 0xfeb8be8): no overlap with our box
            sm = g._sysmem(); tab = p.u32(sm + 0xd)
            ptrs = [v for v in struct.unpack("<%dI" % 0x40000, p.read(tab, 0x40000 * 4)) if v and v != 0xffffffff]
            over = []
            for o in ptrs:
                try:
                    if p.u32(o) != dlc + 0x0feb8be8 - PREF or p.u32(o + 0x44) != par: continue
                    bx, by = struct.unpack("<2f", p.read(o + 8, 8)); bhx, bhy = struct.unpack("<2f", p.read(o + 0x20, 8))
                except Exception: continue
                if bx < x + 2 * hx and x < bx + 2 * bhx and by < y + 2 * hy and y < by + 2 * bhy: over.append((bx, by))
            inside = 0 <= x and x + 2 * hx <= 640 and 440 <= y and y + 2 * hy <= 480
            print("inside the bottom of the page: %s; overlapping stock buttons: %s" % (inside, over))
            good = (made == made_want and vt == 0x0feb4b48 and nm == b"RRVersion" and txt == text
                    and bool(fl & 0x100000) and pn == b"StateIntro" and font != 0 and inside and not over)
            return good, obj
        lit = shot("")
        good = stock
        if not stock:
            good, obj = check(1)
            good = good and lit > 150
            # another page of the same scene: Enter -> the profile list; the text must go with StateIntro
            keys("enter,w3")
            lit2 = shot("_profiles"); shown2 = (p.u32(obj + 0x3c) & 0x100000) if obj else 0   # no object (NativeVersionText=0): FAIL, not a read crash
            print("profile list: object shown %s" % bool(shown2))
            good = good and not shown2 and lit2 < 40
            # Esc -> back to the main page: shown again
            keys("esc,w3")
            lit3 = shot("_profiles_back"); shown3 = (p.u32(obj + 0x3c) & 0x100000) if obj else 0
            print("back from the profile list: object shown %s" % bool(shown3))
            good = good and bool(shown3) and lit3 > 150
            # Options (Right x3 + Enter: OptionsScreen.zip) and Esc back: Intro.zip is loaded again WITHOUT a new
            # StartState (playtest 015: the text was gone) - the Activate hook must build it in the new window
            keys("arrowright,arrowright,arrowright,enter,w2,esc,w3")
            lit4 = shot("_options_back")
            g4, _ = check(2)
            print("back from Options: %s" % ("text rebuilt" if g4 else "NO TEXT"))
            good = good and g4 and lit4 > 150
        else:
            keys("arrowright,arrowright,arrowright,enter,w2,esc,w3")
            lit = max(lit, shot("_options_back"))
        ok = g.alive() and (lit > 150 if stock else True) and good
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
