"""Automated headless test: Alt + a letter never reaches DefWindowProc's menu keys (c47menu window.rs sys_menu_msg).

Account 3, the owner's 042 focus_log (12:26:18 Alt+S): with Jump on Left Alt, Alt + a letter went WM_SYSKEYDOWN ->
TranslateMessage's WM_SYSCHAR -> DefWindowProc's WM_SYSCOMMAND SC_KEYMENU (lParam = the key) -> no menu bar -> Windows
beeps: the owner's "random sounds". C1_2 lockstep with c47menu (c47menu_sysmenu counts what passed and what was eaten):
1. Alt+S (Left Alt down, S down / up, Alt up): no SC_KEYMENU passes on to the game's proc (DefWindowProc); the
   WM_SYSCHAR was swallowed (if the message loop made none - a posted key - one is posted as TranslateMessage would);
   no jump (Alt + another key is a shortcut).
2. The same for Alt+Enter: its WM_SYSKEYDOWN Enter still reaches the game (Alt+Enter is the window's own), its
   WM_SYSCHAR '\\r' is swallowed, no SC_KEYMENU passes.
3. A WM_SYSCOMMAND SC_KEYMENU with a key posted directly: swallowed.
4. Alt+F4 last: the game closes (DefWindowProc SC_CLOSE: its WM_SYSKEYDOWN F4 is not eaten).
MUTATE: [Menu] NoAltBeep=0 -> SC_KEYMENU passes on (red at 1).   exit 0 = pass
"""
import os, sys, struct, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from pe_util import Bin

MUTATE = [("ini", "c47menu", "Menu", "NoAltBeep", "0")]
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
u32 = headless.u32
ALT = 1 << 29                                            # lParam: the Alt key is down (context code)

def main():
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[ASI])
    res = {}
    closed = False
    try:
        g.advance(2); g.press("esc"); g.advance(1)
        b = Bin(ASI); base = g.p.modules()["c47menu.asi"] - b.base
        sm, jd = base + b.exports["c47menu_sysmenu"], base + b.exports["c47menu_jump"]
        def smv(): return struct.unpack("<6I", g.p.read(sm, 24))
        def jumps(): return struct.unpack("<3I", g.p.read(jd, 12))[2]
        def post(msg, wp, lp): u32.PostMessageW(g.hwnd, msg, wp, lp)
        def alt(down): post(0x0104 if down else 0x0105, 0x12, 1 | (0x38 << 16) | ALT | (0 if down else 3 << 30))
        def alt_key(vk, sc, ch):
            """Alt down, the key down / up as WM_SYSKEY*, Alt up; WM_SYSCHAR posted when the loop made none."""
            s0 = smv()
            alt(True); g.step(2)
            post(0x0104, vk, 1 | (sc << 16) | ALT); g.step(2)
            made = smv()[0] + smv()[3] > s0[0] + s0[3]
            if not made: post(0x0106, ch, 1 | (sc << 16) | ALT); g.step(2)
            post(0x0105, vk, 1 | (sc << 16) | ALT | (3 << 30)); g.step(1)
            alt(False); g.step(10)
            return s0, smv(), made
        # 1. Alt+S
        j0 = jumps()
        s0, s1, made = alt_key(0x53, 0x1f, ord("s"))
        print("1. Alt+S: sysmenu %s -> %s (WM_SYSCHAR from the message loop: %s), jumps %d -> %d" % (s0, s1, made, j0, jumps()))
        res["1. Alt+S: no SC_KEYMENU reaches DefWindowProc"] = s1[2] == s0[2] and s1[3] == s0[3]
        res["1. Alt+S: WM_SYSCHAR swallowed"] = s1[0] > s0[0]
        res["1. Alt+S: no jump"] = jumps() == j0
        # 2. Alt+Enter
        s0, s2, made = alt_key(0x0d, 0x1c, 0x0d)
        print("2. Alt+Enter: sysmenu %s -> %s (WM_SYSCHAR from the loop: %s)" % (s0, s2, made))
        res["2. Alt+Enter: key-down reaches the game"] = s2[5] > s0[5]
        res["2. Alt+Enter: no SC_KEYMENU, WM_SYSCHAR swallowed"] = s2[2] == s0[2] and s2[3] == s0[3] and s2[0] > s0[0]
        # 3. SC_KEYMENU posted directly
        s0 = smv(); post(0x0112, 0xf100, ord("s")); g.step(3); s3 = smv()
        print("3. SC_KEYMENU 's' posted: sysmenu %s -> %s" % (s0, s3))
        res["3. SC_KEYMENU with a key swallowed"] = s3[1] > s0[1] and s3[2] == s0[2]
        res["alive before Alt+F4"] = g.alive()
        # 4. Alt+F4: the game closes
        s0 = smv()
        alt(True); g.step(2); post(0x0104, 0x73, 1 | (0x3e << 16) | ALT)
        t_end = time.time() + 20; s4 = s0
        while time.time() < t_end and g.alive():
            try: s4 = smv(); g.step(1, timeout=5)
            except Exception as e: print("   (step after Alt+F4: %s)" % e); time.sleep(0.5)
        closed = not g.alive()
        print("4. Alt+F4: sysmenu %s -> %s, game closed %s" % (s0, s4, closed))
        # (its F4 key-down / SC_CLOSE counts can't be read once the game is gone: the closing is the proof)
        res["4. Alt+F4 closes the game"] = closed
    except Exception as e:
        if not closed: print("error:", e); res["ran"] = False
    finally:
        try: g.close()
        except Exception: pass
    for k, v in res.items(): print("%-52s %s" % (k, "ok" if v else "FAIL"))
    ok = len(res) >= 8 and all(res.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
