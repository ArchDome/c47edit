"""Automated headless test: CROUCH TOGGLE option (c47menu crouch.rs, window.rs; [Menu] CrouchToggle=1).

The crouch-ported C1_2 (as test_crouch.py; SKIPs without Hitman: Contracts). The plugin reports the crouch state in
bit 24+ of c47menu_crouch. Toggle mode: one press + release of Ctrl = crouching stays on (state 1), a second press = off
(state 0), and release after the second changes nothing. Hold mode (default / `--stock`: CrouchToggle=0): the state is 1
only while the key is down. The Options page row "Crouch key" (Hold / Toggle) writes the same ini key (options.rs).
exit 0 = pass"""
import os, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import headless
import test_crouch as C
from anm_crouch_port import CONTRACTS
RUN_ALONE = False     # lockstep, own plugin folder and level copy, keys posted to its own window, nothing shared (12-24)
MUTATE = [("ini", "c47menu", "Menu", "CrouchToggle", "0")]
PLUG = os.path.join(TOOLS, "test-results", "crouch_toggle_plugin")

def run(toggle):
    os.makedirs(PLUG, exist_ok=True); asi = os.path.join(PLUG, "c47menu.asi"); shutil.copy2(C.ASI, asi)
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write("[Menu]\nCrouchToggle=%d\n" % toggle)
    path, rel = headless.cached_level("C1_HongKong", C.build, key=("crouch", 1),
        depends=[os.path.join(headless.GAME, "C1_HongKong", "C1_2.zip"), os.path.join(TOOLS, "anm_crouch_port.py")])
    g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1"], plugins=[asi])
    st = []
    try:
        g.advance(2); g.press("esc"); g.advance(1)
        on = lambda: (g.plugin_call(asi, "c47menu_crouch") >> 24) & 1
        st.append(on())                                   # 0: standing
        g.key_down("ctrl"); g.step(4); st.append(on())    # 1: key down
        g.key_up("ctrl"); g.step(4); st.append(on())      # toggle 1 / hold 0
        g.key_down("ctrl"); g.step(4); st.append(on())    # toggle 0 / hold 1
        g.key_up("ctrl"); g.step(4); st.append(on())      # 0
    finally:
        g.close()
    return st

def main():
    if not os.path.exists(CONTRACTS):
        print("SKIP: no Hitman: Contracts install to port the crouch clips from"); sys.exit(0)
    stock = "--stock" in sys.argv
    tg = run(0 if stock else 1)
    print("toggle option %s: crouch states [start, down, up, down 2, up 2] = %s" % ("OFF (stock)" if stock else "ON", tg))
    ok = tg == [0, 1, 1, 0, 0]
    if not stock:
        hold = run(0)
        print("hold mode (default): %s" % hold)
        ok = ok and hold == [0, 1, 0, 1, 0]
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
