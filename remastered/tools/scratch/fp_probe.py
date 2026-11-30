"""Probe (2026-11-29, FP playtest items): what mouse X does in each camera view, and how the camera's forward relates
to 47's facing and his walking direction. C1_2, lockstep, c47turn + c47menu.
Prints per view: hero yaw change from mouse X, camera forward yaw (from camera pos -> 47 in stock, or the found
matrix), walk direction yaw."""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np

PL = os.path.join(C47, "mod", "assets", "plugins")

def find_cam(g):
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        try:
            if g.p.cstr(g.p.u32(int(p) + 0x34), 16) == "MouseConCam": return int(p)
        except OSError: pass

def mouse(g, dx, frames=1):
    import ctypes
    from ctypes import wintypes
    u32 = ctypes.windll.user32
    r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); cx, cy = r.right // 2, r.bottom // 2
    u32.PostMessageW(g.hwnd, 0x0200, 0, ((cy & 0xFFFF) << 16) | ((cx + dx) & 0xFFFF)); g.step(frames)

def main():
    plugins = [os.path.join(PL, "c47turn.asi"), os.path.join(PL, "c47menu.asi")]
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"], plugins=plugins)
    try:
        g.advance(2)
        cam = find_cam(g)
        print("cam obj %x" % cam)
        si = g.p.u32(g.p.u32(g.p.modules()["globals.dll"] + 0) if False else 0) if False else None
        def camyaw():
            # scan the camera object for an orthonormal 3x3 (once), report its row-0 / row-2 yaw
            m = struct.unpack("<9f", g.p.read(cam + MOFF, 36))
            return math.degrees(math.atan2(m[2], m[0])), m
        global MOFF
        blob = g.p.read(cam, 0x400)
        fl = [struct.unpack_from("<f", blob, i)[0] for i in range(0, 0x3dc, 4)]
        cands = []
        for i in range(len(fl) - 9):
            M = np.array(fl[i:i + 9]).reshape(3, 3)
            if not np.all(np.isfinite(M)): continue
            if np.allclose(M @ M.T, np.eye(3), atol=1e-3): cands.append(i * 4)
        print("matrix candidates in cam obj:", [hex(c) for c in cands])
        MOFF = cands[0] if cands else 0x14
        for view in range(3):
            if view: g.press("v"); g.advance(2.0)
            y0 = g.hero_yaw(); c0 = camyaw()[0]
            for _ in range(10): mouse(g, 40)
            g.step(15)
            y1 = g.hero_yaw(); c1 = camyaw()[0]
            # walk forward 1 s: walking direction vs camera row 0 yaw
            p0 = np.array(g.hero_pos()); g.hold("forward", 1.0); p1 = np.array(g.hero_pos())
            d = p1 - p0; wy = math.degrees(math.atan2(d[2], d[0]))
            cy, m = camyaw()
            print("view %d: mouse +400 px -> hero yaw %.1f -> %.1f (d %.1f), cam yaw %.1f -> %.1f (d %.1f); walk yaw %.1f, hero yaw %.1f, cam yaw %.1f, row0 %s"
                  % (view, y0, y1, y1 - y0, c0, c1, c1 - c0, wy, g.hero_yaw(), cy, np.round(m[:3], 2)))
            # strafe
            p0 = np.array(g.hero_pos()); g.hold("left", 0.7); p1 = np.array(g.hero_pos()); d = p1 - p0
            print("   strafe left %.0f cm yaw %.1f" % (np.linalg.norm(d[[0, 2]]), math.degrees(math.atan2(d[2], d[0]))))
    finally:
        g.close()

if __name__ == "__main__":
    main()
