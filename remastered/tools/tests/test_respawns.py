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
  the death ends in the held mission-failed screen (death.rs).
`--stock`: the main checkout's plugin (it gives the old ini's counts: left > 0, Space respawns - expected FAIL).
"""
import os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

RUN_ALONE = True      # real menu route
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
STOCK_SRC = r"J:\GameDev\C47\mod\assets\plugins\c47menu.asi"
headless.Game.KEYS.setdefault("space", (0x20, 0x39))

def kill(g):
    h = g.hero(); P = lambda v: struct.pack("<I", v)
    code = b"\x60" + b"\xb9" + P(h) + b"\xc7\x81" + P(0x3024) + P(0) + b"\x6a\x01" + b"\x8b\x01" + b"\xff\x90" + P(0x920) + b"\x61\xc2\x04\x00"
    g.game_thread_call(g.remote.alloc(code), 0)

def main():
    stock = "--stock" in sys.argv
    d = os.path.join(TOOLS, "test-results", "respawns_plugin"); os.makedirs(d, exist_ok=True)
    shutil.copy2(STOCK_SRC if stock else ASI, os.path.join(d, "c47menu.asi")); asi = os.path.join(d, "c47menu.asi")
    with open(os.path.join(d, "c47menu.ini"), "w") as f:
        f.write("[Menu]\nRespawns=1\nRespawnsEasy=3\nRespawnsNormal=2\nRespawnsPro=1\nDeathCamSecs=0\n")
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, plugins=[asi])
    log = lambda: [l.split(")", 1)[-1].strip() for l in g.take_log()]
    res = {}
    try:
        g.capture_log()
        for s in g.MENU_TO_LEVEL_LIST.split(","):
            if s.startswith("w"): g.advance(float(s[1:]))
            else: g.press(s); g.advance(0.4)
        for k in ("arrowdown", "arrowdown", "arrowdown", "enter", "enter"): g.press(k); g.advance(0.6)
        g.advance(4); g.press("esc"); g.advance(10); log()
        st = g.plugin_call(asi, "c47menu_respawn")
        print("mission start: LevelControl slots hooked %d" % (st & 0xff))
        try: sm = g.plugin_call(asi, "c47menu_respawn_msg")
        except KeyError: sm = 0                 # --stock: an older plugin without the message hooks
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
        held = 0
        for _ in range(30):                     # the rest of the death camera, then death.rs holds the failed end
            g.advance(1.0)
            held = (g.plugin_call(asi, "c47menu_death") >> 8) & 1
            if held: break
        print("mission-failed screen held: %d" % held)
        res["mission failed held"] = held == 1
        res["alive"] = g.alive()
    finally:
        g.close()
    for k, v in res.items(): print("%-26s %s" % (k, "ok" if v else "FAIL"))
    ok = all(res.values()) and len(res) == 7
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
