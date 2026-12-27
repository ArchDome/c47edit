"""Automated headless test: the action key can't break out of the fibre-wire strangle (c47turn Garrote section,
c47turn.ini [Garrote] NoActionBreak=1).

A  The real kill of test_garrote_camera (C1_4 stairs guard), no key: the strangle's full length (119 frames).
B  Same, action key at frame 25: the action list's default there is "Take clothes" (the victim also drops his AK ~10
   frames in, "Pickup RifleKalashnikovAK47" is listed too; the list is scrolled with the mouse wheel, which headless
   input can't send). Stock: 47's message handler (HitmanDlc 0xfddeec0, message [hero+0x96d]) starts the clothes
   change at once and the strangle ends after 26 frames. Fixed: the message is dropped while strangling.
G  The gun pickup goes another way (traced: the base handler 0xfda51c0 queues it with 47's vfunc 0x5b0 -> pickup
   animation; the [hero+0x96d] branch is not reached). C1_4 start: the Beretta is dropped at 47's feet, his strangle
   bit (state word +0x3034, 0x8000000) is set from the test, action is pressed: stock he picks the gun up anyway
   (holds an item again, state bit 0x20000000); fixed the request is refused. Then the bit is cleared and action
   pressed again: now he must pick it up (normal pickups untouched).
Pass = B strangles as long as A (+-2 frames, > 90) and ends in the drag, the plugin dropped the message in B and refused
the pickup in G (its counters, read from memory - a remote call mid-run would disturb the lockstep run), 47 holds
nothing after G's first press and the gun after the second.
--stock: without c47turn (expected FAIL).   exit 0 = pass
"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(os.path.dirname(HERE), "re"))
import headless
from test_quick_items import to_row
MUTATE = [("ini", "c47turn", "Garrote", "NoActionBreak", "0")]   # tests/mutate.py (batch 5 proofs: tasks/notes/test-audit-antigravity.md)
RUN_ALONE = "timing"  # timing-sensitive under the full suite's load (2026-11-30): runs after the parallel batch
os.environ["C47_CRASHLOG"] = "0"   # with the crash-catching debugger attached c47turn's counters stay 0 (2026-11-30, cause open: HEADLESS.md)
import test_garrote_camera as C
from pe_util import Bin

STRANGLE, HOLDING = 0x8000000, 0x20000000

def counters(g):
    """c47turn_garrote export straight from memory: (action messages dropped, pickups refused)."""
    b = Bin(C.plugins(False)[0]); exp = b.exports["c47turn_garrote"] - b.base
    d = struct.unpack("<7I", g.p.read(g.p.modules()["c47turn.asi"] + exp, 28)); return d[2], d[6]

def strangle_with_action(stock):
    info = {"dropped": None, "texts": []}
    def f(g, fr, state):
        if fr == 2: g.take_text(dedupe=0)
        if fr == 24: info["texts"] = sorted({x[1] for x in g.take_text(dedupe=0) if "Door" not in x[1]})
        if fr == 25: g.key_down("action")
        if fr == 30: g.key_up("action")
        if fr == 60 and not stock: info["dropped"] = counters(g)
    start, s, lines = C.strangle(stock, f, frames=200, text=True)
    info["length"] = sum(1 for x in s if x[2]); info["drag"] = any("RRDRAGGING 1" in l for l in lines)
    return info

def gun_pickup(stock):
    g = headless.Game("C1_HongKong/C1_4.zip", cmds=["god 1", "invisible 1", "giveall"], timeout=120, lock=True,
                      plugins=C.plugins(stock))
    u32 = headless.u32
    try:
        g.advance(1.0); hero = g.hero()
        st = lambda: g.p.u32(hero + 0x3034)
        to_row(g, "GunBeretta92Silenced")     # by name: the 3rd row became the syringe (8d61930e, 2026-12-23)
        r = headless.wintypes.RECT(); u32.GetClientRect(g.hwnd, headless.ctypes.byref(r))
        centre = ((r.bottom // 2) << 16) | (r.right // 2)
        u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, centre)
        g.advance(1.0); held0 = bool(st() & HOLDING)
        g.press("drop"); g.advance(1.5); dropped = not st() & HOLDING
        g.p.write(hero + 0x3034, struct.pack("<I", st() | STRANGLE)); g.step(1)
        g.press("action")
        for _ in range(40):                                         # keep the bit (nothing ends a fake strangle)
            g.p.write(hero + 0x3034, struct.pack("<I", st() | STRANGLE)); g.step(1)
        during = bool(st() & HOLDING)
        cnt = None if stock else counters(g)
        g.p.write(hero + 0x3034, struct.pack("<I", st() & ~STRANGLE)); g.step(2)
        g.press("action"); g.advance(1.5)
        after = bool(st() & HOLDING)
        return held0 and dropped, during, after, cnt
    finally:
        g.close()

def main():
    stock = "--stock" in sys.argv
    a = C.strangle(stock, lambda g, f, s: None, frames=200)
    la = sum(1 for x in a[1] if x[2])
    b = strangle_with_action(stock)
    setup, during, after, cnt = gun_pickup(stock)
    print("A no key: strangle %d frames" % la)
    print("B action at frame 25 (take clothes): strangle %d frames, action list %s, dropped by c47turn %s, drag %s" % (
        b["length"], b["texts"], b["dropped"], b["drag"]))
    print("G Beretta dropped %s; action while 'strangling': picked up %s (plugin counters %s); after: picked up %s" % (
        setup, during, cnt, after))
    ok = la > 90 and abs(b["length"] - la) <= 2 and b["drag"] and setup and not during and after
    ok = ok and (stock or (b["dropped"][0] >= 1 and cnt[1] >= 1))
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
