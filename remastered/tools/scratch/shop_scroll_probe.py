"""One game: a laptop's equipment list with the [2x] boxes, moved by its ZScrollArea (vfunc 0x498(pos, 1)): pictures + drawn lines."""
import os, struct, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(H, "..", "tests"), os.path.join(H, "..", "re"), os.path.join(H, "..")]
import test_shop_dual as T
T.LEVEL = sys.argv[1] if len(sys.argv) > 1 else "C4_1"
s = T.Shop(sys.argv[2] if len(sys.argv) > 2 else "wide_hud"); g = s.g
try:
    s.to_page(); s.money(1000000)
    rs = T.rects(g, s.asi); print(len(rs), [(r["kind"], r["text"], round(r["x0"]), round(r["y0"]), hex(r["align"])) for r in rs if r["kind"] != 2])
    o = next(r for r in rs if r["kind"] == 3)["o"]; area = 0
    for _ in range(10):
        o = g.p.u32(o + 0x44)
        if not o: break
        nm = g.p.cstr(g.p.u32(o + 0x34), 40); print(hex(o), nm, hex(g.p.u32(o)), struct.unpack("<3f", g.p.read(o + 8, 12)), struct.unpack("<2f", g.p.read(o + 0x20, 8)))
        if nm == "EquipmentPanel" and not area: area = o
    def go(tag):
        g.menu_point(320, 440); g.advance(0.4); img = g.shot(os.path.join(T.OUT, "scroll_%s_%s.png" % (T.LEVEL, tag))); rs = T.rects(g, s.asi)
        for b in (r for r in rs if r["kind"] == 3):
            n = T.count_of(rs, b); m = next((r for r in rs if r["kind"] == 2 and r["par"] == b["par"] and 0 < r["x0"] - b["x1"] < 20 and abs(r["y0"] - b["y0"]) < 12), None)
            cy = m and (m["y0"] + m["y1"]) / 2; print("  ", tag, round(b["y0"], 1), n and n["text"], cy, cy and (T.ink(img, s.layout, dict(b, cy=cy)), T.ink(img, s.layout, dict(n, cy=cy))) if n else None)
    go("top")
    for _ in range(3): g.press("pagedown"); g.step(4); g.advance(0.3)
    go("pagedown")
    for d in (7.0, 20.0, 45.0, 75.0, 100.0, 0.0):
        if area: print(d, hex(g.remote.call(g.p.u32(g.p.u32(area) + 0x498), (struct.unpack("<I", struct.pack("<f", d))[0], 1), this=area) or 0)); go("%03d" % d)
finally: g.close()
