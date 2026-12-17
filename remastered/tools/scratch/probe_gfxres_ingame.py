"""Probe (A2, a2-gfxres): in a mission (C1_2), Esc -> Options hub -> Graphics -> 1280x720 Ok -> again -> 640x480 Ok.
The c47gfx rasteriser wrappers are live in a 3D level: a device restart there is the case 027 players hit.
Prints each step; C47_CRASHLOG=1 says where a dead game crashed."""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import gfx_common as G

VT_BUTTON = 0x0feb_8be8

def buttons(g):
    p = g.p; vt = p.modules()["hitmandlc.dlc"] + VT_BUTTON - 0x0fcc0000; out = {}
    raw = struct.unpack("<%dI" % 0x40000, p.read(p.u32(g._sysmem() + 0xd), 0x40000 * 4))
    for o in raw:
        if not o or o == 0xffffffff: continue
        try:
            if p.u32(o) != vt or not p.u32(o + 0x3c) & 0x100000: continue
            x, y = struct.unpack("<2f", p.read(o + 8, 8)); hx, hy = struct.unpack("<2f", p.read(o + 0x20, 8))
            ox = oy = 0.0; cur = o
            for _ in range(8):
                par = p.u32(cur + 0x44)
                if not par: break
                px, py = struct.unpack("<2f", p.read(par + 8, 8)); ox += px; oy += py; cur = par
            out[p.u32(o + 0xb4)] = (round(x + ox + hx), round(y + oy + hy))
        except OSError: continue
    return out

def size(g):
    si = g.sysinterface(); return (g.p.u32(si + 0x21), g.p.u32(si + 0x25))

def main():
    out = os.path.join(TOOLS, "test-results", "graphics_resolution"); os.makedirs(out, exist_ok=True)
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, res="640x480", plugins=[G.GFX, os.path.join(G.PLUGINS, "c47menu.asi")])
    try:
        G.boot(g)
        g.menu_start_level("C1_2"); g.menu_click(503, 413); g.advance(10)
        print("in mission, renders", size(g))
        for target in ((1280, 720), (640, 480)):
            g.press("esc"); g.advance(2.5)
            print("hub buttons", buttons(g))
            obj = None; first = target == (1280, 720)
            for _ in range(3 if first else 1):
                g.menu_click(*G.GRAPHICS); g.advance(1.5)
                if not first or G.on_graphics(g): obj = G.find_screen(g); break   # (the pixel check is 640x480 only)
            g.shot(os.path.join(out, "D_graphics_%dx%d.png" % target))
            print("graphics screen", bool(obj))
            if not obj: return
            print("picked", target, G.drag_resolution(g, obj, target))
            g.menu_click(*G.OK); g.advance(3)
            g.advance(2)
            print("after Ok renders", size(g), "alive", g.alive())
            g.press("esc"); g.advance(2)                    # back into the mission
            g.advance(3)
            print("back in the mission, alive", g.alive(), "renders", size(g))
            g.shot(os.path.join(out, "D_mission_%dx%d.png" % target))
    finally:
        g.close()

if __name__ == "__main__":
    main()
