"""Scratch: which screens run the laptop-main update (HitmanDlc 0xfd39970), with which [this+0x3e]?
Hooks the function entry with a logging stub (records each new `this`: this, [this+0x3e], [this+0x16]) and walks:
boot -> main menu -> level list -> C1_2 laptop -> Enter pages -> mission. Prints the log after each phase."""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

PREF = 0x0fcc0000; FUNC = 0x0fd39970
g = headless.Game(None, lock=True, timeout=120, own_profile=True, unique_class=True)
try:
    dlc = g.p.modules()["hitmandlc.dlc"]; site = FUNC - PREF + dlc
    assert g.p.read(site, 6) == bytes([0x56, 0x8b, 0xf1, 0x8b, 0x46, 0x3e])
    buf = g.remote.alloc(bytes(4 + 16 * 12))        # count, then 16 x (this, [this+0x3e], [this+0x16])
    # stub: push esi; mov esi,ecx; cmp esi,[last]; je done; mov [last],esi; n=count&15; rec = buf+4+n*12;
    #       store esi, [esi+0x3e], [esi+0x16]; inc count; done: mov eax,[esi+0x3e]; jmp site+6
    last = g.remote.alloc(bytes(4))
    c = bytearray()
    c += bytes([0x56, 0x8b, 0xf1])                                   # push esi ; mov esi,ecx
    c += bytes([0x3b, 0x35]) + struct.pack("<I", last)               # cmp esi,[last]
    je_at = len(c); c += bytes([0x74, 0x00])                         # je done
    c += bytes([0x89, 0x35]) + struct.pack("<I", last)               # mov [last],esi
    c += bytes([0x52, 0x51])                                         # push edx ; push ecx
    c += bytes([0xa1]) + struct.pack("<I", buf)                      # mov eax,[buf]
    c += bytes([0x83, 0xe0, 0x0f])                                   # and eax,15
    c += bytes([0x6b, 0xc0, 0x0c])                                   # imul eax,eax,12
    c += bytes([0x05]) + struct.pack("<I", buf + 4)                  # add eax,buf+4
    c += bytes([0x89, 0x30])                                         # mov [eax],esi
    c += bytes([0x8b, 0x4e, 0x3e, 0x89, 0x48, 0x04])                 # mov ecx,[esi+0x3e] ; mov [eax+4],ecx
    c += bytes([0x8b, 0x4e, 0x16, 0x89, 0x48, 0x08])                 # mov ecx,[esi+0x16] ; mov [eax+8],ecx
    c += bytes([0xff, 0x05]) + struct.pack("<I", buf)                # inc dword [buf]
    c += bytes([0x59, 0x5a])                                         # pop ecx ; pop edx
    c[je_at + 1] = len(c) - (je_at + 2)
    c += bytes([0x8b, 0x46, 0x3e, 0xe9]); stub = g.remote.alloc(bytes(len(c) + 4))
    c += struct.pack("<i", (site + 6) - (stub + len(c) + 4))
    g.p.write(stub, bytes(c))
    jmp = bytes([0xe9]) + struct.pack("<i", stub - (site + 5)) + bytes([0x90])
    g.patch_memory(site, jmp)
    g.capture_log(); seen = 0
    def report(phase):
        global seen
        n = struct.unpack("<I", g.p.read(buf, 4))[0]
        scenes = [l.split(")", 1)[-1].strip() for l in g.take_log() if "Scene" in l]
        print("== %s: %d new this-pointers; scenes %s" % (phase, n - seen, scenes))
        for k in range(seen, n):
            t, f3e, sc = struct.unpack("<III", g.p.read(buf + 4 + (k % 16) * 12, 12))
            print("   this %08x  [+0x3e]=%d  state ctl %08x" % (t, f3e, sc))
        seen = n
    for s in "w3,esc,w3,esc,w4,esc,w4,esc,w4".split(","):
        g.advance(float(s[1:])) if s.startswith("w") else g.press(s)
    report("main menu")
    for s in "enter,w4,enter,w4".split(","):
        g.advance(float(s[1:])) if s.startswith("w") else g.press(s)
    report("level list")
    g.menu_click(120, 190 + 18 * 2); g.step(10); g.press("enter"); g.advance(10)
    report("C1_2 laptop")
    for _ in range(4): g.press("enter"); g.advance(1.5)
    report("laptop pages")
    g.menu_click(503, 413); g.advance(8)
    report("power -> mission")
finally:
    g.close()
