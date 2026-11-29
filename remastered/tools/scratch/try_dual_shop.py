"""Scratch: dual pistols from the shop? HitmanDlc slot 7 = a second GunHardBaller entry (pistols bit 0x80, entry 9's
name/model/ammo), C1_2 laptop pistol mask |= 0x80. Real route: menu -> C1_2 laptop -> Equipment (screenshot) ->
click row y (argv) -> mission -> item menu screenshot. Test install files restored afterwards."""
import os, sys, shutil, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, c47spk as S, pefile
from test_menu_click import TO_LEVEL_LIST, ROW_Y
OUT = os.path.join(TOOLS, "test-results"); G = headless.GAME; TABLE = 0xfeb63b0
FILES = [os.path.join(G, "HitmanDlc.dlc"), os.path.join(G, "C1_HongKong", "C1_2_Laptop.zip"), os.path.join(G, "Hitman.sav")]

def patch_dll(dll):
    pe = pefile.PE(dll, fast_load=True); base = pe.OPTIONAL_HEADER.ImageBase
    o7, o9 = pe.get_offset_from_rva(TABLE + 24 * 7 - base), pe.get_offset_from_rva(TABLE + 24 * 9 - base); pe.close(); del pe
    d = bytearray(open(dll, "rb").read())
    d[o7:o7 + 24] = struct.pack("<I", 0x01020080) + d[o9 + 4:o9 + 24]
    return bytes(d)

def build_laptop(src, dst):
    lv = S.Level(src)
    o = [x for x in lv.objects if x.name == "StateEquipment"][0]
    props = o.props(); names = [e[0] for e in (props.items() if isinstance(props, dict) else props)]
    end = names.index("<end ZWINGROUP_StateEquipment>")
    o.dbl.entries[end + 1 + 4][2] |= 0x80; lv.dirty.add(o); lv.save(dst)

y = int(sys.argv[1]) if len(sys.argv) > 1 else 0
baks = [f + ".rrdual" for f in FILES]
for f, b in zip(FILES, baks): shutil.copy2(f, b)
try:
    open(FILES[0], "wb").write(patch_dll(baks[0])); build_laptop(baks[1], FILES[1])
    g = headless.Game(None, lock=True, timeout=120)
    try:
        g.capture_log()
        for s in TO_LEVEL_LIST.split(","):
            if s.startswith("w"): g.advance(float(s[1:]))
            else: g.press(s)
        g.menu_click(120, ROW_Y(2)); g.step(10); g.press("enter"); g.advance(10)
        for _ in range(4): g.press("enter"); g.advance(1.5)
        g.advance(2); g.menu_point(320, 330); g.shot(os.path.join(OUT, "dual_equipment.png"))
        if y:
            g.menu_click(150, y); g.advance(1); g.menu_point(320, 330); g.shot(os.path.join(OUT, "dual_bought.png"))
            g.press("enter"); g.advance(10)
            g.press("pagedown"); g.step(4); g.advance(0.5); g.shot(os.path.join(OUT, "dual_items.png"))
            g.press("pagedown"); g.step(4)
            r = headless.wintypes.RECT(); headless.u32.GetClientRect(g.hwnd, headless.ctypes.byref(r))
            c = ((r.bottom // 2) << 16) | (r.right // 2)
            headless.u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); headless.u32.PostMessageW(g.hwnd, 0x0202, 0, c)
            g.advance(1.5); g.shot(os.path.join(OUT, "dual_held.png"))
            g.key_down("turnleft"); g.step(36); g.key_up("turnleft"); g.advance(0.5); g.shot(os.path.join(OUT, "dual_held_side.png"))
    finally:
        g.close()
finally:
    for f, b in zip(FILES, baks): os.replace(b, f)
fresh = os.path.join(headless.C47, "Hitman Codename 47 GOG FRESH", "HitmanDlc.dlc")
print("restored; DLL == fresh:", open(FILES[0], "rb").read() == open(fresh, "rb").read())
