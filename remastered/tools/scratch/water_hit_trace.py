"""Trace (water splash): the call that instantiates a bullet impact (HitmanDlc 0xfdd6a70 -> impact->vfunc 0x310(node, matrix, pos, 0, 0, 0, 1)), for a shot into the
harbour water of C2_2 (stock build: the water is a floor, 47 can stand on it). 47 is put on a water sheet, aims down, fires 3 shots; every call of the candidate
vfunc 0x310 implementations (0xfd61a60 ZSTDOBJ geom, 0xfd655b0 VertAnim clone) is logged with ecx (the impact object), the stack args (node, matrix, pos...) and the return address.
usage: python water_hit_trace.py [x,y,z]   (47's position, cm, default on a Pier_02 sheet)"""
import os, sys, struct, ctypes, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, watch
os.environ["C47_CRASHLOG"] = "0"
from headless import u32, wintypes

def place(g, obj, pos):
    m = g.p.read(obj + 0x8c4, 36)
    g.remote.call(g.p.u32(g.p.u32(obj) + 0x5a0), (g.remote.alloc(m + bytes(16)), g.remote.alloc(struct.pack("<3f", *pos) + bytes(4))), this=obj)

def main():
    pos = tuple(float(v) for v in sys.argv[1].split(",")) if len(sys.argv) > 1 else (-450.0, 430.0, 1150.0)
    level = os.environ.get("LV", "C2_RotterdamHarbor/C2_2.zip")
    g = headless.Game(level, lock=True, cmds=["god 1", "invisible 1", "giveall"])
    try:
        g.advance(2); h = g.hero(); print("47 starts at", [round(v) for v in g.hero_pos()])
        r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); c = ((r.bottom // 2) << 16) | (r.right // 2)
        for _ in range(int(os.environ.get("PD", "3"))): g.press("pagedown"); g.step(3)
        u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(2)
        place(g, h, pos); g.advance(2); print("placed; 47 at", [round(v) for v in g.hero_pos()])
        g.shot(os.path.join(TOOLS, "test-results", "water_hit_before.png")) if os.path.isdir(os.path.join(TOOLS, "test-results")) else None
        hm = g.p.modules()["hitmandlc.dlc"]; rb = lambda a: hm + (a - 0xfcc0000)
        g.turn(0, int(os.environ.get("DY", "120"))); g.advance(1); g.shot(os.path.join(TOOLS, "test-results", "water_hit_aim.png"))                       # look down (pitch); sign may need flipping: see the printed hits
        site = rb(int(os.environ.get("SITE", "0xfdd6dd2"), 16))     # 0xfdd6dd2 = impact (template->vfunc 0x310), 0xfdd6f38 = bullet hole
        import numpy as np
        tab = g.p.u32(g._sysmem() + 0xd); tb = np.frombuffer(g.p.read(tab, 0x40000 * 4), dtype="<u4").copy()
        if os.environ.get("DIFF"):
            for k in range(3):
                u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0); u32.PostMessageW(g.hwnd, 0x0201, 1, c)
                for _ in range(6): g.step(2)
                u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(0.5)
            ta = np.frombuffer(g.p.read(tab, 0x40000 * 4), dtype="<u4")
            new = [int(i) for i in np.nonzero((tb == 0) & (ta != 0))[0]]
            print("table slots new after 3 shots at the water:", len(new))
            for i in new[:30]:
                p = int(ta[i])
                try: vt = g.p.u32(p); print("  slot", i, hex(p), "vt", hex(vt - hm + 0xfcc0000), "pos+8", [round(v) for v in struct.unpack("<3f", g.p.read(p + 8, 12))])
                except OSError: pass
            g.shot(os.path.join(TOOLS, "test-results", "water_hit_after.png")); return
        if os.environ.get("S3B4"):     # the scene's hit-effect call at the top of the bullet's hit handler: scene->vfunc 0x3b4(matrix*, pos*, material, bullet, 6, owner, id)
            si = g.sysinterface(); scene = g.p.u32(g.p.u32(si + 0x59) + 0x10a); fn = g.p.u32(g.p.u32(scene) + 0x3b4)
            print("scene %#x vfunc 0x3b4 = %#x (hitmandlc+%#x / module %s)" % (scene, fn, fn - hm + 0xfcc0000, [n for n, b in g.p.modules().items() if b <= fn < b + 0x500000]))
            res = []
            t = threading.Thread(target=lambda: res.extend(watch.trace_calls(g.pid, fn, nargs=7, secs=10.0, deref=(1, 12), regs=True)))
            t.start(); time.sleep(0.6)
            for k in range(3):
                u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0); u32.PostMessageW(g.hwnd, 0x0201, 1, c)
                for _ in range(6): g.step(2)
                u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(1.0)
            t.join()
            print(len(res), "calls")
            for item in res[:6]:
                ret, args, ecx, extra, regs = item[0], item[1], item[2], item[3], item[4]
                print("  ret %#x ecx(scene) %#x args %s pos %s" % (ret, ecx, [hex(a) for a in args], [round(v, 1) for v in struct.unpack("<3f", extra[:12])]))
                for nm, ptr in (("material", args[2]), ("bullet", args[3])):
                    try: print("    %s %#x vtable %#x" % (nm, ptr, g.p.u32(ptr) - hm + 0xfcc0000))
                    except OSError: pass
            return
        if os.environ.get("VA"):       # who creates the VertAnim clones: the routine entry 0xfe3bf70 (message handler of ZSTDOBJ_VertAnim)
            res = []
            t = threading.Thread(target=lambda: res.extend(watch.trace_calls(g.pid, rb(0xfe3bf70), nargs=2, secs=10.0, deref=(-1, 0x200))))
            t.start(); time.sleep(0.6)
            for k in range(2):
                u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0); u32.PostMessageW(g.hwnd, 0x0201, 1, c)
                for _ in range(6): g.step(2)
                u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(1.0)
            t.join()
            mods = g.p.modules()
            def where(a):
                for n, b in mods.items():
                    if b <= a < b + 0x500000: return "%s+%#x" % (n, a - b)
            print(len(res), "calls of the VertAnim routine")
            for item in res[:6]:
                ret, args, ecx, raw = item[0], item[1], item[2], item[3]
                words = struct.unpack("<%dI" % (len(raw) // 4), raw)
                print("  ret", where(ret), "args", [hex(a) for a in args], "callers on the stack:", [where(w) for w in words if where(w)][:10])
            return
        res = []
        t = threading.Thread(target=lambda: res.extend(watch.trace_calls(g.pid, site, nargs=6, secs=12.0, deref=(0, 36), regs=True)))
        t.start(); time.sleep(0.6)
        for k in range(3):
            u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0)
            u32.PostMessageW(g.hwnd, 0x0201, 1, c)
            for _ in range(6): g.step(2)
            u32.PostMessageW(g.hwnd, 0x0202, 0, c)
            g.advance(1.5)
        t.join()
        print("call site %#x: %d hits" % (site - hm + 0xfcc0000, len(res)))
        for item in res[:8]:
            ret, args, ecx, extra, regs = item[0], item[1], item[2], item[3], item[4]
            print("  [esp]=node %#x  args(matrix*, pos*, 0,0,0,1...) %s  ecx %#x  regs %s" % (ret, [hex(a) for a in args], ecx, {k: hex(v) for k, v in regs.items()}))
            print("    matrix floats at args[0]:", [round(v, 3) for v in struct.unpack("<9f", extra[:36])])
            for nm, ptr in (("node", ret), ("impact(ecx)", ecx)):
                try: print("    %s %#x vtable %#x" % (nm, ptr, g.p.u32(ptr) - hm + 0xfcc0000))
                except OSError: pass
        g.shot(os.path.join(TOOLS, "test-results", "water_hit_after.png"))
    finally:
        g.close()

if __name__ == "__main__":
    main()
