r"""Probe: the cloud dome's ZSTDOBJ_ScrollTexture instance (HitmanDlc vtable 0xfecc740: +0xc / +0x14 = UV offset, +0x1c / +0x24 = speed per second) read from memory at lockstep dt 1/30 and 1/120.
python tools/c47_cloud_scroll_probe.py [LEVEL=C1_HongKong/C1_4.zip]  -> prints game time, offsets, speeds, and offset delta / game-time delta (should be the speed at any fps)"""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "re")); sys.path.insert(0, os.path.join(HERE, "tests"))
import headless, mem
from gfx_common import GFX, start_early

def find(g):
    base = g.p.modules()["hitmandlc.dlc"] + (0x0fecc740 - 0x0fcc0000); key = struct.pack("<I", base); out = []
    for b, size, typ in mem.regions(g.p):
        if typ != 0x20000 or size > 64 << 20: continue
        try: d = g.p.read(b, size)
        except OSError: continue
        i = d.find(key)
        while i >= 0:
            if i % 4 == 0: out.append(b + i)
            i = d.find(key, i + 1)
    return out

def main():
    level = sys.argv[1] if len(sys.argv) > 1 else "C1_HongKong/C1_4.zip"
    for fps in (30, 120):
        g = start_early(level, GFX, False, lock=True, deterministic=1.0 / fps, cmds=["god 1", "invisible 1"], timeout=240)   # with c47gfx (CloudSpeed from the install ini, default 50)
        try:
            g.advance(3.0); inst = find(g); print("fps", fps, "instances", [hex(x) for x in inst], flush=True)
            for t in range(3):
                for a in inst:
                    d = struct.unpack("<12d", g.p.read(a + 0xc, 96))
                    print("  t=%.2f inst %x off(%.4f, %.4f) speed(%.4f, %.4f) range(%.2f,%.2f)" % (g.time(), a, d[0], d[1], d[2], d[3], d[8] if len(d) > 8 else 0, d[10]), flush=True)
                g.advance(5.0)
        finally: g.close()
if __name__ == "__main__": main()
