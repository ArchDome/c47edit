"""Automated headless test: mission failed waits for the player (c47menu death.rs, ini WaitAfterDeath; playtest 004:
"remove the countdown timer that auto-restarts the mission").

Real route (menu -> level list -> C1_2 -> laptop -> start), then 47 dies the way a fatal hit ends him (health 0 +
vfunc 0x920(1), the bullet-hit handler's call). Stock: ~19 s of the death cut-sequence, then "Terminatelevel" and
the briefing laptop is pushed by itself. Pass =
  30 s after the death: no "Terminatelevel" / laptop push in the scene log, the plugin holds a failed end, and its
  message ("Mission failed - press Enter ...") is being drawn (overlay frame counter grows);
  then Enter -> within 8 s "Terminatelevel" and the push of C1_2's laptop.
`--stock`: the plugin with WaitAfterDeath=0 (its own ini) = the game's own timer (expected to FAIL: the laptop
comes at ~19 s). The plugin-less game does not survive this way of ending 47 (the process ends at the call).
Since Q50 (playtest 041: "if you wait long enough on the death cutscene, or just skip it, it should take you to that
laptop screen") a death with no respawn goes on to the game-over laptop by itself (test_game_over.py). The hold this
test checks now exists only with the game-over screen off, so both runs use a plugin copy with GameOverScreen=0.
"""
import os, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

RUN_ALONE = True      # real menu route
MUTATE = [("ini", "c47menu", "Menu", "WaitAfterDeath", "0")]
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")

def kill(g):
    h = g.hero(); P = lambda v: struct.pack("<I", v)
    code = b"\x60" + b"\xb9" + P(h) + b"\xc7\x81" + P(0x3024) + P(0) + b"\x6a\x01" + b"\x8b\x01" + b"\xff\x90" + P(0x920) + b"\x61\xc2\x04\x00"
    g.game_thread_call(g.remote.alloc(code), 0)

def main():
    stock = "--stock" in sys.argv
    import shutil
    d = os.path.join(TOOLS, "test-results", "death_wait_off" if stock else "death_wait_nogo"); os.makedirs(d, exist_ok=True)
    shutil.copy2(ASI, os.path.join(d, "c47menu.asi")); asi = os.path.join(d, "c47menu.asi")
    with open(os.path.join(d, "c47menu.ini"), "w") as f:
        f.write("[Menu]" + chr(10) + "GameOverScreen=0" + chr(10) + ("WaitAfterDeath=0" + chr(10) if stock else ""))
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, plugins=[asi])
    log = lambda: [l.split(")", 1)[-1].strip() for l in g.take_log()]
    ok = False
    try:
        g.capture_log()
        for s in g.MENU_TO_LEVEL_LIST.split(","):
            if s.startswith("w"): g.advance(float(s[1:]))
            else: g.press(s); g.advance(0.4)
        for k in ("arrowdown", "arrowdown", "arrowdown", "enter", "enter"): g.press(k); g.advance(0.6)
        g.advance(4); g.briefing_power(); g.advance(10); log()
        kill(g)
        ended_at = None; t = 0.0
        while t < 30.0:
            g.advance(1.0); t += 1.0
            if any("Terminatelevel" in l or "_Laptop" in l for l in log()): ended_at = t; break
        held = frames0 = frames1 = 0
        if g.alive():
            held = g.plugin_call(asi, "c47menu_death")
            frames0 = g.plugin_call(asi, "c47menu_toast", (0,)); g.advance(1.0); frames1 = g.plugin_call(asi, "c47menu_toast", (0,))
        g.shot(os.path.join(TOOLS, "test-results", "death_wait.png"))
        print("after the death: %s; plugin state %#x (slots %d, held %d, holds %d); message frames %d -> %d"
              % ("ended by itself at %.0f s" % ended_at if ended_at else "still on the death screen after 30 s",
                 held, held & 0xff, (held >> 8) & 1, (held >> 16) & 0xff, frames0, frames1))
        released = None
        if ended_at is None:
            g.press("enter"); t = 0.0
            while t < 8.0:
                g.advance(0.5); t += 0.5
                ls = log()
                if any("_Laptop" in l for l in ls): released = t; break
            print("Enter -> %s" % ("laptop pushed after %.1f s" % released if released else "nothing within 8 s"))
        ok = (ended_at is None and (held >> 8) & 1 == 1 and frames1 > frames0 and released is not None)
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
