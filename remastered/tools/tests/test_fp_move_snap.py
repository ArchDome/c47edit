"""Automated headless test: first person, the eye never jumps while 47 runs, starts and stops, takes the stairs, sneaks, is on
a ladder or holds the fibre wire ready (c47menu first_person.rs; the look-down cases are test_fp_look_snap).

C1_4, lockstep at 1/165 s a frame, every frame the eye (c47menu_fpview) and the game's own camera point before our offsets
(c47menu_fp_stock). Their difference is what the mod adds: it may ease, not jump. The game's own camera is printed next to it.
The view's heading is not turned, so the difference is not a turn. The ladder is the state bit 0x400 set by the test (no
way found to put 47 on a real ladder headless, see test_fp_third_person), so it covers the eye, not the climb.
Second game: FirstPersonAnchor=1 (an option), starting and stopping a walk and a run.
Pass, per phase: the added part moves at most MAX_STEP cm in a frame (ground plane and height) and that step changes by at
most MAX_JERK from one frame to the next, and the phase really happened (moved / height changed / eye back).
  `--csv PATH` every frame; `--only TEXT` phases whose name has it; `--game 1|2`; `--stats` print only; `--asi PATH`.
  `--stock`: without the plugin (expected FAIL: no first person).   exit 0 = pass
"""
import math, os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, foot_probe
from headless import u32, wintypes, ctypes
from test_fp_jitter import arg
from test_fp_look_snap import plugin_dir
from test_stairs_walk import PHASES as STAIRS

FPS = 165.0
MAX_STEP = 2.0
MAX_JERK = 0.8          # as test_fp_look_snap. Measured: 0.5 at most; the ladder and wire eyes were 1.2 / 1.7 before ease2

SUM = []                # "phase step/jerk" for the last line: run_all keeps only that one
def judge(tag, rows, happened):
    """rows: (eye xyz, stock xyz, pitch, pin blend). Prints both movements, returns ok."""
    def motion(pts):
        s = [tuple(b[k] - a[k] for k in range(3)) for a, b in zip(pts, pts[1:])]
        step = [max(math.hypot(x[0], x[2]), abs(x[1])) for x in s]
        jerk = [max(math.hypot(b[0] - a[0], b[2] - a[2]), abs(b[1] - a[1])) for a, b in zip(s, s[1:])]
        i, j = max(range(len(step)), key=step.__getitem__), max(range(len(jerk)), key=jerk.__getitem__)
        return step[i], i + 1, jerk[j], j + 2
    add = motion([tuple(r[0][k] - r[1][k] for k in range(3)) for r in rows])
    SUM.append("%s %.2f/%.2f" % (tag, add[0], add[2]))
    eye, own = motion([r[0] for r in rows]), motion([r[1] for r in rows])
    ok = add[0] <= MAX_STEP and add[2] <= MAX_JERK and happened
    print("  %-26s %4d frames: added step %.2f cm (frame %d), jerk %.2f (%d) | eye step %.2f, jerk %.2f (%d) | game's camera "
          "step %.2f, jerk %.2f (%d) | pitch %+.0f..%+.0f, pin up to %.2f%s: %s"
          % ((tag, len(rows)) + add + (eye[0], eye[2], eye[3], own[0], own[2], own[3], min(r[2] for r in rows), max(r[2] for r in rows),
              max(r[3] for r in rows), "" if happened else ", DID NOT HAPPEN", "ok" if ok else "FAIL")), flush=True)
    return ok

def play(anchor, only, out):
    plugins, tmp = plugin_dir([("FirstPersonAnchor", int(anchor))])
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "giveall", "invisible 1"], plugins=plugins)
    res = []
    try:
        g.advance(2); g.press("esc"); g.advance(1)
        r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); cx, cy = r.right // 2, r.bottom // 2
        c = (cy << 16) | cx
        h = g.hero(); m0 = g.p.read(h + 0x8c4, 36); p0 = g.hero_pos()
        from pe_util import Bin
        b = Bin(plugins[-1]); base = g.p.modules()["c47menu.asi"] - b.base
        view, pin, stock = (base + b.exports[n] for n in ("c47menu_fpview", "c47menu_fp_pin", "c47menu_fp_stock"))
        state = lambda: g.p.u32(h + 0x3034)
        rows = []
        def frame(dy=0, each=None):
            if dy: u32.PostMessageW(g.hwnd, 0x0200, 0, (((cy + dy) & 0xffff) << 16) | cx)
            if each: each()
            g.step(1)
            v = struct.unpack("<12f", g.p.read(view, 48)); s = struct.unpack("<3f", g.p.read(stock, 12))
            rows.append((v[9:12], s, math.degrees(math.asin(max(-1.0, min(1.0, v[1])))), struct.unpack("<2f", g.p.read(pin, 8))[1]))
        def hold(secs, each=None):
            for _ in range(int(secs * FPS)): frame(each=each)
        def look(target, counts=6, most=250):
            for _ in range(most):
                d = target - rows[-1][2]
                if abs(d) < 0.6: return
                frame(-counts if d > 0 else counts)
        def phase(tag, body, at=None):
            if only and only not in tag: return
            g.p.write(g._vdt, struct.pack("<d", 1 / 30.0))
            if at: foot_probe.place(g, h, (at[0][0], at[0][1] + 10, at[0][2]), at[1])
            else:
                bm = g.remote.alloc(m0 + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", p0[0], p0[1] + 10.0, p0[2]) + bytes(4))
                g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (bm, bp), this=h)
            g.advance(1); g.p.write(g._vdt, struct.pack("<d", 1 / FPS)); g.step(30)
            rows.clear(); frame(); a = g.hero_pos()
            happened = body(); e = g.hero_pos()
            if happened is None: happened = math.dist(a, e) > 100
            res.append(judge(tag, rows, happened))
            out.extend((int(anchor), tag, i) + r[0] + r[1] + r[2:] for i, r in enumerate(rows))
        def go(keys, secs, down=0, mid=None, after=0.6):
            def body():
                if down: look(-down); hold(0.3)
                hold(0.1)
                for k in keys: g.key_down(k)
                hold(secs)
                if mid: mid()
                for k in keys: g.key_up(k)
                hold(after)
                if down: look(-2); hold(0.2)
            return body
        def climb(*a, **k):                                             # the stairs phases: his height must change
            def body():
                y = g.hero_pos()[1]; go(*a, **k)(); return abs(g.hero_pos()[1] - y) > 30
            return body
        g.press("f1"); g.advance(2)
        run, walk = ("run", "forward"), ("forward",)
        if anchor:
            phase("anchor: walk", go(walk, 1.0)); phase("anchor: run", go(run, 1.0))
            phase("anchor: walk, down 45", go(walk, 1.0, 45))
            return all(res) and bool(res)
        phase("run", go(run, 1.2))
        phase("run, down 45", go(run, 1.0, 45))
        phase("run, look down + up", go(run, 0.7, 0, lambda: (look(-45, 10), look(-2, 10))))
        for tag, pos, yaw, _ in STAIRS:
            phase("stairs " + tag, climb(walk, 1.5), (pos, yaw))
        phase("stairs down, down 45", climb(walk, 1.5, 45), (STAIRS[0][1], STAIRS[0][2]))   # (up is alike: left out for time)
        phase("stairs down, run", climb(run, 0.8), (STAIRS[0][1], STAIRS[0][2]))
        def sneak():
            for _ in range(8):
                if state() & 0x40000: break
                g.press("sneak"); g.step(60)
            on = bool(state() & 0x40000); rows.clear(); frame(); a = g.hero_pos()
            go(walk, 1.2)(); go(walk, 1.0, 45)(); moved = math.dist(a, g.hero_pos()); print("    sneaked %.0f cm" % moved)
            return on and moved > 30
        phase("sneak, level + down 45", sneak)
        if state() & 0x40000: g.press("sneak"); g.step(60)
        def ladder():
            on = lambda: g.p.write(h + 0x3034, struct.pack("<I", state() | 0x400))
            d = lambda: math.hypot(rows[-1][0][0] - rows[-1][1][0], rows[-1][0][2] - rows[-1][1][2])
            d0 = d(); hold(0.8, on)
            for _ in range(60): frame(8, on)
            d1 = rows[-1][0]; hold(0.3, on); g.p.write(h + 0x3034, struct.pack("<I", state() & ~0x400)); hold(0.8); look(-2); hold(0.3)
            return math.hypot(d1[0] - rows[-1][0][0], d1[2] - rows[-1][0][2]) > 15 and abs(d() - d0) < 5
        phase("ladder bit", ladder)
        if not only or "wire" in only:
            import garrote_setup as T
            g.p.write(g._vdt, struct.pack("<d", 1 / 30.0)); g.press("f1"); g.advance(1); T.to_wire(g)
            u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(1.5); g.press("f1"); g.advance(1.5)
            def wire(move, down):
                def body():
                    if down: look(-down); hold(0.2)
                    u32.PostMessageW(g.hwnd, 0x0201, 1, c); hold(1.0); held = g.p.read(h + 0x789, 1)[0]
                    if move: g.key_down("forward"); hold(0.9); g.key_up("forward"); hold(0.4)
                    u32.PostMessageW(g.hwnd, 0x0202, 0, c); hold(0.8)
                    return held != 0
                return body
            phase("wire", wire(False, 0)); phase("wire, walk, down 45", wire(True, 45))
        return all(res) and bool(res)
    finally:
        g.close()
        for _ in range(20):
            if os.path.exists(tmp): shutil.rmtree(tmp, ignore_errors=True); time.sleep(0.25)

def main():
    if "--stock" in sys.argv: print("no c47menu: no first person\nFAIL"); sys.exit(1)
    csv = arg("--csv"); only = arg("--only"); game = arg("--game"); out = []; ok = False
    try:
        ok = all([play(a, only, out) for a in (False, True) if game in (None, "2" if a else "1")]) or "--stats" in sys.argv
    finally:
        if csv:
            with open(csv, "w") as f:
                f.write("anchor,phase,frame,eye_x,eye_y,eye_z,stock_x,stock_y,stock_z,pitch,blend\n")
                for r in out: f.write("%d,%s,%d," % (r[0], r[1].replace(",", ""), r[2]) + ",".join("%.3f" % x for x in r[3:]) + "\n")
        print(("PASS" if ok else "FAIL") + " | added step / jerk, cm: " + "; ".join(SUM))
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
