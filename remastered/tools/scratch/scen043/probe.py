import re
from make import *
import test_saves_main_menu_load as mm
def scan(g):
    p = g.p; tab = p.u32(g._sysmem() + 0xd); hit = []; seen = {}
    vs = struct.unpack("<%dI" % 0x40000, p.read(tab, 0x40000 * 4))
    for i, o in enumerate(vs):
        if not o or o == 0xffffffff: continue
        try:
            nm = p.u32(o + 0x34)
            if not 0x10000 < nm < 0x7fff0000: continue
            s = p.cstr(nm, 80)
        except Exception: continue
        m = re.match(r"[^/]{0,39}/(C\d_\d[A-Za-z0-9]{0,2})[-.]", s)
        if m: hit.append((i, m.group(1), s))
        elif re.search(r"C\d_\d", s): seen.setdefault(s[:70], i)
    return hit, seen
for lv in sys.argv[1:]:
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[ASI])
    try:
        if lv == "page":
            for s in g.MENU_TO_LEVEL_LIST.split(","):
                if s.startswith("w"): g.advance(float(s[1:]))
                else: g.press(s)
                p = g.p; dlc = p.modules()["hitmandlc.dlc"]; tab = p.u32(g._sysmem() + 0xd); bs = []
                for o in struct.unpack("<%dI" % 0x40000, p.read(tab, 0x40000 * 4)):
                    if not o or o == 0xffffffff: continue
                    try:
                        if p.u32(o) != dlc + mm.VT_BUTTON - mm.PREF or not p.u32(o + 0x3c) & 0x100000: continue
                        x, y, hx, hy = struct.unpack("<2f", p.read(o + 8, 8)) + struct.unpack("<2f", p.read(o + 0x20, 8))
                        a = p.u32(o + 0x44); ox = oy = 0
                        while a:
                            ax, ay = struct.unpack("<2f", p.read(a + 8, 8)); ox += ax; oy += ay; a = p.u32(a + 0x44)
                        nm = p.u32(o + 0x34); bs.append((p.u32(o + 0xb4), round(x + hx + ox), round(y + hy + oy), p.cstr(nm, 40) if nm > 0x10000 else ""))
                    except Exception: pass
                print("  after", s, len(bs), bs, flush=True)
            continue
        g.capture_log(); g.menu_start_level(lv); g.press("esc"); g.advance(20.0)
        h, near_ = scan(g); print("==", lv, "matches", len(h)); [print("   ", x) for x in h[:12]]
        print("   other names with a mission code:", list(near_.items())[:12], flush=True)
    except Exception:
        import traceback; traceback.print_exc()
    finally: g.close()
