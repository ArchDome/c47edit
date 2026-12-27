"""Automated headless test: C2_2's nuke ends on the game-over laptop with no gameplay after its cut sequence (Q50,
playtest 041: "as of now when the nuke is triggered, the cutscene plays, but gameplay still happens for a few seconds.
After the cutscene ends the game should go straight to this laptop game over screen").

C2_2 from the level list (the briefing laptop's start), 47 alive. The bomb is armed the quick way: its control object
(HitmanDlc vtable 0x0feb2800, a heap scan; +0x30 seconds left, +0x34 armed - what ArmBomb2 sets, 240 s in the game)
gets 4 s. Its update then starts the explosion's cut sequence; the sequence's last frame sends NukeBlown, and the
level control fails the mission (TerminateLevel). Then frame by frame (lockstep): the cut sequence frame counter
(c47menu_cutscene: +1 every frame a sequence runs) and the scene log.
Pass =
  the explosion's cut sequence ran (counter moved > 30 frames);
  the laptop push comes at most 1 frame after the sequence's last frame (no gameplay frames in between);
  the game-over page comes up there (c47menu_gameover: state 2, the "Failed" text shown) with "Restart mission"
  selected (no save in this run);
  2. (review 12-23) Enter = Restart mission, a quicksave (F5, health 80), the nuke again: the page comes up with
  "Load save" selected, and Enter on it loads the quicksave (47 back at its spot with health 80). Before the fix the
  end (47 alive) was released before the mission's saves were looked up: "Load save" grey, Restart selected.
`--stock`: a plugin copy with GameOverScreen=0 (the old hold: 47 alive, the failed end waited) - expected FAIL.
Pictures: test-results/game_over_nuke/.
"""
import glob, os, shutil, struct, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import test_checkpoint as tc
import test_saves as ts
import test_game_over as tgo                # wait_restart; its F5 key
from mem import regions

RUN_ALONE = True      # real menu route
MUTATE = [("ini", "c47menu", "Menu", "GameOverScreen", "0")]
ASI = tc.ASI
OUT = os.path.join(TOOLS, "test-results", "game_over_nuke")
BOMB_VT = 0x0feb2800

def bomb_ctrl(g):
    """C2_2's bomb control objects (0x39 bytes, vtable BOMB_VT): a heap scan."""
    pat = struct.pack("<I", g.p.modules()["hitmandlc.dlc"] + (BOMB_VT - 0x0fcc0000)); out = []
    for b, sz, t in regions(g.p):
        if t != 0x20000 or sz > 0x8000000: continue
        try: d = g.p.read(b, sz)
        except OSError: continue
        i = d.find(pat)
        while i >= 0:
            if i % 4 == 0: out.append(b + i)
            i = d.find(pat, i + 1)
    return out

def nuke(g, call, tag):
    """Arm C2_2's bomb (4 s left), then step frame by frame through its cut sequence to the laptop push and the page.
    Returns (sequence frames, frames from its last frame to the laptop push or None, c47menu_gameover, controls)."""
    shown0 = (call("c47menu_gameover") >> 8) & 0xff      # pages shown so far (the count runs on across part 1 and 2)
    ctrl = bomb_ctrl(g)
    print("%s. bomb control objects: %s" % (tag, [hex(c) for c in ctrl]))
    for c in ctrl:
        g.p.write(c + 0x30, struct.pack("<f", 4.0)); g.p.write(c + 0x34, b"\x01")
    c0 = call("c47menu_cutscene") & 0xffff; started = None
    for i in range(30 * 20):
        g.step(1)
        for l in g.take_log(): print("  log %s" % l.split(")", 1)[-1].strip()[:110])
        if (call("c47menu_cutscene") & 0xffff) != c0: started = i; break
    print("the explosion's sequence started %s" % ("%d frames after arming" % started if started is not None else "NOT within 20 s"))
    last = call("c47menu_cutscene") & 0xffff; c_start = last; last_f = 0; pushed = None; f = 0; shots = 0
    while started is not None and f < 30 * 90:
        g.step(1); f += 1
        c = call("c47menu_cutscene") & 0xffff
        if c != last: last = c; last_f = f
        ls = g.take_log()
        for l in ls: print("  frame %d log %s" % (f, l.split(")", 1)[-1].strip()[:110]))
        if f % 30 == 0 and shots < 40: g.shot(os.path.join(OUT, "%s_f%04d.png" % (tag, f))); shots += 1
        if any("_Laptop" in l for l in ls): pushed = f; break
    ran = (last - c_start) & 0xffff
    gap = pushed - last_f if pushed is not None else None
    print("sequence ran %d frames, its last frame at %d, laptop pushed at %s: %s frames between" % (ran, last_f, pushed, gap))
    go = 0; t = 0.0
    while pushed is not None and t < 8.0:
        tc.run(g, 0.25); t += 0.25
        go = call("c47menu_gameover")
        if go & 0xf == 2 and (go >> 8) & 0xff > shown0: break
    tc.run(g, 2.5); go = call("c47menu_gameover")       # GameOverReadMs 1.5 s: Enter counts only after "Failed" stood that long
    g.shot(os.path.join(OUT, "%s_game_over.png" % tag))
    print("game over %#x (state %d, selected %d, shown %d) after %.2f s" % (go, go & 0xf, (go >> 4) & 0xf, (go >> 8) & 0xff, t))
    return ran, gap, go, ctrl, shown0

def with_save(g, call, checks):
    # ---- 2. a quicksave first (review 12-23: with 47 alive the end was released before the save list was read, so
    # "Load save" stayed grey with saves present): Restart, F5, the nuke -> Load save selected; Enter loads it
    g.take_log(); g.press("enter")
    pre, alive = tgo.wait_restart(g)
    print("2. Enter on Restart mission: C2_2_Pre pushed %s, new 47 alive %s" % (pre, alive))
    tc.run(g, 2.0); g._hero = 0; h = g.hero()
    g.p.write(h + 0x3024, struct.pack("<i", 80)); tc.run(g, 0.5)
    q_pos = np.array(g.hero_pos())
    g.press("f5"); tc.run(g, 1.5)
    nq = len(glob.glob(os.path.join(ts.SAVES, "*.sav")))
    ran2, gap2, go2, ctrl2, s2 = nuke(g, call, "2")
    print("   %d save(s); game over %#x, selected %d (0 = Load save)" % (nq, go2, (go2 >> 4) & 0xf))
    checks["with a save: the page, Load save selected"] = alive and nq >= 1 and len(ctrl2) >= 1 and go2 & 0xf == 2 and (go2 >> 8) & 0xff > s2 and (go2 >> 4) & 0xf == 0
    loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff; pr0 = call("c47menu_gameover_presses")
    g.take_log(); g.press("enter"); tc.run(g, 2.0); pr1 = call("c47menu_gameover_presses")
    end = time.time() + 120
    while time.time() < end:
        tc.run(g, 0.5)
        if any("_Laptop" in l and "ush" in l for l in g.take_log()): tc.power_briefing(g)
        if ((call("c47menu_sv_dbg") >> 8) & 0xff) > loads0 and (call("c47menu_sv_state") >> 28) == 0: break
    tc.run(g, 1.0); g._hero = 0
    h2 = g.hero(); hp2 = struct.unpack("<i", g.p.read(h2 + 0x3024, 4))[0] if h2 else None
    dist = float(np.linalg.norm(np.array(g.hero_pos()) - q_pos)) if h2 else 1e9
    print("   Enter on Load save: presses %#x -> %#x; load error %#x; 47 %.0f cm from the quicksave spot, health %s (saved 80)"
          % (pr0, pr1, call("c47menu_sv_err"), dist, hp2))
    loads1 = (call("c47menu_sv_dbg") >> 8) & 0xff
    print("   loads %d -> %d (a restart puts 47 at the same spot: the health and the load count tell)" % (loads0, loads1))
    checks["with a save: Load save loads it"] = pr1 & 0xff == (pr0 & 0xff) + 1 and loads1 > loads0 and dist < 50 and hp2 == 80

def main():
    stock = "--stock" in sys.argv
    shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT)
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    asi = ASI
    if stock:
        d = os.path.join(TOOLS, "test-results", "game_over_nuke_off"); os.makedirs(d, exist_ok=True)
        shutil.copy2(ASI, os.path.join(d, "c47menu.asi")); asi = os.path.join(d, "c47menu.asi")
        with open(os.path.join(d, "c47menu.ini"), "w") as f: f.write("[Menu]" + chr(10) + "GameOverScreen=0" + chr(10))
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[asi])
    call = lambda name, *a: g.plugin_call(asi, name, a)
    checks = {}
    try:
        g.capture_log()
        g.menu_start_level("C2_2"); g.menu_click(503, 413); g.advance(10)
        for i in range(60):
            if g.hero() and tc.chars(g): break
            g.advance(1.0)
        g.advance(3.0); g.take_log()
        # ---- 1. no save in this run
        ran, gap, go, ctrl, s1 = nuke(g, call, "1")
        checks["the bomb control found"] = len(ctrl) >= 1
        checks["the explosion's sequence ran"] = ran > 30
        checks["the laptop at most 1 frame after the sequence"] = gap is not None and gap <= 1
        checks["the game-over page, Restart selected"] = go & 0xf == 2 and (go >> 8) & 0xff > s1 and (go >> 4) & 0xf == 1
        if not stock: with_save(g, call, checks)
    finally:
        g.close()
    for k, v in checks.items(): print("  %-52s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(checks) and all(checks.values()); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
