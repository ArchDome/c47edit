//! c47menu: menu and laptop tweaks for Hitman: Codename 47 (load as scripts\c47menu.asi via the ASI loader).
//!
//! Each tweak is a switch in c47menu.ini next to the DLL ([Menu], 1 = on; a missing ini or key = on):
//!   InGameGraphics  the Options screen's "Graphics" entry works during a mission. The game greys it out whenever
//!                   a scene sits under the options (HitmanDlc 0xfd2bf8d: "scene count > 1 -> disable button");
//!                   the jle there becomes a jmp. Measured: Ok mid-mission keeps the mission running and saves the
//!                   light settings (shadows, texture quality, filtering, vertex lighting) to the game's ini in place;
//!                   resolution / colour depth / display driver only apply from the main menu, as before.
//!   LaptopKeys      on the laptop (briefing, or F2 in a mission): Backspace = back a page (was Esc) and Esc = the
//!                   power button (closes the laptop; before a mission that starts it).
//!                   How: the laptop main state's per-frame update (vtable +0x8c, 0xfd39970) - the main menu runs the
//!                   same class, so it only counts while more than one scene is loaded (the laptop sits on its
//!                   mission; the main menu is alone) - stamps "laptop active" (GetTickCount) and, when the window
//!                   hook asked for it, does what the power button's handler does (0xfd39900:
//!                   [this+0x16]->vfunc 0x49c("StateExit")). The window hook (game window subclass), while the
//!                   laptop is active: Esc is swallowed and asks for the power button; Backspace is passed on as Esc
//!                   (virtual key and scan code), the game's own back-a-page key.
//! Every patch site is checked byte for byte first; any other game version is left alone.
#![no_std]
#![no_main]

use core::arch::asm;
use core::panic::PanicInfo;
use core::sync::atomic::{AtomicIsize, AtomicUsize, Ordering::SeqCst};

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
type FnGetModuleFileNameA = unsafe extern "system" fn(*const u8, *mut u8, u32) -> u32;
type FnGetPrivateProfileIntA = unsafe extern "system" fn(*const u8, *const u8, i32, *const u8) -> u32;
type FnGetTickCount = unsafe extern "system" fn() -> u32;
type FnLoadLibraryA = unsafe extern "system" fn(*const u8) -> *const u8;
type EnumProc = unsafe extern "system" fn(usize, isize) -> i32;
type FnEnumWindows = unsafe extern "system" fn(EnumProc, isize) -> i32;
type FnGetWindowThreadProcessId = unsafe extern "system" fn(usize, *mut u32) -> u32;
type FnGetClassNameA = unsafe extern "system" fn(usize, *mut u8, i32) -> i32;
type FnSetWindowLongA = unsafe extern "system" fn(usize, i32, isize) -> isize;
type FnGetWindowLongA = unsafe extern "system" fn(usize, i32) -> isize;
type FnCallWindowProcA = unsafe extern "system" fn(isize, usize, u32, usize, isize) -> isize;
type FnIsWindow = unsafe extern "system" fn(usize) -> i32;
type FnGetCurrentProcessId = unsafe extern "system" fn() -> u32;

// ---------------------------------------------------------------- patch sites (HitmanDlc preferred base)
const PREF_BASE: usize = 0x0fcc_0000;
const GFX_SITE: usize = 0x0fd2_bf90;                  // jle +0x0c (skip "disable Graphics button")
const GFX_ORIG: [u8; 2] = [0x7e, 0x0c];
const LAP_FUNC: usize = 0x0fd3_9970;                  // push esi ; mov esi,ecx ; mov eax,[esi+0x3e]
const LAP_ORIG: [u8; 6] = [0x56, 0x8b, 0xf1, 0x8b, 0x46, 0x3e];
const SYS_IAT: usize = 0x0feb_000c;                   // import slot: Globals.dll g_pSysInterface
const STATE_EXIT: usize = 0x0fee_7e68;                // "StateExit"
const ACTIVE_MS: u32 = 400;                           // laptop counts as up this long after its last frame

/// Exported for tests: bit 0 = graphics patched, bit 1 = laptop keys patched, bit 2 = window hooked;
/// -1 = unknown game version (left alone).
static mut STATE: i32 = 0;
#[no_mangle]
pub extern "system" fn c47menu_state() -> i32 { unsafe { STATE } }

static mut INI: [u8; 300] = [0; 300];
// shared with the stub (its data block): [0] last laptop frame (GetTickCount), [1] power requested, [2] GetTickCount
static mut DATA: *mut u32 = core::ptr::null_mut();
static mut TICKS: Option<FnGetTickCount> = None;

struct Code { b: [u8; 128], n: usize }
impl Code {
    fn put(&mut self, x: &[u8]) { for &c in x { self.b[self.n] = c; self.n += 1; } }
    fn u32(&mut self, v: usize) { self.put(&(v as u32).to_le_bytes()); }
}

unsafe fn write(site: *mut u8, bytes: &[u8], vprot: FnVirtualProtect, fic: usize) -> bool {
    let mut old = 0u32;
    if vprot(site, bytes.len(), 0x40, &mut old) == 0 { return false; }
    // a jmp: trailing bytes and the rel32 first, the opcode last, so the site is never half a jump
    for i in (1..bytes.len()).rev() { *site.add(i) = bytes[i]; }
    *site = bytes[0];
    vprot(site, bytes.len(), old, &mut old);
    if fic != 0 { let f: FnFlushIC = core::mem::transmute(fic); f(-1, site, bytes.len()); }
    true
}

unsafe fn same(site: *const u8, orig: &[u8]) -> bool {
    for i in 0..orig.len() { if *site.add(i) != orig[i] { return false; } }
    true
}

/// Laptop stub (data block d = [last tick, power requested, &GetTickCount]):
///   push esi ; mov esi,ecx
///   mov eax,[SYS_IAT] ; mov eax,[eax] ; mov ecx,[eax+0x59] ; mov eax,[ecx] ; call [eax+0x120]  ; scene count
///   cmp eax,1 ; jle skip                                                     ; main menu: leave it alone
///   call [d+8] ; mov [d],eax                                                 ; laptop active now
///   cmp dword [d+4],0 ; je skip ; mov dword [d+4],0
///   mov ecx,[esi+0x16] ; mov eax,[ecx] ; push "StateExit" ; call [eax+0x49c] ; = the power button
/// skip: mov eax,[esi+0x3e] ; jmp LAP_FUNC+6
unsafe fn build_laptop(mem: *mut u8, dlc: usize) -> usize {
    let r = |va: usize| va - PREF_BASE + dlc;
    let d = mem as usize;
    let code_at = d + 16;
    let mut c = Code { b: [0; 128], n: 0 };
    c.put(&[0x56, 0x8b, 0xf1]);
    c.put(&[0xa1]); c.u32(r(SYS_IAT));
    c.put(&[0x8b, 0x00, 0x8b, 0x48, 0x59, 0x8b, 0x01, 0xff, 0x90, 0x20, 0x01, 0x00, 0x00]);
    c.put(&[0x83, 0xf8, 0x01, 0x7e, 0x00]); let j1 = c.n;
    c.put(&[0xff, 0x15]); c.u32(d + 8);
    c.put(&[0xa3]); c.u32(d);
    c.put(&[0x83, 0x3d]); c.u32(d + 4); c.put(&[0x00]);
    c.put(&[0x74, 0x00]); let j2 = c.n;
    c.put(&[0xc7, 0x05]); c.u32(d + 4); c.u32(0);
    c.put(&[0x8b, 0x4e, 0x16, 0x8b, 0x01, 0x68]); c.u32(r(STATE_EXIT));
    c.put(&[0xff, 0x90, 0x9c, 0x04, 0x00, 0x00]);
    c.b[j1 - 1] = (c.n - j1) as u8; c.b[j2 - 1] = (c.n - j2) as u8;
    c.put(&[0x8b, 0x46, 0x3e, 0xe9]);
    let at = code_at + c.n; c.u32(0);
    let v = (r(LAP_FUNC) + 6) as i32 - (at + 4) as i32;
    c.b[c.n - 4..c.n].copy_from_slice(&v.to_le_bytes());
    for i in 0..c.n { *mem.add(16 + i) = c.b[i]; }
    code_at
}

// ---------------------------------------------------------------- window hook (keys reach the game as messages)
static OLD_PROC: AtomicIsize = AtomicIsize::new(0);
static FOUND: AtomicUsize = AtomicUsize::new(0);
static mut CALL_PROC: Option<FnCallWindowProcA> = None;
static mut FIND_PID: u32 = 0;
static mut FIND_TP: Option<FnGetWindowThreadProcessId> = None;
static mut FIND_CN: Option<FnGetClassNameA> = None;

unsafe extern "system" fn find_cb(h: usize, _: isize) -> i32 {
    let mut pid = 0u32;
    (FIND_TP.unwrap())(h, &mut pid);
    if pid != FIND_PID { return 1; }
    let mut cls = [0u8; 64];
    (FIND_CN.unwrap())(h, cls.as_mut_ptr(), 64);
    if cls.starts_with(b"ZSystemClass") { FOUND.store(h, SeqCst); return 0; }
    1
}

unsafe fn laptop_up() -> bool {
    if DATA.is_null() { return false; }
    let t = match TICKS { Some(f) => f(), None => return false };
    let last = *DATA;
    last != 0 && t.wrapping_sub(last) < ACTIVE_MS
}

unsafe extern "system" fn menu_proc(h: usize, msg: u32, wp: usize, lp: isize) -> isize {
    if (msg == 0x0100 || msg == 0x0101) && laptop_up() {         // WM_KEYDOWN / WM_KEYUP
        if wp == 0x1B {                                          // Esc: the power button
            if msg == 0x0100 && lp & (1 << 30) == 0 { *DATA.add(1) = 1; }
            return 0;
        }
        if wp == 0x08 {                                          // Backspace: the game's back key (Esc, scan 0x01)
            let lp2 = (lp & !0x01FF_0000) | (0x01 << 16);
            return (CALL_PROC.unwrap())(OLD_PROC.load(SeqCst), h, msg, 0x1B, lp2);
        }
    }
    (CALL_PROC.unwrap())(OLD_PROC.load(SeqCst), h, msg, wp, lp)
}

struct Win {
    enum_windows: FnEnumWindows, thread_pid: FnGetWindowThreadProcessId, class_name: FnGetClassNameA,
    set_long: FnSetWindowLongA, get_long: FnGetWindowLongA, call_proc: FnCallWindowProcA, is_window: FnIsWindow,
    pid: FnGetCurrentProcessId,
}

unsafe fn win_api(k: *const u8) -> Option<Win> {
    let ll = export(k, b"LoadLibraryA"); let gpid = export(k, b"GetCurrentProcessId");
    if ll == 0 || gpid == 0 { return None; }
    let load: FnLoadLibraryA = core::mem::transmute(ll);
    let user = load(b"user32.dll\0".as_ptr());
    let u = |n: &[u8]| export(user, n);
    let fs = [u(b"EnumWindows"), u(b"GetWindowThreadProcessId"), u(b"GetClassNameA"), u(b"SetWindowLongA"),
              u(b"GetWindowLongA"), u(b"CallWindowProcA"), u(b"IsWindow")];
    if !fs.iter().all(|&a| a != 0) { return None; }
    Some(Win { enum_windows: core::mem::transmute(fs[0]), thread_pid: core::mem::transmute(fs[1]),
               class_name: core::mem::transmute(fs[2]), set_long: core::mem::transmute(fs[3]),
               get_long: core::mem::transmute(fs[4]), call_proc: core::mem::transmute(fs[5]),
               is_window: core::mem::transmute(fs[6]), pid: core::mem::transmute(gpid) })
}

/// Subclass the game window once it exists (and again if it is recreated). Returns true while hooked.
unsafe fn hook_window(w: &Win, hooked: &mut usize) -> bool {
    if *hooked != 0 && (w.is_window)(*hooked) != 0 { return true; }
    FIND_PID = (w.pid)(); FIND_TP = Some(w.thread_pid); FIND_CN = Some(w.class_name); CALL_PROC = Some(w.call_proc);
    FOUND.store(0, SeqCst);
    (w.enum_windows)(find_cb, 0);
    let h = FOUND.load(SeqCst);
    if h == 0 { *hooked = 0; return false; }
    let cur = (w.get_long)(h, -4);                                  // GWL_WNDPROC
    if cur == 0 { return false; }
    OLD_PROC.store(cur, SeqCst);                                     // before the switch: no message sees 0
    let old = (w.set_long)(h, -4, menu_proc as usize as isize);
    if old == 0 { return false; }
    OLD_PROC.store(old, SeqCst);
    *hooked = h;
    true
}

unsafe extern "system" fn worker(_: *mut u8) -> u32 {
    let k = module(b"kernel32.dll");
    let (sl, va, vp, fic, gpi, gtc) = (export(k, b"Sleep"), export(k, b"VirtualAlloc"), export(k, b"VirtualProtect"),
        export(k, b"FlushInstructionCache"), export(k, b"GetPrivateProfileIntA"), export(k, b"GetTickCount"));
    if sl == 0 || va == 0 || vp == 0 { return 1; }
    let sleep: FnSleep = core::mem::transmute(sl);
    let valloc: FnVirtualAlloc = core::mem::transmute(va);
    let vprot: FnVirtualProtect = core::mem::transmute(vp);
    let on = |key: &[u8]| -> bool {
        if gpi == 0 { return true; }
        let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
        f(b"Menu\0".as_ptr(), key.as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0
    };
    // HitmanDlc loads after the ASI plugins: wait for it (up to ~2 minutes)
    let mut dlc = core::ptr::null();
    for _ in 0..120_000 { dlc = module(b"hitmandlc.dlc"); if !dlc.is_null() { break; } sleep(1); }
    if dlc.is_null() { return 1; }
    let dlc = dlc as usize;
    let at = |va: usize| (va - PREF_BASE + dlc) as *mut u8;
    let mut state = 0;
    if on(b"InGameGraphics\0") {
        if !same(at(GFX_SITE), &GFX_ORIG) { STATE = -1; return 1; }
        if write(at(GFX_SITE), &[0xeb], vprot, fic) { state |= 1; }
    }
    let laptop = on(b"LaptopKeys\0") && gtc != 0;
    if laptop {
        if !same(at(LAP_FUNC), &LAP_ORIG) { STATE = -1; return 1; }
        let mem = valloc(core::ptr::null_mut(), 0x1000, 0x3000, 0x40);
        if !mem.is_null() {
            TICKS = Some(core::mem::transmute(gtc));
            let d = mem as *mut u32; *d = 0; *d.add(1) = 0; *d.add(2) = gtc as u32;
            DATA = d;
            let stub = build_laptop(mem, dlc);
            let mut j = [0xe9, 0, 0, 0, 0, 0x90];
            let rel = (stub as i32 - (at(LAP_FUNC) as usize + 5) as i32).to_le_bytes();
            j[1..5].copy_from_slice(&rel);
            if write(at(LAP_FUNC), &j, vprot, fic) { state |= 2; }
        }
    }
    STATE = state;
    if state & 2 == 0 { return 0; }
    // keep the window hooked (it can be recreated, e.g. on a resolution or driver change)
    let w = match win_api(k) { Some(w) => w, None => return 0 };
    let mut hooked = 0usize;
    loop {
        if hook_window(&w, &mut hooked) { STATE |= 4; } else { STATE &= !4; }
        sleep(500);
    }
}

#[no_mangle]
pub extern "system" fn DllMainCRTStartup(h: *mut u8, reason: u32, _r: *mut u8) -> i32 {
    if reason == 1 {
        unsafe {
            let k = module(b"kernel32.dll");
            let gmfn = export(k, b"GetModuleFileNameA");
            if gmfn != 0 {                                        // ini = this DLL's path with .ini
                let gmfn: FnGetModuleFileNameA = core::mem::transmute(gmfn);
                let p = core::ptr::addr_of_mut!(INI) as *mut u8;
                let n = gmfn(h, p, 260) as usize;
                let mut dot = n;
                let mut i = n; while i > 0 { i -= 1; if *p.add(i) == b'.' { dot = i; break; } if *p.add(i) == b'\\' { break; } }
                for (j, c) in b".ini\0".iter().enumerate() { *p.add(dot + j) = *c; }
            }
            let ct = export(k, b"CreateThread");
            if ct != 0 {                                          // no work under the loader lock
                let ct: FnCreateThread = core::mem::transmute(ct);
                ct(core::ptr::null_mut(), 0, worker, core::ptr::null_mut(), 0, core::ptr::null_mut());
            }
        }
    }
    1
}
