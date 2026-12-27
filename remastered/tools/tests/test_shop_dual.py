"""Automated headless test: the laptop shop's "[2x]" box (c47menu dual_buy.rs, feature dual_pistols; owner 2026-12-25:
"fix it so the 2x doesn't clip through shop text").  Needs a TEST build with dual_pistols = yes (the second copies).

Part 1, the page (one game per screen shape, SHAPES): real menu route to the briefing laptop's Equipment page, then the
drawn rectangle of EVERY text and button on it (c47menu_shop_rects: place, drawn width and alignment read from the live
objects). At the top of the list, scrolled down, with every pistol ticked, every 2x on, and with no money left:
  - no "[2x]" and no "[FILL]" touches any other text or button; each box is on its row's line and before its "-" button
  - every pistol row that can be ticked has one box (while its checkbox shows), no other row has any
  - with C47_DUAL_OLDX=1 (the place up to playtest 043) the same check must FAIL on wide_hud (the owner's layout): --old, MUTATE. If it
    passes there, the page's shift is NOT what put the boxes on the names, and the cause is still open
Part 2 (--money), real clicks at the 853x480 layout, C1_2: tick, 2x on / off, untick, 2x on an unticked row, too little
money (both ways), the ammo picked for the row kept, [FILL] with a pair; the money right to the credit each time. Then the
mission: two of the pair and one of the single gun, loaded; Tab dual wield = one in each hand; F5 / F9 keeps both; F11
twice (restart) and the laptop's power button: the pair again; and "giveall" on top.
Pictures: test-results/shop_dual/<shape>_<state>.png.   options: --shape NAME, --old, --money, --level C1_4
exit 0 = pass"""
import os, re, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import headless

RUN_ALONE = True
MUTATE = [("env", "C47_DUAL_OLDX", "1"), ("ini", "c47menu", "Menu", "DualBuy", "0")]
OUT = os.path.join(TOOLS, "test-results", "shop_dual")
ASSETS = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins")
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
PASSED = os.path.join(OUT, "passed.txt")
def asi_hash():
    import hashlib
    return hashlib.sha1(open(os.path.join(ASSETS, "c47menu.asi"), "rb").read()).hexdigest()
LEVEL = arg("--level", "C1_2")
# name -> (window, widescreen fix, c47hud's scaling). wide_hud = the owner's layout: 853x480 units, like 2560x1440
SHAPES = {"stock": ("640x480", False, False), "4x3": ("1024x768", False, True), "wide_hud": ("1280x720", True, True),
          "wide": ("1280x720", True, False), "16x10": ("1280x800", True, True), "21x9": ("1680x720", True, True)}
BITS = {0x01: "Hardballer", 0x80: "Silverballer", 0x20: "Silverballer SD", 0x04: "Beretta 92", 0x40: "Beretta 92 SD",
        0x02: "Desert Eagle", 0x10: "Derringer"}

def rects(g, asi):
    """Every shown text (kind 1), button (2), [2x] (3) and [FILL] (4) of the page, in 640x480 page units."""
    buf = g.remote.alloc(bytes(36 * 400)); n = min(g.plugin_call(asi, "c47menu_shop_rects", (buf, 400)), 400)
    out = []
    raw = g.p.read(buf, 36 * n) if n else b""
    for i in range(n):
        o, k, x0, y0, x1, y1, v, par, al = struct.unpack_from("<2I4f3I", raw, 36 * i)
        t = "%#x" % v
        if k != 2:
            try: t = g.p.read(v, 80).split(b"\0")[0].decode("latin-1") if v else ""
            except OSError: t = "?"
        # a row's text is not placed by its top (+0xb3 has no 0xf0 bits): no height is read then; drawn 6..12 below y (pictures)
        if k != 2 and not al & 0xf0: y0d, y1 = y0 + 5, y0 + 13
        else: y0d = y0
        out.append(dict(o=o, kind=k, x0=x0, y0=y0, x1=x1, y1=y1, top=y0d, text=t, cmd=v, par=par, align=al))
    return out

def clashes(rs):
    """[(ours, other)]: one of our texts and another shown thing share more than half a unit across and a quarter of a
    line in height (line boxes of neighbouring rows are taller than the letters, so they touch by a unit or two)."""
    out = []
    for a in (r for r in rs if r["kind"] >= 3):
        for b in rs:
            if b is a or (b["kind"] >= 3 and b["o"] < a["o"]) or (b["kind"] != 2 and not b["text"].strip()): continue
            if b["x1"] - b["x0"] > 250: continue                    # a page-wide text field or button, not a label
            w = min(a["x1"], b["x1"]) - max(a["x0"], b["x0"]); h = min(a["y1"], b["y1"]) - max(a["top"], b["top"])
            if w > 0.5 and h > 0.25 * min(a["y1"] - a["top"], b["y1"] - b["top"]): out.append((a, b))
    return out

def count_of(rs, box):
    """The ammo count on a box's line (right of it, same parent), None = the box is on no row's line."""
    return min((r for r in rs if r["kind"] == 1 and r["par"] == box["par"] and r["x0"] > box["x1"] and abs(r["y0"] - box["y0"]) < 0.6), key=lambda r: r["x0"], default=None)

def ink(img, layout, r):
    """The rows a text is DRAWN on (top, bottom), page units, from the picture: r's columns, 12 units above to 24 below its y;
    the run of bright rows (letters on the plain or the lit row) nearest the row's '-' button r["cy"]. None = nothing bright."""
    import numpy as np
    W, H = img.size; kx, ky = W / layout[0], H / layout[1]; ox, oy = (layout[0] - 640) / 2, (layout[1] - 480) / 2
    a = np.asarray(img.convert("RGB")).astype(float)[..., 1]
    y0 = int((r["cy"] - 14 + oy) * ky); y1 = int((r["cy"] + 14 + oy) * ky)
    a = a[y0:y1, int((r["x0"] + ox) * kx):int((r["x1"] + ox) * kx)]
    on = ((a - np.percentile(a, 25, axis=1, keepdims=True)) > 40).sum(axis=1) >= 3     # (brighter than their row: also on the lit band)
    runs = []; start = None
    for i, v in enumerate(list(on) + [False] * 3):                 # a gap of one or two rows does not end a letter
        if v: start = i if start is None else start; last = i
        elif start is not None and i - last > max(1, ky): runs.append((start, last + 1)); start = None
    runs = [((s + y0) / ky - oy, (e + y0) / ky - oy) for s, e in runs if (e - s) / ky >= 4]
    return min(runs, key=lambda q: abs((q[0] + q[1]) / 2 - r["cy"])) if runs else None

class Shop:
    def __init__(self, shape, old=False, dual=1, cmds=()):
        res, wide, hud = SHAPES[shape]
        self.dir = os.path.join(OUT, "plug_" + shape + ("_old" if old else "")); os.makedirs(self.dir, exist_ok=True); os.makedirs(OUT, exist_ok=True)
        for f in ["c47menu.asi"] + ["c47hud.asi"] * hud: shutil.copy2(os.path.join(ASSETS, f), self.dir)
        with open(os.path.join(self.dir, "c47menu.ini"), "w") as f:
            f.write("[Menu]\nAmmoFill=1\nDualBuy=%d\nShopSilverballers=1\n[Saves]\nEnabled=1\n" % dual)
        if hud:
            with open(os.path.join(self.dir, "c47hud.ini"), "w") as f: f.write("[HUD]\nScale=auto\n")
        self.asi = os.path.join(self.dir, "c47menu.asi")
        os.environ.pop("C47_WIDE", None)
        fix = []
        if wide:                                                      # the widescreen fix with THIS shape's size: its ini decides, not res (until
            os.environ["C47_WIDE"] = "1"                              # 12-26 every wide shape here was drawn at the ini's 1280x720)
            src = os.path.join(os.path.dirname(TOOLS), "mod", "setup", "scripts"); shutil.copy2(os.path.join(src, "h1w.asi"), self.dir)
            t = open(os.path.join(src, "h47.ini"), encoding="latin-1").read(); w, h = res.split("x")
            t = re.sub(r"(?m)^Width *=.*$", "Width = " + w, re.sub(r"(?m)^Height *=.*$", "Height = " + h, t))
            with open(os.path.join(self.dir, "h47.ini"), "w", encoding="latin-1") as f: f.write(t)
            fix = [os.path.join(self.dir, "h1w.asi")]
        # (never cleared here: mutate.py sets it from outside)
        if old: os.environ["C47_DUAL_OLDX"] = "1"
        self.g = headless.Game(None, lock=True, timeout=180, own_profile=True, res=res, cmds=list(cmds),
                               plugins=fix + [os.path.join(self.dir, f) for f in (["c47hud.asi"] if hud else [])] + [self.asi])
        self.checks = []; self.shape = tuple(int(v) for v in res.split("x"))
    def call(self, name, *a): return self.g.plugin_call(self.asi, name, a)
    def ok(self, what, good, info=""):
        self.checks.append(bool(good)); print("%-4s %s%s" % ("ok" if good else "FAIL", what, "   " + str(info) if info != "" else ""), flush=True)
    def to_page(self):
        g = self.g; g.capture_log(); g.menu_start_level(LEVEL)
        for _ in range(8):
            if rects(g, self.asi): break                             # the Equipment page is up
            g.press("enter"); g.advance(1.5)
        g.advance(1.0)
        si = g.sysinterface(); self.layout = struct.unpack("<2i", g.p.read(si + 0x19, 8))
        print("layout %dx%d units, drawn %s" % (self.layout + (g._render_size(),)))
        r = g._render_size(); self.ok("drawn in this shape", r and abs(r[0] / r[1] - self.shape[0] / self.shape[1]) < 0.02, "%s of %s" % (r, self.shape))
    def row(self, bit):
        v = self.call("c47menu_dual_row", bit); v = v - (1 << 32) if v >> 31 else v
        return dict(listed=v & 1, ticked=bool(v & 2), can=bool(v & 4), box=bool(v & 8), price=v >> 4)
    def bits(self): return self.call("c47menu_dual_bits") & 0xffff
    def money(self, v=-1): return self.call("c47menu_shop_money", v & 0xffffffff)
    def at(self, x, y): self.g.menu_click(x, y); self.g.advance(0.4)
    def click_box(self, bit):
        p = self.call("c47menu_dual_box", bit); assert p, "no 2x box shown for %s" % BITS[bit]
        self.at(p & 0xffff, p >> 16)
    def buttons(self, bit):
        """(checkbox, "-", "+", count text) of a pistol's row, from the drawn page."""
        rs = rects(self.g, self.asi)
        c = next(r for r in rs if r["kind"] == 2 and r["cmd"] == 0x11020000 | bit); cy = (c["y0"] + c["y1"]) / 2
        line = sorted((r for r in rs if r["kind"] == 2 and r["par"] == c["par"] and abs((r["y0"] + r["y1"]) / 2 - cy) < 5 and r["x0"] > c["x0"] + 300), key=lambda r: r["x0"])
        # the count: the number between the two buttons on this row's line (texts and buttons of a row share their y to a unit or two)
        n = min((r for r in rs if r["kind"] == 1 and r["par"] == c["par"] and r["text"].strip("x ").isdigit()
                 and line[0]["x1"] - 2 < (r["x0"] + r["x1"]) / 2 < line[1]["x0"]), key=lambda r: abs(r["y0"] - line[0]["y0"]))
        return c, line[0], line[1], n
    def mid(self, r): self.at((r["x0"] + r["x1"]) / 2, (r["y0"] + r["y1"]) / 2)
    def tick(self, bit): self.mid(self.buttons(bit)[0])
    def rounds(self, bit): return int(self.buttons(bit)[3]["text"].strip("x ") or 0)

def page(shape, old=False):
    s = Shop(shape, old); g = s.g
    try:
        s.to_page()
        money = s.money(100000)
        img = [None]
        def look(state):
            g.menu_point(320, 440); g.advance(0.3); img[0] = g.shot(os.path.join(OUT, "%s%s_%s.png" % (shape, "_old" if old else "", state)))
            rs = rects(g, s.asi); bad = clashes(rs)
            for a, b in bad[:6]: print("     %r (%.0f..%.0f, y %.0f) on %r (%.0f..%.0f)" % (a["text"], a["x0"], a["x1"], a["y0"], b["text"], b["x0"], b["x1"]))
            boxes = [r for r in rs if r["kind"] == 3]; fill = [r for r in rs if r["kind"] == 4]
            s.ok("%s, %s: nothing of ours on another text" % (shape, state), not bad, "%d boxes, %d [FILL], %d texts" % (len(boxes), len(fill), sum(r["kind"] == 1 for r in rs)))
            s.ok("%s, %s: every box on its row's line, before the '-'" % (shape, state), all(count_of(rs, b) for b in boxes))
            rows = []
            for b in boxes:                                          # the picture: the same drawn line as the row's count
                m = min((r for r in rs if r["kind"] == 2 and r["par"] == b["par"] and 0 < r["x0"] - b["x1"] < 20), key=lambda r: abs(r["y0"] - b["y0"]), default=None)
                n = count_of(rs, b); cy = (m["y0"] + m["y1"]) / 2 if m else 0
                if not m or not n or not 126 < cy < 325: continue    # (cut at the list's edge)
                i, j = ink(img[0], s.layout, dict(b, cy=cy)), ink(img[0], s.layout, dict(n, cy=cy))
                rows.append((i, j, cy, i is not None and j is not None and abs(sum(i) - sum(j)) / 2 < 1.6 and max(abs(sum(i) / 2 - cy), abs(sum(j) / 2 - cy)) < 3))
            s.ok("%s, %s: drawn on the row's line (picture)" % (shape, state), rows and all(r[3] for r in rows),
                 ["2x %s count %s '-' %.0f" % tuple([None if v is None else "%.0f-%.0f" % v for v in r[:2]] + [r[2]]) for r in rows])
            shown = [b for b in BITS if any(r["kind"] == 2 and r["cmd"] == 0x11020000 | b for r in rs)]
            s.ok("%s, %s: one box per pistol, none elsewhere" % (shape, state), len(boxes) == len(shown), [BITS[b] for b in shown])
            return rs
        rs = look("top")
        s.ok("%s: there are pistols here" % shape, any(r["kind"] == 3 for r in rs))
        head = next((r for r in rs if r["kind"] == 1 and r["text"].strip().lower().startswith("ammo") and r["y0"] < 118), None)
        f = next((r for r in rs if r["kind"] == 4), None)
        i, j = (ink(img[0], s.layout, dict(r, cy=head["y0"] + 11)) for r in (head, f)) if head and f else (None, None)   # (drawn line)
        s.ok("%s: [FILL] right beside its heading" % shape, i and j and 0 <= f["x0"] - head["x1"] < 40 and abs(sum(i) - sum(j)) / 2 < 2,
             (head and (round(head["x0"]), round(head["x1"]), i), f and (round(f["x0"]), j)))
        can = [b for b in BITS if s.row(b)["can"]]
        for b in can:
            if not s.call("c47menu_dual_box", b): continue
            p = [s.row(b)["price"]]
            for _ in range(3): s.click_box(b); p.append(s.row(b)["price"])      # on, off, on
            s.ok("%s: %s's box clicked on / off / on: the price doubles and comes back" % (shape, BITS[b]), p == [p[0], 2 * p[0], p[0], 2 * p[0]], p)
        s.ok("%s: a click on each drawn box turns it on" % shape, s.bits() and all(s.bits() & b for b in can if s.call("c47menu_dual_box", b)), "%#x" % s.bits())
        look("all_on"); s.money(0); look("no_money")
        for _ in range(3): g.press("pagedown"); g.step(4); g.advance(0.3)
        look("scrolled")
        for b in can:                                                # (C1_2's list fits; --level C4_1's moves) the box is clicked where it is drawn now
            if s.call("c47menu_dual_box", b): p = s.row(b)["price"]; s.click_box(b); s.ok("%s, scrolled: %s's box clicked off" % (shape, BITS[b]), s.row(b)["price"] == p // 2)
        for _ in range(3): g.press("pageup"); g.step(4); g.advance(0.3)
        look("back_up")
        s.money(money)
    finally: g.close()
    return s.checks

def items(g):
    sys.path.insert(0, os.path.join(TOOLS, "scratch"))
    from item_msg_probe import inv
    return inv(g)

MENU = {0x01: "GunHardBaller", 0x04: "GunBeretta92", 0x40: "GunBeretta92Silenced", 0x02: "GunDeserteagle", 0x10: "GunDerringer"}
MODEL = {0x01: "hardballer", 0x04: "beretta92", 0x40: "beretta92silenced", 0x02: "deserteagle", 0x10: "derringer"}

def take_both(g, first):
    """The owner's dual wield: hold Tab in the item menu and click the pistol and its second copy (<item>2). The two
    hands' meshes (right, left), None = no pair in the menu."""
    import test_quick_items as Q
    from test_dual_quickkeys import hands
    g.press("pagedown"); g.step(3); rows = [n for _, n in Q.menu(g)[1]]
    flat = lambda n: n.lower().replace("_", "")
    pair = [next((n for n in rows if flat(n) == flat(first) + e), None) for e in ("", "2")]
    if None in pair: print("  item menu: %s" % rows); return None
    g.press("holster"); Q.settle(g, 1.0); g.key_down("map"); g.step(3)
    for n in pair: Q.to_row(g, n); Q.click(g); Q.settle(g, 0.4)
    g.key_up("map"); g.step(3); Q.settle(g, 1.5)
    return hands(g, g.hero())

def money():
    import test_checkpoint as tc, test_quick_items as Q, test_saves_all_levels as al
    from test_quick_restart import f10 as f11
    s = Shop("wide_hud", cmds=["god 1", "invisible 1"]); g = s.g
    try:
        s.to_page()
        can = [b for b in BITS if s.row(b)["can"] and s.call("c47menu_dual_box", b)]
        s.ok("three pistols to try", len(can) >= 3, [BITS[b] for b in can]); P, Q1, R = can[:3]
        for b in BITS:                                                # start clean: what the profile remembered goes back
            if s.row(b)["ticked"]: s.tick(b)
        own = s.money()                                               # the profile's own money, no pistol bought: what a restart counts from
        s.money(50000); M = 50000; p = s.row(P)["price"]
        def state(what, spent, ticked, two):
            r = s.row(P); m = s.money()
            s.ok(what, m == M - spent and r["ticked"] == ticked and bool(s.bits() & P) == two and r["price"] == p * (2 if two else 1),
                 "money %+d, ticked %s, 2x %s, price %d" % (m - M, r["ticked"], bool(s.bits() & P), r["price"]))
        s.tick(P); state("tick: one gun paid", p, True, False)
        # (the game gives a new tick its first rounds free or not: read, not assumed)
        s.click_box(P); state("2x on a ticked gun: the second one paid", 2 * p, True, True)
        s.click_box(P); state("2x off: one back, the gun stays", p, True, False)
        s.click_box(P); s.tick(P); state("untick a pair: both back", 0, False, False)
        s.click_box(P); state("2x on an unticked gun: ticked, both paid", 2 * p, True, True)
        n0 = s.rounds(P)
        for _ in range(3): s.mid(s.buttons(P)[2])
        n1 = s.rounds(P); a = M - 2 * p - s.money()
        s.ok("rounds bought", n1 > n0 and a > 0, "%d -> %d for %d" % (n0, n1, a))
        s.click_box(P); state("2x off keeps the rounds", p + a, True, False); s.ok("  same count", s.rounds(P) == n1, s.rounds(P))
        s.click_box(P); state("2x on keeps the rounds", 2 * p + a, True, True); s.ok("  same count", s.rounds(P) == n1, s.rounds(P))
        s.tick(P); state("untick: guns and rounds back", 0, False, False)
        M = p + p // 2; s.money(M)
        s.click_box(P); state("one and a half gun's money: 2x refused", 0, False, False)
        s.tick(P); state("  one gun can be had", p, True, False)
        n = s.rounds(P); s.click_box(P); state("  2x refused, the gun stays", p, True, False); s.ok("  same count", s.rounds(P) == n)
        g.shot(os.path.join(OUT, "money_refused.png"))
        s.tick(P); M = 50000; s.money(M)
        q1, r1 = s.row(Q1)["price"], s.row(R)["price"]             # the mission: P and R as pairs, Q1's 2x on and off again
        s.click_box(P); s.click_box(Q1); s.click_box(Q1); s.click_box(R); want = 2 * p + q1 + 2 * r1
        s.ok("two pairs and a 2x on / off: five guns paid", M - s.money() == want, "%d of %d" % (M - s.money(), want)); f = s.call("c47menu_ammo_label"); s.at(f & 0xffff, f >> 16); g.advance(1.5)
        n = s.rounds(P); s.ok("[FILL] with a pair", n > n1 and s.bits() & P and s.row(P)["price"] == 2 * p, "%d rounds" % n)
        g.menu_point(320, 440); g.shot(os.path.join(OUT, "money_bought.png"))
        left = s.money(); print("paid %d" % (M - left))
        while rects(g, s.asi): g.press("enter"); g.advance(3)
        g.advance(8); g._hero = 0
        base = lambda n: n.lower().replace("_", "")
        def pair(tag):
            for _ in range(60):                                       # the intro first; Esc skips it
                g._hero = 0
                try: g.hero(); break
                except RuntimeError: g.press("esc"); tc.run(g, 1.0)
            tc.run(g, 1.0); it = items(g); names = [base(m) for _, m in it if m != "?"]
            guns = {n: names.count(n) for n in names if n in MODEL.values()}
            clips = [(m, g.p.u32(w + 0xed)) for w, m in it if base(m) in guns]
            s.ok("%s: two, one, two, all loaded" % tag, guns == {MODEL[P]: 2, MODEL[Q1]: 1, MODEL[R]: 2} and all(c > 0 for _, c in clips), clips)
            return sorted(names)
        two = pair("mission"); s.ok("mission: the plugin handed two over", s.call("c47menu_dual_buy") >> 24 == 2)
        def wield(tag, bit=P):
            h = take_both(g, MENU[bit]); s.ok("%s: one %s in each hand" % (tag, BITS[bit]), h and base(h[0]) == base(h[1]) == MODEL[bit], h)
            g.shot(os.path.join(OUT, "hands_%s_%x.png" % (tag.replace(" ", "_"), bit)))
        wield("mission"); wield("mission", R)
        if LEVEL == "C1_2": tc.wait_limo(g)                           # F5 is refused until the passengers left the car
        s.call("c47menu_sv_set_difficulty", 0)                        # (the menu route starts on Professional: no saves)
        g.press("f5"); tc.run(g, 1.5); loads0 = (s.call("c47menu_sv_dbg") >> 8) & 0xff; g.take_log(); g.press("f9"); tc.run(g, 1.5)
        s.ok("the save loads", al.wait_load(g, s.call, loads0, LEVEL, True, [0])); s.ok("a load: the same items", pair("after a load") == two); wield("after a load")
        g.take_log(); seen = []; f11(g); g.advance(1.0); f11(g)
        for _ in range(480):
            g.advance(0.25); time.sleep(0.1); seen += [l.strip() for l in g.take_log() if "cene" in l]
            if any(x.endswith(LEVEL + "_Laptop") for x in seen[-2:]): break
        g.advance(3.0); s.ok("restart -> the laptop", bool(seen), seen[-1:]); m1 = s.money(); print("  the profile's money %d, the pistols and rounds %d, left at the restarted laptop %d; 2x bits %#x" % (own, M - left, m1, s.bits()))
        s.ok("restart: bought again once, not twice", m1 == own - (M - left) and s.bits() == P | R, m1 - own + M - left)
        g.press("esc"); g.advance(8); s.ok("a restart: the same items", pair("after a restart") == two); wield("after a restart", R)
        g.cmd("giveall"); g.advance(2); s.ok("giveall on top: alive", g.alive() and len(items(g)) > 3)
    finally: g.close()
    return s.checks

def main():
    bad = [a for i, a in enumerate(sys.argv[1:], 1) if a not in ("--old", "--money", "--shape", "--level") and sys.argv[i - 1] not in ("--shape", "--level")]
    if bad: sys.exit("unknown option %s (nothing started)" % " ".join(bad))
    old = "--old" in sys.argv
    checks = money() if "--money" in sys.argv else []
    if "--money" not in sys.argv:
        for shape in ([arg("--shape", "")] if "--shape" in sys.argv else SHAPES): checks += page(shape, old)
        if "--shape" not in sys.argv and not old: checks += money()
    ok = bool(checks) and all(checks)
    if len(sys.argv) == 1:                                            # the whole test: what tools/re/clip_dual_buy.py waits for
        with open(PASSED, "w") as f: f.write(asi_hash() if ok else "failed")
    print("%d checks, %d failed\n%s" % (len(checks), len(checks) - sum(checks), "PASS" if ok else "FAIL")); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
