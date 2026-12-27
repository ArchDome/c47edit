"""Automated headless test: the fire mode in the weapon's own name in the HUD weapon box (feature c47menu firemode.rs;
owner's FIXES "Fire mode (X): ... the weapon name shows (semi-auto) / (auto)"; playtest 041 Q34: no separate label,
the mode is text in the weapon text next to the weapon name).

C1_2, giveall, the UZI in hand (quick key 3). The game's own X (ToggleWeaponMode) flips the item's mode field
item+0xfe (2 = auto, 1 = semi-auto; tasks/notes/re-weapons.md). Judged by:
- shots: holding fire gives > 3 shots in 1.5 s in auto, one shot per pull in semi-auto (X really switches);
- the GAME's text: the export c47menu_fm[6] names the weapon box ZTEXT the plugin set; the test checks on its own that
  it is a ZCHAROBJ (vtable 0xfeb4b48) whose ZBUTTON is shown (+0x3c & 0x100000) in the window "ActiveGroup" (inside
  "NEWWeaponDisplay"), and that its text (+0x10b) reads "UZI (auto)" / "UZI (semi-auto)" / "UZI (auto)" after each X;
- the picture: the weapon box's name line (top right) has more lit text pixels in semi-auto than in auto (the longer
  name is drawn by the game), and the place where the old separate label was drawn (above the bottom-right corner,
  x = w - 175, y = h - 96 at 640x480, off-white 0.92/0.92/0.88 text) has no near-white pixels in any of the three
  pictures (nothing extra on screen; there it is road and pavement in C1_2; a pixel DIFF between the modes can't be
  used: the auto burst's recoil tilts the camera);
  crops saved to test-results/fire_mode_box_*.png;
- the click (export c47menu_fm_click) asked for on at least 2 of the X presses (whether PlaySoundA started it is only
  printed: headless may have no audio device).
`--stock`: without the plugin (expected to FAIL: the stock name only).   exit 0 = pass
"""
import os, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import numpy as np

RUN_ALONE = False
MUTATE = [("ini", "c47menu", "Menu", "FireModeLabel", "0")]   # tests/mutate.py (batch 4 proofs: tasks/notes/test-audit-antigravity.md)
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
OUT = os.path.join(TOOLS, "test-results")
for k, v in {"three": (0x33, 0x04), "x": (0x58, 0x2d)}.items(): headless.Game.KEYS.setdefault(k, v)
VT_CHAROBJ, SHOWN = 0x0feb4b48, 0x100000
NAME_BOX = (0.72, 0.010, 0.92, 0.046)       # the weapon box's name line at 640x480 (x 461-589, y 5-22; probe shot)
OLD_LABEL = (0.71, 0.77, 1.00, 0.84)        # where firemode.rs drew "(auto)" before 041 (x = w - 175, y = h - 96)

def crop(img, box):
    w, h = img.size
    return np.asarray(img.convert("RGB").crop((int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h))),
                      dtype=np.float32)

def main():
    stock = "--stock" in sys.argv
    os.makedirs(OUT, exist_ok=True)
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"],
                      plugins=[] if stock else [ASI])
    ok = False
    try:
        g.advance(1.5)
        dlc = g.p.modules()["hitmandlc.dlc"] - 0x0fcc0000
        def cstr(p, n=48):
            try: return g.p.read(p, n).split(b"\0")[0].decode("latin1")
            except OSError: return None
        def box_text(o):
            """The game's own name text of weapon-box ZTEXT o, or why it isn't one."""
            if not o: return "(no text object)"
            try:
                if g.p.u32(o) != dlc + VT_CHAROBJ: return "(not a ZCHAROBJ)"
                b = g.p.u32(o + 0x44); grp = g.p.u32(b + 0x44)
                if not g.p.u32(b + 0x3c) & SHOWN: return "(its button is hidden)"
                if cstr(g.p.u32(grp + 0x34), 16) != "ActiveGroup": return "(not in ActiveGroup)"
                if cstr(g.p.u32(g.p.u32(grp + 0x44) + 0x34), 20) != "NEWWeaponDisplay": return "(not in NEWWeaponDisplay)"
                return cstr(g.p.u32(o + 0x10b))
            except OSError as e: return "(unreadable: %s)" % e
        if stock: fm = lambda: (0,) * 8
        else:
            from pe_util import Bin
            b = Bin(ASI); base = g.p.modules()["c47menu.asi"] - b.base
            fm = lambda: struct.unpack("<8i", g.p.read(base + b.exports["c47menu_fm"], 32))
        click = lambda down: headless.u32.PostMessageW(g.hwnd, 0x0201 if down else 0x0202, 1 if down else 0, (240 << 16) | 320)
        shots = (lambda: 0) if stock else (lambda: g.plugin_call(ASI, "c47menu_shots") >> 16)
        g.press("three")
        end = time.time() + 2.0
        while time.time() < end: g.step(1); time.sleep(0.01)
        g.advance(1.0); click(True); g.step(2); click(False); g.advance(2.0)       # draw the gun
        res, pics = [], []
        for i in range(3):
            f = fm(); txt = box_text(f[6] & 0xffffffff)
            img = g.shot(os.path.join(OUT, "fire_mode_%d.png" % i))
            pics.append(img)
            s0 = shots()
            click(True); g.advance(1.5); click(False); g.advance(1.0)
            n = shots() - s0
            print("pass %d: mode %d, Operation %d, %d shots in 1.5 s, weapon box text %r (set %d times)"
                  % (i, f[2], f[3], n, txt, f[0]))
            res.append((f[2], f[3], n, txt))
            g.press("x"); g.advance(1.0)
        a, s, a2 = res
        # the picture: the box's name line, and the old label's place
        lit = lambda im: int(((crop(im, NAME_BOX).max(axis=2)) > 150).sum())
        for i, im in enumerate(pics):
            w, h = im.size
            im.crop((int(NAME_BOX[0] * w), 0, w, int(0.08 * h))).resize((int((1 - NAME_BOX[0]) * w) * 3, int(0.08 * h) * 3)).save(
                os.path.join(OUT, "fire_mode_box_%d.png" % i))
        la, ls, la2 = (lit(p) for p in pics)
        def white(im):
            r = crop(im, OLD_LABEL)
            return int(((r.min(axis=2) > 200) & (r.max(axis=2) - r.min(axis=2) < 30)).sum())
        old = [white(p) for p in pics]
        print("name line lit pixels: auto %d, semi-auto %d, auto again %d; near-white pixels at the old label place: %s"
              % (la, ls, la2, old))
        c = 0 if stock else g.plugin_call(ASI, "c47menu_fm_click")
        tries, played = c & 0xffff, (c >> 16) & 0x7fff
        print("click: %d asked for, %d started by PlaySoundA%s" % (tries, played, " (owner's wav)" if c >> 31 else ""))
        checks = {
            "UZI fires auto / semi / auto (X works)": a[1] in (2, 3) and a[0] == 2 and a[2] > 3 and s[0] == 1 and s[2] == 1
                                                      and a2[0] == 2 and a2[2] > 3,
            "box text 'UZI (auto)' -> 'UZI (semi-auto)' -> 'UZI (auto)'": (a[3], s[3], a2[3]) == ("UZI (auto)", "UZI (semi-auto)", "UZI (auto)"),
            "picture: semi-auto name line longer": ls > la * 1.25 and ls > la2 * 1.25 and la > 20,
            "picture: nothing at the old label place": max(old) < 15,
            "click asked for on X": tries >= 2,
        }
        for k, v in checks.items(): print("%-60s %s" % (k, "ok" if v else "FAIL"))
        ok = all(checks.values())
    finally:
        g.close()
        print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
