"""Scripted input for the hidden-desktop Hitman: Contracts test process (hc_repl.py). The game never sees the real
keyboard, mouse or joystick: every device read is replaced by a stub that returns only what this module queued, and
nothing is ever sent to any desktop. Installed by hc_repl.start() into the still-suspended process (code bytes are
checked first; unknown exe versions are refused).

Contracts' device reads (HitmanContracts.exe, image base 0x400000, found with ReVa, 2026-12-04):
  keyboard  0x4123c0: IDirectInputDevice8::GetDeviceData(0x14, rgdod, &n, 0) at 0x41241a (buffered events; the game
            turns each event into the key table g_pSysInterface + DIK*5 + 0xd15: 0x80 down, 0x40 / 0x20 edges,
            0x10 double tap, press time at + DIK*5 + 0xd11)
  mouse     0x412820: GetDeviceState(0x14 = DIMOUSESTATE2, buf) at 0x412849
  joystick  0x412c80: Poll + GetDeviceState(0x110) - the whole update is made a plain `ret`
  GetAsyncKeyState (import 0x70d33c): call at 0x41be95, `mov ebp, [import]` at 0x6d111e - both get a stub returning 0
Patches:
  0x412417  8b 08 50 ff 51 28          -> push eax ; call kb_stub          (mov ecx,[eax]; push eax; call [ecx+0x28])
  0x412844  8b 10 6a 14 50 ff 52 24    -> push 0x14 ; push eax ; call ms_stub
  0x412c80  81                         -> c3
  0x41be95  ff 15 3c d3 70 00          -> call gaks_stub ; nop
  0x6d111e  8b 2d 3c d3 70 00          -> mov ebp, gaks_stub ; nop
Stub memory (RWX, in the game): +0 head, +4 tail, +0x100 event ring (256 x (DIK, data)), +0x900 mouse state
(lX, lY, lZ, 8 buttons; lX/lY/lZ are consumed by each read), +0xa00 code."""
import ctypes, struct
from ctypes import wintypes

k32 = ctypes.windll.kernel32
k32.VirtualAllocEx.restype = ctypes.c_void_p
k32.VirtualAllocEx.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_size_t, wintypes.DWORD, wintypes.DWORD]
k32.VirtualProtectEx.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_size_t, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
P = lambda v: struct.pack("<I", v & 0xffffffff)

SITES = {0x412417: bytes.fromhex("8b0850ff5128"), 0x412844: bytes.fromhex("8b106a1450ff5224"),
         0x412c80: bytes.fromhex("81ec14010000"), 0x41be95: bytes.fromhex("ff153cd37000"),
         0x6d111e: bytes.fromhex("8b2d3cd37000"),
         # Windows cursor / keyboard paths (stubbed too: never the real cursor or keys, never move / clip a real cursor)
         0x6d129e: bytes.fromhex("ff152cd37000"), 0x6d12ae: bytes.fromhex("ff152cd37000"),   # ClipCursor
         0x41bfec: bytes.fromhex("ff1548d37000"),                                           # GetKeyboardState
         0x41d022: bytes.fromhex("ff15a8d37000"),                                           # GetCursorPos
         0x6d06cd: bytes.fromhex("ff15bcd37000"), 0x6d15c6: bytes.fromhex("ff15bcd37000")}  # SetCursorPos
DIK = {"esc": 0x01, "1": 0x02, "2": 0x03, "w": 0x11, "e": 0x12, "r": 0x13, "a": 0x1e, "s": 0x1f, "d": 0x20,
       "f": 0x21, "q": 0x10, "ctrl": 0x1d, "shift": 0x2a, "space": 0x39, "enter": 0x1c, "tab": 0x0f,
       "up": 0xc8, "down": 0xd0, "left": 0xcb, "right": 0xcd}

def _code(mem):
    H, T, Q, M = mem, mem + 4, mem + 0x100, mem + 0x900
    kb = (b"\xA1" + P(H) +                       # mov eax,[H]
          b"\x3B\x05" + P(T) +                   # cmp eax,[T]
          b"\x74\x3C" +                          # je empty (+0x3c, checked with capstone)
          b"\x8B\x4C\x24\x0C" +                  # mov ecx,[esp+0xc]   rgdod
          b"\x8B\x14\xC5" + P(Q) +               # mov edx,[Q+eax*8]
          b"\x89\x11" +                          # mov [ecx],edx       dwOfs (DIK)
          b"\x8B\x14\xC5" + P(Q + 4) +           # mov edx,[Q+4+eax*8]
          b"\x89\x51\x04" +                      # mov [ecx+4],edx     dwData (0x80 down / 0 up)
          b"\x31\xD2" +                          # xor edx,edx
          b"\x89\x51\x08\x89\x51\x0C\x89\x51\x10" +   # timestamp, sequence, appdata = 0
          b"\x40\x25\xFF\x00\x00\x00" +          # inc eax; and eax,0xff
          b"\xA3" + P(H) +                       # mov [H],eax
          b"\x8B\x4C\x24\x10" +                  # mov ecx,[esp+0x10]  pdwInOut
          b"\xC7\x01\x01\x00\x00\x00" +          # mov dword [ecx],1
          b"\x31\xC0\xC2\x14\x00" +              # xor eax,eax; ret 0x14
          # empty:
          b"\x8B\x4C\x24\x10\xC7\x01\x00\x00\x00\x00\x31\xC0\xC2\x14\x00")
    S = mem + 0xf00                              # game-thread call slot: +0 go, +4 func, +8 this, +0x10..+0x1c a0..a3,
    call = (b"\x83\x3D" + P(S) + b"\x00" +       # +0x20 result, +0x24 saved esp.  cmp dword [S],0
            b"\x74\x3F" +                        # je skip
            b"\x89\x25" + P(S + 0x24) +          # mov [S+0x24],esp
            b"\xFF\x35" + P(S + 0x1c) + b"\xFF\x35" + P(S + 0x18) +
            b"\xFF\x35" + P(S + 0x14) + b"\xFF\x35" + P(S + 0x10) +   # push a3..a0
            b"\x8B\x0D" + P(S + 8) +             # mov ecx,[S+8]   this
            b"\xFF\x15" + P(S + 4) +             # call [S+4]
            b"\x8B\x25" + P(S + 0x24) +          # mov esp,[S+0x24] (any calling convention)
            b"\xA3" + P(S + 0x20) +              # mov [S+0x20],eax
            b"\xC7\x05" + P(S) + P(0))           # mov dword [S],0
    ms = (call +                                 # (runs once a frame on the game's input thread)
          b"\x8B\x4C\x24\x0C" +                  # mov ecx,[esp+0xc]  buf (args: this, cb, buf)
          b"\xA1" + P(M) + b"\x89\x01" +          # lX
          b"\xA1" + P(M + 4) + b"\x89\x41\x04" +  # lY
          b"\xA1" + P(M + 8) + b"\x89\x41\x08" +  # lZ
          b"\xA1" + P(M + 12) + b"\x89\x41\x0C" + # buttons 0-3
          b"\xA1" + P(M + 16) + b"\x89\x41\x10" + # buttons 4-7
          b"\x31\xC0\xA3" + P(M) + b"\xA3" + P(M + 4) + b"\xA3" + P(M + 8) +   # consume the moves
          b"\xC2\x0C\x00")                       # xor eax,eax (already) ; ret 0xc
    gaks = b"\x31\xC0\xC2\x04\x00"               # xor eax,eax ; ret 4
    C = mem + 0x940                              # cursor: +0 x, +4 y (last SetCursorPos), +8 dx, +12 dy (scripted)
    clip = b"\xB8\x01\x00\x00\x00\xC2\x04\x00"  # ClipCursor(rect): return TRUE, touch nothing
    gks = (b"\x56\x57\x8B\x7C\x24\x0C\xBE" + P(mem + 0xe00) +             # push esi; push edi; edi = buf; esi = VK buffer
           b"\xB9\x40\x00\x00\x00\xF3\xA5\x5F\x5E" +                     # copy 256 bytes (scripted VK states only)
           b"\xB8\x01\x00\x00\x00\xC2\x04\x00")                            # return TRUE
    gcp = (b"\x8B\x4C\x24\x04" +                                              # ecx = LPPOINT
           b"\xA1" + P(C) + b"\x03\x05" + P(C + 8) + b"\x89\x01" +            # x = cx + dx
           b"\xA1" + P(C + 4) + b"\x03\x05" + P(C + 12) + b"\x89\x41\x04" +   # y = cy + dy
           b"\x31\xC0\xA3" + P(C + 8) + b"\xA3" + P(C + 12) +                 # consume the scripted move
           b"\x40\xC2\x04\x00")                                               # return TRUE
    scp = (b"\x8B\x44\x24\x04\xA3" + P(C) + b"\x8B\x44\x24\x08\xA3" + P(C + 4) +   # remember (x, y); no real move
           b"\xB8\x01\x00\x00\x00\xC2\x08\x00")
    return kb, ms, gaks, clip, gks, gcp, scp

def install(proc):
    """proc = mem.Proc of the SUSPENDED game. Returns the stub memory base (for Input)."""
    for a, b in SITES.items():
        got = proc.read(a, len(b))
        if got != b: raise RuntimeError("hcinput: unexpected bytes at %#x: %s (want %s) - unknown exe" % (a, got.hex(), b.hex()))
    mem = k32.VirtualAllocEx(proc.h, None, 0x1000, 0x3000, 0x40)
    kb, ms, gaks, clip, gks, gcp, scp = _code(mem)
    kb_at, ms_at, gk_at = mem + 0xa00, mem + 0xa00 + 0x100, mem + 0xa00 + 0x200
    cl_at, ks_at, gc_at, sc_at = mem + 0xc40, mem + 0xc80, mem + 0xcc0, mem + 0xd00
    proc.write(mem, bytes(0xa00)); proc.write(kb_at, kb); proc.write(ms_at, ms); proc.write(gk_at, gaks)
    for at, code in ((cl_at, clip), (ks_at, gks), (gc_at, gcp), (sc_at, scp)): proc.write(at, code)
    rel = lambda at, to: P(to - (at + 5))
    patches = {0x412417: b"\x50\xE8" + rel(0x412418, kb_at),
               0x412844: b"\x6A\x14\x50\xE8" + rel(0x412847, ms_at),
               0x412c80: b"\xC3",
               0x41be95: b"\xE8" + rel(0x41be95, gk_at) + b"\x90",
               0x6d111e: b"\xBD" + P(gk_at) + b"\x90",
               0x6d129e: b"\xE8" + rel(0x6d129e, cl_at) + b"\x90", 0x6d12ae: b"\xE8" + rel(0x6d12ae, cl_at) + b"\x90",
               0x41bfec: b"\xE8" + rel(0x41bfec, ks_at) + b"\x90",
               0x41d022: b"\xE8" + rel(0x41d022, gc_at) + b"\x90",
               0x6d06cd: b"\xE8" + rel(0x6d06cd, sc_at) + b"\x90", 0x6d15c6: b"\xE8" + rel(0x6d15c6, sc_at) + b"\x90"}
    for a, b in patches.items():
        old = wintypes.DWORD(); k32.VirtualProtectEx(proc.h, a, len(b), 0x40, ctypes.byref(old))
        proc.write(a, b); k32.VirtualProtectEx(proc.h, a, len(b), old.value, ctypes.byref(old))
    return mem

class Input:
    """Queue key events / mouse moves for the game (read once a frame by its input update)."""
    def __init__(self, proc, mem):
        self.p, self.mem = proc, mem
    def _push(self, dik, data):
        t = self.p.u32(self.mem + 4)
        self.p.write(self.mem + 0x100 + t * 8, P(dik) + P(data)); self.p.write(self.mem + 4, P((t + 1) & 0xff))
    def down(self, key): self._push(DIK.get(key, key) if isinstance(key, str) else key, 0x80)
    def up(self, key): self._push(DIK.get(key, key) if isinstance(key, str) else key, 0)
    def pending(self): return (self.p.u32(self.mem + 4) - self.p.u32(self.mem)) & 0xff
    def game_call(self, func, this=0, args=(), timeout=5.0):
        """Call func(this; args) ON the game's input thread (the mouse-read stub runs it at the next frame): engine
        calls that start actions / animations crash from an injected thread (re-contracts-syringe.md)."""
        import time
        S = self.mem + 0xf00; a = list(args) + [0] * (4 - len(args))
        self.p.write(S + 4, P(func) + P(this)); self.p.write(S + 0x10, b"".join(P(x) for x in a)); self.p.write(S, P(1))
        t0 = time.time()
        while self.p.u32(S) != 0:
            if time.time() - t0 > timeout: raise TimeoutError("game_call: the input thread did not run it")
            time.sleep(0.005)
        return self.p.u32(S + 0x20)
    def hook_hero_update(self, vt=0x723d80, slot=0xbc, orig=0x527530):
        """Run queued calls inside 47's own per-frame update (hero vtable slot 0xbc = 0x527530), the context in which
        the game itself starts actions. A call from the input-poll stub (game_call) is fine for getters but starting
        an action there crashed (2026-12-04). Test process only: the slot is checked first."""
        import ctypes
        from ctypes import wintypes
        if self.p.u32(vt + slot) != orig: raise RuntimeError("hero update slot is %#x, not %#x" % (self.p.u32(vt + slot), orig))
        S = self.mem + 0xf40; at = self.mem + 0xd80
        body = (b"\x89\x25" + P(S + 0x24) +
                b"\xFF\x35" + P(S + 0x1c) + b"\xFF\x35" + P(S + 0x18) + b"\xFF\x35" + P(S + 0x14) + b"\xFF\x35" + P(S + 0x10) +
                b"\x8B\x0D" + P(S + 8) + b"\xFF\x15" + P(S + 4) +
                b"\x8B\x25" + P(S + 0x24) + b"\xA3" + P(S + 0x20) + b"\xC7\x05" + P(S) + P(0))
        head = b"\x51" + b"\x83\x3D" + P(S) + b"\x00" + b"\x74" + bytes([len(body)])   # push ecx (hero); cmp [S],0; je done
        code = head + body + b"\x59"                             # done: pop ecx
        code += b"\xE9" + P(orig - (at + len(code) + 5))         # jmp original update
        self.p.write(at, code)
        old = wintypes.DWORD(); k32.VirtualProtectEx(self.p.h, vt + slot, 4, 0x40, ctypes.byref(old))
        self.p.write(vt + slot, P(at)); k32.VirtualProtectEx(self.p.h, vt + slot, 4, old.value, ctypes.byref(old))
    def hero_call(self, func, this=0, args=(), timeout=5.0):
        """Like game_call, but runs inside 47's update (needs hook_hero_update)."""
        import time
        S = self.mem + 0xf40; a = list(args) + [0] * (4 - len(args))
        self.p.write(S + 4, P(func) + P(this)); self.p.write(S + 0x10, b"".join(P(x) for x in a)); self.p.write(S, P(1))
        t0 = time.time()
        while self.p.u32(S) != 0:
            if time.time() - t0 > timeout: raise TimeoutError("hero_call: 47's update did not run it")
            time.sleep(0.005)
        return self.p.u32(S + 0x20)
    def vk(self, code, down):
        """GetKeyboardState's buffer (Windows VK codes; the game's "press a key" screens read it)."""
        self.p.write(self.mem + 0xe00 + code, b"\x80" if down else b"\x00")
    def cursor(self, dx=0, dy=0):
        """Move the game's (virtual) Windows cursor relative to where it last put it (its mouse-look path)."""
        a, b = struct.unpack("<2i", self.p.read(self.mem + 0x948, 8))
        self.p.write(self.mem + 0x948, struct.pack("<2i", a + dx, b + dy))
    def mouse(self, dx=0, dy=0, buttons=(0, 0, 0, 0)):
        lx, ly = struct.unpack("<2i", self.p.read(self.mem + 0x900, 8))
        self.p.write(self.mem + 0x900, struct.pack("<2i", lx + dx, ly + dy))
        self.p.write(self.mem + 0x90c, bytes(0x80 if b else 0 for b in buttons))
