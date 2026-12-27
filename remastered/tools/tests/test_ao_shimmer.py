"""Automated headless test (playtest 034): the ambient occlusion does not shimmer far away or on flat surfaces.

Owner 034: "with the ambient occlusion ... there's a fair bit of noise. When I look at an object and simply walk along
side it, it appears like a flat shadow texture that shimmers slightly. It looks especially bad in the distance. In find
the uwa tribe [C4_1] I noticed as I looked far away that there was this static noise that shimmered as I move the camera."

Causes (c47gfx post.rs FS_AO, before 034): the 12 samples were rotated by white noise fixed to the screen; the 9x9
blur only smooths that into soft blotches the size of the blur, which stay put on the screen while the surfaces slide
under them (the "flat shadow texture that shimmers"). Far off the samples fall within a few pixels of sub-pixel foliage,
so the AO there is noise that changes with every small move, and there was no distance fade (only a hard cut once the
screen radius fell under 1.5 px). Fix: a 4x4 ordered rotation pattern (the blur removes a 4-pixel period almost
completely), AO faded out with distance (AODistance, metres, default 40) and with its screen radius, and beyond 10 m a
height bias of 0.2 % of the distance past 10 m. Near AO keeps its strength (test_post_ssao).

Runs (1280x720 + widescreen fix, muted, lockstep, `god 1` + `invisible 1`), c47gfx + c47menu, the playtest preset's AO
(AOStrength 60, AORadius 100, AOContact 40, BetterDepth, MSAA 4), every other effect off. Shots of the AO buffer alone
(mask 0x50); flicker = mean |AO(t) - AO(t-1)| in 0..255 levels over a region, darkness = mean 255 - AO.
  A. C4_1, once the intro is over: 47 put at C4_SPOT facing C4_YAW (his spawn heading), first person (c47menu F1),
     looking along the forest. STEPS small mouse-look turns (TURN px
     each), a shot after each. FAR_BOX = the deep forest; GROUND_BOX = the forest floor near 47 (printed only: its leaf
     litter cut-outs are real geometry in the depth buffer (AlphaDepth) and alias as the view turns, same as before).
  B. C1_4 at the playtest 016 spot, first person, facing the restaurant steps, strafing (A) at a steady speed in frames
     of 1/240 s (about a pixel of motion each), a shot after each. STEPS_BOX = the steps: blotch = mean |AO - its mean
     along the row over 31 px| (the treads and risers run across the frame, so this leaves the blotches, not the steps).
     WALL_BOX (the wall + hanging banners) is printed only: the cloth banners pop in and out of the depth buffer from
     frame to frame (every build, MSAA on or off; rast.rs AlphaDepth territory).
pass = far forest: flicker < FAR_FLICKER and darkness < FAR_DARK; steps blotch < STEPS_BLOTCH; contact shading kept:
       steps darkness >= STEPS_DARK and >= NEAR_MIN % of the C1_4 frame below 200.
Measured 2026-12-17 (before = the 034 build = --stock, after = this fix): far forest flicker 3.9 -> 0.44, darkness
9.4 -> 0.9; steps blotch 2.79 -> 0.99, darkness 71.7 -> 71.8; forest floor flicker 7.9 -> 7.7 (unchanged).
2026-12-21 (fails since 6796222, the System.dll start gate - the measurement changed, not the AO): the harness now
loads the plugins before the renderer, as the owner's ASI loader does. Before, they came after it, so in every test
run the widescreen fix's Hor+ view (horizontal FOV at 16:9: 67.4 degrees before, 83.1 now) and c47gfx's pixel format (MSAA 4 +
24-bit depth: c47gfx_pixfmt calls 0 -> 1) were never applied. With the wider view the fixed pixel FAR_BOX framed the
silhouette of a NEAR leaning trunk (flicker 1.83-1.88, darkness 5.8), and c47menu (now up before the level) told
c47gfx "no level" for its first wall-clock second (the post pass off: plain frames among the AO shots, C1_4 blotch
7.2). Now the boxes follow the measured projection (box()), the shots wait for the level report (level_on()) and 47
is placed explicitly. Same view directions as 12-17: far forest flicker 0.38, darkness 0.7; steps blotch 1.35
(MSAA 4 really on now), darkness 71.5.
Shots: test-results/ao_shimmer/<tag>_{c4,c1}_NN.png (AO buffer) + <tag>_{c4,c1}_final.png (the frame with AO).
Arguments: --asi <path> = another c47gfx.asi (e.g. the build before the fix, for a before / after pair), --tag <name>
(file prefix, default "after"), --stock = the pre-034 AO (c47gfx_post_param 13: white-noise rotation, no plane bias,
no distance fade; expected FAIL). Diagnosis: --msaa <n>
(default 4), --a2c 0|1 (AlphaCoverage, default 1), --c1 (only part B, no verdict).
exit 0 = pass
"""
import math, os, shutil, struct, sys, time
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(TOOLS, "grade"))
import headless
from headless import u32, wintypes, ctypes
import gfx_common as G
import capture_frames

def place(g, pos, yaw=None):
    """47 at pos; yaw (degrees, as headless obj_yaw reads it) or None = keep his facing (capture_frames.place)."""
    if yaw is None: return capture_frames.place(g, pos)
    h = g.hero(); c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    # his matrix rows: forward-ish (c, 0, s), up, (s, 0, -c) - C4_1's spawn matrix is (0,0,1 / 0,1,0 / 1,0,0) at yaw 90
    m = g.remote.alloc(struct.pack("<9f", c, 0, s, 0, 1, 0, s, 0, -c) + bytes(16)); q = g.remote.alloc(struct.pack("<3f", *pos) + bytes(4))
    g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (m, q), this=h)

MUTATE = [("const", "LEGACY", True), ("ini", "c47gfx", "Post", "AmbientOcclusion", "0")]   # tests/mutate.py (batch 1 proofs: tasks/notes/test-audit-antigravity.md)
RUN_ALONE = False
OUT = os.path.join(TOOLS, "test-results", "ao_shimmer")
C1_SPOT = (-446.4, -6.0, -77.8)            # playtest 016 snapshots (C1_4, outside the restaurant), as test_post_ao_bands
C4_SPOT, C4_YAW = (-14405.5, 185.5, 15249.3), 90.0   # C4_1: where the intro leaves 47 (deterministic since 6796222), facing
                                            # +z (his start heading): the forest view the boxes below were picked on
STEPS, TURN = 8, 3
STRAFE_DT = 1.0 / 240
FAR_BOX = (900, 200, 1260, 380)             # x0, y0, x1, y1 in the 1280x720 frame: C4_1 far forest
WALL_BOX = (200, 150, 1080, 450)            # C1_4: the middle of the frame facing the wall
GROUND_BOX = (300, 450, 800, 700)           # C4_1: the forest floor near 47 (leaf litter)
STEPS_BOX = (200, 430, 1260, 680)           # C1_4: the restaurant steps (flat treads + contact shading at each riser)
# The boxes were picked (2026-12-17) on frames whose 3D projection had P0 = 1.4994, P5 = 2.6657 (horizontal FOV 67.4 deg
# at 16:9): before 6796222 the harness loaded the plugins after the renderer, so the widescreen fix (h1w) never set
# its Hor+ view in tests. Since then it does, as in the owner's game (P0 1.1282, P5 2.0057: 83.1 deg); box() maps each
# box through the projection the frame really had, so it covers the same view directions at any FOV.
BOX_PROJ = (1.4994, 2.6657)
FAR_FLICKER, FAR_DARK, STEPS_BLOTCH, STEPS_DARK, NEAR_MIN = 1.2, 5.0, 1.6, 55.0, 10.0

def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv and sys.argv.index(name) + 1 < len(sys.argv) else default

def load(p): return np.asarray(Image.open(p).convert("L")).astype(np.float32)

def setup(tag, asi, stock, msaa=4, a2c=1):
    d = os.path.join(OUT, "plugin_" + tag); os.makedirs(d, exist_ok=True)
    shutil.copy2(asi, os.path.join(d, "c47gfx.asi")); shutil.copy2(G.MENU, os.path.join(d, "c47menu.asi"))
    open(os.path.join(d, "c47gfx.ini"), "w").write(
        "[Post]\nAmbientOcclusion=1\nAOStrength=60\nAORadius=100\nAOContact=40\nAlphaDepth=1\nAlphaCoverage=%d\n" % a2c
        + "[Render]\nBetterDepth=1\nMSAA=%d\n" % msaa)
    return os.path.join(d, "c47gfx.asi"), os.path.join(d, "c47menu.asi")

def box(b, proj, w=1280, h=720):
    """b (picked at BOX_PROJ) in a frame drawn with proj = (P0, P5): the same view directions (same camera)."""
    sx, sy = proj[0] / BOX_PROJ[0], proj[1] / BOX_PROJ[1]
    x0, y0, x1, y1 = b
    return (int(round(w / 2 + (x0 - w / 2) * sx)), int(round(h / 2 + (y0 - h / 2) * sy)),
            int(round(w / 2 + (x1 - w / 2) * sx)), int(round(h / 2 + (y1 - h / 2) * sy)))

def proj(g, gfx):
    """(P0, P5) of the 3D view c47gfx's post pass last drew."""
    f = lambda i: struct.unpack("<f", struct.pack("<I", g.plugin_call(gfx, "c47gfx_post_count", (i,)) & 0xffffffff))[0]
    p = (f(6), f(7))
    if not (0.3 < p[0] < 5 and 0.3 < p[1] < 9): raise RuntimeError("no 3D projection from c47gfx: %r" % (p,))
    return p

def level_on(g, gfx, wall=30.0):
    """Wait until c47menu has told c47gfx a level runs (c47gfx_post_count(13) == 0). c47menu looks for the hero once a
    WALL-clock second (modern.rs lvl_tick) and reports "no level" (no post pass at all) until it finds him: since
    6796222 it starts before the level, and a lockstep game at ~20x real time ran C1_4's first 4-5 s of game time in
    that second, so part of the AO-buffer shots were plain frames (run to run, by wall clock). Its worker thread does
    this between frames: waiting here (the game held in lockstep) keeps the run frame-exact."""
    t = time.time()
    while g.plugin_call(gfx, "c47gfx_post_count", (13,)) != 0:
        if time.time() - t > wall: raise RuntimeError("c47menu never reported the level to c47gfx (%.0f s)" % wall)
        time.sleep(0.05)
    if time.time() - t > 0.5: print("  (waited %.1f s for c47menu to report the level)" % (time.time() - t))

def look(g, dx, dy, n=1):
    r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); cx, cy = r.right // 2, r.bottom // 2
    for _ in range(n):
        u32.PostMessageW(g.hwnd, 0x0200, 0, (((cy + dy) & 0xFFFF) << 16) | ((cx + dx) & 0xFFFF)); g.step(2)

def series(g, gfx, name, tag, move):
    """STEPS AO-buffer shots, `move()` before each; returns the stack (STEPS x H x W) and the 3D projection."""
    level_on(g, gfx)
    m = g.plugin_call(gfx, "c47gfx_post_count", (0,))           # the effect mask c47gfx.ini gave (16 = AO)
    if m & 16 == 0:   # the shots below force the AO views on: without this an AO switched off still "passed"
        print("FAIL: AO is not on (c47gfx effect mask %#x from its ini)" % m); sys.exit(1)
    g.plugin_call(gfx, "c47gfx_post_set", (16,)); fin = os.path.join(OUT, "%s_%s_final.png" % (tag, name)); g.shot(fin)
    g.plugin_call(gfx, "c47gfx_post_set", (0x50,))
    out = []
    for i in range(STEPS):
        move()
        p = os.path.join(OUT, "%s_%s_%02d.png" % (tag, name, i)); g.shot(p); out.append(load(p))
        if g.plugin_call(gfx, "c47gfx_post_count", (13,)) != 0: raise RuntimeError("post pass off during the shots (c47menu: no level)")
    pr = proj(g, gfx)
    print("  %s: 3D projection P0 %.4f P5 %.4f (horizontal FOV %.1f deg)" % (name, pr[0], pr[1], 2 * math.degrees(math.atan(1 / pr[0]))))
    return np.stack(out), pr

def blotch(st, box):
    """Mean |AO - its 31-px running mean along the row| in box (the steps run across the frame: this leaves blotches)."""
    x0, y0, x1, y1 = box; s = st[:, y0:y1, x0:x1]; k = 31
    c = np.cumsum(np.pad(s, ((0, 0), (0, 0), (k // 2 + 1, k // 2)), mode="edge"), 2)
    return float(np.abs(s - (c[:, :, k:] - c[:, :, :-k]) / k).mean())

def stats(st, box):
    """(flicker = mean |AO(t) - AO(t-1)|, darkness = mean 255 - AO, grain = mean |AO - its 7x7 box mean|) in box."""
    x0, y0, x1, y1 = box; s = st[:, y0:y1, x0:x1]
    k = 7; c = np.cumsum(np.cumsum(np.pad(s, ((0, 0), (k // 2 + 1, k // 2), (k // 2 + 1, k // 2)), mode="edge"), 1), 2)
    box_mean = (c[:, k:, k:] - c[:, :-k, k:] - c[:, k:, :-k] + c[:, :-k, :-k]) / (k * k)
    return float(np.abs(np.diff(s, axis=0)).mean()), float((255 - s).mean()), float(np.abs(s - box_mean).mean())

def first_person(g):
    g.press("f1"); g.advance(1)
    u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(2)

LEGACY = "--stock" in sys.argv

def legacy(g, gfx):
    if LEGACY: g.plugin_call(gfx, "c47gfx_post_param", (13, 1))

def run_c4(tag, plugins, gfx):
    os.environ["C47_WIDE"] = "1"
    g = headless.Game("C4_ColombianRainForest/C4_1.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=plugins, timeout=240)
    try:
        g.step(60)
        for _ in range(40):                                       # C4_1's intro (~17 s): hero_pos() reads 0 until 47
            g._hero = 0                                           # is in the level (that was the old "until 47 walks":
            try:                                                  # 0 -> his spawn counted as a step)
                if any(g.hero_pos()): break
            except Exception: pass
            g.advance(2.0)
        else: raise RuntimeError("C4_1: 47 never appeared")
        g.advance(1.0)
        place(g, C4_SPOT, C4_YAW); g.advance(0.5)                  # the view, explicitly (not wherever the intro ended)
        print("  C4_1: 47 at %s, facing %.1f" % (np.round(g.hero_pos(), 1), g.hero_yaw()))
        first_person(g); legacy(g, gfx); g.step(5); level_on(g, gfx); g.step(2)
        print("  C4_1: AO drawn %d, AO fade end %d units" % (g.plugin_call(gfx, "c47gfx_post_count", (5,)),
                                                             g.plugin_call(gfx, "c47gfx_post_count", (17,))))
        return series(g, gfx, "c4", tag, lambda: look(g, TURN, 0))
    finally:
        g.close(); os.environ.pop("C47_WIDE", None)

def run_c1(tag, plugins, gfx):
    os.environ["C47_WIDE"] = "1"
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=plugins, timeout=240)
    try:
        g.advance(3); place(g, C1_SPOT); g.advance(1)
        first_person(g); legacy(g, gfx); g.step(5)
        g.key_down("left"); g.step(12)                            # strafing at a steady speed (shots run at dt 0)
        dt = g.p.read(g._vdt, 8)
        g.p.write(g._vdt, struct.pack("<d", STRAFE_DT))           # frames of 1/240 s: ~1 px of motion each, so the
        try: return series(g, gfx, "c1", tag, lambda: g.step(1))  # change left is the AO's own, not the walls moving
        finally: g.p.write(g._vdt, dt); g.key_up("left")
    finally:
        g.close(); os.environ.pop("C47_WIDE", None)

def main():
    stock = "--stock" in sys.argv
    tag = arg("--tag", "stock" if stock else "after")
    asi = arg("--asi", G.GFX)
    os.makedirs(OUT, exist_ok=True)
    gfx, menu = setup(tag, asi, stock, int(arg("--msaa", 4)), int(arg("--a2c", 1)))
    plugins = [menu, gfx]
    if "--c1" in sys.argv:                                        # diagnosis: the C1_4 part alone
        st, pr = run_c1(tag, plugins, gfx); wf, wd, wg = stats(st, box(WALL_BOX, pr))
        print("  %s C1_4 wall strafe: flicker %.2f, darkness %.1f, grain %.2f" % (tag, wf, wd, wg)); return
    c4, p4 = run_c4(tag, plugins, gfx)
    c1, p1 = run_c1(tag, plugins, gfx)
    print("  boxes in these frames: far forest %s, steps %s" % (box(FAR_BOX, p4), box(STEPS_BOX, p1)))
    ff, fd, fg = stats(c4, box(FAR_BOX, p4)); gf, gd, gg = stats(c4, box(GROUND_BOX, p4))
    sf, sd, sg = stats(c1, box(STEPS_BOX, p1)); sb = blotch(c1, box(STEPS_BOX, p1)); wf, wd, wg = stats(c1, box(WALL_BOX, p1))
    near = float((c1[:, 60:] < 200).mean() * 100)
    print("  %s C4_1 far forest: flicker %.2f (need < %.1f), darkness %.1f (need < %.1f)" % (tag, ff, FAR_FLICKER, fd, FAR_DARK))
    print("  %s C4_1 forest floor (info): flicker %.2f, darkness %.1f" % (tag, gf, gd))
    print("  %s C1_4 steps: blotch %.2f (need < %.1f), darkness %.1f (need >= %.0f), flicker %.2f" % (tag, sb, STEPS_BLOTCH, sd, STEPS_DARK, sf))
    print("  %s C1_4 wall + banners (info): flicker %.2f, darkness %.1f; contact shading %.1f %% of the frame (need >= %.0f)"
          % (tag, wf, wd, near, NEAR_MIN))
    res = {"far forest AO steady": ff < FAR_FLICKER and fd < FAR_DARK, "steps AO without blotches": sb < STEPS_BLOTCH,
           "near contact shading kept": sd >= STEPS_DARK and near >= NEAR_MIN}
    for k, v in res.items(): print("  %-30s %s" % (k, "ok" if v else "FAIL"))
    ok = all(res.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
