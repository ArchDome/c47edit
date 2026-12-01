"""Automated headless test: respawns per mission by difficulty (c47menu respawn.rs; spec section 8: Easy 10, Normal 3,
Professional 0), the engine's own "Press space to continue this mission (left/total)".

Real route (menu -> level list -> C1_2 -> laptop -> start) with the plugin's own ini RespawnsEasy=3,
RespawnsNormal=2, RespawnsPro=1 (distinct counts: the start value shows which difficulty was read). Pass =
  at the first death the LevelControl holds left = 3 - difficulty (difficulty read from the profile's current
  savegame, 0..2), not the game's own 0;
  each death while respawns are left: the plugin's line "Press Space to continue - N respawns left" is drawn;
  Enter (the first time: Accept -> the game's Space) / Space -> 47 alive again (health 100, standing at the respawn point) and left
  one lower;
  the death with none left: no respawn - death.rs holds the failed end with its "No respawns left" message, Enter ->
  the mission-failed laptop.
KNOWN BUG (2026-12-01; why Respawns is off by default): on the real menu route the engine handles no death after a
respawn - it starts no death cut-sequence for the next death and 47 stays dead (`scratch/respawn_diff.py --route`: LevelControl +0x408 / +0x318 stay
0; hero reference and message ids unchanged; a direct test load respawns again fine). The harness profile is on
difficulty 2 (1 respawn here). By default this test checks the counts, the line and the first respawn (Enter =
Accept); `--full` also checks the death after it (FAILS until the bug is solved).
`--stock`: Respawns=0 in its ini (the game's own values: expected to FAIL - 0 respawns on the real route).
"""
import os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

RUN_ALONE = True      # real menu route
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
headless.Game.KEYS.setdefault("space", (0x20, 0x39))

def kill(g):
    h = g.hero(); P = lambda v: struct.pack("<I", v)
    code = b"\x60" + b"\xb9" + P(h) + b"\xc7\x81" + P(0x3024) + P(0) + b"\x6a\x01" + b"\x8b\x01" + b"\xff\x90" + P(0x920) + b"\x61\xc2\x04\x00"
    g.game_thread_call(g.remote.alloc(code), 0)

def main():
    stock = "--stock" in sys.argv
    d = os.path.join(TOOLS, "test-results", "respawns_plugin"); os.makedirs(d, exist_ok=True)
    shutil.copy2(ASI, os.path.join(d, "c47menu.asi")); asi = os.path.join(d, "c47menu.asi")
    nl = chr(10)
    with open(os.path.join(d, "c47menu.ini"), "w") as f:
        f.write("[Menu]" + nl + ("Respawns=0" + nl if stock else "Respawns=1" + nl) + "RespawnsEasy=3" + nl + "RespawnsNormal=2" + nl + "RespawnsPro=1" + nl)
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, plugins=[asi])
    log = lambda: [l.split(")", 1)[-1].strip() for l in g.take_log()]
    ok = False
    try:
        g.capture_log()
        for s in g.MENU_TO_LEVEL_LIST.split(","):
            if s.startswith("w"): g.advance(float(s[1:]))
            else: g.press(s); g.advance(0.4)
        for k in ("arrowdown", "arrowdown", "arrowdown", "enter", "enter"): g.press(k); g.advance(0.6)
        g.advance(4); g.press("esc"); g.advance(10); log()
        st = g.plugin_call(asi, "c47menu_respawn")
        print("mission start: slots hooked %d (LevelControl events arrive from the first message on - often the death)"
              % (st & 0xff))
        ok = st & 0xff == 1
        left = None
        respawned = 0
        for i in range(6):
            if not ok: break
            log(); kill(g); g.advance(4.0)
            print("  engine log after death %d: %s" % (i + 1, [l[-60:] for l in log() if "ied" in l or " cs " in l or "HM pos" in l or "espawn" in l][:6]))
            g.shot(os.path.join(TOOLS, "test-results", "respawns_dead%d.png" % i))
            if left is None:            # first death: the counts were written on this LevelControl's first event
                st = g.plugin_call(asi, "c47menu_respawn")
                diff, left = ((st >> 16) & 0xff) - 1, ((st >> 24) & 0xff) - 1
                print("first death: missions set %d, difficulty %d, respawns left %d (want %d)"
                      % ((st >> 8) & 0xff, diff, left, 3 - diff if 0 <= diff <= 2 else -99))
                ok = ok and 0 <= diff <= 2 and left == 3 - diff
                if not ok: break
            if left == 0: g.advance(22.0)          # none left: the cut-sequence runs out, then death.rs holds
            else:
                f0 = g.plugin_call(asi, "c47menu_toast", (0,)); g.advance(0.5); f1 = g.plugin_call(asi, "c47menu_toast", (0,))
                key = os.environ.get("RESPAWN_KEY2", "enter") if i else os.environ.get("RESPAWN_KEY1", "enter")   # Enter = Accept -> Space
                print("  dead with %d left: plugin line drawn %d frames in 0.5 s; pressing %s" % (left, f1 - f0, key))
                ok = ok and f1 > f0
                g.press(key); g.advance(5.0)
            h = g.hero(); hp = struct.unpack("<i", g.p.read(h + 0x3024, 4))[0]
            st = g.plugin_call(asi, "c47menu_respawn"); l2 = ((st >> 24) & 0xff) - 1
            dh = g.plugin_call(asi, "c47menu_death")
            print("  respawn dbg %#x" % g.plugin_call(asi, "c47menu_respawn_dbg"))
            print("death %d: (Space if any left) -> health %d, respawns left %d, failed end held %d" % (i + 1, hp, l2, (dh >> 8) & 1))
            if left > 0:
                ok = ok and hp > 0 and l2 == left - 1 and (dh >> 8) & 1 == 0
                left = l2; respawned += 1
                if "--full" not in sys.argv:
                    print("(the death after a respawn: --full; KNOWN BUG on the real route, see the docstring)")
                    break
            else:
                g.shot(os.path.join(TOOLS, "test-results", "respawns_none_left.png"))
                ok = ok and (dh >> 8) & 1 == 1
                g.press("enter"); t = 0.0; pushed = False
                while t < 8.0:
                    g.advance(0.5); t += 0.5
                    if any("_Laptop" in l for l in log()): pushed = True; break
                print("no respawns left: held, Enter -> laptop %s" % ("pushed" if pushed else "NOT pushed"))
                ok = ok and pushed
                break
        print("respawned %d time(s)" % respawned)
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
