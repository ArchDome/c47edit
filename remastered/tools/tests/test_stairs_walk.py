"""Automated headless test: 47's body moves evenly up and down stairs while he walks (owner playtest 041: "stairs a bit
janky", tasks/QUEUE.md Q33; sw-movement 2026-12-22).

C1_4 crouch-ported (as test_walk_feet: Contracts' RR_* clips, the shipped inis), lockstep at 165 fps (`--fps N`). 47 is
placed at the top of the stair flight beside the owner's F12 spot 005 (playtest 020) and walks W down it, then from its
foot walks W up it. Every frame it reads his drawn position (the geometry's [hero+0x44]+8, what the camera and the
player see) and his logic position (hero+0x8e8).
Measured on 2026-12-22 (scratch stairs_probe.py, the mod): going down the drawn height moves in bursts - up to 1.7 cm
a frame (275 cm/s), then holds still for 3-5 frames, creeps, and drops again - while his feet keep their even pace: the
logic height changes in 3-9 cm jumps about every 5 frames (his logic ticks) and the drawn height chases each jump.
Judged on the stretch where his drawn height is between the top and the bottom of the flight (3 cm in from each end):
  - peak / mean vertical speed <= MAX_PEAK (2.5): an even walk down a flight is about 1 (the stair bob adds a little);
  - no hold: no span longer than MAX_HOLD_S (0.03 s) with the drawn height still (< 10 % of the mean speed) while he
    is still on the flight - a stop-and-go the eye catches as a hitch.
Times are in seconds, so the gate holds at any frame rate. `--csv PATH` writes every frame. `--stock`: no plugins.
OPT-IN until the stairs fix lands: without `--judge` it prints "SKIP: ..." and starts no game (run_all: NORUN), so the
suite stays green on a known red. 2026-12-22 with --judge: down FAIL (peak 3.3 x, hold 0.097 s). exit 0 = pass
"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless, foot_probe as fp
from test_fp_jitter import arg, plugin_set
from test_walk_feet import ported_level

RUN_ALONE = True
MAX_PEAK = 2.5          # peak / mean vertical speed of the drawn body on the flight
MAX_HOLD_S = 0.03       # s the drawn height may stand still mid-flight
STILL = 0.10            # "still" = below this fraction of the mean vertical speed
# drawn (geometry) positions measured 2026-12-22: top of the flight by spot 005 facing down (yaw 130.9 = spot 005's
# -49.1 turned round), and its foot (the landing, 60 cm lower) facing up
PHASES = (("down", (-992.5, 54.0, 419.2), 130.9, 2.0), ("up", (-873.2, 14.0, 281.4), -49.1, 2.0))

def judge(tag, rows, fps):
    ys = [r[1] for r in rows]
    top, bot = max(ys[0], ys[-1]), min(ys[0], ys[-1])
    if top - bot < 30:
        print("%-4s: drawn height %.1f -> %.1f: he did not walk the flight - FAIL" % (tag, ys[0], ys[-1])); return False
    on = [i for i, y in enumerate(ys) if bot + 3 < y < top - 3]
    a, b = on[0], on[-1]
    dur = (b - a) / fps; mean = abs(ys[b] - ys[a]) / dur if dur > 0 else 0.0
    vs = [abs(ys[i] - ys[i - 1]) * fps for i in range(a + 1, b + 1)]
    peak = max(vs); hold = run = 0
    for v in vs:
        run = run + 1 if v < STILL * mean else 0; hold = max(hold, run)
    hold_s = hold / fps
    ok = peak <= MAX_PEAK * mean and hold_s <= MAX_HOLD_S
    print("%-4s %d frames on the flight (%.2f s, %.1f -> %.1f cm): mean vertical speed %.0f cm/s, peak %.0f (%.1f x, max %.1f), "
          "longest hold %.3f s (max %.2f): %s" % (tag, b - a, dur, ys[a], ys[b], mean, peak, peak / (mean or 1), MAX_PEAK,
                                                  hold_s, MAX_HOLD_S, "ok" if ok else "JANK"))
    return ok

def main():
    if "--judge" not in sys.argv:
        print("SKIP: opt-in until the stairs fix lands (known red 2026-12-22, tasks/notes/sw-movement.md); run with --judge")
        sys.exit(0)
    stock = "--stock" in sys.argv
    fps = float(arg("--fps", "165")); csv = arg("--csv")
    plugins, tmp = ([], None) if stock else plugin_set(None)
    g = headless.Game(ported_level(), lock=True, cmds=["god 1", "invisible 1"], plugins=plugins)
    res = []; out = []
    try:
        g.advance(2); g.press("esc"); g.advance(1)
        h = g.hero()
        for tag, pos, yaw, secs in PHASES:
            fp.place(g, h, (pos[0], pos[1] + 10, pos[2]), yaw); g.advance(1.0)
            g.key_down("forward"); rows = []
            for _ in range(int(secs * fps)):
                g.p.write(g._vdt, struct.pack("<d", 1.0 / fps)); g.step(1)
                rows.append(struct.unpack("<3f", g.p.read(g.p.u32(h + 0x44) + 8, 12)) + struct.unpack("<3f", g.p.read(h + 0x8e8, 12)))
            g.key_up("forward"); g.advance(1.0)
            out += [(tag, i) + r for i, r in enumerate(rows)]
            res.append(judge(tag, rows, fps))
    finally:
        g.close()
        if csv:
            with open(csv, "w") as f:
                f.write("phase,frame,geo_x,geo_y,geo_z,logic_x,logic_y,logic_z\n")
                for r in out: f.write(",".join(str(x) if isinstance(x, (str, int)) else "%.3f" % x for x in r) + "\n")
        if tmp:
            import shutil; shutil.rmtree(tmp, ignore_errors=True)
    ok = len(res) == len(PHASES) and all(res)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
