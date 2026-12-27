"""Automated headless test: the shop's [FILL] label code survives a stale Equipment-page pointer (playtest 034: entering
C3_1 after dying in C4_1 crashed at c47menu+0x38211 - ammo_fill.rs af_label read a font holder from the old, freed
page and called its vfunc 0x4b0 through a null vtable).

Why the other tests missed it: each starts one level in a fresh game; the crash needs a shop visit, then another
briefing laptop in the same session, with the freed page's memory reused.

Route: C1_2 -> laptop Equipment page (c47menu [Menu] AmmoFill=1). Then c47menu_ammo_poke_state points the plugin's
page state at a fake object built like the crash (its +0xe holds an object whose vtable is 0) and the worker's next
label check (WM_AF, every 200 ms while the laptop is up) runs on it. Expected: the game lives, the plugin drops the
bad state (c47menu_ammo_state -> 0).
`--asi PATH`: test another c47menu.asi (an unfixed build with the exports crashes here - checked 2026-12-17).
"""
import os, sys, shutil, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless

RUN_ALONE = True      # menu route
OUT = os.path.join(TOOLS, "test-results")
SRC = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
PLUG = os.path.join(OUT, "shop_stale_plugin")
MUTATE = [("ini", "c47menu", "Menu", "AmmoFill", "0")]   # tests/mutate.py (batch 11: tasks/notes/audit-batch11.md)   # set-up only: the stale-pointer guard has no switch

def main():
    src = sys.argv[sys.argv.index("--asi") + 1] if "--asi" in sys.argv else SRC     # --asi: an unfixed build (expected to crash)
    os.makedirs(PLUG, exist_ok=True); shutil.copy2(src, os.path.join(PLUG, "c47menu.asi"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f:
        f.write("[Menu]\nAmmoFill=1\nDualBuy=0\n")
    asi = os.path.join(PLUG, "c47menu.asi")
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, plugins=[asi])
    res = {}
    try:
        def call(name, *a):
            try: return g.plugin_call(asi, name, a)
            except Exception as e: print("%s: %s" % (name, e)); return None
        g.menu_start_level("C1_2", laptop_pages=4)                        # .. Equipment page
        g.advance(2)
        lab0 = call("c47menu_ammo_label") or 0
        real = call("c47menu_ammo_state") or 0
        print("Equipment page: state %#x, label %#x" % (real, lab0))
        res["real page seen"] = real != 0 and lab0 != 0
        holder = g.remote.alloc(bytes(64))                                # vtable 0, as in the crash (eax 0)
        fake = g.remote.alloc(bytes(0x100))
        g.p.write(fake + 0xe, struct.pack("<I", holder))
        old = call("c47menu_ammo_poke_state", fake)
        g.advance(2)                                                      # several WM_AF label checks
        alive = g.alive()
        now = call("c47menu_ammo_state") if alive else None
        print("poked fake state %#x (was %#x): alive %s, state now %s" % (fake, old or 0, alive, None if now is None else "%#x" % now))
        res["alive after the stale state"] = alive
        res["stale state dropped"] = alive and now == 0
        res["still alive 3 s later"] = alive and (g.advance(3) or True) and g.alive()
    finally:
        g.close()
    print(res)
    ok = all(res.values()) and len(res) == 4
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
