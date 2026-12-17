"""Probe (saves-solid): where does an SMG / rifle reserve live? C1_4 + giveall, no save.
Remove AmmoSMG -> Uzi reserve; add it back (by template) -> does the item stay, Uzi reserve; set Uzi reserve -> sticks?"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import test_checkpoint as tc
import test_saves_all_levels as al

def state(g, tag):
    inv = tc.inventory(g)
    ammo = [(nm, a) for _, nm, a in inv if nm.startswith("Ammo") or nm in ("Uzi", "M16A2", "PistolAmmo", "Hardballer")]
    print("  %-28s %s" % (tag, ammo)); sys.stdout.flush()
    return {nm: w for w, nm, _ in inv}

def main():
    g = headless.Game(None, cmds=["god 1", "invisible 1", "giveall"], lock=True, timeout=240, own_profile=True, plugins=[tc.ASI])
    try:
        al.to_level(g, al.ROW["C1_4"], True)
        g.plugin_call(tc.ASI, "c47menu_sv_set_difficulty", (0,))
        for i in range(6):
            if not (g.plugin_call(tc.ASI, "c47menu_sv_state", ()) >> 1) & 1: break
            g.press("esc"); tc.run(g, 5.0)
        tc.run(g, 3.0); tc.keep_alive(g)
        w = state(g, "giveall")
        # template names: the Items_Group child that holds the model
        grp_names = {}
        for nm, wr in w.items():
            if nm.startswith("Ammo") or nm in ("Uzi", "PistolAmmo"):
                try:
                    mdl = g.p.u32(wr + 0x70); par = g.p.u32(mdl + 0x44)
                    grp_names[nm] = (tc._name(g, par), tc._name(g, g.p.u32(par + 0x44)) if par else "-")
                except OSError as e: grp_names[nm] = repr(e)
        print("  model parents:", grp_names)
        for nm in ("AmmoSMG", "AmmoRifle556", "AmmoRifle762"): tc.take(g, w[nm]); tc.run(g, 0.5)
        w = state(g, "3 ammo items removed")
        mgr = g.p.u32(g.sysinterface() + 0x59); db = g.remote.call(tc._vf(g, mgr, 0x30), (), this=mgr)
        out = g.remote.alloc(bytes(4)); g.remote.call(tc._vf(g, db, 0x9c), (g.remote.alloc(b"Items_Group" + bytes(1)), out), this=db)
        grp = g.obj(g.p.u32(out)); amt = None; kids = {}
        t = g.p.u32(grp + 0x70)
        while t:
            if tc._name(g, t) == "Ammonition":
                amt = t; c = g.p.u32(t + 0x70)
                while c: kids[tc._name(g, c)] = c; c = g.p.u32(c + 0x48)
            t = g.p.u32(t + 0x48)
        h = g.hero(); add = tc._msg(g, "MSG_ADDITEMTOINVENTORY")
        for tag, ammo, gun, a, b in (("(template, child ref)", "AmmoSMG", "Uzi", g.p.u32(amt - 4), g.p.u32(kids["AmmoSMG"] - 4)),
                                     ("(child ref, 0)", "AmmoRifle556", "M16A2", g.p.u32(kids["AmmoRifle556"] - 4), 0),
                                     ("(template, 1)", "AmmoRifle762", "KalashnikovAK47", g.p.u32(amt - 4), 1)):
            try:
                g.remote.call(tc._vf(g, h, 0x268), (add, a, b), this=h); tc.run(g, 0.5)
                inv = {nm: (wr, am) for wr, nm, am in tc.inventory(g)}
                if gun in inv: tc.set_reserve(g, inv[gun][0], 44); tc.run(g, 0.5)
                inv = {nm: (wr, am) for wr, nm, am in tc.inventory(g)}
                print("  add %-22s for %-13s: %s in list %s, %s reserve after set 44: %s" % (tag, ammo, ammo, ammo in inv, gun, inv.get(gun, (0, None))[1]))
                sys.stdout.flush()
            except Exception as e: print("  add %s: %r" % (tag, e))
    finally:
        g.close()

if __name__ == "__main__":
    main()
