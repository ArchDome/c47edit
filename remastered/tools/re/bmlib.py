"""Helpers for Blood Money RE runs driven by bm_repl.py (addresses: the unpacked HitmanBloodMoney.exe, base 0x400000).
Research notes: tasks/notes/re-bloodmoney-ai.md. Use from a bm_repl "run" command:  import bmlib; bm = bmlib.BM(p)

Read-mostly. Writes: the screenshot hook (IDirect3DDevice9::Present slot of this game process's d3d9.dll), and
whatever a check explicitly asks for (positions, flags)."""
import ctypes, os, struct, time
from ctypes import wintypes
import bm_repl
from pe_util import Bin

SHOTS = r"J:\GameDev\HBM-shots"
DI_DEV_VTABLE_RVA = 0x265a0    # dinput8.dll (SysWOW64, this machine): the device interface BM polls (slots 9 / 10)
DIK = {"w": 0x11, "a": 0x1e, "s": 0x1f, "d": 0x20, "e": 0x12, "g": 0x22, "2": 0x03, "1": 0x02, "space": 0x39,
       "lshift": 0x2a, "lctrl": 0x1d, "r": 0x13, "x": 0x2d, "i": 0x17, "3": 0x04, "4": 0x05, "q": 0x10}

class GameCall:
    """Run a no-argument cdecl game function ON THE GAME THREAD (remote threads deadlock: the suspended game threads
    hold engine locks; inside Present the game froze). A request check is chained in front of the mouse poll
    (dinput8 GetDeviceState), which the main loop calls once per frame outside rendering."""
    def __init__(self, bm):
        p, k = bm.p, bm.k32
        va = ctypes.c_void_p
        k.VirtualAllocEx.restype = va; k.VirtualAllocEx.argtypes = [wintypes.HANDLE, va, ctypes.c_size_t, wintypes.DWORD, wintypes.DWORD]
        k.VirtualProtectEx.argtypes = [wintypes.HANDLE, va, ctypes.c_size_t, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
        self.p = p
        mem = k.VirtualAllocEx(p.h, None, 0x1000, 0x3000, 0x40)
        self.req, self.res, self.cnt = mem + 0x800, mem + 0x804, mem + 0x808
        p.write(self.req, P(0) * 3)
        body = (b"\x60" + b"\xa1" + P(self.req) + b"\xff\xd0" + b"\xa3" + P(self.res)
                + b"\xc7\x05" + P(self.req) + P(0) + b"\x61")
        slot = bm_repl.modbase(p, "dinput8.dll") + DI_DEV_VTABLE_RVA + 9 * 4   # mouse GetDeviceState: main loop, every frame
        prev = p.u32(slot)
        code = (b"\xff\x05" + P(self.cnt) + b"\x83\x3d" + P(self.req) + b"\x00" + b"\x74" + bytes([len(body)])
                + body + b"\x68" + P(prev) + b"\xc3")
        p.write(mem, code)
        old = wintypes.DWORD(); k.VirtualProtectEx(p.h, slot, 4, 0x40, ctypes.byref(old))
        p.write(slot, P(mem)); k.VirtualProtectEx(p.h, slot, 4, old.value, ctypes.byref(old))
    def __call__(self, fn, timeout=5):
        self.p.write(self.req, P(fn)); t = time.time()
        while self.p.u32(self.req) and time.time() - t < timeout: time.sleep(0.005)
        return None if self.p.u32(self.req) else self.p.u32(self.res)

def remote_async(bm, fn):
    """Run a no-argument cdecl game function on a NEW thread of the game, without suspending the game (GiveAll waits
    on the main loop, so it can't run on it, and inject.Remote's suspend deadlocks it). Fire and forget."""
    p, k = bm.p, bm.k32
    va = ctypes.c_void_p
    k.VirtualAllocEx.restype = va; k.VirtualAllocEx.argtypes = [wintypes.HANDLE, va, ctypes.c_size_t, wintypes.DWORD, wintypes.DWORD]
    k.CreateRemoteThread.restype = wintypes.HANDLE
    k.CreateRemoteThread.argtypes = [wintypes.HANDLE, va, ctypes.c_size_t, va, va, wintypes.DWORD, va]
    mem = k.VirtualAllocEx(p.h, None, 0x100, 0x3000, 0x40)
    p.write(mem, b"\xb8" + P(fn) + b"\xff\xd0" + b"\x31\xc0\xc2\x04\x00")            # call fn ; return 0
    h = k.CreateRemoteThread(p.h, None, 0, mem, None, 0, None)
    return bool(h)

GIVE_ALL = 0x65ad50           # cheat menu "GiveAll" callback (sends MSG_GIVEALLITEMS to 47)

def facing(bm, obj):
    """Rows of the rotation of the first positioned node of a character's chain (row 2 assumed forward; see notes)."""
    g = bm.u32(obj + 4)
    while g:
        if any(abs(v) > 1e-3 for v in struct.unpack("<3f", bm.p.read(g + 0x24, 12))):
            m = struct.unpack("<9f", bm.p.read(g, 36)); return [m[0:3], m[3:6], m[6:9]]
        g = bm.u32(g + 0x50)

class KeyEvents:
    """Keyboard input for THIS game process only. BM's keyboard (sysinputwintel, poll 0x44fa50) reads BUFFERED
    events: IDirectInputDevice8::GetDeviceData (slot 10) with 20-byte DIDEVICEOBJECTDATA {ofs=DIK, data=0x80/0,
    time, seq, app}. The game's own dinput8 slot 10 is wrapped: when we have queued events, they replace what the
    real call returned (nothing: on the hidden desktop the device sees no keys) and the call reports DI_OK.
    The mouse polls GetDeviceState, untouched. down('w') / up('w') / tap('2')."""
    def __init__(self, bm):
        p, k = bm.p, bm.k32
        va = ctypes.c_void_p
        k.VirtualAllocEx.restype = va; k.VirtualAllocEx.argtypes = [wintypes.HANDLE, va, ctypes.c_size_t, wintypes.DWORD, wintypes.DWORD]
        k.VirtualProtectEx.argtypes = [wintypes.HANDLE, va, ctypes.c_size_t, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
        self.p, self.bm = p, bm
        vt = bm_repl.modbase(p, "dinput8.dll") + DI_DEV_VTABLE_RVA
        slot = vt + 10 * 4
        mem = k.VirtualAllocEx(p.h, None, 0x1000, 0x3000, 0x40)
        self.cnt, self.ev = mem + 0x7fc, mem + 0x800
        p.write(self.cnt, P(0))
        real = p.u32(slot)
        body = (b"\x56\x57" + b"\xbe" + P(self.ev) + b"\x8b\x7c\x24\x14"              # esi=events edi=rgdod
               + b"\x89\xc8" + b"\x6b\xc9\x05" + b"\xf3\xa5"                          # n=ecx ; copy n*5 dwords
               + b"\x8b\x7c\x24\x18" + b"\x89\x07"                                   # *pdwInOut = n
               + b"\xc7\x05" + P(self.cnt) + P(0)                                    # queue empty
               + b"\x5f\x5e" + b"\x31\xc0")                                          # DI_OK
        inj = b"\x83\x7c\x24\x08\x14" + b"\x75" + bytes([len(body)]) + body          # only when cb == 20
        code = (b"\xff\x74\x24\x14" * 5 + b"\xb8" + P(real) + b"\xff\xd0"           # real GetDeviceData
                + b"\x8b\x0d" + P(self.cnt) + b"\x85\xc9" + b"\x74" + bytes([len(inj)])   # nothing queued -> out
                + inj + b"\xc2\x14\x00")
        p.write(mem, code)
        old = wintypes.DWORD(); k.VirtualProtectEx(p.h, slot, 4, 0x40, ctypes.byref(old))
        p.write(slot, P(mem)); k.VirtualProtectEx(p.h, slot, 4, old.value, ctypes.byref(old))
    def send(self, events, timeout=2.0):
        """events: [(key, down)]; waits until the game has taken them."""
        t = time.time()
        while self.p.u32(self.cnt) and time.time() - t < timeout: time.sleep(0.003)
        blob = b"".join(struct.pack("<5I", DIK[k], 0x80 if dn else 0, 0, 0, 0) for k, dn in events)
        self.p.write(self.ev, blob); self.p.write(self.cnt, P(len(events)))
        t = time.time()
        while self.p.u32(self.cnt) and time.time() - t < timeout: time.sleep(0.003)
    def down(self, key): self.send([(key, True)])
    def up(self, key): self.send([(key, False)])
    def tap(self, key, hold_s=0.1):
        self.down(key); time.sleep(hold_s); self.up(key)

class Mouse:
    """Mouse input for THIS game process only: BM's mouse poll (0x450010) calls GetDeviceState(0x14 = DIMOUSESTATE2:
    lX, lY, lZ, 8 buttons) through dinput8 slot 9. The wrapper adds our one-shot deltas and ORs our buttons, and
    reports DI_OK. move(dx, dy) turns / aims, press(0) / release(0) = left button (fire)."""
    def __init__(self, bm):
        p, k = bm.p, bm.k32
        va = ctypes.c_void_p
        k.VirtualAllocEx.restype = va; k.VirtualAllocEx.argtypes = [wintypes.HANDLE, va, ctypes.c_size_t, wintypes.DWORD, wintypes.DWORD]
        k.VirtualProtectEx.argtypes = [wintypes.HANDLE, va, ctypes.c_size_t, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
        self.p = p
        slot = bm_repl.modbase(p, "dinput8.dll") + DI_DEV_VTABLE_RVA + 9 * 4
        mem = k.VirtualAllocEx(p.h, None, 0x1000, 0x3000, 0x40)
        self.ov = mem + 0x800
        p.write(self.ov, bytes(0x14))
        real = p.u32(slot)
        zero = b"\x57\x8b\x7c\x24\x10\x31\xc0\xab\xab\xab\xab\xab\x5f"            # buf = 0 (5 dwords) when the call failed
        body = (b"\x85\xc0" + b"\x7d" + bytes([len(zero)]) + zero
                + b"\x56\x57" + b"\xbe" + P(self.ov) + b"\x8b\x7c\x24\x14"            # esi=ov edi=buf
                + b"\x8b\x06\x01\x07\x8b\x46\x04\x01\x47\x04\x8b\x46\x08\x01\x47\x08"   # buf.lX/lY/lZ += ov
                + b"\x8b\x46\x0c\x09\x47\x0c\x8b\x46\x10\x09\x47\x10"                  # buttons |= ov buttons
                + b"\x31\xc0\x89\x06\x89\x46\x04\x89\x46\x08"                          # deltas are one-shot
                + b"\x5f\x5e" + b"\x31\xc0")                                         # DI_OK
        code = (b"\xff\x74\x24\x0c" * 3 + b"\xb8" + P(real) + b"\xff\xd0"           # real GetDeviceState
                + b"\x83\x7c\x24\x08\x14" + b"\x75" + bytes([len(body)]) + body + b"\xc2\x0c\x00")
        p.write(mem, code)
        old = wintypes.DWORD(); k.VirtualProtectEx(p.h, slot, 4, 0x40, ctypes.byref(old))
        p.write(slot, P(mem)); k.VirtualProtectEx(p.h, slot, 4, old.value, ctypes.byref(old))
    def move(self, dx, dy=0):
        self.p.write(self.ov, struct.pack("<ii", dx, dy)); t = time.time()
        while struct.unpack("<ii", self.p.read(self.ov, 8)) != (0, 0) and time.time() - t < 1: time.sleep(0.003)
    def press(self, b=0): self.p.write(self.ov + 12 + b, b"\x80")
    def release(self, b=0): self.p.write(self.ov + 12 + b, b"\x00")
    def click(self, b=0, hold_s=0.08): self.press(b); time.sleep(hold_s); self.release(b)

class Keys:
    """Keyboard input for THIS game process only: IDirectInputDevice8::GetDeviceState (slot 9) of the game's own
    dinput8.dll is wrapped so a 256-byte overlay we write is OR-ed into the keyboard state and the call reports
    DI_OK (on the hidden desktop the device is never acquired). Nothing reaches the real keyboard or any other
    process. hold('w'), release('w'), tap('2')."""
    def __init__(self, bm):
        p, k = bm.p, bm.k32
        va = ctypes.c_void_p
        k.VirtualAllocEx.restype = va; k.VirtualAllocEx.argtypes = [wintypes.HANDLE, va, ctypes.c_size_t, wintypes.DWORD, wintypes.DWORD]
        k.VirtualProtectEx.argtypes = [wintypes.HANDLE, va, ctypes.c_size_t, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
        self.p, self.bm = p, bm
        vt = bm_repl.modbase(p, "dinput8.dll") + DI_DEV_VTABLE_RVA
        slot = vt + 9 * 4
        mem = k.VirtualAllocEx(p.h, None, 0x1000, 0x3000, 0x40)
        self.ov = mem + 0x800
        p.write(self.ov, bytes(256))
        real = p.u32(slot)
        orit = (b"\x56\x57\x51" + b"\xbe" + P(self.ov) + b"\x8b\x7c\x24\x18" + b"\xb9\x40\x00\x00\x00"   # esi=ov edi=buf ecx=64
                + b"\x8b\x06\x09\x07\x83\xc6\x04\x83\xc7\x04\x49\x75\xf3"                         # loop: or dword
                + b"\x59\x5f\x5e" + b"\x31\xc0")                                                   # DI_OK
        zero = (b"\x57\x8b\x7c\x24\x10\x51\x31\xc0\xb9\x40\x00\x00\x00\xf3\xab\x59\x5f")        # buf = 0 when not acquired
        tail = orit + b"\xc2\x0c\x00"
        head = (b"\xff\x74\x24\x0c" * 3 + b"\xb8" + P(real) + b"\xff\xd0"                       # real GetDeviceState
                + b"\x81\x7c\x24\x08\x00\x01\x00\x00" + b"\x75" + bytes([2 + 2 + len(zero) + len(tail)])  # cb != 256 -> out
                + b"\x85\xc0" + b"\x7d" + bytes([len(zero)]) + zero + tail)
        code = head + b"\xc2\x0c\x00"                                                            # out: ret 0xc (hr)
        p.write(mem, code)
        old = wintypes.DWORD(); k.VirtualProtectEx(p.h, slot, 4, 0x40, ctypes.byref(old))
        p.write(slot, P(mem)); k.VirtualProtectEx(p.h, slot, 4, old.value, ctypes.byref(old))
    def hold(self, key): self.p.write(self.ov + DIK[key], b"\x80")
    def release(self, key): self.p.write(self.ov + DIK[key], b"\x00")
    def tap(self, key, frames=3):
        c = self.bm.counter if getattr(self.bm, "counter", 0) else None
        self.hold(key)
        if c:
            f0 = self.p.u32(c)
            while self.p.u32(c) < f0 + frames: time.sleep(0.003)
        else: time.sleep(0.1)
        self.release(key)
G_GAMEDATA = 0x81f83c          # ZHM3GameData*: +0xa40 hitman, +0xa4c HUD (OSD), +0x6664 difficulty
G_ENGINE = 0x81f820            # engine/sys: +0x48 time ms, +0x50 frame dt
P = lambda v: struct.pack("<I", v)
f32 = lambda b: struct.unpack("<f", b)[0]

class BM:
    def __init__(self, p):
        self.p = p
        self.k32 = bm_repl.k32
        self._shot = None

    def u32(self, a): return self.p.u32(a)
    def f(self, a): return f32(self.p.read(a, 4))
    def gd(self): return self.u32(G_GAMEDATA)
    def hitman(self): return self.u32(self.gd() + 0xa40)
    def hud(self): return self.u32(self.gd() + 0xa4c)

    def _install_shot(self):
        p, k = self.p, self.k32
        va = ctypes.c_void_p
        k.VirtualAllocEx.restype = va; k.VirtualAllocEx.argtypes = [wintypes.HANDLE, va, ctypes.c_size_t, wintypes.DWORD, wintypes.DWORD]
        k.VirtualProtectEx.argtypes = [wintypes.HANDLE, va, ctypes.c_size_t, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
        # BM presents through its swap chain (IDirect3DSwapChain9::Present, slot 3), not the device's Present:
        # hook that slot; the capture asks the DEVICE for back buffer 0.
        import inject
        dev = bm_repl.DEV[0]
        dvt = p.u32(dev)
        dx = Bin(os.path.join(bm_repl.GAME, "d3dx9_27.dll"))
        save = bm_repl.modbase(p, "d3dx9_27.dll") + dx.exports["D3DXSaveSurfaceToFileA"] - dx.base
        mem = k.VirtualAllocEx(p.h, None, 0x1000, 0x3000, 0x40)
        req, surf, res, path, cnt = mem + 0x800, mem + 0x804, mem + 0x808, mem + 0x900, mem + 0x80c
        out = mem + 0x810
        hr = 0; sc = p.u32(self.renderer() + 0x16a0); scvt = p.u32(sc)       # ZRenderWintelD3D's swap chain
        slot = scvt + 3 * 4
        real = p.u32(slot)
        self.counter = cnt
        body = (b"\x60" + b"\x8b\x74\x24\x24"                                   # pushad ; esi = this swap chain
                + b"\x68" + P(surf) + b"\x6a\x00\x6a\x00" + b"\x56"                 # sc->GetBackBuffer(0, MONO, &surf)
                + b"\x8b\x06" + b"\xff\x50\x14"
                + b"\x6a\x00\x6a\x00" + b"\xff\x35" + P(surf) + b"\x6a\x03" + b"\x68" + P(path)   # (path, PNG, surf, 0, 0)
                + b"\xb8" + P(save) + b"\xff\xd0" + b"\xa3" + P(res)               # D3DXSaveSurfaceToFileA ; [res]=hr
                + b"\xa1" + P(surf) + b"\x50" + b"\x8b\x08" + b"\xff\x51\x08"       # surf->Release()
                + b"\xc7\x05" + P(req) + P(0)                                     # [req]=0
                + b"\x61")                                                        # popad
        code = (b"\xff\x05" + P(cnt)                                              # inc [cnt] (frames presented)
                + b"\x83\x3d" + P(req) + b"\x00" + b"\x74" + bytes([len(body)])    # cmp [req],0 ; je go
                + body
                + b"\xff\x74\x24\x18" * 6 + b"\xb8" + P(real) + b"\xff\xd0"         # go: real Present(this, 5 args)
                + b"\x33\xc0" + b"\xc2\x18\x00")                                  # report D3D_OK (not OCCLUDED)
        p.write(mem, code)
        old = wintypes.DWORD(); k.VirtualProtectEx(p.h, slot, 4, 0x40, ctypes.byref(old))
        p.write(slot, P(mem)); k.VirtualProtectEx(p.h, slot, 4, old.value, ctypes.byref(old))
        print("shot hook: swapchain %#x (GetSwapChain hr %#x)" % (sc, hr))
        self._shot = (req, res, path)

    def find_objects(self, vtable, minaddr=0x800000):
        """Heap objects whose first dword is this vtable (class instances)."""
        import mem
        pat = P(vtable); hits = []
        for base, size, _t in mem.regions(self.p):
            if size > 0x4000000 or base < minaddr: continue
            try: data = self.p.read(base, size)
            except OSError: continue
            i = data.find(pat)
            while i != -1:
                if i % 4 == 0: hits.append(base + i)
                i = data.find(pat, i + 1)
        return hits

    def renderer(self):
        if not getattr(self, "_rend", 0): self._rend = self.find_objects(0x7628ec)[0]    # ZRenderWintelD3D vtable
        return self._rend

    def device_vtable(self):
        """The game's d3d9 device vtable, as bm_repl.d3d9ex_patch saw it at CreateDevice."""
        return bm_repl.DEV_VT[0]

    def shot(self, name, timeout=10, blank_ok=False):
        if not self._shot: self._install_shot()
        req, res, path = self._shot
        out = os.path.join(SHOTS, name + ".png")
        if os.path.exists(out): os.remove(out)
        self.p.write(path, out.encode("mbcs") + b"\0"); self.p.write(res, P(0xffffffff)); self.p.write(req, P(1))
        t = time.time()
        while self.p.u32(req) and time.time() - t < timeout: time.sleep(0.02)
        hr = self.p.u32(res)
        if hr == 0 and os.path.exists(out):
            # a one-colour picture raises shotcheck.BlankShot unless blank_ok=True (tasks/notes/qa-research.md #2)
            import shotcheck
            from PIL import Image
            with Image.open(out) as im:
                im.load(); prev, self._prev_shot = getattr(self, "_prev_shot", None), im.copy()
                shotcheck.check(self._prev_shot, prev, blank_ok=blank_ok, what=name)
            return out
        return "shot failed hr=%#x req=%d" % (hr, self.p.u32(req))

# ---------------------------------------------------------------- AI state readers (tasks/notes/re-bloodmoney-ai.md)
def _blk(p, base, arr, shift, mask, esize, i):
    """Element i of an engine block array (pointer table at +arr, shift +shift, mask +mask, element size +esize)."""
    return p.u32(p.u32(base + arr) + (i >> (p.u32(base + shift) & 31)) * 4) + (p.u32(base + mask) & i) * p.u32(base + esize)

def wpos(bm, obj):
    """World position of a character: sum of the local positions (+0x24) up its geom chain (parent +0x50)."""
    g = bm.u32(obj + 4); s = [0.0, 0.0, 0.0]
    while g:
        v = struct.unpack("<3f", bm.p.read(g + 0x24, 12)); s = [s[i] + v[i] for i in range(3)]; g = bm.u32(g + 0x50)
    return s

def teleport(bm, obj, xyz):
    """Move a character by writing the one node of its chain that carries a position (47: the parent node)."""
    g = bm.u32(obj + 4); node = None
    while g:
        if any(abs(v) > 1e-3 for v in struct.unpack("<3f", bm.p.read(g + 0x24, 12))): node = g
        g = bm.u32(g + 0x50)
    cur = wpos(bm, obj); old = struct.unpack("<3f", bm.p.read(node + 0x24, 12))
    bm.p.write(node + 0x24, struct.pack("<3f", *[old[i] + xyz[i] - cur[i] for i in range(3)]))

def cloth_tracker(bm):
    if not getattr(bm, "_ct", 0): bm._ct = [h for h in bm.find_objects(0x7887cc)][0]   # ZClothTracker vtable
    return bm._ct

def cloth_records(bm):
    """[(actor, trust, template, group, flags)] - flags bit0 = watching 47, bit1 = template, bit2 = instant."""
    ct = cloth_tracker(bm); out = []
    for i in range(bm.u32(ct + 100)):
        e = _blk(bm.p, ct, 0x60, 0x54, 0x58, 0x50, i)
        a, t, tp = struct.unpack("<IfI", bm.p.read(e, 12)); grp, fl = bm.p.read(e + 0xc, 2)
        out.append((a, t, tp, grp, fl))
    return out

def cloth_groups(bm):
    ct = cloth_tracker(bm); out = []
    for i in range(bm.u32(ct + 0x48)):
        e = _blk(bm.p, ct, 0x44, 0x38, 0x3c, 0x34, i)
        out.append((hex(bm.u32(e)), round(bm.f(e + 4), 3), bm.p.read(e + 8, 1)[0]))
    return out
