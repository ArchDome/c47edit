"""Automated headless test: the write trap on HitmanDlc's data (c47menu data_trap.rs; [Menu] DataTrap, PlaytestDebug only).

The Jade Figurine crash (playtests 030, 042) comes from the item type table or the string "rItem" being overwritten, by whom is
not known. The trap makes the two pages (rva 0x220000, 0x23c000) read-only; a write is caught, logged and let through.
Game 1 (C1_4, lockstep), PlaytestDebug=1:
  1. both pages are read-only, a "trap" line in the session log says so, known spots as shipped;
  2. HitmanDlc's own code (0x0fe80320: mov [arg1],ecx ... mov [arg1+4],arg2) is made to write 8 bytes into each page (and to put them back), once
     on another thread and once on the GAME thread: the bytes arrive, the log names writer (HitmanDlc.dlc+0x001c0324),
     target and the bytes before / after, no KNOWN SPOT; the pages are read-only again afterwards;
  3. the same write onto the type table's letter count (0x23c4a8): KNOWN SPOT in the log, and in the crash report;
  4. a page made writable from outside and changed is noticed too, without a writer;
  5. four threads write into both pages without a pause for 6 s (single writes and rep movsb over the page's start) while the
     game steps on and the trap keeps closing the pages: every write gets through (each thread counts), nothing crashes.
Game 2, DataTrap=0: the pages keep their protection, the same writes work, no "trap" line.
Game 3, PlaytestDebug=0 with DataTrap=1: the same as game 2.
A normal session with the trap on: test_data_trap_session.py.
MUTATE DataTrap=0 -> red at 1.   exit 0 = pass
"""
import ctypes, glob, json, os, shutil, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless, mem

MUTATE = [("ini", "c47menu", "Menu", "DataTrap", "0")]
SRC = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
PAGES = (0x220000, 0x23c000); COUNT = 0x23c4a8
WRITE8 = 0x0fe80320 - 0x0fcc0000                       # thiscall (dst, b): [dst] = ecx ; [dst+4] = b
FEED = os.path.join(headless.GAME, "Feedback")

def plugin(tag, ini):
    d = os.path.join(TOOLS, "test-results", "data_trap_" + tag); os.makedirs(d, exist_ok=True)
    asi = shutil.copy2(SRC, os.path.join(d, "c47menu.asi"))
    with open(os.path.join(d, "c47menu.ini"), "w") as f: f.write("[Menu]\n" + ini)
    return asi

class Log:
    """The trap's lines in the session log since this object was made. The log is shared by every game of this install, so
    another test running beside this one can add its "data trap on" line: that one is asked for apart."""
    def __init__(self): self.at = {f: os.path.getsize(f) for f in glob.glob(os.path.join(FEED, "session_*.jsonl"))}
    def trap(self, on=False):
        out = []
        for f in sorted(glob.glob(os.path.join(FEED, "session_*.jsonl"))):
            with open(f, "rb") as h: h.seek(self.at.get(f, 0)); data = h.read().decode("latin-1")
            for l in data.splitlines():
                if '"e":"trap' in l: e = json.loads(l); out.append((e["e"], e["d"]))       # json: the line must be whole
        return [x for x in out if x[1].startswith("data trap on") == on]

def prot(g):
    dlc = g.p.modules()["hitmandlc.dlc"]; o = []
    for a in PAGES:
        m = mem.MEMORY_BASIC_INFORMATION(); mem.k32.VirtualQueryEx(g.p.h, ctypes.c_void_p(dlc + a), ctypes.byref(m), ctypes.sizeof(m)); o.append(m.Protect)
    return o

def trap(g, asi):
    """c47menu_trap: (pages read-only, writes caught, logged, writer, target rva, state, found writable, -)"""
    k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
    a = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(b"c47menu_trap\0")))
    return [g.p.u32(a + 4 * i) for i in range(8)]

def until(f, secs=6.0):                                 # the plugin's worker runs in real time
    end = time.time() + secs
    while time.time() < end:
        if f(): return True
        time.sleep(0.05)
    return bool(f())

def spare(g, page):
    """(rva, its 16 bytes) to write to, away from the known spots: zeros if the page has any, else its last bytes (page
    0x220000 is all strings; the game stands still between the write and the putting back)."""
    dlc = g.p.modules()["hitmandlc.dlc"]; b = g.p.read(dlc + page, 4096)
    i = next((i for i in range(0xff0, 0, -16) if b[i:i + 16] == bytes(16) and abs(page + i - COUNT) > 64), 0xff0)
    return page + i, b[i:i + 16]

def write8(g, rva, v, thread="other"):
    dlc = g.p.modules()["hitmandlc.dlc"]; P = lambda x: headless.struct.pack("<I", x & 0xffffffff)
    a, b = headless.struct.unpack("<II", v)
    if thread == "other": g.remote.call(dlc + WRITE8, (dlc + rva, b), this=a); return
    # stdcall stub(arg): pushad ; push b ; push dst ; mov ecx, a ; mov eax, fn ; call eax ; popad ; ret 4
    g.game_thread_call(g.remote.alloc(b"\x60\x68" + P(b) + b"\x68" + P(dlc + rva) + b"\xb9" + P(a) + b"\xb8" + P(dlc + WRITE8) + b"\xff\xd0\x61\xc2\x04\x00"), 0)

def hammer(g, asi, secs=6.0):
    """Threads in the game, each: until GetTickCount passes the end: a write + a rep movsb of a spare range's own bytes onto itself."""
    P = lambda x: headless.struct.pack("<I", x & 0xffffffff); k = headless.k32; mods = g.p.modules(); dlc = mods["hitmandlc.dlc"]
    gtc = g.remote.call(mods["kernel32.dll"] + headless.Game._k32["GetProcAddress"], (mods["kernel32.dll"], g.remote.alloc(b"GetTickCount\0")))
    k.CreateRemoteThread.restype = ctypes.c_void_p; c0 = trap(g, asi)[1]; ths = []; end = (g.remote.call(gtc, ()) + int(secs * 1000)) & 0xffffffff
    for i in range(4):
        page = PAGES[i & 1]; rva, was = spare(g, page); cnt = g.remote.alloc(bytes(4))
        src = g.remote.alloc(g.p.read(dlc + page - 4, 36))          # 4 bytes before the page, 32 in it, as they are
        code = (b"\xb8" + was[8:12] + b"\xa3" + P(dlc + rva + 8)                                    # mov eax, v ; mov [spare+8], eax
                + b"\xbe" + P(src) + b"\xbf" + P(dlc + page - 4) + b"\xb9" + P(36) + b"\xfc\xf3\xa4"   # mov esi, edi, ecx ; cld ; rep movsb
                + b"\xff\x05" + P(cnt) + b"\xb8" + P(gtc) + b"\xff\xd0\x3d" + P(end))                 # inc [cnt] ; call GetTickCount ; cmp eax, end
        code = b"\x56\x57" + code + b"\x0f\x82" + P(-(len(code) + 6)) + b"\x5f\x5e\x33\xc0\xc2\x04\x00"   # push esi, edi ; loop: ... ; jb loop ; pop ; xor eax ; ret 4
        h = k.CreateRemoteThread(ctypes.c_void_p(int(g.p.h)), None, ctypes.c_size_t(0), ctypes.c_void_p(g.remote.alloc(code)), None, 0, None); ths.append((h, cnt))
    g.advance(8.0)
    done = [k.WaitForSingleObject(ctypes.c_void_p(h), 10000) == 0 for h, _ in ths]; n = [g.p.u32(c) for _, c in ths]
    until(lambda: prot(g) == [2, 2]); g.advance(1.0); t = trap(g, asi)
    print("5 hammer: threads done %s, rounds %s, writes caught %d, trap %s" % (done, n, t[1] - c0, t))
    return all(done) and min(n) > 100000 and t[1] - c0 >= 20 and prot(g) == [2, 2] and g.alive()

def deliberate(res):
    asi = plugin("on", "PlaytestDebug=1\nDataTrap=1\nDataHeal=0\n"); log = Log()   # DataHeal (test_data_heal.py) would put the known spot back first
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[asi])
    try:
        g.advance(1.0); dlc = g.p.modules()["hitmandlc.dlc"]
        until(lambda: trap(g, asi)[5] != 0, 10); t = trap(g, asi); print("trap state", t, "protection", [hex(x) for x in prot(g)])
        res["1 both pages read-only"] = t[0] == 3 and t[5] == 1 and prot(g) == [2, 2]
        res["1 logged as on, spots as shipped"] = any("data trap on, known spots as shipped" in d for _, d in log.trap(on=True))
        if not res["1 both pages read-only"]: return
        for page, thread in ((PAGES[0], "other"), (PAGES[1], "game")):
            rva, was = spare(g, page); new = b"\x11\x22\x33\x44\x55\x66\x77\x88"; tag = "2 +%#x, %s thread: " % (rva, thread)
            n0 = len(log.trap()); c0 = trap(g, asi)[1]
            write8(g, rva, new, thread); got = g.p.read(dlc + rva, 8)
            until(lambda: len(log.trap()) >= n0 + 3 and prot(g) == [2, 2]); lines = log.trap()[n0:]
            print(tag); [print("   ", *l) for l in lines]
            first = lines[0][1] if lines else ""; by = next((d for e, d in lines if e == "trapbytes"), "")
            res[tag + "the write arrives"] = got == new
            res[tag + "writer and target logged"] = ("HitmanDlc.dlc+0x001c0324 wrote to HitmanDlc+0x%08x," % rva) in first and "KNOWN" not in first
            res[tag + "bytes before and after"] = "line before: " + was.hex(" ") in first and "-> 11 22 33 44" in by
            res[tag + "read-only again"] = prot(g) == [2, 2] and trap(g, asi)[1] > c0
            write8(g, rva, was[:8], thread); until(lambda: prot(g) == [2, 2]); time.sleep(0.2)
        old = g.p.read(dlc + COUNT, 8); n0 = len(log.trap())
        write8(g, COUNT, b"\x02" + old[1:]); buf = g.remote.alloc(bytes(320)); g.plugin_call(asi, "c47menu_pt_fake_crash", (buf,))
        write8(g, COUNT, old); until(lambda: len(log.trap()) >= n0 + 3 and prot(g) == [2, 2]); time.sleep(0.3); lines = log.trap()[n0:]
        print("3 known spot"); [print("   ", *l) for l in lines]
        rep = open(g.p.read(buf, 320).split(b"\0")[0].decode("latin-1"), encoding="latin-1").read()
        print("\n".join(l for l in rep.splitlines() if "wrote to" in l or "data trap" in l or "   from" in l))
        res["3 known spot named"] = any("wrote to HitmanDlc+0x0023c4a8 = KNOWN SPOT type table, row r" in d for _, d in lines)
        res["3 in the crash report"] = "HitmanDlc.dlc+0x001c0324 wrote to HitmanDlc+0x0023c4a8 = KNOWN SPOT" in rep and "20 20 20 72 02 00" in rep
        res["3 put back"] = g.p.read(dlc + COUNT, 8) == old
        rva, was = spare(g, PAGES[0]); n0 = len(log.trap())
        g.patch_memory(dlc + rva, b"\x5a"); until(lambda: len(log.trap()) > n0 and prot(g) == [2, 2]); lines = log.trap()[n0:]
        print("4 from outside"); [print("   ", *l) for l in lines]
        res["4 change without a fault noticed"] = any("made writable by someone: 1 bytes changed from +0x%08x" % rva in d for _, d in lines) and prot(g) == [2, 2]
        g.patch_memory(dlc + rva, was[:1])
        res["5 all hammering threads finish, the game lives"] = hammer(g, asi)
    finally: g.close()

def switched_off(res, tag, ini):
    asi = plugin(tag, ini); log = Log()
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[asi])
    try:
        g.advance(1.0); time.sleep(2.5); dlc = g.p.modules()["hitmandlc.dlc"]; p = prot(g)
        rva, was = spare(g, PAGES[1]); write8(g, rva, b"\x11" * 8); got = g.p.read(dlc + rva, 8); write8(g, rva, was[:8]); time.sleep(0.5); g.advance(1.0)
        print(tag, "protection", [hex(x) for x in p], "trap", trap(g, asi), log.trap())
        res[tag + ": nothing protected"] = all(x & 0xcc for x in p) and trap(g, asi)[0] == 0 and trap(g, asi)[1] == 0
        res[tag + ": writes as ever, nothing logged"] = got == b"\x11" * 8 and trap(g, asi)[2] == 0 and not log.trap() and g.alive()
    finally: g.close()

def main():
    res = {}; deliberate(res)
    if all(res.values()):
        switched_off(res, "off", "PlaytestDebug=1\nDataTrap=0\n")
        switched_off(res, "not a playtest build", "PlaytestDebug=0\nDataTrap=1\n")
    for k, v in res.items(): print("%-60s %s" % (k, "ok" if v else "FAIL"))
    ok = all(res.values()) and len(res) == 19
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
