//! c47turn: steady turning on the spot for Hitman: Codename 47 (load as scripts\c47turn.asi via the ASI loader).
//!
//! 47's position is pivot + (centre of the box around his two feet), rotated into the world (HitmanDlc 0xfde3120,
//! the "SetBox" code). While he turns on the spot the turn animation steps his feet, the box centre wanders and he -
//! and the follow camera - sway in a 3-4 cm loop about every 24 frames: the "jittery turn".
//! Fix: just before that sum (0xfde358f), for the player only (vtable 0xfec9eb4) and only while his velocity x/z
//! (+0x2eda / +0x2ee2) is exactly zero, keep the world-space offset x/z at the value it had when he stopped. Moving
//! -> the engine's value again. Measured headless: turn-in-place drift 8.1 cm -> 0.01 cm, walking unchanged.
//! SteadyHead (c47turn.ini [Turn], default 1): the turn-in-place animation also rocks his head and shoulders from
//! side to side. 47's set-up caches his animations in 0xa4-byte slots on the player object; while he turns on the
//! spot the game reads the two turn slots (+0x20a9 left, +0x214d right; found with read watches, nothing else
//! reads them). The hook copies the standing-pose slot (+0xae1, Std_Pose) over both once per player object: he
//! turns in his standing pose, head upright. Measured: same turn rate, pistol / sneaking turns and walking off fine.
//! The patch site is checked byte for byte first; any other game version is left alone.
#![no_std]
#![no_main]

use core::arch::asm;
use core::panic::PanicInfo;

#[panic_handler]
fn panic(_: &PanicInfo) -> ! { loop {} }

#[no_mangle] pub unsafe extern "C" fn memcpy(d: *mut u8, s: *const u8, n: usize) -> *mut u8 { let mut i = 0; while i < n { *d.add(i) = *s.add(i); i += 1; } d }
#[no_mangle] pub unsafe extern "C" fn memmove(d: *mut u8, s: *const u8, n: usize) -> *mut u8 {
    if (d as usize) < (s as usize) { memcpy(d, s, n) } else { let mut i = n; while i > 0 { i -= 1; *d.add(i) = *s.add(i); } d } }
#[no_mangle] pub unsafe extern "C" fn memset(d: *mut u8, c: i32, n: usize) -> *mut u8 { let mut i = 0; while i < n { *d.add(i) = c as u8; i += 1; } d }
#[no_mangle] pub unsafe extern "C" fn memcmp(a: *const u8, b: *const u8, n: usize) -> i32 {
    let mut i = 0; while i < n { let (x, y) = (*a.add(i), *b.add(i)); if x != y { return x as i32 - y as i32; } i += 1; } 0 }
#[no_mangle] pub static _fltused: i32 = 0;
#[no_mangle] pub extern "C" fn __register_frame_info(_a: *const u8, _b: *mut u8) {}
#[no_mangle] pub extern "C" fn __deregister_frame_info(_a: *const u8) -> *mut u8 { core::ptr::null_mut() }

// ---------------------------------------------------------------- Windows API without an import table
unsafe fn peb() -> *const u8 { let p: usize; asm!("mov {}, fs:[0x30]", out(reg) p); p as *const u8 }
unsafe fn rd32(p: *const u8) -> u32 { (p as *const u32).read_unaligned() }
unsafe fn rd16(p: *const u8) -> u16 { (p as *const u16).read_unaligned() }

unsafe fn module(name: &[u8]) -> *const u8 {
    let ldr = rd32(peb().add(0x0C)) as *const u8;
    let head = ldr.add(0x0C);
    let mut e = rd32(head) as *const u8;
    while e != head {
        let base = rd32(e.add(0x18)) as *const u8;
        let len = rd16(e.add(0x2C)) as usize / 2;
        let buf = rd32(e.add(0x30)) as *const u16;
        if len == name.len() {
            let mut ok = true;
            for i in 0..len { if (*buf.add(i) as u8).to_ascii_lowercase() != name[i].to_ascii_lowercase() { ok = false; break; } }
            if ok { return base; }
        }
        e = rd32(e) as *const u8;
    }
    core::ptr::null()
}

unsafe fn export(base: *const u8, name: &[u8]) -> usize {
    if base.is_null() { return 0; }
    let pe = base.add(rd32(base.add(0x3C)) as usize);
    let dir = base.add(rd32(pe.add(0x78)) as usize);
    let n = rd32(dir.add(0x18)) as usize;
    let funcs = base.add(rd32(dir.add(0x1C)) as usize);
    let names = base.add(rd32(dir.add(0x20)) as usize);
    let ords = base.add(rd32(dir.add(0x24)) as usize);
    for i in 0..n {
        let s = base.add(rd32(names.add(4 * i)) as usize);
        let mut j = 0; let mut ok = true;
        while j < name.len() { if *s.add(j) != name[j] { ok = false; break; } j += 1; }
        if ok && *s.add(name.len()) == 0 {
            let o = rd16(ords.add(2 * i)) as usize;
            return base as usize + rd32(funcs.add(4 * o)) as usize;
        }
    }
    0
}

type FnSleep = unsafe extern "system" fn(u32);
type FnCreateThread = unsafe extern "system" fn(*mut u8, usize, unsafe extern "system" fn(*mut u8) -> u32, *mut u8, u32, *mut u32) -> *mut u8;
type FnVirtualAlloc = unsafe extern "system" fn(*mut u8, usize, u32, u32) -> *mut u8;
type FnVirtualProtect = unsafe extern "system" fn(*mut u8, usize, u32, *mut u32) -> i32;
type FnFlushIC = unsafe extern "system" fn(isize, *const u8, usize) -> i32;

// ---------------------------------------------------------------- the patch
const PREF_BASE: usize = 0x0fcc_0000;                 // HitmanDlc.dlc's preferred base (addresses below use it)
const SITE: usize = 0x0fde_358f;                      // lea edx,[ebp-0x24] ; lea eax,[esi+0x8e8]
const BACK: usize = 0x0fde_3598;
const HERO_VTABLE: usize = 0x0fec_9eb4;
const ORIG: [u8; 9] = [0x8d, 0x55, 0xdc, 0x8d, 0x86, 0xe8, 0x08, 0x00, 0x00];

/// Exported for tests: 1 = patched, 0 = not (yet), -1 = unknown game version (left alone).
static mut STATE: i32 = 0;
#[no_mangle]
pub extern "system" fn c47turn_state() -> i32 { unsafe { STATE } }

struct Code { b: [u8; 256], n: usize }
impl Code {
    fn put(&mut self, x: &[u8]) { for &c in x { self.b[self.n] = c; self.n += 1; } }
    fn u32(&mut self, v: usize) { self.put(&(v as u32).to_le_bytes()); }
    fn rel(&mut self, at: usize, target_off: usize) {            // rel32 at offset `at` to code offset target_off
        let v = target_off as i32 - (at as i32 + 4);
        self.b[at..at + 4].copy_from_slice(&v.to_le_bytes());
    }
}

const SLOT_STD: usize = 0xae1;                        // Std_Pose animation slot on the player object
const SLOT_TURN: [usize; 2] = [0x20a9, 0x214d];       // Turn*L* / Turn*R*
const SLOT_LEN: usize = 0xa4;
static mut HEAD_ON: bool = true;
static mut INI: [u8; 300] = [0; 300];

/// Game thread, every player position step: turn slots = standing-pose slot (copied only when they differ).
unsafe extern "C" fn head_fix(hero: usize) {
    if !HEAD_ON { return; }
    let std = (hero + SLOT_STD) as *const u8;
    if rd32(std) == 0 { return; }                                 // not set up yet
    for t in SLOT_TURN {
        let d = (hero + t) as *mut u8;
        if rd32(d) == 0 { return; }
        let mut same = true;
        for i in 0..12 { if *d.add(i) != *std.add(i) { same = false; break; } }
        if !same { for i in 0..SLOT_LEN { *d.add(i) = *std.add(i); } }
    }
}

/// Stub layout (data block first: FROZEN, FX, FZ):
///   mov eax,[esi] ; cmp eax,HERO_VTABLE ; jne orig          - player only
///   pushad ; push esi ; call head_fix ; add esp,4 ; popad   - SteadyHead
///   mov eax,[esi+0x2eda] ; mov edx,[esi+0x2ee2] ; or eax,edx ; add eax,eax ; jnz moving   - velocity x/z == +-0 ?
///   cmp byte [FROZEN],0 ; jne apply
///   mov eax,[ebp-0x24] ; mov [FX],eax ; mov eax,[ebp-0x1c] ; mov [FZ],eax ; mov byte [FROZEN],1
/// apply: mov eax,[FX] ; mov [ebp-0x24],eax ; mov eax,[FZ] ; mov [ebp-0x1c],eax ; jmp orig
/// moving: mov byte [FROZEN],0
/// orig: (the 9 original bytes) ; jmp BACK
unsafe fn build(mem: *mut u8, dlc: usize) -> usize {
    let frozen = mem as usize; let fx = frozen + 4; let fz = frozen + 8;
    let code_at = frozen + 16;
    let mut c = Code { b: [0; 256], n: 0 };
    c.put(&[0x8b, 0x06, 0x3d]); c.u32(HERO_VTABLE - PREF_BASE + dlc);
    c.put(&[0x0f, 0x85]); let j_orig1 = c.n; c.u32(0);
    c.put(&[0x60, 0x56, 0xb8]); c.u32(head_fix as usize);                 // pushad ; push esi ; mov eax,head_fix
    c.put(&[0xff, 0xd0, 0x83, 0xc4, 0x04, 0x61]);                         // call eax ; add esp,4 ; popad
    c.put(&[0x8b, 0x86, 0xda, 0x2e, 0, 0, 0x8b, 0x96, 0xe2, 0x2e, 0, 0, 0x09, 0xd0, 0x01, 0xc0]);
    c.put(&[0x0f, 0x85]); let j_moving = c.n; c.u32(0);
    c.put(&[0x80, 0x3d]); c.u32(frozen); c.put(&[0x00]);
    c.put(&[0x0f, 0x85]); let j_apply = c.n; c.u32(0);
    c.put(&[0x8b, 0x45, 0xdc, 0xa3]); c.u32(fx);
    c.put(&[0x8b, 0x45, 0xe4, 0xa3]); c.u32(fz);
    c.put(&[0xc6, 0x05]); c.u32(frozen); c.put(&[0x01]);
    let apply = c.n;
    c.put(&[0xa1]); c.u32(fx); c.put(&[0x89, 0x45, 0xdc]);
    c.put(&[0xa1]); c.u32(fz); c.put(&[0x89, 0x45, 0xe4]);
    c.put(&[0xe9]); let j_orig2 = c.n; c.u32(0);
    let moving = c.n;
    c.put(&[0xc6, 0x05]); c.u32(frozen); c.put(&[0x00]);
    let orig = c.n;
    c.put(&ORIG);
    c.put(&[0xe9]); let j_back = c.n; c.u32(0);
    c.rel(j_orig1, orig); c.rel(j_moving, moving); c.rel(j_apply, apply); c.rel(j_orig2, orig);
    let back = BACK - PREF_BASE + dlc;
    let v = back as i32 - (code_at + j_back + 4) as i32;
    c.b[j_back..j_back + 4].copy_from_slice(&v.to_le_bytes());
    for i in 0..16 { *mem.add(i) = 0; }
    for i in 0..c.n { *mem.add(16 + i) = c.b[i]; }
    code_at
}

unsafe extern "system" fn worker(_: *mut u8) -> u32 {
    let k = module(b"kernel32.dll");
    let (sl, va, vp, fic) = (export(k, b"Sleep"), export(k, b"VirtualAlloc"), export(k, b"VirtualProtect"),
                             export(k, b"FlushInstructionCache"));
    if sl == 0 || va == 0 || vp == 0 { return 1; }
    let sleep: FnSleep = core::mem::transmute(sl);
    let gpi = export(k, b"GetPrivateProfileIntA");              // c47turn.ini [Turn] SteadyHead (missing = 1)
    if gpi != 0 {
        let f: unsafe extern "system" fn(*const u8, *const u8, i32, *const u8) -> u32 = core::mem::transmute(gpi);
        HEAD_ON = f(b"Turn\0".as_ptr(), b"SteadyHead\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0;
    }
    let valloc: FnVirtualAlloc = core::mem::transmute(va);
    let vprot: FnVirtualProtect = core::mem::transmute(vp);
    // HitmanDlc loads after the ASI plugins: wait for it (up to ~2 minutes)
    let mut dlc = core::ptr::null();
    for _ in 0..120_000 { dlc = module(b"hitmandlc.dlc"); if !dlc.is_null() { break; } sleep(1); }
    if dlc.is_null() { return 1; }
    let dlc = dlc as usize;
    let site = (SITE - PREF_BASE + dlc) as *mut u8;
    for i in 0..ORIG.len() { if *site.add(i) != ORIG[i] { STATE = -1; return 1; } }
    let mem = valloc(core::ptr::null_mut(), 0x1000, 0x3000, 0x40);
    if mem.is_null() { return 1; }
    let stub = build(mem, dlc);
    let mut old = 0u32;
    if vprot(site, ORIG.len(), 0x40, &mut old) == 0 { return 1; }
    let rel = (stub as i32 - (site as usize + 5) as i32).to_le_bytes();
    // write the 4 trailing NOPs and the rel32 first, the jmp opcode last, so the site is never half a jump
    for i in 5..9 { *site.add(i) = 0x90; }
    for i in 0..4 { *site.add(1 + i) = rel[i]; }
    *site = 0xe9;
    vprot(site, ORIG.len(), old, &mut old);
    if fic != 0 { let f: FnFlushIC = core::mem::transmute(fic); f(-1, site, ORIG.len()); }
    STATE = 1;
    0
}

#[no_mangle]
pub extern "system" fn DllMainCRTStartup(_h: *mut u8, reason: u32, _r: *mut u8) -> i32 {
    if reason == 1 {
        unsafe {
            let gmfn = export(module(b"kernel32.dll"), b"GetModuleFileNameA");
            if gmfn != 0 {                                        // ini = this DLL's path with .ini
                let gmfn: unsafe extern "system" fn(*mut u8, *mut u8, u32) -> u32 = core::mem::transmute(gmfn);
                let p = core::ptr::addr_of_mut!(INI) as *mut u8;
                let n = gmfn(_h, p, 260) as usize;
                let mut dot = n; let mut i = n;
                while i > 0 { i -= 1; if *p.add(i) == b'.' { dot = i; break; } if *p.add(i) == b'\\' { break; } }
                for (j, c) in b".ini\0".iter().enumerate() { *p.add(dot + j) = *c; }
            }
            let ct = export(module(b"kernel32.dll"), b"CreateThread");
            if ct != 0 {                                          // no work under the loader lock
                let ct: FnCreateThread = core::mem::transmute(ct);
                ct(core::ptr::null_mut(), 0, worker, core::ptr::null_mut(), 0, core::ptr::null_mut());
            }
        }
    }
    1
}
