"""Automated headless test: the mission rating in the Esc pause menu, clear of its text, and none on the laptop the
mission starts with (owner, playtest 017; c47menu rating.rs rt_mini_hub, pause_diff.rs pd_hub_up).

C1_2 started the real way (c47menu with Rating=1):
1. the briefing laptop the mission starts with: no rating panel drawn (c47menu_rating_get(12) stays put);
2. in the mission, Esc (the Options hub): the rating block is drawn (the counter grows), its box lies inside the page,
   right of the hub's buttons, over none of the hub's shown buttons / texts (StateMainMenu), and the screenshot has
   dark text pixels in it.
Screenshot: tools/test-results/pause_rating.png.   exit 0 = pass
"""
import os, sys, struct, shutil
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import gfx_common as G

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Menu", "Rating", "0"), ("ini", "c47menu", "Menu", "PauseDifficulty", "0")]    # no rating / no hub (rating.rs:305 pd_hub_up)
OUT = os.path.join(TOOLS, "test-results")
PLUG = os.path.join(OUT, "pause_rating_plugin")
PREF = 0x0fcc0000

def main():
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(os.path.join(G.PLUGINS, "c47menu.asi"), os.path.join(PLUG, "c47menu.asi"))
    open(os.path.join(PLUG, "c47menu.ini"), "w").write("[Menu]\nRating=1\nRatingCircle=1\n")
    asi = os.path.join(PLUG, "c47menu.asi")
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, text=True, plugins=[asi])
    res = {}
    try:
        p = g.p
        frames = lambda: g.plugin_call(asi, "c47menu_rating_get", (12,))
        g.menu_start_level("C1_2")                           # waits for its briefing laptop
        f0 = frames(); g.advance(2.0); f1 = frames()
        print("briefing laptop: rating frames %d -> %d" % (f0, f1))
        res["no rating on the start laptop"] = f1 == f0
        g.menu_click(503, 413); g.advance(10)                # start the mission
        g.press("esc"); g.advance(2.0)
        a0 = frames(); g.advance(1.0); a1 = frames()
        img = g.shot(os.path.join(OUT, "pause_rating.png"))
        buf = g.remote.alloc(b"\0" * 16)
        g.plugin_call(asi, "c47menu_rating_hub_box", (buf,))
        box = struct.unpack("<4f", p.read(buf, 16))
        print("hub: rating frames %d -> %d, box %s" % (a0, a1, [round(v) for v in box]))
        res["rating drawn in the hub"] = a1 > a0 and box[2] > box[0]
        # the hub's own buttons and texts (absolute page boxes)
        dlc = p.modules()["hitmandlc.dlc"]; R = lambda v: v - dlc + PREF
        objs = [v for v in struct.unpack("<%dI" % 0x40000, p.read(p.u32(g._sysmem() + 0xd), 0x40000 * 4)) if v and v != 0xffffffff]
        def name(o):
            try: return p.read(p.u32(o + 0x34), 24).split(b"\0")[0]
            except OSError: return b""
        cands = [o for o in objs if name(o) == b"StateMainMenu"]
        win = next((o for o in cands if p.u32(o + 0x3c) & 0x100000), 0) or (cands[-1] if cands else 0)
        over = []
        for o in objs:
            try:
                if R(p.u32(o)) not in (0x0feb8be8, 0x0feb4b48) or not p.u32(o + 0x3c) & 0x100000: continue
                q, ox, oy, hops = o, 0.0, 0.0, 0
                while q and q != win and hops < 6:
                    x, y = struct.unpack("<2f", p.read(q + 8, 8)); ox += x; oy += y; q = p.u32(q + 0x44); hops += 1
                if q != win: continue
                hx, hy = struct.unpack("<2f", p.read(o + 0x20, 8))
                b = (ox, oy, ox + 2 * hx, oy + 2 * hy)
                if b[0] < box[2] and box[0] < b[2] and b[1] < box[3] and box[1] < b[3]: over.append((name(o), [round(v) for v in b]))
            except OSError: pass
        a = np.asarray(img.convert("L"), dtype=int)
        (X0, Y0), (X1, Y1) = g.menu_px(box[0], box[1], img.size), g.menu_px(box[2], box[3], img.size)
        dark = int((a[Y0:Y1, X0:X1] < 140).sum())
        print("hub window %s; the box over hub objects: %s; dark pixels %d" % ("found" if win else "MISSING", over, dark))
        res["inside, clear of the hub text"] = bool(win) and 0 <= box[0] and box[2] <= 640 and box[3] <= 440 and not over
        res["drawn"] = dark > 300
        res["alive"] = g.alive()
    finally:
        g.close()
    for k, v in res.items(): print("%-32s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(res) and all(res.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
