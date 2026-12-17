"""Automated headless test: a REAL fibre-wire kill flows into dragging (feature garrote_drag).

Private copy of the built C1_4: 47 starts right behind the Red Dragon guard at the top of the HQ stairs, facing the
same way. In game: "giveall", PageDown x14 + click picks the Fibre wire from the item menu, then the fire button is
held, then released (the kill finishes ~5 s later with the strangle animation). Pass = the victim's script went
through the strangle (RRDRAG printed by the garrote_drag patch), 1 s later TrackLinkObj.IsDraggingBody(47) is true,
and when 47 walks the body comes along (positions read from memory: headless.hero_pos, char_pos)
(test-only RRDRAGGING print).
python tests/test_garrote_real.py [--behind 60] [--forward]   (47's start: 60 cm behind the guard)
"""
import os, struct, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, testcopy, c47spk as S, shutil, re, zipfile, rr_garrote_drag
from test_garrote_drag import CHECK

DONOR = "RedDragonMemberTriadHQStairsUp"
WIRE_INDEX = 14          # (old) PageDown presses to the wire in C1_4's giveall menu - since daf41e6 (M16 / Persuader / sword rows) use to_wire

def to_wire(g, most=40):
    """PageDown until the item menu's highlight is on the fibre wire (rows differ per build: inventory_rows adds some)."""
    import types, walklib
    w = types.SimpleNamespace(g=g); seen = []
    for _ in range(most):
        g.press("pagedown"); g.step(3)
        try: bar = walklib.Walk.item_bar(w) or ""
        except Exception: continue
        if walklib.same_item(bar, "PianoWire"): return
        if bar not in seen: seen.append(bar)
    raise RuntimeError("fibre wire not in the item menu (it showed %s)" % seen)

def place_behind(path, behind, flip):
    lv = S.Level(path); W = testcopy.world_positions(lv)
    d = [o for o in lv.objects if o.name == DONOR and o.path == ["Characters"]][0]
    m = W[d.id]; fwd = m[2, :3] * (-1 if flip else 1)
    pos = m[3, :3] - fwd * behind + np.array([0, 5.0, 0])
    testcopy.place_hero(path, pos)
    lv = S.Level(path)
    hero = [o for o in lv.objects if o.name == "Hero" and o.path == ["Characters"]][0]
    heads = bytearray(lv.phea.maindata)
    struct.pack_into("<I", heads, hero.hoff + 12, lv.header(d.hoff)[3])        # same facing as the guard
    lv.phea.maindata = bytes(heads); lv.dirty.add(lv.objects[0])
    tmp = path + ".t.zip"; lv.save(tmp); shutil.move(tmp, path)
    return pos

def add_check(path):
    """Test-only: 1 s after the drag request, print whether 47 is dragging (all scripts recompile from source)."""
    z = zipfile.ZipFile(path)
    being = [n for n in z.namelist() if n.replace("\\", "/").lower().endswith("std/being.sdl")][0]
    b = z.read(being).decode("latin-1"); z.close()
    # garrote_drag is off by default since playtest 003 (owner: no auto-drag); these tests use the drag as a set-up
    if "iRRStrangled" not in b: b = rr_garrote_drag.patch_being(b)
    nl = "\r\n" if "\r\n" in b else "\n"
    m = re.search(r'GeomObj\.SendCommand_i\(iRefHitman, "DragdeadBody", tmp\);', b); assert m, "garrote_drag patch missing"
    b = b[:m.end()] + CHECK.replace("\n", nl) + b[m.end():]
    if "--vanilla" in sys.argv:                  # baseline: no drag request (the check still prints)
        b = b.replace('GeomObj.SendCommand_i(iRefHitman, "DragdeadBody", tmp);', "")
    testcopy.make(path, path, drop=("",), scripts={being: b.encode("latin-1")})

def main():
    behind = float(sys.argv[sys.argv.index("--behind") + 1]) if "--behind" in sys.argv else 60.0
    flip = "--forward" not in sys.argv          # the guard's matrix row 2 points backwards (found by trying)
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")
    def build(p):
        shutil.copy2(src, p); place_behind(p, behind, flip); add_check(p)
    path, rel = headless.cached_level("C1_HongKong", build, key=("garrote_real", behind, flip, "--vanilla" in sys.argv, CHECK),
        depends=[src, os.path.abspath(__file__), os.path.join(TOOLS, "re", "testcopy.py"), os.path.join(TOOLS, "c47spk.py"), os.path.join(TOOLS, "rr_garrote_drag.py")])
    lines = []; shots = []; ok = False
    try:
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1", "invisible 1", "giveall"], timeout=120, lock=True)
        u32 = headless.u32
        def collect(): return [l for l in g.take_log() if "strangulate" in l or "RRDRAG" in l]
        try:
            g.capture_log(); g.advance(1.0)
            shots.append(g.shot())
            to_wire(g)
            r = headless.wintypes.RECT(); u32.GetClientRect(g.hwnd, headless.ctypes.byref(r))
            centre = ((r.bottom // 2) << 16) | (r.right // 2)
            u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, centre)
            g.advance(0.8); shots.append(g.shot())
            # strangle: hold the fire button 4 s, release (the kill finishes with the animation ~5 s later)
            u32.PostMessageW(g.hwnd, 0x0201, 1, centre)
            for _ in range(8): g.advance(0.5); lines += collect()
            u32.PostMessageW(g.hwnd, 0x0202, 0, centre)
            shots.append(g.shot())
            for _ in range(16):
                g.advance(0.5); lines += collect()
                if any("RRDRAGGING" in l for l in lines): break
            g.advance(1.2); lines += collect()
            shots.append(g.shot())
            refs = [int(m.group(1)) for m in (re.search(r"RRDRAG (\d+)", l) for l in lines) if m]
            body = g.obj(refs[0]) if refs else 0                  # the victim's track-link object
            body_moved = []
            for way in ("back", "forward", "left", "right"):
                h0 = np.array(g.hero_pos()); b0 = np.array(g.char_pos(body)) if body else None
                g.hold(way, 1.5)
                h1 = np.array(g.hero_pos()); b1 = np.array(g.char_pos(body)) if body else None
                dh = float(np.linalg.norm((h1 - h0)[[0, 2]]))
                db = float(np.linalg.norm((b1 - b0)[[0, 2]])) if body else -1
                gap = float(np.linalg.norm((b1 - h1)[[0, 2]])) if body else -1
                lines.append("after the kill: '%s' moved 47 %.0f cm, the body %.0f cm (%.0f cm from 47)" % (way, dh, db, gap))
                if dh > 20: body_moved.append(db > 0.5 * dh and gap < 250)
            shots.append(g.shot())
        finally:
            g.close()
        for l in lines: print(l)
        # (behind 47 is the stairwell: 'back' is blocked here with or without the drag)
        ok = any("RRDRAG " in l for l in lines) and any("RRDRAGGING 1" in l for l in lines) and \
             len(body_moved) >= 2 and all(body_moved)
        print("PASS" if ok else "FAIL")
    finally:
        if os.path.exists(path): os.remove(path)
        from PIL import Image
        if shots:
            s = Image.new("RGB", (320 * len(shots), 240))
            for i, im in enumerate(shots): s.paste(im.resize((320, 240)), (i * 320, 0))
            s.save(os.path.join(TOOLS, "test-results", "garrote_real.png"))
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
