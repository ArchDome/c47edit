"""Automated headless test: dual pistols - a reload reloads EVERY gun that needs it, the left gun with its own MIRRORED
reload animation (c47menu dual_reload.rs, [Menu] DualReloadBoth; tools/anm_crouch_port.py OWN_MIRRORED).

C1_4 (built with C47's own mirrored reload clips RR_Mir_*, `anm_crouch_port.py --own-only`, cached) + giveall: Uzi first
(clears dual mode), Holster, HOLD Tab (the DualKey) + quick key 2 twice = two pistols in hand (Hardballer right, a second
pistol left). Each gun's clip count is a dword at item +0xed (hero vfunc 0x78c right, 0x788 left). Cases, each ends with
both clips full (owner playtest 040: the double reload only happened after a few shots + the reload key):
  A  both low (3 real shots, reload key)           right reload, then the left reload (mirrored clip)
  B  right low only (memory write)                  one reload, left untouched
  C  LEFT low only, right full (key)                one reload: the left gun's (mirrored clip); stock refused (right full)
  D  fire until both clips are empty (3 clicks on 2-round clips), no key: the automatic reload reloads both
  E  both full, reload key                          nothing starts (no reload action, no clip change)
Every reload's clip name is read from the hero (+0x710): the right gun's = the stock clip, the left's = RR_Mir_<that>.
Screenshots in test-results/dual_reload/; then the camera is turned to look at 47 from the front (c47turn_cam_test) and
frames of the first and second reload of case A (and of C) go to test-results/dual_reload2/ (+ contact sheets).
`--stock`: DualReloadBoth=0 (expected FAIL).
Needs the c47menu + c47turn plugins built (mod/assets/plugins).   exit 0 = pass"""
import os, sys, shutil, struct, subprocess, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import headless
import test_quick_items as Q
import test_dual_quickkeys as D
RUN_ALONE = True
u32 = headless.u32
PLUG = os.path.join(TOOLS, "test-results", "dual_reload_plugin")
SHOTS = os.path.join(TOOLS, "test-results", "dual_reload")
SHOTS2 = os.path.join(TOOLS, "test-results", "dual_reload2")
HERO_CLIP = 0x710
MUTATE = [("ini", "c47menu", "Menu", "DualReloadBoth", "0")]   # the private ini's switch (= --stock's value, all checks on)

def clip(g, it): return struct.unpack_from("<i", g.p.read(it, 0x100), 0xed)[0]

def build(out):
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")
    r = subprocess.run([sys.executable, os.path.join(TOOLS, "anm_crouch_port.py"), src, out, "--own-only", "--game", headless.GAME],
                       capture_output=True, text=True)
    if r.returncode != 0 or not os.path.exists(out): raise SystemExit("clip build failed: " + (r.stdout + r.stderr)[-600:])

def main():
    stock = "--stock" in sys.argv
    os.makedirs(PLUG, exist_ok=True); asi = os.path.join(PLUG, "c47menu.asi"); shutil.copy2(Q.ASI, asi)
    turn = os.path.join(PLUG, "c47turn.asi"); shutil.copy2(os.path.join(os.path.dirname(Q.ASI), "c47turn.asi"), turn)
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write("[Menu]\nFieldOfView=125\nDualReloadBoth=%d\n" % (0 if stock else 1))
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")
    _, rel = headless.cached_level("C1_HongKong", build, key=("dual_reload_mir", 1),
                                   depends=[src, os.path.join(TOOLS, "anm_crouch_port.py"), os.path.join(TOOLS, "anm_mirror.py")])
    g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[turn, asi])
    ok = False; res = {}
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
        names = []
        for _ in range(2):
            g.press("2"); Q.settle(g, 2.0); names.append(Q.bar_row(g)[1]); Q.click(g); g.advance(0.4)
        g.key_up("map"); g.step(3); g.advance(1.5)
        R, L = call(0x78c), call(0x788)
        print("picked", names, "hands", D.hands(g, hero))
        if not R or not L or R == L: print("FAIL: not dual-wielding"); sys.exit(1)
        full = (clip(g, R), clip(g, L))
        print("full clips", full)
        c = (240 << 16) | 320
        def cname():
            p = g.p.u32(hero + HERO_CLIP)
            if not p: return "-"
            try: return g.p.read(p, 0x50).split(b"\0")[0].decode("latin-1")
            except Exception: return "?"
        def click(n=1, wait=1.0):
            for _ in range(n):
                u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(wait)
        def active(): return struct.unpack_from("<I", g.p.read(hero + 0x75e, 4))[0] & 0x400000 != 0
        os.makedirs(SHOTS, exist_ok=True)

        class W:
            """polls every 0.1 s: times the clips became full, clip names seen while a reload runs, time spans of the reload action"""
            def __init__(s): s.t = 0.0; s.tr = s.tl = None; s.names = []; s.act = False; s.start = None; s.spans = []; s.hook = None
            def poll(s, secs, until_full=False):
                end = s.t + secs
                while s.t < end - 1e-6:
                    g.advance(0.1); s.t += 0.1
                    a = active(); n = cname()
                    if a and (not s.names or s.names[-1] != n): s.names.append(n)
                    if a and not s.act: s.start = s.t
                    if not a and s.act: s.spans.append((s.start, s.t))
                    s.act = a
                    r_, l_ = clip(g, R), clip(g, L)
                    if r_ == full[0] and s.tr is None and r_ != s.lo[0]: s.tr = s.t
                    if l_ == full[1] and s.tl is None and l_ != s.lo[1]: s.tl = s.t
                    if s.hook: s.hook(s)
                    if until_full and r_ == full[0] and l_ == full[1] and not a and s.t > 0.3: break
        def lower(r_, l_):
            g.p.write(R + 0xed, struct.pack("<i", r_)); g.p.write(L + 0xed, struct.pack("<i", l_)); g.advance(0.4)
        def case(tag, r_, l_, press=True, secs=14.0, shots=None):
            lower(r_, l_)
            w = W(); w.lo = (clip(g, R), clip(g, L)); w.hook = shots
            if shots: g.shot(os.path.join(shots_dir, tag + "_0_before.png"))
            if press: g.press("reload")
            w.poll(secs, until_full=True); g.advance(1.0)
            end = (clip(g, R), clip(g, L))
            print("%s: low %s -> end %s; right full at %s, left full at %s; reload spans %s; clips played %s" % (
                tag, w.lo, end, w.tr, w.tl, [(round(a, 1), round(b, 1)) for a, b in w.spans], w.names))
            res[tag] = (w, end); return w, end
        shots_dir = SHOTS
        mir = lambda w: any(n.startswith("RR_Mir_") for n in w.names)
        stk = lambda w: any(not n.startswith("RR_Mir_") for n in w.names)
        # A: both low (3 real shots)
        click(3, 1.5); shot = (clip(g, R), clip(g, L)); g.advance(0.5)
        w, e = case("A_both_low", shot[0], shot[1], True, shots=None)
        dbgA = 0 if stock else g.plugin_call(asi, "c47menu_dual_reload")
        print("plugin dbg %#x (reloads | left refills << 8 | second queued << 16 | mirrored swaps << 24)" % dbgA)
        okA = e == full and w.tl is not None and w.tr is not None and (stock or (mir(w) and stk(w) and w.tl > w.tr + 0.5))
        # B: only the right gun low: one reload, the left untouched
        w, e = case("B_right_low", max(1, full[0] - 3), full[1], True)
        okB = e == full and w.tl is None and (stock or (stk(w) and not mir(w)))
        # C: only the LEFT gun low, right full (stock refused: nothing happened)
        w, e = case("C_left_low_right_full", full[0], max(1, full[1] - 3), True)
        okC = e == full and (stock or (mir(w) and not stk(w)))
        # D: fire until both clips are empty: the automatic reload (no key). 2-round clips, click 3 times.
        lower(2, 2); w = W(); w.lo = (2, 2)
        for _ in range(3):
            u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); w.poll(0.8)
        print("D: after 3 clicks clips %s (empty = 0), reload running %s" % ((clip(g, R), clip(g, L)), active()))
        w.poll(14.0, until_full=True); g.advance(1.0)
        e = (clip(g, R), clip(g, L))
        print("D auto reload on empty: end %s; right full at %s, left full at %s; spans %s; clips %s" % (e, w.tr, w.tl, [(round(a, 1), round(b, 1)) for a, b in w.spans], w.names))
        okD = e == full and (stock or (mir(w) and stk(w)))
        # E: both full, reload key: nothing
        lower(full[0], full[1]); w = W(); w.lo = full
        g.press("reload"); w.poll(3.0)
        e = (clip(g, R), clip(g, L))
        print("E both full: clips %s, reload action ever seen %s, spans %s" % (e, bool(w.spans or w.act), w.spans))
        okE = e == full and not (w.spans or w.act)
        dbg = 0 if stock else g.plugin_call(asi, "c47menu_dual_reload")
        print("plugin dbg end %#x" % dbg)
        # ---- front view frames (47 seen from the front, both hands): A and C
        from pe_util import Bin
        from PIL import Image, ImageDraw
        cb = Bin(turn); cam = g.p.modules()["c47turn.asi"] - cb.base + cb.exports["c47turn_cam_test"]
        u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(2)
        g.p.write(cam, struct.pack("<f", 180.0)); g.p.write(cam + 8, struct.pack("<f", 2.0)); g.step(5); g.advance(1.0)
        g.turn(0, 1000); g.advance(1.0)
        os.makedirs(SHOTS2, exist_ok=True)
        def frames(tag, r_, l_):
            lower(r_, l_); g.advance(0.5)
            fr = []; t = [0.0]
            def hook(w):
                if round(w.t * 10) % 2 == 0 and w.act:
                    im = g.shot().convert("RGB").crop((150, 190, 490, 480))
                    d = ImageDraw.Draw(im); d.rectangle((0, 0, im.width, 30), fill=(0, 0, 0))
                    d.text((4, 2), "t=%.1f s  %s" % (w.t, cname()), fill=(255, 255, 0))
                    d.text((4, 15), "clip right %d  left %d" % (clip(g, R), clip(g, L)), fill=(255, 255, 255))
                    fr.append(im)
                    if len(fr) <= 40: im.save(os.path.join(SHOTS2, "%s_%02d.png" % (tag, len(fr))))
            w = W(); w.lo = (clip(g, R), clip(g, L)); w.hook = hook
            g.press("reload"); w.poll(14.0, until_full=True)
            if fr:
                cols = 6; rows = (len(fr) + cols - 1) // cols; fr = fr[:cols * 6]; rows = (len(fr) + cols - 1) // cols
                th = [f.resize((f.width // 2 * 1, f.height // 2 * 1)) for f in fr]
                sheet = Image.new("RGB", (cols * th[0].width, rows * th[0].height))
                for i, f in enumerate(th): sheet.paste(f, ((i % cols) * f.width, (i // cols) * f.height))
                sheet.save(os.path.join(SHOTS2, tag + "_sheet.png"))
            print("%s: %d frames saved to %s" % (tag, len(fr), SHOTS2)); g.advance(1.0)
        frames("front_A_both_low", max(1, full[0] - 3), max(1, full[1] - 3))
        frames("front_C_left_only", full[0], max(1, full[1] - 3))
        ok = okA and okB and okC and okD and okE
        print("A %s  B %s  C %s  D %s  E %s" % (okA, okB, okC, okD, okE))
        print("every trigger reloads every gun that needs it; left uses the mirrored clip" if ok else "FAIL: expectations not met")
    finally:
        g.close()
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
