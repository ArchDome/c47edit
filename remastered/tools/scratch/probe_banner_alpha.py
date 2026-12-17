"""Scratch (a2-022, playtest 022 item 5): the C1_4 restaurant's hanging banners show the far side's letters through.
47 at the F12 004 spot (pos -883.7, 54.6, 412.2, yaw -136.8) in C1_4 of the a2-buymenu TEST install; screens with
the stock textures and with the playtest's replacement folder (read-only: TextureCache=0 so nothing is written
there). The install's c47gfx.ini is restored after. Screens -> test-results/banner_<variant>.png

python scratch/probe_banner_alpha.py [variant ...]    variants: stock, hd (default both)
"""
import os, sys, math, struct, shutil, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "tests"))
os.environ.setdefault("C47_GAME", r"J:\GameDev\C47-wt\a2-buymenu\build\Hitman Codename 47 TEST")
import headless
import test_checkpoint as tc

OUT = os.path.join(TOOLS, "test-results"); os.makedirs(OUT, exist_ok=True)
HD = r"J:\GameDev\C47\playtests\022 2026-12-10 Fast loads disarm badass rating\scripts\textures"
POS, YAW = (-883.7, 54.6, 412.2), -136.8
PT_INI = os.path.join(os.path.dirname(HD), "c47gfx.ini")
if "--005" in sys.argv: YAW = -179.7; sys.argv.remove("--005")
if "--010" in sys.argv: POS, YAW = (-190.1, -6.0, -175.3), -177.7; sys.argv.remove("--010")
if "--006" in sys.argv: YAW = -145.2; sys.argv.remove("--006")
if "--002" in sys.argv: POS, YAW = (-760.1, 114.0, 841.9), -86.3; sys.argv.remove("--002")
TAG = "_010" if POS[0] == -190.1 else "_002" if POS[0] == -760.1 else ("_006" if YAW == -145.2 else "")
TAG += os.environ.get("TAG", "")
if os.environ.get("POSYAW"):                           # x,y,z,yaw override
    _v = [float(t) for t in os.environ["POSYAW"].split(",")]; POS, YAW = tuple(_v[:3]), _v[3]

def set_ini(path, sect, kv):
    lines = open(path, encoding="latin-1").read().splitlines(); out = []; cur = None
    for l in lines:
        s = l.strip()
        if s.startswith("["): cur = s[1:-1]
        k = s.split("=", 1)[0] if "=" in s and not s.startswith(";") else None
        if cur == sect and k in kv: out.append("%s=%s" % (k, kv[k])); continue
        out.append(l)
    open(path, "w", encoding="latin-1", newline="\r\n").write("\n".join(out) + "\n")

def run(variant):
    ini = os.path.join(headless.GAME, "scripts", "c47gfx.ini")
    keep = open(ini, "rb").read()
    try:
        if variant.startswith("pt"):                      # the playtest's whole c47gfx.ini (its textures read-only, no cache)
            shutil.copy2(PT_INI, ini); set_ini(ini, "Render", {"TextureFolder": HD, "TextureCache": "0"})
            for kv in variant.split("-")[1:]:              # pt-MSAA=0-BetterDepth=0 ...
                k, v = kv.split("="); set_ini(ini, "Render", {k: v}); set_ini(ini, "Post", {k: v}); set_ini(ini, "Window", {k: v})
                if k == "AlphaDepth": open(ini, "a").write("")
        elif variant == "hd": set_ini(ini, "Render", {"TextureReplace": "1", "TextureFolder": HD, "TextureCache": "0"})
        else: set_ini(ini, "Render", {"TextureReplace": "0"})
        asi = os.path.join(headless.GAME, "scripts", "c47gfx.asi")
        early = os.environ.get("EARLY") == "1"
        asi_keep = open(asi, "rb").read()
        if early and os.environ.get("PROBE_ASI"):           # MSAA needs the loader's start (pixel format): the build goes into scripts/
            shutil.copy2(os.environ["PROBE_ASI"], asi)
        elif os.environ.get("PROBE_ASI"):                     # a built DLL reads the ini next to itself: copy both to a temp dir
            pd = os.path.join(OUT, "probe_plugin"); os.makedirs(pd, exist_ok=True)
            asi = os.path.join(pd, "c47gfx.asi"); shutil.copy2(os.environ["PROBE_ASI"], asi); shutil.copy2(ini, os.path.join(pd, "c47gfx.ini"))
        if early:                                            # the install's ASI loader: c47gfx + every scripts/ plugin (h1w too)
            sys.path.insert(0, os.path.join(TOOLS, "tests")); from gfx_common import start_early
            g = start_early("C1_HongKong/C1_4.zip", "GFX", False, lock=True, timeout=200, cmds=["god 1", "invisible 1"])
        else:
            g = headless.Game("C1_HongKong/C1_4.zip", lock=True, timeout=200, cmds=["god 1", "invisible 1"],
                              plugins=[asi])   # muted: no ASI loader, inject
        try:
            tc.run(g, 3.0)
            h = g.hero(); c, s = math.cos(math.radians(YAW)), math.sin(math.radians(YAW))
            bm = g.remote.alloc(struct.pack("<9f", c, 0, s, 0, 1, 0, -s, 0, c) + bytes(16))
            bp = g.remote.alloc(struct.pack("<3f", *POS) + bytes(4))
            g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (bm, bp), this=h)
            tc.run(g, float(os.environ.get("SETTLE", "2.5")))
            print(variant, "hero at", [round(v, 1) for v in g.hero_pos()], "yaw", round(g.obj_yaw(h), 1))
            for k in range(int(os.environ.get("SHOTS", "1")) - 1):
                g.shot(os.path.join(OUT, "banner%s_%s_t%d.png" % (TAG, variant, k)))
                st = float(os.environ.get("YAWSTEP", "0"))
                if st:                                       # turn 47 a little between shots (the camera follows)
                    a = math.radians(YAW + st * (k + 1)); c2, s2 = math.cos(a), math.sin(a)
                    g.p.write(bm, struct.pack("<9f", c2, 0, s2, 0, 1, 0, -s2, 0, c2))
                    g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (bm, bp), this=h)
                tc.run(g, float(os.environ.get("GAP", "0.7")))
            g.shot(os.path.join(OUT, "banner%s_%s.png" % (TAG, variant)))
            asi = "GFX" if early else next((h for h in g.plugin_handles if "c47gfx" in os.path.basename(h).lower()), None)
            try:
                print("  rast 904 status %#x  908 zw polys %d  909 zw %d  post mask %#x" % tuple([g.plugin_call(asi, "c47gfx_rast", (i,)) for i in (904, 908, 909)] + [g.plugin_call(asi, "c47gfx_post_count", (0,))]))
                print("  a2c polys %d  a2c %d  ms_live %d" % tuple(g.plugin_call(asi, "c47gfx_rast", (i,)) for i in (920, 921, 922)))
            except KeyError as e: print("  (stats: export not found:", e, ")")
        finally: g.close()
    finally:
        open(ini, "wb").write(keep)
        if os.environ.get("EARLY") == "1": open(os.path.join(headless.GAME, "scripts", "c47gfx.asi"), "wb").write(asi_keep)

if __name__ == "__main__":
    for v in (sys.argv[1:] or ["stock", "hd"]): run(v)
