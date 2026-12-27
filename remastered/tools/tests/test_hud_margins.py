"""Automated headless test: the scaled HUD keeps the stock edge gaps (c47menu hud_edges.rs; FIXES 020 "HUD zoom: right
element (inventory) drifts inward when zoomed. Keep the edge margins fixed, elements grow inwards").

Boots to the main menu with c47hud (Scale=1.5, 1280x720 -> layout 853x480) and c47menu, starts C1_2 from the level list
(the HUD is laid out at the scaled size, as in the real game), then reads the top HUD's windows (position +8/+0xc,
relative to the parent) and turns them into real pixels (x s):
  - NEWWeaponDisplay (the whole top HUD) top gap = 3 px, as at 1x (stock: 3 x 1.5 = 4.5)
  - ActionGroup (health, left) left gap = 10 px (stock: 15)
  - AmmoDisplay (weapon icon, right) at real width - 73 x s + 10 x (s - 1): right gap 10 px (stock: 15)
  - ActiveGroup (weapon box) keeps its stock 102 layout units left of the icon (73 - 175), scaled
  - the stub ran (c47menu_hud_edges) and the worker pass found the windows (c47menu_hud_edges_stage 3)
Env: HUD_MARGINS_SCALE (1.5), HUD_MARGINS_RES (1280x720), HUD_MARGINS_OFF=1 (fix off, for before shots).
Shot: test-results/hud_margins_<scale>_<res>[_off].png.  exit code 0 = pass
"""
import os, shutil, struct, sys, uuid
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
MENU = os.path.join(C47, "mod", "assets", "plugins", "c47menu.asi")
HUD = os.path.join(C47, "mod", "assets", "plugins", "c47hud.asi")
MUTATE = [("ini", "c47menu", "Menu", "HudFixedMargins", "0")]   # tests/mutate.py (batch 5 proofs: tasks/notes/test-audit-antigravity.md)
RUN_ALONE = True
OUT = os.path.join(TOOLS, "test-results")
S = float(os.environ.get("HUD_MARGINS_SCALE", "1.5"))     # 1 = stock positions must stay
RES = os.environ.get("HUD_MARGINS_RES", "1280x720")      # the scale is capped at height / 480
OFF = os.environ.get("HUD_MARGINS_OFF") == "1"           # before / after shots: [Menu] HudFixedMargins=0 (checks then fail)

def windows(g, names):
    """{name: [(ptr, x, y, parent ptr)]} of the shown windows with those names."""
    p = g.p; out = {}
    raw = struct.unpack("<%dI" % 0x40000, p.read(p.u32(g._sysmem() + 0xd), 0x40000 * 4))
    for o in set(raw):
        if not o or o == 0xffffffff: continue
        try:
            nm = p.cstr(p.u32(o + 0x34), 40)
            if nm not in names: continue
            if nm not in ("NEWWeaponDisplay", "ActiveGroup") and not p.u32(o + 0x3c) & 0x100000: continue   # (those two lack that bit)
            x, y = struct.unpack("<2f", p.read(o + 8, 8))
            out.setdefault(nm, []).append((o, x, y, p.u32(o + 0x44)))
        except OSError:
            continue
    return out

def main():
    os.makedirs(OUT, exist_ok=True)
    d = os.path.join(headless.RUNS, "plug_" + uuid.uuid4().hex[:6]); os.makedirs(d)
    shutil.copy2(HUD, os.path.join(d, "c47hud.asi"))
    open(os.path.join(d, "c47hud.ini"), "w").write("[HUD]\nScale=%s\n" % S)
    shutil.copy2(MENU, os.path.join(d, "c47menu.asi"))
    if OFF: open(os.path.join(d, "c47menu.ini"), "w").write("[Menu]\nHudFixedMargins=0\n")
    menu = os.path.join(d, "c47menu.asi")
    tag = "%s_%s%s" % (S, RES, "_off" if OFF else "")
    checks = []
    try:
        g = headless.Game(None, lock=True, timeout=200, own_profile=True, unique_class=True, res=RES,
                          plugins=[os.path.join(d, "c47hud.asi"), menu])
        try:
            for s in "w3,esc,w3,esc,w4,esc,w4,esc,w4".split(","):
                if s.startswith("w"): g.advance(float(s[1:]))
                else: g.press(s)
            g.menu_start_level("C1_2")
            for _ in range(12):                               # laptop pages (Enter = next) up to the mission
                if windows(g, ("AmmoDisplay",)): break
                g.press("enter"); g.advance(3)
            g.advance(4)
            W, H, CW, CH = struct.unpack("<4i", g.p.read(g.sysinterface() + 0x19, 16))
            s = CW / W
            ws = windows(g, ("NEWWeaponDisplay", "ActionGroup", "AmmoDisplay", "ActiveGroup"))
            g.shot(os.path.join(OUT, "hud_margins_%s.png" % tag))
            dbg = g.plugin_call(menu, "c47menu_hud_edges", ())
            stage = g.plugin_call(menu, "c47menu_hud_edges_stage", ())
            for nm, lst in sorted(ws.items()):
                for o, x, y, pa in lst: print("  %-18s %08x x %8.2f y %6.2f parent %08x" % (nm, o, x, y, pa))
            checks.append(("layout %dx%d of %dx%d (s %.3f)" % (W, H, CW, CH, s), (W, H), abs(s - S) < 0.01 * S))
            checks.append(("stub ran (calls, worker re-places)", (dbg >> 16, dbg & 0xffff), dbg >> 16 > 0))
            checks.append(("worker found the windows (stage 3)", stage, stage == 3))
            par = {o: (x, y) for o, x, y, _ in ws.get("NEWWeaponDisplay", [])}
            def real(nm):
                """(real x, real y) of the first `nm` whose parent is a NEWWeaponDisplay."""
                for o, x, y, pa in ws.get(nm, []):
                    if pa in par: return ((par[pa][0] + x) * s, (par[pa][1] + y) * s), par[pa]
                return None, None
            ag, pxy = real("ActionGroup")
            am, _ = real("AmmoDisplay")
            ab, _ = real("ActiveGroup")
            checks.append(("top HUD found", (ag, am, ab), None not in (ag, am, ab)))
            if None not in (ag, am, ab):
                checks.append(("top gap 3 px (container y x s)", round(pxy[1] * s, 2), abs(pxy[1] * s - 3) < 0.05))
                checks.append(("left gap: ActionGroup at real x 10", round(ag[0], 2), abs(ag[0] - 10) < 0.05))
                want = CW - 73 * s + 10 * (s - 1)
                checks.append(("right gap: AmmoDisplay at %.1f" % want, round(am[0], 2), abs(am[0] - want) < 0.05))
                checks.append(("weapon box 102 x s left of the icon", round(am[0] - ab[0], 2), abs(am[0] - ab[0] - 102 * s) < 0.05))
        finally:
            g.close()
    finally:
        shutil.rmtree(d, ignore_errors=True)
    for name, got, ok in checks:
        print("%-4s %-50s %s" % ("ok" if ok else "FAIL", name, got))
    ok = len(checks) == 8 and all(c[2] for c in checks)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
