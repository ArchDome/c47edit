"""C47 foot placement probe (movement-020 item 2, owner playtest 020 F12 001-008): put 47 on each of the owner's
standing spots in C1_4 and read how the engine placed his feet.

Engine (HitmanDlc, read in the decompile): 47's feet are IK link objects, hero+0x2ea9 (left) / +0x2ead (right),
ground +0x2eb9. FUN_0fdeea00 each frame: a foot whose floor is 1..85 cm above it is PLANTED (link+0x100 bit 8, attached
to the world at its floor point); a foot more than 120 cm (horizontal) from 47, or higher than 50 cm under his origin,
is UNPLANTED and put back beside the body: x = +-0.5 * hero+0x2e75 (double), y = -hero+0x2e65, z = 0 (no forward offset).
47 is placed with his own vfunc 0x190 (read matrix + position) / 0x5a0 (place, = 0xfde1b10: 400 cm floor ray).

    python tools/re/foot_probe.py [--spots 1,2,5] [--secs 2] [--shots]     # lockstep, muted, C1_4, both plugins
Prints per spot: link flags, foot / toe heights (model space, cm), foot spread along / across 47, the fields
0x2e65 / 0x2e6d / 0x2e75; --shots: tools/test-results/foot_probe/spot_NNN.png.
"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, HERE)
import headless

PL = os.path.join(C47, "mod", "assets", "plugins")
OUT = os.path.join(TOOLS, "test-results", "foot_probe")
# owner's F12 playtest 020 (C1_4): spot -> (pos, yaw deg); 005 = the good case
SPOTS = {1: ((-192.9, 14.0, 103.0), -7.5), 2: ((-190.6, -6.0, 75.3), -7.5), 3: ((-979.4, 44.0, 359.3), -5.4),
         5: ((-992.5, 54.0, 419.2), -49.1), 6: ((-557.5, 14.0, 318.6), 177.2), 8: ((-1634.7, 14.0, -399.7), -7.7)}
BONES = {"Pelvis": 2, "LFoot": 23, "LToe": 24, "RFoot": 27, "RToe": 28, "LThigh": 21, "RThigh": 25, "LCalf": 22, "RCalf": 26}

def place(g, h, pos, yaw):
    m = g.remote.alloc(bytes(52)); q = g.remote.alloc(bytes(16))
    P = lambda v: struct.pack("<I", v)
    get = (b"\x68" + P(q) + b"\x68" + P(m) + b"\xb9" + P(h) + b"\x8b\x01\xff\x90" + P(0x190) + b"\xc2\x04\x00")
    g.game_thread_call(g.remote.alloc(get), 0); g.step(1)
    mm = list(struct.unpack("<13f", g.p.read(m, 52)))
    cur = math.atan2(mm[2], mm[0]); d = math.radians(yaw) - cur
    c, s = math.cos(d), math.sin(d)
    for r in range(3):
        x, z = mm[3 * r], mm[3 * r + 2]
        mm[3 * r], mm[3 * r + 2] = x * c - z * s, x * s + z * c
    g.p.write(m, struct.pack("<13f", *mm)); g.p.write(q, struct.pack("<3f", *pos))
    put = (b"\x68" + P(q) + b"\x68" + P(m) + b"\xb9" + P(h) + b"\x8b\x01\xff\x90" + P(0x5a0) + b"\xc2\x04\x00")
    g.game_thread_call(g.remote.alloc(put), 0); g.step(1)

def read(g, h):
    skin = g.p.u32(h + 0x1f6); arr = g.p.u32(skin + 0x18)
    b = {n: struct.unpack("<3f", g.p.read(arr + k * 0x30, 12)) for n, k in BONES.items()}
    lk = [g.p.u32(g.p.u32(h + o) + 0x100) for o in (0x2ea9, 0x2ead)]
    f = [struct.unpack("<d", g.p.read(h + o, 8))[0] for o in (0x2e65, 0x2e6d, 0x2e75)]
    return b, lk, f, g.hero_pos(), g.hero_yaw(), g.p.u32(h + 0x3034)

def main():
    spots = [int(x) for x in sys.argv[sys.argv.index("--spots") + 1].split(",")] if "--spots" in sys.argv else sorted(SPOTS)
    secs = float(sys.argv[sys.argv.index("--secs") + 1]) if "--secs" in sys.argv else 2.0
    shots = "--shots" in sys.argv
    os.makedirs(OUT, exist_ok=True)
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1"], timeout=120,
                      plugins=[os.path.join(PL, "c47turn.asi"), os.path.join(PL, "c47menu.asi")])
    try:
        g.advance(2); h = g.hero()
        if "--walk" in sys.argv:
            # walk-and-stop: from a spot, turned by DYAW, walk W for n frames, stop, wait 1.5 s, measure
            # (the owner's poses came from stopping at an edge, not from being placed there)
            runs = [(2, 90), (2, -90), (5, 0), (3, 0)]
            for k, dyaw in runs:
                pos, yaw = SPOTS[k]
                for n in range(4, 40, 3):
                    place(g, h, pos, yaw + dyaw); g.advance(1.0)
                    g.key_down("forward"); g.step(n); g.key_up("forward"); g.advance(1.5)
                    b, lk, f, p, y, st = read(g, h)
                    dl = [b["LFoot"][i] - b["RFoot"][i] for i in range(3)]
                    lift = max(b["LToe"][1], b["RToe"][1]) - min(b["LToe"][1], b["RToe"][1])
                    print("spot %03d %+4d deg, W %2d frames: links L %x R %x  toe height gap %5.1f  feet L-R x %5.1f z %5.1f  "
                          "foot y L %6.1f R %6.1f  at (%.0f %.0f %.0f)" % (
                          k, dyaw, n, lk[0] & 0x2f, lk[1] & 0x2f, lift, dl[0], dl[2], b["LFoot"][1], b["RFoot"][1], *p))
                    if shots and lift > 5: g.shot(os.path.join(OUT, "walk_%03d_%+d_%02d.png" % (k, dyaw, n)))
            return
        for k in spots:
            pos, yaw = SPOTS[k]
            place(g, h, pos, yaw); g.advance(secs)
            b, lk, f, p, y, st = read(g, h)
            # model space: x across (+ = 47's left?), y up, z along - spread in model space
            dl = [b["LFoot"][i] - b["RFoot"][i] for i in range(3)]
            print("spot %03d: placed at (%.1f %.1f %.1f) yaw %.1f (asked %.1f %.1f %.1f / %.1f) state %08x" % (k, *p, y, *pos, yaw, st))
            print("   links L %03x R %03x (8 = planted, 0x20 / 0x28 seen by 0xfdeea00); 2e65 %.1f 2e6d %.1f 2e75 %.1f" % (lk[0] & 0xfff, lk[1] & 0xfff, *f))
            print("   feet y L %.1f R %.1f (diff %.1f), toes y L %.1f R %.1f; L-R foot x %.1f z %.1f" % (
                b["LFoot"][1], b["RFoot"][1], dl[1], b["LToe"][1], b["RToe"][1], dl[0], dl[2]))
            print("   thigh->foot L (%.1f %.1f %.1f)  R (%.1f %.1f %.1f)" % tuple(
                [b["LFoot"][i] - b["LThigh"][i] for i in range(3)] + [b["RFoot"][i] - b["RThigh"][i] for i in range(3)]))
            if shots: g.shot(os.path.join(OUT, "spot_%03d.png" % k))
    finally:
        g.close()

if __name__ == "__main__":
    main()
