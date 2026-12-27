"""Automated headless test: the engine's own respawn is gone for good - no "Press space to continue this mission"
and Space does not stand 47 up again (owner, playtest 030; c47menu respawn.rs writes LevelControl total = left = 0).

Real route (menu -> level list -> C1_2 -> laptop -> start) with an OLD player's ini that still asks for respawns
(Respawns=1, RespawnsEasy=3, RespawnsNormal=2, RespawnsPro=1: those keys must be ignored now) and DeathCamSecs=0
(the engine's whole ~19 s death camera, the time its "continue" line used to show). Pass =
  the LevelControl hook is in (1 slot); total / left = 2 / 2 written mid-mission (what the engine's own late copy of
  lNumberRestarts does, 0xfd04f40: playtest 031 showed "(2/2)" in C1_4) right before the death; at the death, the LevelControl holds left = 0 (the engine shows its
  "Press space to continue this mission (left/total)" line and takes Space only while left != 0);
  no "Press space to continue this mission" line in the bar at the bottom of test-results/respawns_dead.png (bright
  pixels at its row, right of the cut-sequence's "Esc to skip"; a build without the message-handler zeroing draws
  "(2/2)" there, 2026-12-16);
  Space (and Enter) during the death camera -> 47 stays dead (health <= 0), no engine respawn in the log;
  the death ends on the laptop's mission-failed page by itself (death.rs game over: c47menu_gameover state 2, its buttons
  drawn). Until 2026-12-24 this asked for the end HELD on the body, which Q50 (dd1ec0a4; the owner after
  playtest 041) took away for a death that offers no respawn - this run is Professional, so it never does. The hold itself:
  test_death_wait.py. C47Saves is emptied first, so nothing an earlier test left plays a part.
Sabotage (tests/mutate.py): [Menu] EngineRespawnOff=0 - the hooks stay in, the 0 / 0 write is skipped (left = 2, the line is
drawn, Space stands 47 up). The old --stock copied main's plugin, which has had the fix since 030: removed (Q6).
"""
import os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

RUN_ALONE = True      # real menu route
# tests/mutate.py: the 0 / 0 write off on its own (respawn.rs RP_ZERO_ON, Q6). It replaces audit batch 9's LaptopKeys=0, which
# only took rp_init out with the whole laptop block (red at "hook in", a set-up failure).
MUTATE = [("ini", "c47menu", "Menu", "EngineRespawnOff", "0")]
SAVES = os.path.join(headless.GAME, "C47Saves")
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
headless.Game.KEYS.setdefault("space", (0x20, 0x39))

def kill(g):
    h = g.hero(); P = lambda v: struct.pack("<I", v)
    code = b"\x60" + b"\xb9" + P(h) + b"\xc7\x81" + P(0x3024) + P(0) + b"\x6a\x01" + b"\x8b\x01" + b"\xff\x90" + P(0x920) + b"\x61\xc2\x04\x00"
    g.game_thread_call(g.remote.alloc(code), 0)

def main():
    d = os.path.join(TOOLS, "test-results", "respawns_plugin"); os.makedirs(d, exist_ok=True)
    shutil.copy2(ASI, os.path.join(d, "c47menu.asi")); asi = os.path.join(d, "c47menu.asi")
    with open(os.path.join(d, "c47menu.ini"), "w") as f:
        f.write("[Menu]\nRespawns=1\nRespawnsEasy=3\nRespawnsNormal=2\nRespawnsPro=1\nDeathCamSecs=0\n")
    shutil.rmtree(SAVES, ignore_errors=True)
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, plugins=[asi])
    log = lambda: [l.split(")", 1)[-1].strip() for l in g.take_log()]
    res = {}
    try:
        g.capture_log()
        for s in g.MENU_TO_LEVEL_LIST.split(","):
            if s.startswith("w"): g.advance(float(s[1:]))
            else: g.press(s); g.advance(0.4)
        for k in ("arrowdown", "arrowdown", "arrowdown", "enter", "enter"): g.press(k); g.advance(0.6)
        g.advance(4); g.briefing_power(); g.advance(10); log()
        st = g.plugin_call(asi, "c47menu_respawn")
        print("mission start: LevelControl slots hooked %d" % (st & 0xff))
        try: sm = g.plugin_call(asi, "c47menu_respawn_msg")
        except KeyError: sm = 0                 # an older plugin without the message hooks
        print("message handler slots %d, lNumberRestarts copy slots %d (want 1, 1)" % (sm & 0xff, (sm >> 8) & 0xff))
        res["hook in"] = st & 0xff == 1 and sm == 0x101
        # playtest 031: the engine copies lNumberRestarts (a mission x difficulty table, C1_4 Normal = 2) into
        # total / left mid-mission (0xfd04f40), after the hook's first write. Do what it does: 2 / 2 just before the death
        # (the death message itself must come back with left = 0: no text, no Space).
        lc = 0
        for _ in range(60):                     # the level may still be loading: wait for its LevelControl
            lc = g.plugin_call(asi, "c47menu_lc")
            if lc: break
            g.advance(0.5)
        if lc: g.p.write(lc + 0x3d0, struct.pack("<ii", 2, 2))
        tl = struct.unpack("<ii", g.p.read(lc + 0x3d0, 8)) if lc else (-9, -9)
        print("engine's late 2 / 2 written to LevelControl %#x (reads %d / %d); 47 dies right away" % (lc, tl[0], tl[1]))
        res["LevelControl seen"] = lc != 0 and tl == (2, 2)
        kill(g); g.advance(3.0)
        st = g.plugin_call(asi, "c47menu_respawn")
        diff, left = ((st >> 16) & 0xff) - 1, ((st >> 24) & 0xff) - 1
        print("dead: LevelControls set %d, difficulty %d, engine respawns left %d (want 0)" % ((st >> 8) & 0xff, diff, left))
        res["left = 0"] = left == 0
        g.advance(1.0)
        shot = os.path.join(TOOLS, "test-results", "respawns_dead.png"); g.shot(shot)
        # the engine's line is drawn in the black bar under the death camera, bottom left, at the subtitle row
        # (640x480: rows 458-465 from x 12 to 341; the cut-sequence's "Esc to skip" above it ends at x ~105)
        from PIL import Image
        im = Image.open(shot).convert("L"); w, hh = im.size
        band = im.crop((int(w * 0.17), int(hh * 0.953), int(w * 0.55), int(hh * 0.97)))
        lit = sum(1 for v in band.getdata() if v > 128)
        print("'Press space to continue' row: %d bright px (want < 20; the line drawn = ~300)" % lit)
        res["no continue text"] = lit < 20
        for key in ("space", "enter", "space"):
            g.press(key); g.advance(2.0)
        h = g.hero(); hp = struct.unpack("<i", g.p.read(h + 0x3024, 4))[0] if h else 0
        lines = [l[-60:] for l in log() if "espawn" in l or "RESPAWN" in l]
        print("after Space / Enter / Space: health %d, engine respawn log lines %s" % (hp, lines[:4]))
        res["Space does not respawn"] = hp <= 0 and not lines
        go = 0; pushed = None; seen_held = 0; laptop = []
        for i in range(40):                     # the rest of the death camera, then the laptop builds its page up
            g.advance(1.0); laptop += [l for l in log() if "_Laptop" in l]
            if laptop and pushed is None: pushed = i + 1
            seen_held |= (g.plugin_call(asi, "c47menu_death") >> 8) & 1
            go = g.plugin_call(asi, "c47menu_gameover")
            if go & 0xf == 2 and go >> 24: break
        print("the end: laptop pushed %s; game-over page state %d, button frames %d; held on the body: %d"
              % ("%d s after the last key" % pushed if pushed else "NOT within 40 s", go & 0xf, go >> 24, seen_held))
        res["laptop's mission failed"] = pushed is not None and go & 0xf == 2 and go >> 24 > 0
        res["alive"] = g.alive()
    finally:
        g.close()
    for k, v in res.items(): print("%-26s %s" % (k, "ok" if v else "FAIL"))
    ok = all(res.values()) and len(res) == 7
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
