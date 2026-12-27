"""Automated headless test: the "Mission failed" info text names the player's restart key (owner, playtest 035: it said
"Press SHIFT+ESCAPE to restart", but the mod turns Shift+Esc off; the restart is QuickRestartKey pressed twice,
rebindable in Options). c47menu hints.rs rewrites the level locale's text in place.

C1_2 the real way, c47menu from the test install's ini with [Menu] KeyHints=1 QuickRestartKey=120 (F9, not the F11
default, so the text must come from the setting). Pass: the locale text reads
"Mission failed\\nPress F9 twice to restart".
"""
import contextlib
import os, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Menu", "KeyHints", "0")]   # hints.rs kh_init (lib.rs kh_init call); NativeKeys=0 would keep F9 from the ini (batch 7 notes)
OUT = os.path.join(TOOLS, "test-results")
PLUG = os.path.join(OUT, "mission_failed_plugin")
SRC = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
WANT = "Mission failed\nPress F9 twice to restart"

def main():
    os.makedirs(PLUG, exist_ok=True); shutil.copy2(SRC, os.path.join(PLUG, "c47menu.asi"))
    src = os.path.join(headless.GAME, "scripts", "c47menu.ini")
    text = open(src, encoding="latin-1").read() if os.path.exists(src) else ""
    keys = "KeyHints=1\nQuickRestartKey=120\n"
    text = text.replace("[Menu]\n", "[Menu]\n" + keys, 1) if "[Menu]\n" in text else text + "\n[Menu]\n" + keys
    open(os.path.join(PLUG, "c47menu.ini"), "w", encoding="latin-1").write(text)
    asi = os.path.join(PLUG, "c47menu.asi")
    keys = contextlib.ExitStack()    # the plugin takes its keys from Hitman.cfg (native keys): bind there, restored at the end
    keys.enter_context(headless.cfg_keys({"RRRestart": 0x78}))    # F9 (not the F11 default)
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, plugins=[asi])
    res = {}
    try:
        g.menu_start_level("C1_2"); g.menu_click(503, 413); g.advance(8); g.advance(2.0)
        buf = g.remote.alloc(b"\0" * 64)
        n = g.plugin_call(asi, "c47menu_mf_text", (buf,))
        t = g.p.read(buf, n).decode("latin-1") if n else ""
        print("mission failed text: %r" % t)
        res["text names the restart key"] = t == WANT
        res["alive"] = g.alive()
    finally:
        g.close(); keys.close()
    print(res)
    ok = all(res.values()) and len(res) == 2
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
