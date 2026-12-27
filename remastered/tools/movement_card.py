"""Test card 1: movement vs Hitman: Contracts (tasks/REVIEW_PLAN.md). One page, one row per movement state:
Contracts in game | the mod in game | skeleton overlay (Contracts clip vs what the mod draws) | numbers | verdict.

python tools/movement_card.py contracts [state ...]   film Hitman: Contracts (hidden desktop, scripted input, 30 fps cap)
python tools/movement_card.py mod [state ...]         film the mod (headless lockstep 30 fps, 1280x960, 3 camera views,
                                                      full-size PNG stills at the key moments)
python tools/movement_card.py skeleton [state ...]    capture what the mod draws (capture_bvh), export the clips (anm_bvh),
                                                      stick-figure overlays + numbers (walk_gifs)
python tools/movement_card.py page                    write index.html from what the three steps left
  --out DIR   default: the MAIN checkout's tools/test-results/cards/movement/ (git-ignored: game imagery, Contracts
              footage; never commit or upload any of it)

Every game runs off-screen: the mod through tools/re/headless.py (hidden test desktop, muted, mouse posted to the game
window only), Contracts through tools/re/hc_repl.start (hidden desktop "HCTests", hcinput's scripted input: the game
never reads the real keyboard / mouse, ClipCursor / SetCursorPos are stubs; job object = only that process ends).
Both wait until no other Hitman game runs (another session's tests). Nothing here changes the game or the mod.
"""
import json, math, os, struct, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "re")); sys.path.insert(0, os.path.join(HERE, "tests"))


def main_checkout():
    try:
        common = subprocess.run(["git", "-C", C47, "rev-parse", "--path-format=absolute", "--git-common-dir"],
                                capture_output=True, text=True, check=True).stdout.strip()
        return os.path.dirname(os.path.normpath(common))
    except Exception:
        return C47


def arg(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d


OUT = arg("--out") or os.path.join(main_checkout(), "tools", "test-results", "cards", "movement")
FPS = 30                     # both games: 30 frames a second (mod lockstep; Contracts frame cap HC_FPS)

# id: (title, mod keys, Space sneak toggled, start turned round, seconds held, Contracts keys, walk_gifs action / capture
#      scenario or None)
# mod keys: headless.Game.KEYS names; Contracts keys: hcinput.DIK names (Sneak = Space and Crouch = Left Ctrl are held there)
STATES = {
    "walk":        ("walk forward (W)", ("forward",), False, False, 2.4, ("w",), "walk"),
    "walk_back":   ("walk back (S)", ("back",), False, True, 2.4, ("s",), "walk_back"),
    "strafe_l":    ("strafe left (A)", ("left",), False, False, 2.4, ("a",), "strafe_l"),
    "strafe_r":    ("strafe right (D)", ("right",), False, False, 2.4, ("d",), "strafe_r"),
    "diag_l":      ("walk forward-left (W+A)", ("forward", "left"), False, False, 2.4, ("w", "a"), "diag_l"),
    "diag_r":      ("walk forward-right (W+D)", ("forward", "right"), False, False, 2.4, ("w", "d"), "diag_r"),
    "run":         ("run (Shift+W)", ("run", "forward"), False, False, 1.6, ("shift", "w"), None),
    "sneak":       ("sneak forward (Space, W)", ("forward",), True, False, 2.4, ("space", "w"), "sneak"),
    "sneak_back":  ("sneak back (Space, S)", ("back",), True, True, 2.4, ("space", "s"), "sneak_back"),
    "sneak_l":     ("sneak left (Space, A)", ("left",), True, False, 2.4, ("space", "a"), "sneak_l"),
    "sneak_r":     ("sneak right (Space, D)", ("right",), True, False, 2.4, ("space", "d"), "sneak_r"),
    "sneak_dl":    ("sneak forward-left (Space, W+A)", ("forward", "left"), True, False, 2.4, ("space", "w", "a"), "sneak_dl"),
    "sneak_dr":    ("sneak forward-right (Space, W+D)", ("forward", "right"), True, False, 2.4, ("space", "w", "d"), "sneak_dr"),
    "crouch":      ("crouch-walk forward (Ctrl, W)", ("ctrl", "forward"), False, False, 4.0, ("ctrl", "w"), "crouch"),
    "crouch_back": ("crouch-walk back (Ctrl, S)", ("ctrl", "back"), False, True, 4.0, ("ctrl", "s"), "crouch_back"),
    "crouch_l":    ("crouch-walk left (Ctrl, A)", ("ctrl", "left"), False, False, 4.0, ("ctrl", "a"), "crouch_l"),
    "crouch_r":    ("crouch-walk right (Ctrl, D)", ("ctrl", "right"), False, False, 4.0, ("ctrl", "d"), "crouch_r"),
    "crouch_dl":   ("crouch-walk forward-left (Ctrl, W+A)", ("ctrl", "forward", "left"), False, False, 4.0, ("ctrl", "w", "a"), "crouch_dl"),
    "crouch_dr":   ("crouch-walk forward-right (Ctrl, W+D)", ("ctrl", "forward", "right"), False, False, 4.0, ("ctrl", "w", "d"), "crouch_dr"),
    "turn":        ("standing turn (mouse)", ("@turn",), False, False, 2.0, ("@turn",), None),
    "crouch_turn": ("crouch turn (Ctrl + mouse)", ("ctrl", "@turn"), False, False, 2.0, ("ctrl", "@turn"), None),
}
PRE, POST = 0.4, 0.6         # seconds filmed standing before the keys go down / after they come up (start and stop)
VIEWS = (("behind", 0.0), ("side", 90.0), ("front", 180.0))   # the mod's camera yaw round 47 (c47turn_cam_test)


def wait_no_hitman(tag):
    """the game-slot gate: no hitman.exe / HitmanContracts.exe of anyone else may run (AGENTS.md)"""
    t0 = time.time(); said = False
    while True:
        out = subprocess.run(["tasklist"], capture_output=True, text=True).stdout.lower()
        if "hitman" not in out: return
        if not said: print("%s: waiting for the other Hitman game(s) to end ..." % tag, flush=True); said = True
        if time.time() - t0 > 3 * 3600: sys.exit("gave up waiting for a free game slot")
        time.sleep(3)


def save_gif(frames, path, fps):
    from PIL import Image
    probe = Image.new("RGB", (frames[0].width, frames[0].height * 4))
    for i in range(4): probe.paste(frames[len(frames) * i // 4], (0, frames[0].height * i))
    pal = probe.quantize(colors=128, method=Image.MEDIANCUT)
    q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
    q[0].save(path, save_all=True, append_images=q[1:], duration=round(1000 / fps), loop=0, optimize=True)
    print("  %s  %d frames  %.1f MB" % (os.path.basename(path), len(frames), os.path.getsize(path) / 1e6), flush=True)


def save_webp(frames, path, fps):
    """animated WebP: the mod's textured streets made 30-50 MB GIFs at 128 colours; WebP keeps the detail at ~1/6 the size"""
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=round(1000 / fps), loop=0, quality=80, method=4)
    print("  %s  %d frames  %.1f MB" % (os.path.basename(path), len(frames), os.path.getsize(path) / 1e6), flush=True)


def label(im, text, size=16):
    from PIL import ImageDraw, ImageFont
    try: f = ImageFont.truetype("arial.ttf", size)
    except OSError: f = ImageFont.load_default()
    d = ImageDraw.Draw(im); w = d.textlength(text, font=f)
    d.rectangle((0, 0, w + 10, size + 8), fill=(0, 0, 0)); d.text((5, 3), text, fill=(255, 255, 0), font=f)
    return im


def jdump(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(obj, open(path, "w"), indent=1)


def jload(path, default=None):
    try: return json.load(open(path))
    except (OSError, ValueError): return default


# ====================================================================================== Hitman: Contracts in game
def contracts(names):
    os.environ.setdefault("HC_GAME", r"J:\GameDev\HC-test2")      # the working copy (HC-test stopped starting, 2026-12-04)
    os.environ.setdefault("HC_FPS", str(FPS))                      # frame cap in the SwapBuffers hook (hclib._fpscap)
    os.environ["HC_MUTE"] = "1"
    import hc_repl, hclib, hcinput
    from mem import Proc
    from PIL import Image
    res = arg("--hcres", "1024x768")         # 1280x960 ended the game at start (2026-12-20)
    W, H = (int(v) for v in res.split("x"))
    scene = arg("--scene", "C01-1/C01-1_MAIN.gms")   # the white dream room at the start: open, plain background
    real_ini = hc_repl.write_ini

    def write_ini(sc, extra=()):                                  # same, at the card's resolution
        real_ini(sc, extra)
        p = os.path.join(hc_repl.GAME, "HitmanContracts.ini")
        txt = open(p, encoding="latin-1").read().replace("Resolution 800x600", "Resolution %dx%d" % (W, H))
        open(p, "w", encoding="latin-1").write(txt)
    hc_repl.write_ini = write_ini

    class HC(hclib.HC):
        def __init__(self, p, game, shots):
            self.p, self.game, self.shots = p, game, shots
            self.R = hclib.inject.Remote(p); self.W, self.H = W, H; self._glcap()

        def grab(self):
            req, cw, chh, cbuf = self.cells; p = self.p
            p.write(cw, hclib.P(self.W)); p.write(chh, hclib.P(self.H)); p.write(cbuf, hclib.P(self.glbuf)); p.write(req, hclib.P(1))
            t0 = time.time()
            while p.u32(req) != 0:
                if time.time() - t0 > 15: raise TimeoutError("no frame drawn")
                time.sleep(0.002)
            return Image.frombuffer("RGBA", (self.W, self.H), p.read(self.glbuf, self.W * self.H * 4), "raw", "BGRA", 0, -1).convert("RGB")

    wait_no_hitman("contracts")
    d = os.path.join(OUT, "contracts"); os.makedirs(d, exist_ok=True)
    desk, job, pi = hc_repl.start(scene)
    p = Proc(pi.dwProcessId); print("Contracts pid", pi.dwProcessId, scene, res, flush=True)
    data = jload(os.path.join(d, "contracts.json"), {})
    try:
        hc = HC(p, hc_repl.GAME, d); IN = hcinput.Input(p, hc_repl.INPUT_MEM)
        if not hc.wait_start(300): raise RuntimeError("the level did not start in 300 s")
        time.sleep(3); print("enabled devices:", hc.enable_devices(), flush=True); time.sleep(2)
        pitch = int(arg("--pitch", "0"))                           # mouse y once: tilt Contracts' follow camera (feet in frame)
        for _ in range(abs(pitch) // 10): IN.mouse(dy=10 if pitch > 0 else -10); time.sleep(0.05)
        time.sleep(0.5)
        hero = hc.hero(); m0 = hc.wmat(hero); pos0 = m0[9:12]
        hc.grab().save(os.path.join(d, "start.png"))
        print("hero %#x at %s, rows %s" % (hero, ["%.0f" % v for v in pos0], ["%.2f" % v for v in m0[:9]]), flush=True)
        for name in names:
            title, _mk, _sn, _fl, secs, keys, _wg = STATES[name]
            hc.teleport(hero, pos0); time.sleep(1.0)
            frames, track = [], []
            t_end = [None]

            def film(dur, tag):
                t1 = time.time()
                while time.time() - t1 < dur:
                    im = hc.grab(); m = hc.wmat(hero)
                    frames.append((im, tag)); track.append((hc.now(), m[9], m[10], m[11], m[0], m[1], m[2], m[6], m[7], m[8], tag))
            if "space" in keys: hc.tap(IN, "space", 0.15, 0.6)  # Sneak is a TOGGLE in Contracts (held Space toggled it every other state)
            film(PRE, "still")
            for k in keys:
                if k not in ("@turn", "space"): IN.down(k)
            t1 = time.time()
            while time.time() - t1 < secs:
                if "@turn" in keys: IN.mouse(dx=12)                  # a steady mouse turn (Contracts' own sensitivity)
                film(0.0001, "keys")
            for k in keys:
                if k not in ("@turn", "space"): IN.up(k)
            film(POST, "stop")
            if "space" in keys: hc.tap(IN, "space", 0.15, 0.6)
            # numbers from the game: speed while the keys were held (after a 0.5 s start), travel vs his facing
            kt = [t for t in track if t[-1] == "keys"]
            a = [t for t in kt if t[0] >= kt[0][0] + 0.5] or kt
            dt = a[-1][0] - a[0][0]; dx, dz = a[-1][1] - a[0][1], a[-1][3] - a[0][3]
            r0 = track[0]
            row = {"title": title, "frames": len(frames), "fps_filmed": len(frames) / (time.time() - t1 + secs + PRE),
                   "speed": math.hypot(dx, dz) / dt if dt > 0 else None, "dx": dx, "dz": dz, "dy": a[-1][2] - a[0][2],
                   "rows0": r0[4:10], "game_s": dt}
            # facing (row 0 / row 2 of the world matrix, horizontal) and the turn over the hold
            def head(t, c): return math.degrees(math.atan2(t[c], t[c + 2]))
            row["turned_deg"] = ((head(track[-1], 4) - head(track[0], 4) + 180) % 360) - 180
            row["travel_vs_row0_deg"] = math.degrees(math.atan2(dz, dx)) - head(r0, 4) if dt > 0 else None
            data[name] = row
            print("%-12s %3d frames  %s cm/s  dx %.0f dz %.0f  turned %.0f" % (name, len(frames),
                  "%.0f" % row["speed"] if row["speed"] else "-", dx, dz, row["turned_deg"]), flush=True)
            n = len(frames); sel = [frames[i] for i in range(0, n, 2)]          # 15 fps GIF
            gif = [label(im.resize((W // 2, H // 2), Image.LANCZOS), "Contracts: %s%s" % (title, "" if tag == "keys" else "  (%s)" % tag), 14)
                   for im, tag in sel]
            save_gif(gif, os.path.join(d, "%s.gif" % name), row["fps_filmed"] / 2)   # real time: Contracts films at ~16-18 fps
            ks = [i for i, (_, tag) in enumerate(frames) if tag == "keys"]
            for j, fr in enumerate((0.35, 0.65)):
                if ks: frames[ks[int(len(ks) * fr)]][0].save(os.path.join(d, "%s_still%d.png" % (name, j + 1)))
            jdump(os.path.join(d, "contracts.json"), data)
    finally:
        hclib.k32.TerminateProcess(hclib.wintypes.HANDLE(pi.hProcess), 0)
        hc_repl.k32.CloseHandle(hclib.wintypes.HANDLE(job))


# ====================================================================================== the mod in game
OPEN_SPOT = None             # (dx, dz) from 47's start in the crouch-ported C1_4: set by --spot or the probe below


def mod(names):
    import headless
    from pe_util import Bin
    from test_fp_jitter import plugin_set
    from test_walk_feet import ported_level
    from capture_bvh import BONES
    from PIL import Image
    res = arg("--res", "1280x960"); W, H = (int(v) for v in res.split("x"))
    spot = tuple(float(v) for v in arg("--spot", "0,300").split(","))   # the street, clear of trees and fences (probe 2026-12-20)
    scale = float(arg("--camscale", "3.2"))   # far enough that the feet are in frame
    wait_no_hitman("mod")
    d = os.path.join(OUT, "mod"); os.makedirs(d, exist_ok=True)
    plugins, tmp = plugin_set(None)
    level = ported_level()
    g = headless.Game(level, lock=True, deterministic=1.0 / FPS, cmds=["god 1", "invisible 1"], plugins=plugins, res=res)
    data = jload(os.path.join(d, "mod.json"), {})
    try:
        g.advance(2); g.press("esc"); g.advance(1)
        cb = Bin(g.plugins[0]); cam = g.p.modules()["c47turn.asi"] - cb.base + cb.exports["c47turn_cam_test"]
        h = g.hero(); m0 = g.p.read(h + 0x8c4, 36); p0 = g.hero_pos()
        headless.u32.PostMessageW(g.hwnd, 0x001C, 1, 0); headless.u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(2)
        r = headless.wintypes.RECT(); headless.u32.GetClientRect(g.hwnd, headless.ctypes.byref(r)); cx, cy = r.right // 2, r.bottom // 2
        start = (p0[0] + spot[0], p0[1] + 10.0, p0[2] + spot[1])

        rows0 = struct.unpack("<9f", m0)
        if "--noturn" not in sys.argv:              # turn 47 90 deg at the start: he then walks ALONG the street (no kerb)
            rows0 = sum(((r[2], r[1], -r[0]) for r in (rows0[0:3], rows0[3:6], rows0[6:9])), ())

        def home(flip):
            m = struct.pack("<9f", *[-v if i % 3 != 1 else v for i, v in enumerate(rows0)] if flip else rows0)
            bm = g.remote.alloc(m + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", *start) + bytes(4))
            g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (bm, bp), this=h); g.step(20)

        def view(yaw):
            g.p.write(cam, struct.pack("<f", yaw)); g.p.write(cam + 8, struct.pack("<f", scale)); g.step(8)

        def pose():
            skin = g.p.u32(h + 0x1f6); arr = g.p.u32(skin + 0x18); n = g.p.u32(skin)
            pz = struct.unpack("<%df" % (12 * n), g.p.read(arr, 0x30 * n))
            return {BONES[b]: (pz[12 * b], pz[12 * b + 1], pz[12 * b + 2]) for b in range(min(n, len(BONES)))}

        if "--probe" in sys.argv:                    # look for an open spot: 47 placed at offsets, a side-view shot each
            for k, off in enumerate([(0, 0), (300, 0), (-300, 0), (0, 300), (0, -300), (600, 0), (-600, 0), (0, 600), (0, -600)]):
                start = (p0[0] + off[0], p0[1] + 10.0, p0[2] + off[1]); home(False); view(90.0); g.advance(0.5)
                label(g.shot(), "offset %d,%d  pos %s" % (off[0], off[1], ["%.0f" % v for v in g.hero_pos()])).save(os.path.join(d, "probe_%d.png" % k))
                print("probe", k, off, g.hero_pos(), flush=True)
            return
        for name in names:
            title, keys, sneak, flip, secs, _hk, _wg = STATES[name]
            panels, rows = [], {}
            # sideways moves cross the street: start them on the far side so the kerb / trees are not reached
            side = (1 if "left" in keys else -1 if "right" in keys else 0) * float(arg("--sidestart", "170"))
            rx, rz = rows0[0], rows0[2]; rl = math.hypot(rx, rz) or 1.0
            start = (p0[0] + spot[0] + side * rx / rl, p0[1] + 10.0, p0[2] + spot[1] + side * rz / rl)
            for vname, yaw in VIEWS:
                home(flip); view(yaw); g.advance(0.4)
                if sneak: g.press("sneak"); g.advance(0.5)
                fr, poses, tags = [], [], []

                def frame(tag):
                    g.step(1); fr.append(g.shot()); poses.append((pose(), g.hero_pos())); tags.append(tag)
                for _ in range(round(PRE * FPS)): frame("still")
                for k in keys:
                    if k != "@turn": g.key_down(k)
                acc = 0.0
                for i in range(round(secs * FPS)):
                    if "@turn" in keys:                  # 90 deg/s, as capture_bvh's "turn" (0.03125 deg a mouse pixel)
                        acc += 90.0 / FPS / 0.03125; px = int(acc); acc -= px
                        headless.u32.PostMessageW(g.hwnd, 0x0200, 0, ((cy & 0xffff) << 16) | ((cx + px) & 0xffff))
                    frame("keys")
                    if i % 3 == 2:
                        for k in keys:
                            if k == "@turn": continue
                            vk, sc = headless.Game.KEYS[k]
                            headless.u32.PostMessageW(g.hwnd, 0x0100, vk, 1 | (sc << 16) | (1 << 30))
                for k in keys:
                    if k != "@turn": g.key_up(k)
                for _ in range(round(POST * FPS)): frame("stop")
                if sneak: g.press("sneak")
                panels.append((vname, fr, tags))
                if vname == "side":                     # stills from the side view: foot plant, mid swing, worst pop
                    rows = stills(name, title, fr, poses, tags, d)
            n = min(len(p[1]) for p in panels); pw = W * 9 // 20; ph = H * 9 // 20; out = []
            for i in range(0, n, 2):                    # 15 fps, 3 panels side by side, each half size
                im = Image.new("RGB", (3 * pw + 4, ph), (0, 0, 0))
                for j, (vname, fr, tags) in enumerate(panels):
                    t = tags[i]
                    im.paste(label(fr[i].resize((pw, ph), Image.LANCZOS), "mod: %s - %s%s" % (title, vname, "" if t == "keys" else " (%s)" % t), 14), (j * (pw + 2), 0))
                out.append(im)
            save_webp(out, os.path.join(d, "%s.webp" % name), FPS / 2)
            data[name] = rows
            jdump(os.path.join(d, "mod.json"), data)
    finally:
        g.close()
        try: os.remove(os.path.join(headless.GAME, level))
        except OSError: pass


def stills(name, title, fr, poses, tags, d):
    """3-4 lossless full-size PNGs + what to look at, and the game-side numbers of this run (side view)"""
    ks = [i for i, t in enumerate(tags) if t == "keys"]
    if not ks: return {}
    body = ks[len(ks) // 4:]                                         # skip the start
    hips = lambda P: P["Bip01"] if "Bip01" in P else P["Pelvis"]
    rel = lambda P, k: [P[k][a] - hips(P)[a] for a in range(3)]
    # worst one-frame ankle step, hips-relative (what walk_gifs.pose_error and test_strafe_pose judge)
    steps = []
    for i in body[1:]:
        a, b = poses[i - 1][0], poses[i][0]
        steps.append((max(math.dist(rel(a, k), rel(b, k)) for k in ("LFoot", "RFoot")), i))
    worst = max(steps) if steps else (0.0, body[0])
    # left foot planted: the lowest left toe; mid swing: the feet furthest apart
    plant = min(body, key=lambda i: poses[i][0]["LToe"][1])
    swing = max(body, key=lambda i: math.dist(poses[i][0]["LFoot"], poses[i][0]["RFoot"]))
    rplant = min(body, key=lambda i: poses[i][0]["RToe"][1])
    toe = min(min(poses[i][0]["LToe"][1], poses[i][0]["RToe"][1]) for i in body)
    hh = sum(hips(poses[i][0])[1] for i in body) / len(body) - toe
    picks = [("plant_l", plant, "LEFT foot planted (lowest left toe): is the foot flat on the ground, the knee over it, nothing sinking?"),
             ("plant_r", rplant, "RIGHT foot planted: same check. Crouch: does the right knee rest near the floor (Contracts' half-kneel)?"),
             ("swing", swing, "Mid stride (feet furthest apart): stride length, arms, the hips / chest turn into the step."),
             ("pop", worst[1], "Worst one-frame foot jump (%.1f cm): look for a leg that snaps to a new place; the frame before is _pop0.png." % worst[0])]
    out = {"title": title, "stills": [], "worst_step_cm": worst[0], "hip_height_cm": hh}
    for tag, i, cap in picks:
        fn = "%s_%s.png" % (name, tag); fr[i].save(os.path.join(d, fn)); out["stills"].append((fn, cap, i))
        if tag == "pop" and i > 0: fr[i - 1].save(os.path.join(d, "%s_pop0.png" % name))
    p_a, p_b = poses[ks[len(ks) // 4]][1], poses[ks[-1]][1]
    out["speed"] = math.hypot(p_b[0] - p_a[0], p_b[2] - p_a[2]) / ((ks[-1] - ks[len(ks) // 4]) / FPS)
    return out


# ====================================================================================== skeleton overlays + numbers
def skeleton(names):
    import headless, walk_gifs as WG
    from test_walk_feet import ported_level
    cap = os.path.join(HERE, "_tmp_bvh", "card_capture"); clips = os.path.join(HERE, "_tmp_bvh", "card_clips")
    scen = [STATES[n][6] for n in names if STATES[n][6]]
    acts = [a for a in scen]
    scen_cb = [WG.ACTIONS[a][2] for a in acts]
    wait_no_hitman("skeleton")
    r = subprocess.run([sys.executable, os.path.join(HERE, "capture_bvh.py")] + scen_cb + ["--out", cap],
                       capture_output=True, text=True)
    open(os.path.join(cap, "capture.log") if os.path.isdir(cap) else os.devnull, "w").write(r.stdout + r.stderr)
    played = {}
    for line in r.stdout.splitlines():                   # "strafe_r: clips in +0x945: ['RR_Walk_Strafe_Right_Mir']"
        if ": clips in +0x945:" in line:
            s, rest = line.split(": clips in +0x945:"); played[s.strip()] = eval(rest.strip())
    print(r.stdout[-3000:], r.stderr[-2000:], flush=True)
    # the clips: Contracts' (as ported to 47's skeleton), what each capture plays, C47's stock ones
    level = ported_level(); full = os.path.join(headless.GAME, level)
    want = set()
    for a in acts:
        _t, c, s, st = WG.ACTIONS[a]; want.add(c); want.update(played.get(s, []))
        if st: want.add(st)
    try:
        rr = subprocess.run([sys.executable, os.path.join(HERE, "anm_bvh.py"), full] + sorted(want) + ["--out", clips],
                            capture_output=True, text=True)
        print(rr.stdout[-1500:], rr.stderr[-1500:])
    finally:
        try: os.remove(full)
        except OSError: pass
    WG.CLIPS, WG.CAP = clips, cap
    d = os.path.join(OUT, "skeleton"); os.makedirs(d, exist_ok=True)
    data = jload(os.path.join(d, "skeleton.json"), {})
    for name in names:
        a = STATES[name][6]
        if not a: continue
        rows = WG.render(a, d)
        _t, c, s, st = WG.ACTIONS[a]
        row = {"rows": {lab: m for lab, m in rows}, "played": played.get(s, [])}
        # mean joint error / worst one-frame ankle step against the clip the game really plays (first named RR_/Walk clip)
        pl = [x for x in played.get(s, []) if os.path.exists(os.path.join(clips, x + ".bvh"))]
        moving = [x for x in pl if "Ambient" not in x and "Stand" not in x and "Idle" not in x] or pl
        if moving and os.path.exists(os.path.join(cap, s + ".bvh")):
            e, w = WG.pose_error(os.path.join(cap, s + ".bvh"), os.path.join(clips, moving[0] + ".bvh"))
            row.update(pose_err=e, worst_step=w, pose_clip=moving[0])
            if moving[0] != c and os.path.exists(os.path.join(clips, c + ".bvh")):
                e2, w2 = WG.pose_error(os.path.join(cap, s + ".bvh"), os.path.join(clips, c + ".bvh"))
                row.update(pose_err_contracts=e2)
        data[name] = row
        print("%-12s %s" % (name, {k: (round(v, 1) if isinstance(v, float) else v) for k, v in row.items() if k != "rows"}), flush=True)
    jdump(os.path.join(d, "skeleton.json"), data)


# ====================================================================================== the page
# tolerances (stated on the page): outside them a number is highlighted
TOL = {"speed": ("rel", 0.10), "cycle": ("rel", 0.10), "hips": ("abs", 10.0), "chest": ("abs", 10.0),
       "stride": ("rel", 0.15), "arm": ("abs", 5.0), "hipsh": ("abs", 5.0)}
MAX_ERR, MAX_ERR_CROUCH, MAX_STEP = 5.0, 8.0, 16.0      # as test_strafe_pose / test_crouch_pose
CLIP_FPS_IN_GAME = 31.0                                   # both games play the walk clips at ~31 clip frames a second
# what I (Claude) saw looking at the GIFs / stills, per state: filled in by hand after each regeneration
SEEN = {   # 2026-12-20 after the pace fix; strafe_r, sneak W / W+A / W+D and crouch rows 2026-12-21 after movement steps 2-4 (tasks/notes/movement-pace.md): from the numbers on this page; GIFs not re-judged by eye
    "walk": "matches: same pose as the clip (2.4 cm), same speed as Contracts (155 cm/s), no foot pop. Steps 10 % shorter (foot placement).",
    "walk_back": "matches: Contracts' turned back-step, same pose (3.8 cm); the mod is 5 % faster (178 vs 169 cm/s).",
    "strafe_l": "matches the pace (135 vs 129 cm/s) with C47's own side step (owner 2026-12-20: StrafeLeftClip=0): pose 4.0 cm, no pop. C47's side step turns the hips less than Contracts' (41 vs 88 deg).",
    "strafe_r": "matches the pace (130 vs 129 cm/s) with C47's own side step started on its other foot (StrafeRightClip=3, StrafeRightPace=105, 2026-12-21): pose 3.1 cm, worst foot step 15 cm, planted-foot slide gone (0.93 -> 0.37 cm a frame). Like strafe left it turns the hips less than Contracts' (40 vs 82 deg).",
    "diag_l": "matches: Contracts' diagonal, same pose (3.1 cm), same speed (155 cm/s).",
    "diag_r": "matches: Contracts' diagonal, same pose (2.4 cm), same speed (155 cm/s).",
    "run": "partly: speed close (578 vs 535 cm/s, +8 %); the run pose is not measured against a clip yet (no skeleton row): judge it by eye.",
    "sneak": "matches (2026-12-21, SneakLegs=1: the clip drives the legs): pose 0.9 cm (was 7.4), 138 vs 132 cm/s, stride 47 vs 51 cm (8 % short, inside 15 %), worst foot step 8.5 cm.",
    "sneak_back": "matches: pose 2.2 cm, 66 vs 68 cm/s.",
    "sneak_l": "C47's own sneak strafe by choice (owner 2026-12-20, SneakLeftClip=0): 50 cm/s against Contracts' 87, pose 2.4 cm, no pop.",
    "sneak_r": "C47's own sneak strafe by choice (SneakRightClip=0): 52 cm/s against Contracts' 87, pose 4.3 cm, 15.5 cm worst step.",
    "sneak_dl": "matches (SneakLegs=1): pose 0.9 cm (was 6.3), 140 vs 132 cm/s (+6 %), stride 45 vs 51 cm (11 % short, inside 15 %).",
    "sneak_dr": "matches: Contracts' own W+D (SneakFwdRightClip=1) with SneakLegs=1: pose 0.7 cm (was 6.1), 112 vs 110 cm/s, worst foot step 7.4 cm.",
    "crouch": "matches (2026-12-21, CrouchLegs=1: the clip's half kneel drives the legs): pose 0.4 cm (was 16), worst foot step 8.7 cm (was 26), 38 vs 37 cm/s, cycle 1.77 vs 1.88 s.",
    "crouch_back": "matches: pose 0.4 cm (was 17.8), worst foot step 6.9 cm (was 25), 36 vs 33 cm/s (+8 %).",
    "crouch_l": "matches: pose 0.5 cm (was 10.7), worst foot step 6.5 cm, 37 vs 37 cm/s.",
    "crouch_r": "matches: pose 1.9 cm (was 19.7), worst foot step 4.9 cm, 36 vs 35 cm/s, hips as deep as the clip (an earlier 59 vs 46 cm reading was a kerb step inside the measured cycle, fixed in walk_gifs 2026-12-21).",
    "crouch_dl": "matches: pose 0.4 cm (was 17.7), worst foot step 9.0 cm (was 21), 37 vs 36 cm/s, hips as deep as the clip (the earlier 51 vs 42 cm was the same kerb-step measuring error).",
    "crouch_dr": "matches: pose 0.4 cm (was 19.2), worst foot step 8.9 cm (was 25), 38 vs 37 cm/s.",
    "turn": "look only: no turn numbers compared (Contracts turned 36 deg in 2 s with its scripted mouse, the mod 90 deg/s); check the feet step round rather than slide.",
    "crouch_turn": "look only: as the standing turn, crouched.",
}
FINDINGS = [
    "Pace fix (2026-12-20): Contracts plays its sneak, strafe and crouch clips at their own 25 frames a second, C47's engine every clip at ~31. The mod now slows Contracts' sneak (SneakPace=81) and crouch (CrouchSpeed=85, CrouchSteps=1) to Contracts' speeds; every state is within 10 % of Contracts except the two sneak strafes, which play C47's own slower clips by the owner's choice.",
    "Strafe A / D now play C47's own side steps (owner's choice): right at 113 % pace to match Contracts' 129 cm/s. The strafe-right pop (26.5 cm) is gone with it; why Contracts' right strafe pops in C47's right slot is still unknown (step 3).",
    "Sneak W+D now plays Contracts' own W+D clip (not the mirrored W+A): its speed (115 vs 110) and no foot jump (7 cm, was 42).",
    "Crouch-walk: Contracts' 47 crouch-walks on one knee; the mod's kneeling leg is still pulled up and snaps back once a cycle (15-26 cm). That is step 2 (let the clip's contacts win over the foot IK), not the pace.",
]


def page():
    import html, movement_card_tests as MT
    E = html.escape
    con = jload(os.path.join(OUT, "contracts", "contracts.json"), {})
    mo = jload(os.path.join(OUT, "mod", "mod.json"), {})
    sk = jload(os.path.join(OUT, "skeleton", "skeleton.json"), {})
    seen = jload(os.path.join(OUT, "seen.json"), {}); seen.update(SEEN)
    css = """body{font:15px/1.45 Segoe UI,Arial,sans-serif;background:#16181c;color:#e6e6e6;margin:20px;max-width:2600px}
h1,h2,h3{color:#fff}a{color:#9cf}table{border-collapse:collapse}td,th{border:1px solid #444;padding:4px 7px;vertical-align:top}
th{background:#262a31}.bad{background:#6b1f1f;color:#fff;font-weight:bold}.ok{color:#9e9}.na{color:#888}
.row{border:1px solid #555;margin:18px 0;padding:10px;background:#1d2026}.cells{display:flex;gap:10px;flex-wrap:wrap}
.cell{flex:0 0 auto}.cell img{max-width:100%;display:block}.cap{font-size:13px;color:#bbb;max-width:640px}
.verdict{font-size:17px;padding:6px 10px;margin:6px 0;border-left:6px solid #888}.v-match{border-color:#3a3}.v-differ{border-color:#d33}
.v-partly{border-color:#da3}.stills{display:flex;gap:6px;flex-wrap:wrap}.stills figure{margin:0;width:320px}
.stills img{width:320px}.test{background:#1d2026;border:1px solid #444;padding:8px 14px;margin:10px 0}code{color:#fc9}"""
    out = ["<!DOCTYPE html><html><head><meta charset='utf-8'><title>Test card 1: movement vs Contracts</title><style>%s</style></head><body>" % css]
    out.append("<h1>Test card 1: movement vs Hitman: Contracts</h1>")
    out.append("<p>Generated %s by <code>tools/movement_card.py</code> (contracts / mod / skeleton / page). Local only: "
               "this folder holds Contracts footage and game imagery - never commit or upload it.</p>" % time.strftime("%Y-%m-%d %H:%M"))
    out.append("<h2>What this card found (2026-12-20)</h2><ul>%s</ul>" % "".join("<li>%s</li>" % E(f) for f in FINDINGS))
    out.append("""<h2>How to read a row</h2><ol>
<li><b>Contracts in game</b>: Hitman: Contracts itself, filmed from its own camera (behind 47, as you play it), 30 fps cap,
1280x960, keys held for the time shown; "(still)" / "(stop)" = before the keys go down / after they come up (start and stop).</li>
<li><b>The mod in game</b>: the current main build, same keys, three camera views side by side: behind (like Contracts), from
47's side, from the front. Under it full-size lossless stills from the side view at the key moments (click to open full size).</li>
<li><b>Skeleton overlay</b>: stick figures, one walk cycle, phase-locked, side / front / top view. Left = Contracts' clip (ported to
47's skeleton), middle = what the mod really draws in game (read from 47's pose every frame), right = C47's own stock clip
where one exists. Blue = 47's left side, red = right. Floor ticks are fixed in the world: a planted foot stays on its tick.</li>
<li><b>Numbers</b>: Contracts vs the mod; a red cell is outside the tolerance below.</li>
<li><b>Verdict</b>: plain language.</li></ol>""")
    out.append("<h3>Numbers and tolerances</h3><table><tr><th>number</th><th>what it means</th><th>tolerance</th></tr>")
    for k, what, tol in (
            ("speed cm/s", "how fast 47 moves over the ground while the key is held (Contracts: measured in Contracts; mod: in the mod)", "+-10 %"),
            ("cycle s", "time for one full walk cycle (two steps). Contracts: the clip's distance per cycle / Contracts' measured speed", "+-10 %"),
            ("hips / chest deg", "where the hips and the shoulders point, relative to the travel direction of a forward walk (- = 47's left)", "+-10 deg"),
            ("stride cm", "how far an ankle swings front-to-back along the hips' heading", "+-15 %"),
            ("arm swing cm", "the same for a hand", "+-5 cm"),
            ("hip height cm", "hips over the lowest toe, averaged over a cycle (crouch depth)", "+-5 cm"),
            ("mean joint error cm", "every game frame vs the closest pose of the clip it plays (ankles, calves, toes, hands, relative to the hips)", "<= 5 cm (crouch <= 8)"),
            ("worst foot step cm", "the biggest one-frame jump of an ankle (relative to the hips): a pop. Clips themselves reach ~11", "<= 16 cm")):
        out.append("<tr><td>%s</td><td>%s</td><td>%s</td></tr>" % (k, what, tol))
    out.append("</table>")
    # ---- the tests
    out.append("<h2>The movement tests: what the code does, what passes</h2>")
    if getattr(MT, "GLOSSARY", None):
        out.append("<p>" + "<br>".join("<b>%s</b>: %s" % (E(k), E(v)) for k, v in MT.GLOSSARY.items()) + "</p>")
    for t in MT.TESTS:
        out.append("<div class='test'><h3>%s</h3><p>%s</p><b>Step by step</b><ol>%s</ol><b>Pass when</b><ul>%s</ul>"
                   "<b>Latest run (2026-12-21)</b><p>%s</p><b>Notes</b><ul>%s</ul></div>" % (
                       E(t["name"]), E(t["what"]), "".join("<li>%s</li>" % E(x) for x in t["steps"]),
                       "".join("<li>%s</li>" % E(x) for x in t["thresholds"]), E(t["result"]),
                       "".join("<li>%s</li>" % E(x) for x in t["notes"])))
    # ---- summary
    out.append("<h2>Summary</h2><table><tr><th>state</th><th>verdict</th></tr>")
    rows_html = []
    for name, st in STATES.items():
        title = st[0]; s = sk.get(name, {}); c = con.get(name, {}); m = mo.get(name, {})
        nums, bad = numbers(name, s, c, m)
        v = seen.get(name)
        auto = ("differs: " + ", ".join(bad)) if bad else ("matches (numbers)" if nums else "no numbers")
        verdict = v or auto
        cls = "v-match" if verdict.startswith("match") else ("v-differ" if verdict.startswith("differ") else "v-partly")
        out.append("<tr><td><a href='#%s'>%s</a></td><td class='%s'>%s</td></tr>" % (name, E(title), cls, E(verdict)))
        r = ["<div class='row' id='%s'><h2>%s</h2><div class='verdict %s'>%s</div>" % (name, E(title), cls, E(verdict))]
        if v and bad: r.append("<p class='cap'>Numbers outside tolerance: %s</p>" % E(", ".join(bad)))
        r.append("<div class='cells'>")
        cg = os.path.join("contracts", name + ".gif")
        if os.path.exists(os.path.join(OUT, cg)):
            r.append("<div class='cell'><b>Contracts in game</b> (behind, its own camera)<img src='%s'><div class='stills'>%s</div></div>" % (cg,
                     "".join("<figure><a href='contracts/%s_still%d.png'><img src='contracts/%s_still%d.png'></a><figcaption class='cap'>Contracts, %s of the way in</figcaption></figure>" % (name, j, name, j, ("35 %", "65 %")[j - 1])
                             for j in (1, 2) if os.path.exists(os.path.join(OUT, "contracts", "%s_still%d.png" % (name, j))))))
        else:
            r.append("<div class='cell'><b>Contracts in game</b><p class='na'>%s</p></div>" % E(seen.get("_contracts_missing", "Contracts footage: not yet.")))
        mg = os.path.join("mod", name + ".webp")
        if os.path.exists(os.path.join(OUT, mg)):
            r.append("<div class='cell'><b>The mod in game</b> (behind | side | front)<img src='%s'></div>" % mg)
        else:
            r.append("<div class='cell'><b>The mod in game</b><p class='na'>not filmed yet</p></div>")
        a = st[6]
        if a and os.path.exists(os.path.join(OUT, "skeleton", a + ".gif")):
            r.append("<div class='cell'><b>Skeleton overlay</b> (Contracts clip | mod in game | C47 stock)<img src='skeleton/%s.gif' style='width:%dpx'></div>" % (a, 3 * 168 * 1.4 + 6))
        r.append("<div class='cell'><b>Numbers</b>%s</div></div>" % nums_table(nums))
        if m.get("stills"):
            r.append("<b>Mod stills (side view, full size 1280x960, lossless: click)</b><div class='stills'>")
            for fn, cap, _i in m["stills"]:
                r.append("<figure><a href='mod/%s'><img src='mod/%s'></a><figcaption class='cap'>%s</figcaption></figure>" % (fn, fn, E(cap)))
            r.append("</div>")
        if s.get("played"): r.append("<p class='cap'>Clips the mod played (47's main slot): %s</p>" % E(", ".join(s["played"])))
        r.append("</div>")
        rows_html.append("".join(r))
    out.append("</table>")
    out += rows_html
    out.append("</body></html>")
    open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write("\n".join(out))
    print(os.path.join(OUT, "index.html"))


def numbers(name, s, c, m):
    """[(label, contracts value, mod value, bad?, fmt)], [labels out of tolerance]"""
    rows = s.get("rows", {}); cl = rows.get("Contracts clip (ported)"); md = rows.get("mod in game")
    crouch = name.startswith("crouch")
    nums = []; bad = []
    def add(lab, key, cv, mv, fmt="%.0f"):
        b = False
        if cv is not None and mv is not None and key in TOL:
            kind, t = TOL[key]
            b = abs(mv - cv) > (t * abs(cv) if kind == "rel" else t)
        nums.append((lab, cv, mv, b, fmt))
        if b: bad.append(lab)
    cspeed = c.get("speed")
    mspeed = m.get("speed") or (md or {}).get("speed")
    if cspeed is not None or mspeed is not None: add("speed cm/s", "speed", cspeed, mspeed)
    if cl and md:
        ccyc = cl["dist"] / cspeed if cspeed else cl["T"] * 25.0 / CLIP_FPS_IN_GAME
        add("cycle s" + ("" if cspeed else " (clip at 31 fps)"), "cycle", ccyc, md["T"], "%.2f")
        for lab, k in (("hips deg", "hips"), ("chest deg", "chest"), ("stride cm", "stride"), ("arm swing cm", "arm"), ("hip height cm", "hipsh")):
            add(lab, k, cl[k], md[k])
    if "pose_err" in s:
        lim = MAX_ERR_CROUCH if crouch else MAX_ERR
        b = s["pose_err"] > lim; nums.append(("mean joint error cm (vs %s)" % s.get("pose_clip", "?"), "<= %.0f" % lim, s["pose_err"], b, "%.1f"))
        if b: bad.append("pose error %.1f cm" % s["pose_err"])
        b = s["worst_step"] > MAX_STEP; nums.append(("worst foot step cm", "<= %.0f" % MAX_STEP, s["worst_step"], b, "%.1f"))
        if b: bad.append("foot pop %.0f cm" % s["worst_step"])
    if c.get("turned_deg") is not None and name in ("turn", "crouch_turn"):
        nums.append(("Contracts turned deg", c["turned_deg"], None, False, "%.0f"))
    return nums, bad


def nums_table(nums):
    if not nums: return "<p class='na'>none yet</p>"
    f = lambda v, fmt: "<span class='na'>-</span>" if v is None else (v if isinstance(v, str) else fmt % v)
    t = ["<table><tr><th></th><th>Contracts</th><th>mod</th></tr>"]
    for lab, cv, mv, b, fmt in nums:
        t.append("<tr><td>%s</td><td>%s</td><td class='%s'>%s</td></tr>" % (lab, f(cv, fmt), "bad" if b else "ok", f(mv, fmt)))
    return "".join(t) + "</table>"


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    names = [a for a in sys.argv[2:] if a in STATES] or list(STATES)
    if what == "contracts": contracts(names)
    elif what == "mod": mod(names)
    elif what == "skeleton": skeleton(names)
    elif what == "page":
        page()
    else: sys.exit(__doc__)
