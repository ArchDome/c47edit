"""Scratch (suspicion meter, first live check): test_escort's set-up (47 in C1_4's VIP corridor NoGo box next to
RedDragonMember_sf_vip_Corr01Elevator). Lockstep; prints c47menu_sus every 0.25 s for 6 s and when the trespass
warning (HUD key C1_4/Info/RRTrespass) appears.
usage: python sus_probe.py on|stock [Difficulty]"""
import os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, place_near_guard
ON = sys.argv[1] == "on"; DIFF = sys.argv[2] if len(sys.argv) > 2 else "1"
GUARD, BOX = "RedDragonMember_sf_vip_Corr01Elevator", "NoGoVipArea2"
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
plugins = []
if ON:
    d = os.path.join(TOOLS, "test-results", "sus_probe"); os.makedirs(d, exist_ok=True)
    shutil.copy2(ASI, d)
    with open(os.path.join(d, "c47menu.ini"), "w") as f: f.write("[Menu]\nSuspicion=1\nDifficulty=%s\n" % DIFF)
    plugins = [os.path.join(d, "c47menu.asi")]
SPOT = [float(v) for v in os.environ.get("SPOT", "-2165,214,2782").split(",")]   # test_escort's spot (spot_probe.py)
path, rel = headless.private_level("C1_HongKong")
import shutil as _sh; _sh.copy2(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), path)
def place(g, pos):
    h = g.hero(); m = g.p.read(h + 0x8c4, 36)
    g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (g.remote.alloc(m + bytes(16)), g.remote.alloc(struct.pack("<3f", *pos) + bytes(4))), this=h)
try:
    g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], lock=True, text=True, plugins=plugins)
    try:
        hud = []
        sym = None
        if ON:
            k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
            sym = g.remote.call(k, (g.plugin_handles[plugins[0]], g.remote.alloc(b"c47menu_sus\0")))
        g.advance(3.0); g.take_text(); place(g, SPOT)
        t0 = g.time(); warned = None
        for i in range(int(float(os.environ.get('SECS', '12')) / 0.25)):
            g.advance(0.25)
            hud.extend(k.rsplit("/", 1)[-1] for _, k, _ in g.take_text() if "/Info/RR" in k)
            if warned is None and any("RRTrespass" in str(h) for h in hud): warned = g.time() - t0
            if sym and i % 2 == 1:
                v = struct.unpack("<16I", g.p.read(sym, 64))
                print("t %.2f calls %d held %d pass0 %d passfull %d top %.3f rate %.3f dist %d ang %d zone %d n %d disg %d act %d hook %d" % (
                    g.time() - t0, v[0], v[1], v[2], v[3], v[4] / 1000, v[7] / 1000, v[8], v[9], v[10], v[11], v[12], v[13], v[14]))
        print("trespass warning at", warned, "s; last HUD:", hud[-4:] if hud else None)
    finally:
        g.close()
finally:
    if os.path.exists(path): os.remove(path)
