"""Probe (a2-buymenu, 2x box): does the laptop charge from the shop entry's price field? Real menu -> C1_2 Equipment
page; find the StateEquipment state object (its window "StateEquipment" sits at state+8; the entry map at +0x54,
vfunc 0x20(row flags) -> node, entry = node+4: +4 price, +0x2c selected). Tick the Hardballer row, then double its
entry price, untick + tick again; a screen after each step (the MERCERS counter). Hitman.sav restored."""
import os, sys, shutil, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from test_laptop_previews import centre, objects
from c47_ragdoll_find import scan

OUT = os.path.join(TOOLS, "test-results"); os.makedirs(OUT, exist_ok=True)
HB = 0x01020001

def main():
    sav = os.path.join(headless.GAME, "Hitman.sav"); bak = sav + ".rrtest"; shutil.copy2(sav, bak)
    try:
        g = headless.Game(None, lock=True, timeout=150, own_profile=True)
        try:
            g.menu_start_level("C1_2", laptop_pages=4); g.advance(2)
            dlc = g.p.modules()["hitmandlc.dlc"]; rb = lambda a: dlc + (a - 0x0fcc0000)
            wins = [p for p, nm in objects(g) if nm == "StateEquipment"]
            print("StateEquipment windows:", [hex(w) for w in wins])
            state = None
            for w in wins:
                for a in scan(g, w):
                    c = a - 8
                    try: vt, mp = g.p.u32(c), g.p.u32(c + 0x54)
                    except OSError: continue
                    if dlc <= vt < dlc + 0x400000 and dlc <= mp < dlc + 0x400000:
                        state = c; print("state %#x vt %#x map vt %#x" % (c, vt - dlc + 0x0fcc0000, mp - dlc + 0x0fcc0000)); break
                if state: break
            if not state: print("no state found"); return
            def entry():
                node = g.remote.call(g.p.u32(g.p.u32(state + 0x54) + 0x20), (HB,), this=state + 0x54)
                return node + 4 if node else 0
            e = entry(); print("entry %#x price %d sel %d flags %#x" % (e, g.p.u32(e + 4), g.p.read(e + 0x2c, 1)[0], g.p.u32(e + 0x28)))
            box = [centre(g, p) for p, nm in objects(g) if nm.startswith("Checkbutton_AMT")]
            print("Hardballer box", box)
            def shot(tag): g.menu_point(320, 330); g.advance(0.5); g.shot(os.path.join(OUT, "money_%s.png" % tag))
            shot("0_start")
            sel = g.p.read(e + 0x2c, 1)[0]
            if not sel: g.menu_click(*box[0]); g.advance(1)
            print("after tick: sel %d" % g.p.read(e + 0x2c, 1)[0]); shot("1_ticked")
            price = g.p.u32(e + 4); g.p.write(e + 4, struct.pack("<I", price * 2)); g.advance(1)
            shot("2_price_doubled")
            g.menu_click(*box[0]); g.advance(1); print("untick: sel %d" % g.p.read(e + 0x2c, 1)[0]); shot("3_unticked")
            g.menu_click(*box[0]); g.advance(1); print("tick: sel %d" % g.p.read(e + 0x2c, 1)[0]); shot("4_ticked_double")
            g.p.write(e + 4, struct.pack("<I", price)); g.advance(1); shot("5_price_back")
        finally:
            g.close()
    finally:
        os.replace(bak, sav)

if __name__ == "__main__":
    main()
