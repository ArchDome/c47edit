"""Automated headless test: first person, looking down and up again through 30 degrees (standing and walking, without and
with a gun drawn) never makes the eye jump (c47menu first_person.rs fp_down_pin; playtest 042 "jitter in first person" -
whether this is what the owner saw is NOT confirmed).

With FirstPersonAnchor=0 (shipped) the eye is the stock follow camera's point, and past 30 deg down it moves over to a
point on 47 himself (FirstPersonDownPin, tasks/notes/fp-lookdown.md). The first version eased in but not out: the release
put the eye back on the stock point in ONE frame (up to 5 cm), it flipped at exactly 30 deg, and while walking (the stock
point trails 47 by more than 5 cm) it never let go: the eye then followed 47's logic position, which leaps 62 cm ahead of his
body in one frame whenever he starts to walk. After a lean the eye fell back 9 cm in one frame, 2 s later.
C1_4's street, lockstep at 1/165 s a frame (the owner's rate), FirstPersonBack 0 and 15 (the rest = the shipped inis). In every phase the mouse goes: level -> 45 down -> level, three small crossings of 30 deg (24..36), level again, and
with the gun also far past the down limit and back; one phase starts and stops walking while looking down, one is a lean instead (the eye rides the same point on 47 until
the game's own camera is back). Every frame: the eye (c47menu_fpview) minus 47's geometry node
([hero+0x44]+8: the drawn body, it moves at his average speed every frame - not the head bone, whose own animation
would hide or fake a jump). No screenshots: one costs an ~87 ms step.
Pass, per phase: the eye moves against the body by at most MAX_STEP cm in a frame, that movement changes by at most
MAX_JERK cm from a frame to the next (ground plane and height), and the look went down past 40 deg, up again, and the pin
let go at the end; standing, it did take hold (else the look-down fix of fp-lookdown is gone). Starting and stopping is
judged by the eye's own movement, at most 2 x MAX_STEP a frame (walking alone is 0.94).
  `--csv PATH` every frame; `--back N` one FirstPersonBack only; `-iKey=value` c47menu.ini override; `--stats` print only.
  `--asi PATH`: another build of c47menu.asi (before / after).
  `--stock`: without the plugin (expected FAIL: no first person).   exit 0 = pass
"""
import math, os, shutil, struct, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from headless import u32, wintypes, ctypes
from test_fp_jitter import arg
from test_quick_items import to_row

MUTATE = [("ini", "c47menu", "Menu", "FirstPersonDownPin", "0")]   # tests/mutate.py: "held" must FAIL
FPS = 165.0
FIRST_ONLY = ("walking", "after a lean", "standing, gun")   # not repeated for the second FirstPersonBack (the laptop lane allows
                        # 270 s a test, a frame costs it ~20 ms): all phases passed / failed alike at 0 and 15 (fp-snap notes)
MAX_STEP = 1.0          # cm per frame, eye against 47's body
MAX_JERK = 0.8          # cm, change of that step from one frame to the next. The defects are 2.3 .. 9 cm; the game's own camera
                        # makes 0.6 when its tilt runs into its limit (walking with the gun, same with FirstPersonDownPin=0)

PL = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins")

def plugin_dir(pairs):
    """c47turn + c47menu with the test install's shipped inis (+ pairs) in a private copy; Hitman.cfg one folder up, where
    lean.rs looks for the lean keys."""
    os.makedirs(os.path.join(TOOLS, "test-results"), exist_ok=True)
    root = tempfile.mkdtemp(prefix="fpsnap_", dir=os.path.join(TOOLS, "test-results")); d = os.path.join(root, "scripts"); os.makedirs(d)
    shutil.copy2(os.path.join(headless.GAME, "Hitman.cfg"), root)
    for n in ("c47turn.asi", "c47menu.asi"): shutil.copy2(os.path.join(PL, n), d)
    if arg("--asi"): shutil.copy2(arg("--asi"), os.path.join(d, "c47menu.asi"))
    for n in ("c47turn.ini", "c47menu.ini"): shutil.copy2(os.path.join(headless.GAME, "scripts", n), d)
    set_keys(os.path.join(d, "c47menu.ini"), pairs)
    return [os.path.join(d, "c47turn.asi"), os.path.join(d, "c47menu.asi")], root

def set_keys(ini, pairs):
    lines = open(ini).read().splitlines()
    for k, v in pairs:
        lines = [l for l in lines if not l.startswith(k + "=")]
        lines.insert(lines.index("[Menu]") + 1, "%s=%s" % (k, v))
    open(ini, "w").write("\n".join(lines) + "\n")

def judge(tag, rows, look=True, let_go=True, max_step=MAX_STEP, held=False):
    """rows: (frame, rel x, rel y, rel z, pitch deg, pinned, blend). Prints the phase's numbers, returns ok."""
    st = [tuple(rows[i][k] - rows[i - 1][k] for k in (1, 2, 3)) for i in range(1, len(rows))]
    step = [math.hypot(s[0], s[2]) for s in st]
    jerk = [math.hypot(st[i][0] - st[i - 1][0], st[i][2] - st[i - 1][2]) for i in range(1, len(st))]
    ystep = [abs(s[1]) for s in st]; yjerk = [abs(st[i][1] - st[i - 1][1]) for i in range(1, len(st))]
    i = max(range(len(step)), key=step.__getitem__); j = max(range(len(jerk)), key=jerk.__getitem__)
    looked = not look or (min(r[4] for r in rows) < -40 and rows[-1][4] > -10)
    res = {"step": step[i] <= max_step and max(ystep) <= MAX_STEP, "jerk": jerk[j] <= MAX_JERK and max(yjerk) <= MAX_JERK,
           "looked": looked, "let go": not let_go or rows[-1][5] == 0,
           "held": not held or max(r[6] for r in rows) > 0.9}
    flips = sum(1 for k in range(1, len(rows)) if rows[k][5] != rows[k - 1][5])
    print("  %-17s %4d frames: worst step %.2f cm (frame %d, pitch %+.1f), worst jerk %.2f cm (frame %d, pitch %+.1f); height %.2f / %.2f; "
          "pin changed %d times; frames with jerk > %.1f: %d: %s"
          % (tag, len(rows), step[i], rows[i + 1][0], rows[i + 1][4], jerk[j], rows[j + 2][0], rows[j + 2][4], max(ystep), max(yjerk),
             flips, MAX_JERK, sum(1 for x in jerk if x > MAX_JERK), "ok" if all(res.values()) else "FAIL " + ", ".join(k for k in res if not res[k])))
    return all(res.values())

def run(backs, extra, out, stock):
    """One game for all of `backs` (export c47menu_fp_back); a build without that export plays the first one only. -> ok, backs left"""
    back = [backs[0]]
    plugins, tmp = ([], None) if stock else plugin_dir([("FirstPersonBack", backs[0]), ("Lean", 1)] + extra)
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "giveall", "invisible 1"], plugins=plugins)
    try:
        g.advance(2); g.press("esc"); g.advance(1)
        if stock: print("no c47menu: no first person"); return False, []
        r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); cx, cy = r.right // 2, r.bottom // 2
        c = (cy << 16) | cx
        h47 = g.hero(); m0 = g.p.read(h47 + 0x8c4, 36); p0 = g.hero_pos()
        def home():
            bm = g.remote.alloc(m0 + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", p0[0], p0[1] + 10.0, p0[2]) + bytes(4))
            g.remote.call(g.p.u32(g.p.u32(h47) + 0x5a0), (bm, bp), this=h47); g.step(20)
        from pe_util import Bin
        b = Bin(plugins[-1]); base = g.p.modules()["c47menu.asi"] - b.base
        view, pin = base + b.exports["c47menu_fpview"], base + b.exports["c47menu_fp_pin"]
        node = g.p.u32(h47 + 0x44)
        gpa = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
        lean_fn = g.remote.call(gpa, (g.plugin_handles[plugins[-1]], g.remote.alloc(b"c47menu_lean\0")))
        live = "c47menu_fp_back" in b.exports; now = backs if live else backs[:1]
        back_fn = live and g.remote.call(gpa, (g.plugin_handles[plugins[-1]], g.remote.alloc(b"c47menu_fp_back\0")))
        lean_key = lambda d: g.remote.call(lean_fn, (d & 0xffffffff,))
        def phase(tag, armed=False, walk=False, lean=False, stop=False):
            home(); g.p.write(g._vdt, struct.pack("<d", 1 / FPS)); g.step(60)
            rows = []
            def frame(dy=0):
                if dy: u32.PostMessageW(g.hwnd, 0x0200, 0, (((cy + dy) & 0xffff) << 16) | cx)
                g.step(1)
                v = struct.unpack("<16f", g.p.read(view, 64)); n = struct.unpack("<3f", g.p.read(node + 8, 12))
                p = struct.unpack("<5f", g.p.read(pin, 20)) if live else struct.unpack("<3f", g.p.read(pin, 12)) + (0.0, 0.0)
                rows.append((len(rows), v[9] - n[0], v[10] - n[1], v[11] - n[2],
                             math.degrees(math.asin(max(-1.0, min(1.0, v[1])))), int(p[0]), p[1]) + tuple(v[9:12]))
                out.append((back[0], tag) + rows[-1] + n + p[3:5])
            def hold(secs):
                for _ in range(int(secs * FPS)): frame()
            def look(target, counts=6, most=400):                        # 6 counts = ~0.5 deg a frame, ~80 deg/s
                for _ in range(most):
                    d = target - rows[-1][4]
                    if abs(d) < 0.6: return
                    frame(-counts if d > 0 else counts)
            if lean:                                                      # lean out 1 s, let go; judged from 0.3 s after (LeanMs 180)
                lean_key(-1); hold(1.0); peak = max(math.hypot(r[1] - rows[0][1], r[3] - rows[0][3]) for r in rows)
                lean_key(0); hold(0.3); rows[:] = rows[-1:]; hold(2.8)
                g.p.write(g._vdt, struct.pack("<d", 1 / 30.0)); g.advance(1)
                print("  leaned out %.1f cm" % peak)
                return judge(tag, rows, look=False) and peak > 15
            if stop:                                                      # start and stop walking while looking down
                frame(); look(-45); hold(0.6); g.key_down("forward"); hold(1.2); g.key_up("forward"); hold(1.0); look(-2); hold(0.7)
                g.p.write(g._vdt, struct.pack("<d", 1 / 30.0)); g.advance(1)
                # 47 himself starts and stops here, so the movement against him is not the measure: judged by the eye's own
                # movement here. Walking is 0.94 cm a frame; the eye catching up with him or falling behind comes on top.
                return judge(tag, [r[:1] + r[7:10] + r[4:7] for r in rows], let_go=False, max_step=2 * MAX_STEP)
            if walk: g.key_down("forward"); g.step(int(0.8 * FPS))        # up to speed first: the start itself is not judged
            frame()
            look(-45); hold(0.2); look(-2); hold(0.2)
            for _ in range(3): look(-36, 4); look(-24, 4)                 # 30 deg, three times
            look(-2); hold(0.2)
            if armed:                                                     # the stock camera's own tilt: on past the limit
                for _ in range(120): frame(10)
                for _ in range(120): frame(-10)
                look(-2)
            hold(0.7)
            if walk: g.key_up("forward")
            g.p.write(g._vdt, struct.pack("<d", 1 / 30.0)); g.advance(1)
            return judge(tag, rows, held=not walk)
        def each(phases):
            res = []
            for n in now:
                back[0] = n
                if live: g.remote.call(back_fn, (int(n),))
                print("FirstPersonBack=%s" % n); res += [phase(t, **k) for t, k in phases if n == now[0] or t not in FIRST_ONLY]
            return res
        g.press("f1"); g.advance(2)
        res = each([("standing", {}), ("walking", dict(walk=True)), ("after a lean", dict(lean=True))])
        g.press("f1"); g.advance(1)
        to_row(g, "GunBeretta92Silenced")
        u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(2)
        g.press("f1"); g.advance(2)
        res += each([("standing, gun", dict(armed=True)), ("walking, gun", dict(armed=True, walk=True)),
                     ("start + stop, gun", dict(armed=True, stop=True))])
        return all(res), backs[len(now):]
    finally:
        g.close()
        for _ in range(20):                                               # the closed game lets go of the .asi files a moment later
            if tmp and os.path.exists(tmp): shutil.rmtree(tmp, ignore_errors=True); time.sleep(0.25)

def main():
    stock = "--stock" in sys.argv; csv = arg("--csv"); one = arg("--back")
    extra = [tuple(a[2:].split("=", 1)) for a in sys.argv if a.startswith("-i") and "=" in a]
    out = []; ok = False
    try:
        left = [one] if one else ["0", "15"]; res = []
        while left: r, left = run(left, extra, out, stock); res.append(r)
        ok = all(res) or "--stats" in sys.argv
    finally:
        if csv:
            with open(csv, "w") as f:
                f.write("back,phase,frame,rel_x,rel_y,rel_z,pitch,pinned,blend,eye_x,eye_y,eye_z,node_x,node_y,node_z,gap_ahead,gap_right\n")
                for r in out: f.write("%s,%s,%d,%.3f,%.3f,%.3f,%.2f,%d,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.2f,%.2f\n" % ((r[0], r[1].replace(",", "")) + r[2:]))
        print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
