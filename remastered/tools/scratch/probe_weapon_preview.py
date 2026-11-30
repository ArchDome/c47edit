"""Probe rendered GL pixels and ZGEOM flags for every (i) weapon preview across laptop buy menus."""
import ctypes, os, re, shutil, struct, sys, uuid
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, pe_util

OUT = os.path.join(TOOLS, "test-results", "weapon_previews")
k32 = ctypes.windll.kernel32


def wide_plugins():
    d = os.path.join(headless.RUNS, "wepwide_" + uuid.uuid4().hex[:6])
    os.makedirs(d, exist_ok=True)
    for n in ("h1w.asi", "h47.ini"):
        shutil.copy2(os.path.join(os.path.dirname(TOOLS), "mod", "setup", "scripts", n), d)
    return [os.path.join(d, "h1w.asi")]


def abs_pos(g, b):
    ox, oy, cur = 0.0, 0.0, b
    for _ in range(16):
        par = g.p.u32(cur + 0x44)
        if par == 0:
            break
        px, py = struct.unpack("<2f", g.p.read(par + 8, 8))
        ox += px
        oy += py
        cur = par
    x, y = struct.unpack("<2f", g.p.read(b + 8, 8))
    hx, hy = struct.unpack("<2f", g.p.read(b + 0x20, 8))
    return (x + ox + hx, y + oy + hy)


def probe_laptop(lap_zip, wide=False):
    os.makedirs(OUT, exist_ok=True)
    plugins = wide_plugins() if wide else []
    kw = {"res": "1280x720"} if wide else {}
    g = headless.Game(lap_zip, lock=True, timeout=60, own_profile=True, plugins=plugins, **kw)
    try:
        g.capture_log()
        g.advance(4)
        for i in range(4):
            g.press("enter")
            g.advance(2)
        g.take_log()
        gl = pe_util.Bin(os.path.join(os.environ["SystemRoot"], "SysWOW64", "opengl32.dll"))
        gl_base = g.p.modules()["opengl32.dll"]
        glReadPixels = gl_base + (gl.exports["glReadPixels"] - gl.base)
        glReadBuffer = gl_base + (gl.exports["glReadBuffer"] - gl.base)
        fw, fh = (1280, 720) if wide else (640, 480)
        pix = k32.VirtualAllocEx(g.hproc, None, fw * fh * 4, 0x3000, 0x04)
        code = bytearray()
        code += b"\x68\x04\x04\x00\x00" + b"\xb8" + struct.pack("<I", glReadBuffer) + b"\xff\xd0"
        code += b"\x68" + struct.pack("<I", pix)
        code += b"\x68\x01\x14\x00\x00" + b"\x68\x08\x19\x00\x00"
        code += b"\x68" + struct.pack("<I", rh := fh) + b"\x68" + struct.pack("<I", rw := fw)
        code += b"\x6a\x00\x6a\x00"
        code += b"\xb8" + struct.pack("<I", glReadPixels) + b"\xff\xd0"
        code += b"\xc2\x04\x00"
        fn = g.remote.alloc(bytes(code))

        def grab(tag=None):
            g.game_thread_call(fn, 0)
            g.step(1)
            raw = g.p.read(pix, fw * fh * 4)
            arr = np.frombuffer(raw, dtype=np.uint8).reshape((fh, fw, 4))[::-1, :, :3]
            if tag:
                Image.fromarray(arr).save(os.path.join(OUT, f"{tag}.png"))
            return arr

        tag_lv = os.path.basename(lap_zip).replace(".zip", "") + ("_wide" if wide else "")
        grab(f"equip_{tag_lv}")

        dlc = g.p.modules()["hitmandlc.dlc"]
        vt_btn = dlc + (0x0feb8be8 - 0x0fcc0000)

        def scan():
            raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
            infos, checks = [], []
            sw_base, lights = None, None
            for p in raw[(raw != 0) & (raw != 0xffffffff)]:
                p = int(p)
                try:
                    fl = g.p.u32(p + 0x3c)
                    nm = g.p.cstr(g.p.u32(p + 0x34), 64)
                    if nm == "StateWeaponBase" and (fl & 0x01000000):
                        sw_base = p
                    if nm == "LaptopItemDetailLights_01":
                        lights = p
                    if g.p.u32(p) == vt_btn and (fl & 0x100000):
                        cx, cy = abs_pos(g, p)
                        if nm == "WeaponInfo":
                            infos.append((p, cx, cy))
                        elif nm.startswith("Checkbutton_"):
                            checks.append((nm[12:], cy))
                except OSError:
                    pass
            infos.sort(key=lambda t: t[2])
            return infos, checks, sw_base, lights

        infos, checks, sw_base, lights = scan()
        print(f"=== {tag_lv} ({len(infos)} items) ===", flush=True)
        ox = (fw - 640) // 2
        oy = (fh - 480) // 2
        for idx, (p, cx, cy) in enumerate(infos):
            lbl = min(checks, key=lambda c: abs(c[1] - cy))[0] if checks else "?"
            if cy - oy < 120 or cy - oy > 290:
                continue
            g.menu_click(cx, cy)
            g.advance(1.5)
            logs = [l.strip() for l in g.take_log() if "ERROR" in l or "StateWeapon" in l]
            sw_on = bool(g.p.u32(sw_base + 0x3c) & 0x100000) if sw_base else None
            safe_lbl = re.sub(r"[^A-Za-z0-9_-]", "_", lbl[:16])
            full = grab(f"{tag_lv}_{idx:02d}_{safe_lbl}")
            mid = full[oy + 155 : oy + 245, ox + 210 : ox + 380]
            kids = []
            if lights:
                ch = g.p.u32(lights + 0x70)
                while ch:
                    try:
                        cnm = g.p.cstr(g.p.u32(ch + 0x34), 48)
                        cfl = g.p.u32(ch + 0x3c)
                        if not cnm.startswith("Spot") and not cnm.startswith("AmmoContainer"):
                            kids.append(f"{cnm}(0x{cfl:x})")
                        ch = g.p.u32(ch + 0x48)
                    except OSError:
                        break
            print(f"  {lbl:34s} sw={sw_on} mid_mean={mid.mean():5.2f} mid_std={mid.std():5.2f} mid_max={mid.max():3d} kids={kids} logs={logs}", flush=True)
            if sw_on:
                g.press("esc")
                g.advance(1.5)
    finally:
        g.close()


def main():
    wide = "--wide" in sys.argv
    targets = [a for a in sys.argv[1:] if not a.startswith("--")] or [
        "C1_HongKong/C1_4_Laptop.zip",
        "C2_RotterdamHarbor/C2_2_Laptop.zip",
        "C3_BudapestHotel/C3_1_Laptop.zip",
    ]
    for z in targets:
        probe_laptop(z, wide=wide)


if __name__ == "__main__":
    main()
