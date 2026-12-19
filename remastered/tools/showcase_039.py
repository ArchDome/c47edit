"""Playtest 039 showcase: short GIFs / screenshots of the new features, made by real headless games (muted, lockstep),
for the owner to judge at a glance. Output (git-ignored game imagery): tools/test-results/showcase_039/ (+ index.html,
written by hand from these).

python tools/showcase_039.py <feature> [<feature> ...]
  features: pole tree arrows crouch options overlay dual bino cheat suit
Each feature runs its own game(s) and writes <feature>_*.gif / .png into the output folder. Before every game launch it
waits until no Hitman process is running (shared machine). Never run with --help: an unknown name is simply ignored.
"""
import math, os, shutil, struct, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(HERE)
for p in (os.path.join(HERE, "re"), HERE, os.path.join(HERE, "tests")): sys.path.insert(0, p)
import headless
from PIL import Image, ImageDraw, ImageFont
from capture_gif import save_gif
from test_suspicion import place              # (c,0,s),(0,1,0),(s,0,-c): the game's mirrored matrices, 47 upright

OUT = os.path.join(HERE, "test-results", "showcase_039")
ASI = os.path.join(C47, "mod", "assets", "plugins", "c47menu.asi")
WIDTH = 480
try: FONT = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 14)
except Exception: FONT = ImageFont.load_default()


def gate():
    """No game launch while any Hitman process runs (another helper's test, or the owner's playtest)."""
    n = 0
    while True:
        out = subprocess.run(["tasklist"], capture_output=True, text=True).stdout.lower()
        if "hitman" not in out: return
        if n % 3 == 0: print("  waiting for another Hitman process to end ...", flush=True)
        n += 1; time.sleep(20)


def Game(*a, **k):
    gate()
    return headless.Game(*a, **k)


def plug(tag, ini):
    """c47menu.asi in a private folder with its own ini (+ FieldOfView=125, the playtest look); returns the asi path."""
    d = os.path.join(OUT, "plug_" + tag); os.makedirs(d, exist_ok=True)
    shutil.copy2(ASI, os.path.join(d, "c47menu.asi"))
    base = "FieldOfView=125\nLiveStats=0\nLiveTimer=0\nRatingScreen=0\n"
    if "[Menu]" in ini: ini = ini.replace("[Menu]\n", "[Menu]\n" + base, 1)
    else: ini = "[Menu]\n" + base + ini
    open(os.path.join(d, "c47menu.ini"), "w").write(ini)
    return os.path.join(d, "c47menu.asi")


def sym(g, asi, name):
    k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
    return g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(name.encode() + b"\0")))


def keep_keys(g, keys):
    for kk in keys:
        vk, sc = headless.Game.KEYS[kk]
        headless.u32.PostMessageW(g.hwnd, 0x0100, vk, 1 | (sc << 16) | (1 << 30))


class Rec:
    """Frames of a lockstep game: step(n) runs n frames and keeps every `every`th with the caption drawn on it."""
    def __init__(self, g, every=2, crop=None):
        self.g = g; self.every = every; self.frames = []; self.n = 0; self.cap = ""; self.sub = ""; self.crop = crop; self.on = True; self.width = WIDTH

    def grab(self, name=None):
        im = self.g.shot().convert("RGB")
        if self.crop: im = im.crop(self.crop)
        im = im.resize((self.width, round(im.height * self.width / im.width)), Image.LANCZOS)
        d = ImageDraw.Draw(im)
        for i, (txt, col) in enumerate(((self.cap, (255, 255, 0)), (self.sub, (255, 255, 255)))):
            if not txt: continue
            y = im.height - 22 * (2 - i) - 2 if self.sub else im.height - 22
            d.rectangle((0, y, im.width, y + 20), fill=(0, 0, 0)); d.text((4, y + 2), txt, fill=col, font=FONT)
        if name: im.save(os.path.join(OUT, name)); print("  wrote", name)
        return im

    def step(self, n=1, keys=()):
        for _ in range(n):
            self.g.step(1); self.n += 1
            if keys and self.n % 3 == 0: keep_keys(self.g, keys)
            if self.on and self.n % self.every == 0: self.frames.append(self.grab())

    def secs(self, s, keys=()): self.step(max(1, round(s * 30)), keys)

    def save(self, name, colors=64):
        os.makedirs(OUT, exist_ok=True)
        if not self.frames: print("  NO FRAMES for", name); return
        save_gif(self.frames, os.path.join(OUT, name), 30 // self.every, colors=colors)


def still(g, name, cap=""):
    r = Rec(g); r.cap = cap; return r.grab(name)


# ---------------------------------------------------------------- 1. guard collision: a pole in C1_4
def pole(on):
    import test_npc_collision as N
    path, rel = headless.cached_level("C1_HongKong", N.build_zun, key=("npc_col_zun", N.state_text()),
                                      depends=[os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), os.path.join(HERE, "tests", "test_npc_collision.py")])
    asi = plug("pole%d" % on, "[Npc]\nCollide=%d\nFarCm=1000000\n" % on)
    g = Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1"], plugins=[asi])
    try:
        g.capture_log(); g.advance(0.3)
        zun = min(g.characters(), key=lambda c: math.dist(g.char_pos(c), N.ZUN_HQ))
        r = Rec(g); r.on = False
        phase = None; t0 = g.time(); done = False; worst = 1e9; spot = None; allc = []
        while g.time() - t0 < 200 and not done:
            r.step(1)
            for l in g.take_log():
                if "RRPH" in l:
                    phase = l.split("RRPH", 1)[1].strip()
                    print("  phase", phase, "t %.0f" % (g.time() - t0))
                    if phase.startswith("A"):                         # 47 south of the pole row, looking along +z at it
                        if not os.environ.get('NOPLACE'): place(g, (-900.0, N.FLOOR_Y + 20.0, N.ROW_Z - float(os.environ.get('BACK', '330'))), 90.0); g.advance(0.5)
                    r.on = phase.startswith("B") and not os.environ.get("NOSHOT")                      # B: pathfinder off, RUNS west through the three poles
                    if phase.startswith("C"): done = True
            if phase and phase.startswith("B"):
                p = g.char_pos(zun); c, nm = N.clearance(p); worst = min(worst, c); allc.append((round(g.time()-t0,1), round(c), tuple(round(v) for v in p)))
                if r.on: r.cap = "Guard runs west along the pole row   Npc Collide = %s" % ("ON" if on else "OFF")
                if r.on: r.sub = "guard centre to nearest pole surface: %4.0f cm%s" % (c, "  (INSIDE the pole)" if c <= 0 else "")
        print("  closest to a pole surface: %.0f cm" % worst); print("  inside samples:", [a for a in allc if a[1] <= 0][:8])
        r.save("pole_%s.gif" % ("on" if on else "off"))
        return worst
    finally:
        g.close()
        if os.path.exists(path): os.remove(path)


# ---------------------------------------------------------------- features that need more set-up come below
FEATURES = {"pole": lambda: [pole(0), pole(1)]}


# ---------------------------------------------------------------- 5. dual pistols: the double reload, camera in front
def dual(single=False, yaw=180.0, scale=2.0, tag=None):
    import test_quick_items as Q, test_dual_quickkeys as D
    from pe_util import Bin
    u32 = headless.u32
    tag = tag or ("single" if single else "dual")
    asi = plug("dual_" + tag, "[Menu]\nDualReloadBoth=1\n")
    turn = os.path.join(OUT, "plug_dual_" + tag, "c47turn.asi"); shutil.copy2(os.path.join(os.path.dirname(ASI), "c47turn.asi"), turn)
    g = Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[turn, asi])
    sub = os.path.join(OUT, "dual_reload"); os.makedirs(sub, exist_ok=True)
    try:
        g.advance(1.5)
        hero = g.hero(); vt = g.p.u32(hero)
        call = lambda vf, *a: g.remote.call(g.p.u32(vt + vf), a, this=hero)
        clip = lambda it: struct.unpack_from("<i", g.p.read(it, 0x100), 0xed)[0]
        def to(want):
            for _ in range(40):
                g.press("pagedown"); g.step(3)
                try: got = Q.bar_row(g)[1]
                except Exception: got = None
                if got and got.lower().replace("_", "") == want.lower().replace("_", ""): return True
            return False
        to("SubUzi"); Q.click(g); g.advance(0.8)
        g.press("holster"); Q.settle(g, 1.0)
        if single:
            g.press("2"); Q.settle(g, 2.0); Q.click(g); g.advance(1.5)
        else:
            g.key_down("map"); g.step(3)
            for _ in range(2): g.press("2"); Q.settle(g, 2.0); Q.click(g); g.advance(0.4)
            g.key_up("map"); g.step(3); g.advance(1.5)
        R, L = call(0x78c), call(0x788)
        print("hands", D.hands(g, hero), "R %#x L %#x" % (R, L))
        c = (240 << 16) | 320
        for _ in range(3):
            u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(1.0)
        cb = Bin(turn); cam = g.p.modules()["c47turn.asi"] - cb.base + cb.exports["c47turn_cam_test"]
        u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(2)
        g.p.write(cam, struct.pack("<f", yaw)); g.p.write(cam + 8, struct.pack("<f", scale)); g.step(5); g.advance(1.0)
        if not any(a.startswith('pitch=') for a in sys.argv): sys.argv.append('pitch=1000')
        pitch = [int(a[6:]) for a in sys.argv if a.startswith("pitch=")]
        for a in sys.argv:
            if a.startswith("press="): g.press(a[6:]); g.advance(1.0)
        if pitch: g.turn(0, pitch[0]); g.advance(1.0)
        if any(a == "stillonly" for a in sys.argv):
            still(g, "dual_reload/cam_try_yaw%d_scale%s_pitch%s.png" % (yaw, scale, pitch)); return
        rec = Rec(g, every=2, crop=(150, 190, 490, 480)); rec.width = 640; rec.on = False
        rd = lambda: (clip(R), clip(L) if L and L != R else -1)
        meta = []
        def tick(n):
            for _ in range(n):
                rec.step(1); a, b = rd(); t = (rec.n - t0) / 30.0
                rec.cap = "%s reload   t=%.1f s" % ("single gun" if single else "dual pistols", t)
                rec.sub = "clip right %d   left %s" % (a, b if b >= 0 else "-")
                if rec.n % 2 == 0: pass
        t0 = rec.n; rec.on = True; tick(15)
        g.press("reload"); t0 = rec.n - 5
        rec.frames.clear(); meta.clear()
        # frames are grabbed inside step(): keep the clip values per frame by wrapping grab
        orig = rec.grab
        def grab2(name=None):
            a, b = rd(); rec.cap = "%s reload   t=%.1f s" % ("single gun" if single else "dual pistols", (rec.n - t0) / 30.0)
            rec.sub = "clip right %d   left %s" % (a, b if b >= 0 else "-"); meta.append((rec.n - t0, a, b)); return orig(name)
        rec.grab = grab2
        end_n = None
        for k in range(30 * 9):
            rec.step(1)
            a, b = rd()
            if end_n is None and a == max(a, 1) and k > 20 and (b == -1 or b >= 1):
                pass
        # trim: from the press to 0.7 s after the last clip change
        ch = [i for i in range(1, len(meta)) if meta[i][1:] != meta[i - 1][1:]]
        last = ch[-1] if ch else len(meta) - 1
        n = min(len(rec.frames), last + 12); rec.frames = rec.frames[:n]; meta = meta[:n]
        print("clip changes at frames", ch, "of", len(meta))
        rec.save("dual_reload/reload_%s.gif" % tag)
        picks = [round(i * (n - 1) / 7) for i in range(8)]
        for j, i in enumerate(picks):
            rec.frames[i].save(os.path.join(sub, "%s_f%d_t%04.1fs_R%d-L%d.png" % (tag, j + 1, meta[i][0] / 30.0, meta[i][1], meta[i][2])))
        print("saved", len(picks), "frames")
    finally:
        g.close()

FEATURES["dualcam"] = lambda: dual(False, yaw=float(os.environ.get("CY","180")), scale=float(os.environ.get("CS","1.5")))
FEATURES["dual"] = lambda: dual(False)
FEATURES["single"] = lambda: dual(True)


# ---------------------------------------------------------------- 2. detection arrows (C1_4, the needle case of test_suspicion)
def arrows(on):
    import test_suspicion as S
    path, rel = headless.private_level("C1_HongKong")
    shutil.copy2(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), path)
    asi = plug("arrows%d" % on, "[Menu]\nSuspicion=1\nDifficulty=1\nDifficultyFromProfile=0\nDetectionArrows=%d\n" % on)
    g = Game(rel.replace("\\", "/"), cmds=["god 1"], lock=True, plugins=[asi])
    try:
        sus = sym(g, asi, "c47menu_sus"); met = sym(g, asi, "c47menu_meter")
        g.advance(3.0)
        r = Rec(g, every=2); r.on = False
        place(g, S.SPOT, 0.0); g.advance(1.0); r.on = True
        for deg, side in ((0.0, "ahead"), (90.0, "to the right"), (180.0, "behind"), (270.0, "to the left")):
            place(g, S.SPOT, deg)
            for _ in range(45):
                r.step(1)
                m = struct.unpack("<8i", g.p.read(met, 32))
                r.cap = "DetectionArrows = %s   47 faces %d deg" % ("ON" if on else "OFF", deg)
                r.sub = "meter fill %d%%  arrows drawn: %d" % (m[2] // 10, m[6])
        r.save("arrows_%s.gif" % ("on" if on else "off"))
    finally:
        g.close()
        if os.path.exists(path): os.remove(path)


# ---------------------------------------------------------------- 3. crouch toggle (C1_2 crouch-ported level)
def crouch():
    import test_crouch as C
    from anm_crouch_port import CONTRACTS
    if not os.path.exists(CONTRACTS): print("  no Contracts install: crouch cannot be shown"); return
    path, rel = headless.cached_level("C1_HongKong", C.build, key=("crouch", 1),
        depends=[os.path.join(headless.GAME, "C1_HongKong", "C1_2.zip"), os.path.join(HERE, "anm_crouch_port.py")])
    asi = plug("crouch", "[Menu]\nCrouchToggle=1\n")
    g = Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1"], plugins=[asi])
    try:
        g.advance(2); g.press("esc"); g.advance(1)
        on = lambda: (g.plugin_call(asi, "c47menu_crouch") >> 24) & 1
        r = Rec(g, every=2)
        def lab(t): r.cap = "Crouch key = Toggle   " + t; r.sub = "crouching: %s" % ("YES" if on() else "no")
        def tap():
            g.key_down("ctrl"); r.step(4); g.key_up("ctrl")
        lab("standing"); r.secs(1.0)
        lab("tap Ctrl once"); tap(); lab("released Ctrl: still crouched"); r.secs(1.2)
        for _ in range(75):
            r.step(1, keys=("forward",)); lab("walking crouched (W held, Ctrl NOT held)")
            if _ == 0: g.key_down("forward")
        g.key_up("forward"); r.secs(0.4)
        lab("tap Ctrl again"); tap(); lab("stands up"); r.secs(1.5)
        r.save("crouch_toggle.gif")
    finally:
        g.close()


# ---------------------------------------------------------------- 4. debug overlay Ctrl+Shift+F12 (C1_2)
def overlay():
    import test_playtest_debug as P
    headless.Game.KEYS["f12"] = (0x7B, 0x58)
    os.makedirs(P.PLUG, exist_ok=True); shutil.copy2(P.ASI, os.path.join(P.PLUG, "c47menu.asi"))
    open(os.path.join(P.PLUG, "c47menu.ini"), "w").write("[Menu]\nPlaytestDebug=1\nFieldOfView=125\n")
    g = Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[P.PLUG_ASI])
    try:
        g.advance(2); g.press("esc"); g.advance(1.5)
        still(g, "overlay_0_normal.png", "normal view (overlay off)")
        g.key_down("ctrl"); g.step(3); g.press("f12"); g.step(3); g.key_up("ctrl"); P.settle(g, 1.5)
        still(g, "overlay_1_ctrl_f12_only.png", "after Ctrl+F12 alone: nothing changes")
        g.key_down("ctrl"); g.key_down("run"); g.step(3); g.press("f12"); g.step(3); g.key_up("run"); g.key_up("ctrl"); P.settle(g, 1.5)
        still(g, "overlay_2_ctrl_shift_f12.png", "after Ctrl+Shift+F12: debug overlay")
    finally:
        g.close()


# ---------------------------------------------------------------- 6. binoculars distance readout (C1_2)
def bino():
    import test_scope_zoom as Z
    from pe_util import Bin
    asi = plug("bino", "[Menu]\nBinoDistance=1\n")
    g = Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[asi])
    try:
        g.advance(2)
        b = Bin(ASI); va = g.p.modules()["c47menu.asi"] + b.exports["c47menu_bino_dist"] - b.base
        rd = lambda: struct.unpack("<fI", g.p.read(va, 8))[0]
        g.press("binoculars"); g.advance(1.5)
        r = Rec(g, every=2)
        def lab(t): r.cap = "Binoculars " + t; r.sub = "plugin's measured distance: %.1f m" % (rd() / 100.0)
        for _ in range(30): r.step(1); lab("up, standing")
        g.key_down("forward")
        for _ in range(90): r.step(1, keys=("forward",)); lab("up, walking forward")
        g.key_up("forward")
        for _ in range(20): r.step(1); lab("up, stopped")
        r.save("bino_distance.gif")
        still(g, "bino_distance.png", "binoculars: distance readout")
    finally:
        g.close()


# ---------------------------------------------------------------- 7. cheat "need a medic" (real menu route, wall clock)
def cheat():
    import ctypes
    import test_checkpoint as tc
    for c in "abcdefghijklmnopqrstuvwxyz":
        headless.Game.KEYS.setdefault("key_" + c, (ord(c.upper()), ctypes.windll.user32.MapVirtualKeyW(ord(c.upper()), 0)))
    asi = plug("cheat", "[Cheats]\nEnabled=1\n")
    g = Game(None, lock=True, timeout=180, own_profile=True, plugins=[asi])
    try:
        tc.to_mission(g); tc.run(g, 2.0)
        r = Rec(g, every=3)
        def run(secs, cap, sub=""):
            end = time.time() + secs
            while time.time() < end:
                hp, ar = struct.unpack("<ii", g.p.read(h + 0x3024, 8)); r.cap = cap; r.sub = "health %d   armour %d" % (hp, ar); r.step(1); time.sleep(0.02)
        h = g.hero()
        g.p.write(h + 0x3024, struct.pack("<i", 40)); g.p.write(h + 0x3028, struct.pack("<i", 10)); g.p.write(h + 0x302c, struct.pack("<i", 100))
        run(1.5, "Cheats on: health and armour are low")
        g.press("esc"); run(1.0, "pause menu: typing the cheat")
        for c in "need a medic":
            if c != " ": g.press("key_" + c)
            run(0.1, "typing: need a medic")
        run(1.5, "cheat typed: toast and refill")
        g.press("esc"); run(2.0, "back in the game: health and armour full")
        r.save("cheat_needamedic.gif")
    finally:
        g.close()


# ---------------------------------------------------------------- 9. C5_1 own suit near guards: suspicion stays empty
def suit():
    import test_suspicion_c5_suit as T
    asi = T.plugin_dir()
    open(os.path.join(os.path.dirname(asi), "c47menu.ini"), "a").write("[Menu]\nFieldOfView=125\n")
    ch = [d for d in os.listdir(headless.GAME) if d.startswith("C5_") and os.path.exists(os.path.join(headless.GAME, d, "C5_1.zip"))][0]
    path, rel = headless.private_level(ch)
    shutil.copy2(os.path.join(headless.GAME, ch, "C5_1.zip"), path)
    g = Game(rel.replace("\\", "/"), cmds=["god 1"], lock=True, plugins=[asi])
    try:
        sus = sym(g, asi, "c47menu_sus"); met = sym(g, asi, "c47menu_meter")
        rd = lambda a, n, f: struct.unpack("<%d%s" % (n, f), g.p.read(a, 4 * n))
        name = lambda t: g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60)
        g.advance(3.0); g.press("esc"); g.advance(3.0); g._hero = 0          # skip the gate intro (as capture_detection_gifs)
        guards = [t for t in g.characters() if name(t).startswith(("SP_", "Police")) and name(t) != "Hero"]
        found = None
        for t in guards:
            gp = g.char_pos(t)
            for k in range(4):
                a = k * math.pi / 2
                pos = (gp[0] + 150 * math.cos(a), gp[1], gp[2] + 150 * math.sin(a))
                n0 = rd(sus, 16, "I")[0]; place(g, pos, math.degrees(a) + 180.0); g.advance(1.5)
                if rd(sus, 16, "I")[0] > n0: found = (t, pos, math.degrees(a) + 180.0); break
            if found: break
        if not found: print("  no guard saw 47: C5_1 suit cannot be shown"); return
        t, pos, deg = found
        r = Rec(g, every=2); top = 0
        def lab(what):
            nonlocal top
            s = rd(sus, 16, "I"); top = max(top, s[4])
            r.cap = "C5_1, 47 in his own suit, %s" % what
            r.sub = "suspicion fill %.1f%%   (guard has seen him %d times)" % (s[4] / 10.0, s[0])
        for _ in range(60): r.step(1); lab("standing 1.5 m from a guard")
        ca, sa = math.cos(math.radians(deg + 90)), math.sin(math.radians(deg + 90))
        for i in range(120):                                  # running: 47 sweeps +-2 m across the guard's view at 3.6 m/s
            d = -200 + (i * 12) % 400 if (i // 33) % 2 == 0 else 200 - (i * 12) % 400
            place(g, (pos[0] + d * ca, pos[1], pos[2] + d * sa), deg + (0 if (i // 33) % 2 == 0 else 180)); r.step(1); lab("running past him")
        print("  top suspicion fill x1000 during the clip: %d" % top)
        r.save("suit_c5_1.gif")
    finally:
        g.close()
        if os.path.exists(path):
            try: os.remove(path)
            except OSError: pass


FEATURES.update({"arrows": lambda: [arrows(1), arrows(0)], "crouch": crouch, "overlay": overlay, "bino": bino, "cheat": cheat, "suit": suit})


# ---------------------------------------------------------------- 3b. Options page row "Crouch key" (main menu route)
def options():
    import gfx_common as G
    d = os.path.join(OUT, "plug_options"); os.makedirs(d, exist_ok=True)
    for n in ("c47menu.asi", "c47hud.asi", "c47gfx.asi", "c47turn.asi"): shutil.copy2(os.path.join(G.PLUGINS, n), os.path.join(d, n))
    for n, t in (("c47menu.ini", "[Menu]\nCrouchToggle=0\n[Controller]\nEnabled=1\n"), ("c47hud.ini", "[HUD]\nScale=auto\n"),
                 ("c47gfx.ini", "[Post]\nBloom=0\n"), ("c47turn.ini", "[Turn]\nSteadyHead=1\n")):
        open(os.path.join(d, n), "w").write(t)
    asi = os.path.join(d, "c47menu.asi")
    g = Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, text=True,
             plugins=[asi] + [os.path.join(d, n) for n in ("c47hud.asi", "c47gfx.asi", "c47turn.asi")])
    try:
        opt = lambda: g.plugin_call(asi, "c47menu_options")
        G.boot(g)
        for _ in range(3):
            g.menu_click(*G.OPTIONS); g.advance(1.5); g.menu_click(*G.KEYS if hasattr(G, "KEYS") else (207, 250)); g.advance(1.5)
            if G.wait_opt(opt, 3): break
            g.press("esc"); g.advance(1.0); g.press("esc"); g.advance(1.0)
        page = lambda: g.plugin_call(asi, "c47menu_page")
        for _ in range(4):
            g.advance(1.0); g.menu_click(540, 96 + 26 + 19 * 11 + 9); g.advance(1.5)
            if page() & 0xf == 2: break
        print('  mod page open:', page() & 0xf == 2)
        still(g, "options_page_before.png", "Options > Mouse & Keyboard > More settings (Crouch key = Hold)")
        x = int(os.environ.get("OX", "450")); y = int(os.environ.get("OY", "300"))
        g.menu_click(x, y); g.advance(0.8)
        still(g, "options_page_after.png", "after clicking at (%d, %d)" % (x, y))
        print("crouch toggle ini now:", [l for l in open(os.path.join(d, "c47menu.ini")) if "Crouch" in l])
    finally:
        g.close()


FEATURES["options"] = options


def main():
    os.makedirs(OUT, exist_ok=True)
    for name in [a for a in sys.argv[1:] if a in FEATURES]:
        print("== %s" % name, flush=True); t = time.time(); FEATURES[name](); print("== %s done (%.0f s)" % (name, time.time() - t), flush=True)


if __name__ == "__main__":
    main()
