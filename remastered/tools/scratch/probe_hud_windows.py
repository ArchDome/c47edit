"""Probe (FIXES 020 HUD zoom margins): C1_4 at 1280x720, c47hud Scale=1 then 1.5; lists the shown top-level HUD
windows (parent not a shown window): name, top-left (+8/+0xc) and size (2x +0x20/+0x24) in layout units, and the
margin to the nearest layout edge. Layout size = ZSysInterface +0x19/+0x1d."""
import os, shutil, struct, sys, uuid
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
ASI = os.environ.get("C47HUD_ASI") or os.path.join(C47, "mod", "assets", "plugins", "c47hud.asi")

def windows(g):
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    out = {}
    for p in set(int(x) for x in raw[(raw != 0) & (raw != 0xffffffff)]):
        try:
            vt = g.p.u32(p); fl = g.p.u32(p + 0x3c); par = g.p.u32(p + 0x44)
            try: nm = g.p.cstr(g.p.u32(p + 0x34), 40) or "<%08x>" % vt
            except (OSError, UnicodeDecodeError): nm = "<%08x>" % vt
            x, y, hw, hh = struct.unpack("<ff", g.p.read(p + 8, 8)) + struct.unpack("<ff", g.p.read(p + 0x20, 8))
        except (OSError, UnicodeDecodeError, struct.error):
            continue
        if not (0 < len(nm) < 40) or not all(32 <= ord(c) < 127 for c in nm): continue
        out[p] = (vt, fl, nm, par, x, y, 2 * hw, 2 * hh)
    return out

for scale in sys.argv[1:] or ("1", "1.5"):
    d = os.path.join(headless.RUNS, "plug_" + uuid.uuid4().hex[:6]); os.makedirs(d)
    shutil.copy2(ASI, os.path.join(d, "c47hud.asi"))
    open(os.path.join(d, "c47hud.ini"), "w").write("[HUD]\nScale=%s\n" % scale)
    try:
        g = headless.Game("C1_4", cmds=["god 1"], res="1280x720", plugins=[os.path.join(d, "c47hud.asi")], lock=True)
        try:
            g.advance(3)
            # the harness loads the level before c47hud has written the layout size (the real game has the main menu
            # first): stock Shift+Esc (QuitLevel) reloads it, now laid out at the scaled size
            g.key_down("run"); g.step(3); g.press("esc"); g.step(3); g.key_up("run"); g.advance(8)
            g.shot(os.path.join(TOOLS, "test-results", "hud_windows_%s.png" % scale))
            if os.environ.get("PROBE_KEYS"): g.press("1"); g.advance(1.5)
            W, H = struct.unpack("<ii", g.p.read(g.sysinterface() + 0x19, 8))
            ws = windows(g)
            print("scale", scale, "layout", W, H)
            for p, (vt, fl, nm, par, x, y, w, h) in sorted(ws.items(), key=lambda kv: kv[1][2]):
                if abs(x - (W - 175)) < 0.6 or abs(x - (W - 339)) < 0.6 or abs(y - 32) < 0.01:
                    chain = []; q = par
                    while q in ws and len(chain) < 6: chain.append(ws[q][2]); q = ws[q][3]
                    print("  # %08x %-20s fl %08x x %7.1f y %7.1f w %6.1f h %6.1f chain %s" % (p, nm, fl, x, y, w, h, chain))
                if ws.get(par, (0, 0, ""))[2] in ("IngameDisplay", "NEWWeaponDisplay", "ActionGroup", "AmmoDisplay") and fl & 0x100000:
                    print("  * %08x %-20s fl %08x x %7.1f y %7.1f w %6.1f h %6.1f parent %s" % (p, nm, fl, x, y, w, h, ws.get(par, (0,0,"-"))[2]))
                if not fl & 0x100000: continue
                if par in ws and ws[par][1] & 0x100000: continue          # child of a shown window
                if w <= 0 or h <= 0 or w > W * 0.9: continue
                print("  %08x vt=%08x %-24s x %7.1f y %7.1f w %6.1f h %6.1f  L %5.1f R %5.1f T %5.1f B %5.1f" % (
                    p, vt, nm, x, y, w, h, x, W - x - w, y, H - y - h))
        finally:
            g.close()
    finally:
        shutil.rmtree(d, ignore_errors=True)
