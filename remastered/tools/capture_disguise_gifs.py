"""GIFs of the disguise recognition rule in C47 (playtest 031, owner: "walk past a guard at different distances and watch how the
suspicion increases based on proximity"). Real game, headless, lockstep at 30 fps, one screenshot a frame, muted.

python tools/capture_disguise_gifs.py [s1 s2 s3 walk3 run3] [--out DIR]
  NOTE: only s1 / s2 are usable: the VIP corridor has no floor further than ~3 m from this guard (47 falls) and the
  3 m spot is against the map edge, so walking up to him / past him can't be filmed here (walk3 / run3 / s3 are kept but show a wall).
  C1_4, 47 dressed as a Red Dragon member (as test_suspicion_disguise), standing at the start of a line that passes
  the Red Dragon guard RedDragonMember_sf_vip_Corr01Elevator at the closest distance (d1 = 1 m, d2, d3, d5), walking
  past him (W); run2 = running past at 2 m. The label shows the distance, the time, the suspicion meter (the plugin's
  own number) and "GUARD ATTACKS" the moment he is recognised (the log line from tools/rr_recognize.py).
  Output (git-ignored game imagery): tools/test-results/gifs/disguise_c47_<case>.gif; the times are printed.
"""
import math, os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = HERE
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from PIL import Image, ImageDraw
import test_suspicion_disguise as T
from test_suspicion import GUARD, place, sym
from capture_gif import save_gif

FPS = 30
OUT = os.path.join(TOOLS, "test-results", "gifs")
# case: (start distance cm, running, walks toward him) - the VIP corridor is too narrow to pass at 2-5 m (47 ends up against a wall)
CASES = {"s1": (100.0, False, False), "s2": (200.0, False, False), "s3": (300.0, False, False),
         "walk3": (300.0, False, True), "run3": (300.0, True, True)}

def label(im, lines):
    d = ImageDraw.Draw(im)
    for i, (text, col) in enumerate(lines):
        d.rectangle((0, i * 16, 8 + d.textlength(text), i * 16 + 15), fill=(0, 0, 0)); d.text((4, i * 16 + 2), text, fill=col)
    return im

def run(name):
    d, running, walk = CASES[name]
    path, rel = headless.private_level("C1_HongKong")
    shutil.copy2(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), path)
    asi = T.plugin_dir("gif_" + name)
    g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], lock=True, plugins=[asi], deterministic=1.0 / FPS)
    frames = []; seen = full = rec = None; self_d = []; top = 0
    try:
        sus = sym(g, asi, "c47menu_sus"); rd = lambda: struct.unpack("<16I", g.p.read(sus, 64))
        g.advance(3.0); g.press("esc"); g.advance(1.0)
        chars = {T.name_of(g, t): t for t in g.characters()}; guard = chars[GUARD]
        cands = T.stems(T.outfit(g, guard)); worn = None
        for want in cands:
            T.dress(g, want); g.advance(0.5); worn = T.outfit(g, g.hero())
            if worn == want: break
        gp = g.char_pos(guard)
        nx, nz = [v / math.hypot(gp[0] - T.SPOT[0], gp[2] - T.SPOT[2]) for v in (gp[0] - T.SPOT[0], gp[2] - T.SPOT[2])]
        tx, tz = -nz, nx                                              # along the line that passes him
        reach = 400.0                                                 # start / end of the line, cm from the closest point
        start = (gp[0] + nx * d, T.SPOT[1], gp[2] + nz * d)
        yaw = math.degrees(math.atan2(nz, nx))                      # facing him
        place(g, start, yaw); g.step(1)
        g.capture_log(); g.take_log(); base = rd()[0]; t0 = g.time(); key = "forward"
        if walk: g.key_down(key)
        if running: g.key_down("run")
        end_t = None; k = 0
        while g.time() - t0 < (14.0 if not walk else 12.0) and not (end_t and g.time() - t0 > end_t + 1.2):
            g.step(1); t = g.time() - t0; k += 1
            if walk and k % 3 == 2:                                            # keep the key alive for the game (capture_gif.Run.hold)
                for kk in ((key, "run") if running else (key,)):
                    vk, sc = headless.Game.KEYS[kk]
                    headless.u32.PostMessageW(g.hwnd, 0x0100, vk, 1 | (sc << 16) | (1 << 30))
            s = rd()
            if seen is None and s[0] > base: seen = t
            if full is None and s[3] > 0: full = t
            for l in g.take_log():
                if "RRRECOG attack" in l and rec is None: rec = t; end_t = t
            hp = g.hero_pos(); gq = g.char_pos(guard)
            dist = math.sqrt(sum((a - b) ** 2 for a, b in zip(hp, gq))) / 100.0
            if k % 30 == 1: print('   t=%.1f hero %s guard %s' % (t, [round(v) for v in hp], [round(v) for v in gq]))
            self_d.append(dist); top = max(top, s[4])
            if walk and dist < 0.6 and end_t is None: end_t = t - 0.5; g.key_up(key)
            im = g.shot()
            cols = [("C47  %s, %.0f m from the guard   now %.1f m   t=%.1f s" % (("running" if running else "walking") if walk else "standing", d / 100, dist, t), (255, 255, 0)),
                    ("suspicion meter %3d%%%s" % (s[4] / 10, "" if seen is not None else "  (not seen yet)"), (255, 255, 0))]
            if rec is not None: cols.append(("GUARD RECOGNISES 47 and attacks", (255, 80, 80)))
            frames.append(label(im.resize((im.width * 400 // im.height * 1, 400)) if im.height != 400 else im, cols))
        g.key_up(key)
        if running: g.key_up("run")
        print("  distances %.1f..%.1f m, start %s, top meter %d, rate %d" % (min(self_d), max(self_d), [round(v) for v in start], top, rd()[7]))
        return frames, seen, full, rec
    finally:
        g.close()
        if os.path.exists(path): os.remove(path)

def main():
    want = [a for a in sys.argv[1:] if a in CASES] or list(CASES)
    out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else OUT
    os.makedirs(out, exist_ok=True)
    for c in want:
        fr, seen, full, rec = run(c)
        f = lambda v: "never" if v is None else "%.2f s" % (v - (seen or 0))
        print("%s: first looked at %s s; meter full %s; recognised (attack) %s after it" % (c, "never" if seen is None else "%.2f" % seen, f(full), f(rec)))
        save_gif(fr, os.path.join(out, "disguise_c47_%s.gif" % c), FPS)

if __name__ == "__main__":
    main()
