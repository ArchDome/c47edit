"""Probe (fp-jitter, steady head): which model object does the per-frame deform 0xfdb4520 run on for 47, and where is
his head bone's pose matrix (skin = [model+0x1f6]; 12 floats a bone at [skin+0x18]: translation, then a 3x3)?
Does the game rewrite the matrix every frame (write a marker, step, read back)?"""
import os, struct, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, watch
os.environ["C47_CRASHLOG"] = "0"

def main():
    g = headless.Game(sys.argv[1] if len(sys.argv) > 1 else "C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[])
    try:
        g.advance(2)
        dlc = g.p.modules()["hitmandlc.dlc"]; fn = dlc + (0xfdb4520 - 0xfcc0000)
        res = []
        t = threading.Thread(target=lambda: res.extend(watch.trace_calls(g.pid, fn, nargs=0, secs=2.0, regs=True)))
        t.start(); time.sleep(0.5)
        for _ in range(8): g.step(2)
        t.join()
        from collections import Counter
        cnt = Counter(r[2] for r in res)
        print("deform calls:", len(res), "distinct ecx:", len(cnt))
        h = g.hero(); hb = g.p.read(h, 0x3038)
        for ecx, n in cnt.most_common(12):
            hit = [hex(o) for o in range(0, 0x3034, 4) if struct.unpack_from("<I", hb, o)[0] == ecx]
            skin = g.p.u32(ecx + 0x1f6); arr = g.p.u32(skin + 0x18); nb = g.p.u32(skin)
            if nb == 29:
                links = []
                for o in range(0, 0x3034, 4):
                    q = struct.unpack_from("<I", hb, o)[0]
                    if q < 0x10000 or q > 0x7fff0000: continue
                    try: blk = g.p.read(q, 0x600)
                    except Exception: continue
                    for o2 in range(0, 0x5fd, 4):
                        if struct.unpack_from("<I", blk, o2)[0] == ecx: links.append((hex(o), hex(o2)))
                print("   links hero+a -> *+b == model:", links[:10])
                a44 = g.p.u32(h + 0x44)
                print("   hero+0x44 =", hex(a44), "[+0x70] =", hex(g.p.u32(a44 + 0x70)), "[+0x74] =", hex(g.p.u32(a44 + 0x74)), "model", hex(ecx), "hero", hex(h))
                for bi in range(nb):
                    mm = struct.unpack("<12f", g.p.read(arr + bi * 0x30, 48)); print("   bone %2d t=(%.1f %.1f %.1f)" % (bi, mm[0], mm[1], mm[2]))
                m = struct.unpack("<12f", g.p.read(arr + 6 * 0x30, 48)); print("   bone 6 pose:", [round(x, 3) for x in m])
                g.p.write(arr + 6 * 0x30, struct.pack("<f", 1234.5)); g.step(2)
                print("   after a marker write + 2 frames, [0] reads", struct.unpack("<f", g.p.read(arr + 6 * 0x30, 4))[0])
            print(hex(ecx), "calls", n, "in hero at", hit, "skin", hex(skin), "bones", nb, "arr", hex(arr))
    finally:
        g.close()

if __name__ == "__main__":
    main()
