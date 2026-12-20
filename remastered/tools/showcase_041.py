"""Playtest 041 QC page: GIFs / stills of each new feature, made by real headless games (muted, lockstep) on the CURRENT
build, for the owner to judge (tools/showcase_041_index.py writes the page). Output (git-ignored game imagery):
tools/test-results/showcase_041/.

python tools/showcase_041.py <card> [<card> ...]
  cards: arrows dual pole bino portier keys crouch overlay cheat suit
Reuses tools/showcase_039.py (Rec, plug, gate and the 039 captures, writing into the 041 folder). Before every game launch
it waits until no Hitman process is running (shared machine). An unknown name is ignored; never run with --help.

`record_test`: runs a tools/tests test module unchanged and keeps every Nth lockstep frame as a GIF (captioned with the
test's last printed line), so the owner sees the test itself running. Its frames add screenshot frames (dt = 0) between
the test's own frames, so that run's PASS/FAIL is not the one reported on the page (that comes from a plain run).
"""
import math, os, re, runpy, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(HERE)
for p in (os.path.join(HERE, "re"), HERE, os.path.join(HERE, "tests")): sys.path.insert(0, p)
import headless
import showcase_039 as S39
from PIL import Image, ImageDraw
from capture_gif import save_gif

OUT = os.path.join(HERE, "test-results", "showcase_041")
S39.OUT = OUT                                     # the 039 captures write here too
Rec, plug, still, sym, Game, FONT = S39.Rec, S39.plug, S39.still, S39.sym, S39.Game, S39.FONT


def caption(im, lines):
    d = ImageDraw.Draw(im)
    for i, (txt, col) in enumerate(lines):
        y = im.height - 22 * (len(lines) - i) - 2
        d.rectangle((0, y, im.width, y + 20), fill=(0, 0, 0)); d.text((4, y + 2), txt, fill=col, font=FONT)
    return im


# ---------------------------------------------------------------- generic: a GIF of a test module running
def record_test(module, args, gif, every=6, width=480, crop=None, window=None, stills=None, fps=None, dump=0, add_plugins=()):
    """Run tools/tests/<module>.py with argv `args`; every `every` lockstep frames keep a screenshot captioned with the
    test's latest printed line. window=(start_re, end_re, tail_frames): keep frames only from a log line matching
    start_re until tail_frames after one matching end_re (needs the test to capture the log). stills=(prefix, every_s):
    inside the window also save full-size PNG stills every every_s seconds of game time, named with the time.
    dump=k: also save every k-th kept frame as <gif name>_NNN.png. add_plugins: asi paths added to every game the test
    starts (e.g. c47menu for the subtitles in a test that loads no plugin)."""
    import builtins
    frames, last, st = [], [""], {"n": 0, "busy": False, "on": window is None, "t0": None, "end": None, "seen": 0, "ns": 0}
    orig_step, orig_print = headless.Game.step, builtins.print

    def p2(*a, **k):
        orig_print(*a, **k)
        s = " ".join(str(x) for x in a).strip().splitlines()
        if s and not s[-1].startswith("headless:"): last[0] = s[-1][:88]

    def grab(g):
        try: im = g.shot().convert("RGB")
        except Exception: return
        full = im
        if crop: im = im.crop(crop)
        H = width * 3 // 4                       # one canvas size: the window size changes during a run (menus,
        sc = min(width / im.width, H / im.height)  # loading) and a GIF with mixed frame sizes decodes garbled
        im = im.resize((max(1, round(im.width * sc)), max(1, round(im.height * sc))), Image.LANCZOS)
        cv = Image.new("RGB", (width, H)); cv.paste(im, ((width - im.width) // 2, (H - im.height) // 2)); im = cv
        t = st["n"] / 30.0 if st["t0"] is None else (st["n"] - st["t0"]) / 30.0
        caption(im, [("%s   t=%.1f s" % (module, t), (255, 255, 0)), (last[0], (255, 255, 255))])
        frames.append(im)
        if dump and len(frames) % dump == 0: im.save(os.path.join(OUT, "%s_%03d.png" % (gif[:-4], len(frames))))
        if stills and st["t0"] is not None and st["n"] - st["ns"] >= stills[1] * 30:
            st["ns"] = st["n"]
            fn = "%s_t%04.1fs.png" % (stills[0], t)
            caption(full, [("%s   %.1f s after the line started" % (module, t), (255, 255, 0))]).save(os.path.join(OUT, fn))

    def watch(g):
        log = getattr(g, "log", None) or []
        if len(log) < st["seen"]: st["seen"] = 0
        new = log[st["seen"]:]; st["seen"] = len(log)
        for l in new:
            if st["t0"] is None and re.search(window[0], l):
                st["t0"] = st["n"]; st["ns"] = st["n"] - 10 ** 6; st["on"] = True; orig_print("  [rec] window start:", l.strip()[-80:])
            elif st["t0"] is not None and st["end"] is None and re.search(window[1], l):
                st["end"] = st["n"]; orig_print("  [rec] window end:", l.strip()[-80:])
        if st["end"] is not None and st["n"] - st["end"] > window[2]: st["on"] = False

    def step2(self, frames_=1, timeout=60):
        if st["busy"]: return orig_step(self, frames_, timeout)
        n = frames_
        while n > 0:
            k = min(n, every - st["n"] % every); orig_step(self, k, timeout); n -= k; st["n"] += k
            if st["n"] % every == 0:
                st["busy"] = True
                try:
                    if window: watch(self)
                    if st["on"]: grab(self)
                finally: st["busy"] = False

    orig_init = headless.Game.__init__
    def init2(self, *a, **k):
        if add_plugins: k["plugins"] = list(k.get("plugins") or []) + list(add_plugins)
        orig_init(self, *a, **k)
    headless.Game.step = step2; headless.Game.__init__ = init2; builtins.print = p2
    argv0 = sys.argv[:]; sys.argv = [module + ".py"] + list(args)
    rc = None
    try:
        S39.gate(); runpy.run_path(os.path.join(HERE, "tests", module + ".py"), run_name="__main__")
    except SystemExit as e: rc = e.code
    finally:
        headless.Game.step = orig_step; headless.Game.__init__ = orig_init; builtins.print = orig_print; sys.argv = argv0
    print("  %s ended (exit %s, the recording run); %d frames" % (module, rc, len(frames)))
    if frames:
        while len(frames) > 900: frames = frames[::2]; every *= 2
        save_gif(frames, os.path.join(OUT, gif), fps or max(1, 30 // every), colors=64)
        print("  wrote", gif)
    return rc


# ---------------------------------------------------------------- 1. detection arrows: watcher on 47's left, then right
def arrows():
    """C1_4, test_suspicion's spot. Facing 270 the watcher (RedDragonMember_sf_vip_Corr01Elevator) is 73 deg to 47's
    LEFT; facing 90 he is 110 deg to his RIGHT (checked by strafing 47: key D moves him +x when he faces +z)."""
    import test_suspicion as S
    path, rel = headless.private_level("C1_HongKong")
    shutil.copy2(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), path)
    asi = plug("arrows41", "[Menu]\nSuspicion=1\nDifficulty=1\nDifficultyFromProfile=0\nDetectionArrows=1\n")
    g = Game(rel.replace("\\", "/"), cmds=["god 1"], lock=True, plugins=[asi])
    try:
        met = sym(g, asi, "c47menu_meter"); sus = sym(g, asi, "c47menu_sus")
        g.advance(3.0)
        tg = [t for t in g.characters() if g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60) == S.GUARD]
        r = Rec(g, every=2); r.on = False
        S.place(g, S.SPOT, 0.0); g.advance(1.0); r.on = True
        for deg, n in ((270.0, 75), (90.0, 75), (270.0, 45)):
            S.place(g, S.SPOT, deg)
            for i in range(n):
                r.step(1)
                m = struct.unpack("<8i", g.p.read(met, 32))
                top = struct.unpack("<16I", g.p.read(sus, 64))[5] or (tg[0] if tg else 0)
                h, gp = g.hero_pos(), g.char_pos(top)
                want = -(((math.degrees(math.atan2(gp[2] - h[2], gp[0] - h[0])) - deg + 180) % 360) - 180)   # + = his right
                side = "RIGHT" if want > 0 else "LEFT"
                r.cap = "watching guard is on 47's %s (%+.0f deg)" % (side, want)
                r.sub = "the arrow should be on the screen's %s   (plugin needle %+d, arrows %d)" % (side.lower(), m[1], m[6])
                if i == n - 5: r.grab("arrows_%s_%d.png" % (side.lower(), deg))
        r.save("arrows_sides.gif")
    finally:
        g.close()
        if os.path.exists(path): os.remove(path)


# ---------------------------------------------------------------- 2. dual pistols: key reload, auto reload, left only
def dual():
    import test_quick_items as Q, test_dual_quickkeys as D, test_dual_reload as T
    from pe_util import Bin
    u32 = headless.u32
    asi = plug("dual41", "[Menu]\nDualReloadBoth=1\n")
    turn = os.path.join(OUT, "plug_dual41", "c47turn.asi"); shutil.copy2(os.path.join(os.path.dirname(S39.ASI), "c47turn.asi"), turn)
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")
    _, rel = headless.cached_level("C1_HongKong", T.build, key=("dual_reload_mir", 1),
                                   depends=[src, os.path.join(HERE, "anm_crouch_port.py"), os.path.join(HERE, "anm_mirror.py")])
    g = Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[turn, asi])
    try:
        g.advance(1.5)
        hero = g.hero(); vt = g.p.u32(hero)
        call = lambda vf, *a: g.remote.call(g.p.u32(vt + vf), a, this=hero)
        def to(want):
            for _ in range(40):
                g.press("pagedown"); g.step(3)
                try: got = Q.bar_row(g)[1]
                except Exception: got = None
                if got and got.lower().replace("_", "") == want.lower().replace("_", ""): return True
            return False
        to("SubUzi"); Q.click(g); g.advance(0.8)
        g.press("holster"); Q.settle(g, 1.0)
        g.key_down("map"); g.step(3)
        for _ in range(2): g.press("2"); Q.settle(g, 2.0); Q.click(g); g.advance(0.4)
        g.key_up("map"); g.step(3); g.advance(1.5)
        R, L = call(0x78c), call(0x788)
        if not R or not L or R == L: print("  not dual-wielding: dual card cannot be shown"); return
        clip = lambda it: T.clip(g, it); full = (clip(R), clip(L))
        def cname():
            p = g.p.u32(hero + T.HERO_CLIP)
            try: return g.p.read(p, 0x50).split(b"\0")[0].decode("latin-1") if p else "-"
            except Exception: return "?"
        active = lambda: struct.unpack_from("<I", g.p.read(hero + 0x75e, 4))[0] & 0x400000 != 0
        cb = Bin(turn); cam = g.p.modules()["c47turn.asi"] - cb.base + cb.exports["c47turn_cam_test"]
        u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(2)
        g.p.write(cam, struct.pack("<f", 180.0)); g.p.write(cam + 8, struct.pack("<f", 2.0)); g.step(5); g.advance(1.0)
        g.turn(0, 1000); g.advance(1.0)
        c = (240 << 16) | 320
        def lower(r_, l_): g.p.write(R + 0xed, struct.pack("<i", r_)); g.p.write(L + 0xed, struct.pack("<i", l_)); g.advance(0.4)
        def film(tag, title, start, max_s=14.0):
            rec = Rec(g, every=2); rec.width = 560                           # full frame: the hands sit low in the view
            t0 = [rec.n]
            def lab():
                n = cname() if active() else "-"
                rec.cap = "%s   t=%.1f s" % (title, (rec.n - t0[0]) / 30.0)
                rec.sub = "clip right %d  left %d   playing: %s" % (clip(R), clip(L), n)
            for _ in range(10): lab(); rec.step(1)
            start(); seen = False; quiet = 0
            for k in range(int(max_s * 30)):
                lab(); rec.step(1)
                a = active(); seen |= a
                quiet = 0 if a or (clip(R), clip(L)) != full else quiet + 1
                if seen and quiet > 25: break
            rec.save("dual_%s.gif" % tag)
            for j, i in enumerate(round(i * (len(rec.frames) - 1) / 5) for i in range(6)):
                rec.frames[i].save(os.path.join(OUT, "dual_%s_%d.png" % (tag, j + 1)))
        lower(max(1, full[0] - 3), max(1, full[1] - 3))
        film("A_key", "both clips low, reload key", lambda: g.press("reload"))
        lower(2, 2)
        def shoot():
            for _ in range(3): u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(0.8)
        film("D_auto", "fire until both clips are empty (no key)", shoot)
        lower(full[0], max(1, full[1] - 3))
        film("C_left_only", "only the LEFT clip low, reload key", lambda: g.press("reload"))
    finally:
        g.close()


# ---------------------------------------------------------------- 3. guard collision: the C1_4 restaurant poles
def pole(on=1):
    """showcase_039.pole with Zun found by name (test_npc_collision.find_zun) and the camera on the guard's run: 47 is put
    south of the pole row looking at it (the --tele case) when the script's phase A starts; frames of phase B (pathfinder
    off, running west through the row) and C (walking east)."""
    import test_npc_collision as N
    path, rel = headless.cached_level("C1_HongKong", N.build_zun, key=("npc_col_zun", N.state_text()),
                                      depends=[os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), N.__file__])
    asi = plug("pole41_%d" % on, "[Npc]\nCollide=%d\nFarCm=1000000\n" % on)
    g = Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1"], plugins=[asi])
    try:
        g.capture_log(); g.advance(0.3)
        zun = N.find_zun(g)
        r = Rec(g); r.on = False
        phase = None; t0 = g.time(); worst = 1e9
        while g.time() - t0 < 200:
            r.step(1)
            for l in g.take_log():
                if "RRPH" in l:
                    phase = l.split("RRPH", 1)[1].strip(); print("  phase", phase, "t %.0f" % (g.time() - t0))
                    if phase.startswith("A"):
                        S39.place(g, (-900.0, N.FLOOR_Y + 20.0, N.ROW_Z - 330.0), 90.0); g.advance(0.5)
                    r.on = phase.startswith(("B", "C"))
            if phase and phase.startswith("done"): break
            if r.on:
                p = g.char_pos(zun); c, nm = N.clearance(p); worst = min(worst, c)
                r.cap = "Guard %s   npc_collision %s" % ("RUNS west (pathfinder off)" if phase.startswith("B") else "walks east (pathfinder off)", "ON" if on else "OFF")
                r.sub = "guard centre to nearest pole surface: %4.0f cm%s" % (c, "  (INSIDE the pole)" if c <= 0 else "")
        print("  closest to a pole surface: %.0f cm" % worst)
        r.save("pole_%s.gif" % ("on" if on else "off"))
    finally:
        g.close()
        if os.path.exists(path): os.remove(path)


# ---------------------------------------------------------------- 4. binoculars: zoomed crop of the readout corner
def bino():
    """showcase_039.bino (GIF), with its closing still taken at full size plus a x4 zoom of the DIST. readout (upper
    middle-right of the binocular view at 800 x 600)."""
    def full_still(g, name, cap=""):
        im = g.shot().convert("RGB"); im.save(os.path.join(OUT, name))
        w, h = im.size; box = (int(w * 0.50), int(h * 0.25), int(w * 0.78), int(h * 0.37))
        c = im.crop(box); c.resize((c.width * 4, c.height * 4), Image.NEAREST).save(os.path.join(OUT, "bino_dist_zoom.png"))
        print("  wrote", name, "+ bino_dist_zoom.png")
    old = S39.still; S39.still = full_still
    try: S39.bino()
    finally: S39.still = old


FEATURES = {
    "arrows": arrows,
    "dual": dual,
    "pole": lambda: pole(1),
    "bino": bino,
    "portier": lambda: record_test("test_portier_line", [], "portier_line.gif", every=3, fps=10,
                                   window=(r"RRPORTIER 4G start", r"RRPORTIER 4G end", 45), stills=("portier", 0.5)),
    # (with c47menu Subtitles=1 added the headless game still drew no subtitle text, 2026-12-19: not worth the clutter)
    "keys": lambda: record_test("test_native_keys", [], "native_keys.gif", every=3, fps=10, dump=40),
    "crouch": S39.crouch,
    "crouchtest": lambda: record_test("test_crouch_toggle", [], "crouch_toggle_test.gif", every=3, fps=10),
    "overlay": S39.overlay,
    "cheat": S39.cheat,
    "suit": S39.suit,
}


def main():
    os.makedirs(OUT, exist_ok=True)
    for name in [a for a in sys.argv[1:] if a in FEATURES]:
        print("== %s" % name, flush=True); t = time.time()
        try: FEATURES[name]()
        except Exception as e: print("  %s FAILED: %r" % (name, e))
        print("== %s done (%.0f s)" % (name, time.time() - t), flush=True)


if __name__ == "__main__":
    main()
