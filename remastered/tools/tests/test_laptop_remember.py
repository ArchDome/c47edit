"""Automated headless test: the laptop's kept page (c47menu lappage.rs, ini [Menu] LaptopRemember) never sends the
laptop into the playtest 017 crash (stack overflow at HitmanDlc +0x1be54d, endless StateMain enter/exit recursion) and
never reopens on a blank page.

Owner's sequence (C1_4, in mission): open the laptop, page to the end, close, reopen (blank page), close, reopen (crash).
The harness cannot open the IN-MISSION laptop (posted ShowLaptop keys do nothing, and pushing the laptop scene
ourselves stops the lockstep frames), so this drives the same mechanism on C1_4's laptop scene loaded directly:
  1. page with Enter; at each page read what LaptopRemember would keep (c47menu_laptop_cur) - must be a "<page>Base"
     state (never StateMain, never a bare page);
  2. "close + reopen": write the kept name as sStateOverride on the game thread (c47menu_laptop_test_go, the write the
     plugin does when the laptop closes) from another page; the StateController applies it on its next update, as at
     a reopen. The game must live and the laptop must be back on the kept page (not blank);
  3. again (the owner's second close + reopen).
`--stock` = the old kept name, "StateMain" (what the old scan of shown "State*" objects took: StateMain is always
shown and first in the object table) -> the game dies (expected FAIL).   exit 0 = pass
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
RUN_ALONE = True                    # laptop + Enter paging
STOCK = "--stock" in sys.argv   # the old kept name "StateMain" (playtest 017 crash)
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (batch 6 notes; LaptopRemember=0 would stay green: the test drives the page logic through its own exports)

def main():
    stock = STOCK
    g = headless.Game("C1_HongKong/C1_4_Laptop.zip", lock=True, plugins=[ASI])
    ok = False
    try:
        def cur():
            buf = g.remote.alloc(bytes(48)); g.plugin_call(ASI, "c47menu_laptop_cur", (buf,))
            return g.p.read(buf, 48).split(b"\0")[0].decode("latin-1")
        k32 = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
        go = g.remote.call(k32, (g.plugin_handles[ASI], g.remote.alloc(b"c47menu_laptop_test_go\0")))
        def page():
            g.step(1); g.press("enter"); g.advance(1.5)
        def reopen(name):
            g.plugin_call(ASI, "c47menu_laptop_test_state", (g.remote.alloc(name.encode() + b"\0"),))
            g.game_thread_call(go, 1)
            g.advance(2.0)
        g.advance(3)
        kept = []
        for i in range(4):                                  # Mission, Target, (greeting), Equipment; a 5th Enter exits
            page(); kept.append(cur())
        print("kept per page:", kept)
        names = [k for k in kept if k]
        good = len(names) >= 2 and all(k.startswith("State") and k.endswith("Base") and k != "StateMainBase" for k in names)
        first = "StateMain" if stock else names[0]
        alive = True; back = []
        for n in range(2):                                  # close + reopen, twice
            try:
                reopen(first)
                back.append(cur())
            except (RuntimeError, OSError, TimeoutError) as e:
                print("reopen %d with %s: game died (%s)" % (n + 1, first, type(e).__name__)); alive = False; break
            print("reopen %d with %s: alive, page now %s" % (n + 1, first, back[-1] or "(none)"))
            if n == 0:
                try: page()                                 # move off the page before the second reopen
                except (RuntimeError, OSError, TimeoutError): alive = False; break
        mapok = False
        if alive:                                           # (every mode: with `not stock` here --stock was red by construction) the map key's redirect writes StateLocationBase (lappage.rs)
            try: reopen("StateLocationBase"); mapok = g.alive()
            except (RuntimeError, OSError, TimeoutError): pass
            print("map key's page StateLocationBase: alive=%s" % mapok)
        ok = good and alive and g.alive() and len(back) == 2 and all(b == first for b in back) and mapok
        if ok: g.shot(os.path.join(TOOLS, "test-results", "laptop_remember.png"))
    finally:
        try: g.close()
        except Exception: pass
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
