//! c47hud: HUD scaling for Hitman: Codename 47 (load as scripts\c47hud.asi via the Ultimate ASI Loader).
//!
//! The game lays out its HUD once per level load in pixels of ZSysInterface's resolution fields (+0x19 width,
//! +0x1d height): e.g. the weapon box at x = width - 175. The 2D layer is mapped with the same fields, while the
//! renderer keeps its own copy (+0x21/+0x25) for the real viewport. So: whenever the renderer (re)sets the
//! resolution (fields equal the copy), we set the fields to copy / scale. The HUD then lays out on a smaller
//! "virtual" screen and is drawn `scale` times bigger, corners still anchored; the 3D view stays at full resolution.
//!
//! c47hud.ini next to the DLL:   [HUD]  Scale=auto   (auto = height / 480, so 640x480 laptop screens still fit;
//!                                                     or a number such as 1.5; 1 = off)
//! In game: Ctrl+PageUp / Ctrl+PageDown change the scale in 0.25 steps (saved to the ini; applies from the next
//! level load, because the game only lays out its HUD when a level loads).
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
type FnLoadLibraryA = unsafe extern "system" fn(*const u8) -> *const u8;
type FnGetModuleFileNameA = unsafe extern "system" fn(*const u8, *mut u8, u32) -> u32;
type FnGetPrivateProfileStringA = unsafe extern "system" fn(*const u8, *const u8, *const u8, *mut u8, u32, *const u8) -> u32;
type FnWritePrivateProfileStringA = unsafe extern "system" fn(*const u8, *const u8, *const u8, *const u8) -> i32;
type FnGetAsyncKeyState = unsafe extern "system" fn(i32) -> i16;

struct Api {
    sleep: FnSleep, gpps: FnGetPrivateProfileStringA, wpps: FnWritePrivateProfileStringA,
    keys: Option<FnGetAsyncKeyState>,
}

static mut MODULE: *const u8 = core::ptr::null();
static mut INI: [u8; 300] = [0; 300];

unsafe fn api() -> Option<Api> {
    let k = module(b"kernel32.dll");
    let f = |n: &[u8]| export(k, n);
    let (sl, gp, wp, ll) = (f(b"Sleep"), f(b"GetPrivateProfileStringA"), f(b"WritePrivateProfileStringA"), f(b"LoadLibraryA"));
    if sl == 0 || gp == 0 || wp == 0 || ll == 0 { return None; }
    let load: FnLoadLibraryA = core::mem::transmute(ll);
    let user = load(b"user32.dll\0".as_ptr());
    let ks = export(user, b"GetAsyncKeyState");
    Some(Api { sleep: core::mem::transmute(sl), gpps: core::mem::transmute(gp), wpps: core::mem::transmute(wp),
               keys: if ks != 0 { Some(core::mem::transmute(ks)) } else { None } })
}

/// Parse "auto" / "1.5" / "2"; returns 0.0 for auto.
fn parse_scale(s: &[u8]) -> f32 {
    let mut v = 0.0f32; let mut frac = 0.0f32; let mut seen = false;
    for &c in s {
        match c {
            b'0'..=b'9' => { let d = (c - b'0') as f32; if frac > 0.0 { v += d * frac; frac *= 0.1; } else { v = v * 10.0 + d; } seen = true; }
            b'.' | b',' => { if frac == 0.0 { frac = 0.1; } }
            0 => break,
            _ => {}
        }
    }
    if seen { v } else { 0.0 }
}

fn fmt_scale(v: f32, out: &mut [u8; 8]) {
    // "x.yy" for 0.25 steps
    let c = (v * 100.0 + 0.5) as u32;
    let (i, f) = (c / 100, c % 100);
    out[0] = b'0' + (i % 10) as u8; out[1] = b'.'; out[2] = b'0' + (f / 10) as u8; out[3] = b'0' + (f % 10) as u8; out[4] = 0;
}

unsafe fn read_scale(a: &Api) -> f32 {
    let mut buf = [0u8; 32];
    (a.gpps)(b"HUD\0".as_ptr(), b"Scale\0".as_ptr(), b"auto\0".as_ptr(), buf.as_mut_ptr(), 32, core::ptr::addr_of!(INI) as *const u8);
    parse_scale(&buf)
}

unsafe extern "system" fn worker(_: *mut u8) -> u32 {
    let a = match api() { Some(a) => a, None => return 1 };
    let mut user_scale = read_scale(&a);                        // 0 = auto
    let mut sip: usize = 0;
    let mut prev_up = false; let mut prev_dn = false;
    loop {
        (a.sleep)(1);
        if sip == 0 {
            sip = export(module(b"globals.dll"), b"?g_pSysInterface@@3PAVZSysInterface@@A");
            if sip == 0 { (a.sleep)(50); continue; }
        }
        let si = *(sip as *const usize) as *mut u8;
        if si.is_null() { continue; }
        let w = si.add(0x19) as *mut i32; let h = si.add(0x1d) as *mut i32;
        let cw = *(si.add(0x21) as *const i32); let ch = *(si.add(0x25) as *const i32);
        if cw <= 0 || ch <= 0 { continue; }
        let auto = ch as f32 / 480.0;
        let mut scale = if user_scale > 0.0 { user_scale } else { auto };
        if scale > auto { scale = auto; }                        // keep 640x480 screens (laptop) on screen
        if scale > 1.0 && w.read_unaligned() == cw && h.read_unaligned() == ch {
            w.write_unaligned((cw as f32 / scale) as i32);
            h.write_unaligned((ch as f32 / scale) as i32);
        }
        // hotkeys: Ctrl+PageUp / Ctrl+PageDown
        if let Some(k) = a.keys {
            let ctrl = k(0x11) as u16 & 0x8000 != 0;
            let up = ctrl && (k(0x21) as u16 & 0x8000 != 0);
            let dn = ctrl && (k(0x22) as u16 & 0x8000 != 0);
            if (up && !prev_up) || (dn && !prev_dn) {
                let cur = if user_scale > 0.0 { user_scale } else { auto };
                let mut nv = if up { cur + 0.25 } else { cur - 0.25 };
                if nv < 1.0 { nv = 1.0; }
                if nv > auto { nv = auto; }
                user_scale = nv;
                let mut s = [0u8; 8]; fmt_scale(nv, &mut s);
                (a.wpps)(b"HUD\0".as_ptr(), b"Scale\0".as_ptr(), s.as_ptr(), core::ptr::addr_of!(INI) as *const u8);
            }
            prev_up = up; prev_dn = dn;
        }
    }
}

/// Test/diagnostic export: the scale the plugin would use right now (x100), or -1 if the game is not ready.
#[no_mangle]
pub extern "system" fn c47hud_scale_x100() -> i32 {
    unsafe {
        let a = match api() { Some(a) => a, None => return -1 };
        let s = read_scale(&a);
        (s * 100.0) as i32
    }
}

#[no_mangle]
pub extern "system" fn DllMainCRTStartup(h: *mut u8, reason: u32, _r: *mut u8) -> i32 {
    if reason == 1 {
        unsafe {
            MODULE = h;
            // ini path = this DLL's path with the extension replaced by .ini
            let k = module(b"kernel32.dll");
            let gmfn = export(k, b"GetModuleFileNameA");
            let ct = export(k, b"CreateThread");
            if gmfn != 0 {
                let gmfn: FnGetModuleFileNameA = core::mem::transmute(gmfn);
                let p = core::ptr::addr_of_mut!(INI) as *mut u8;
                let n = gmfn(h, p, 260) as usize;
                let mut dot = n;
                let mut i = n; while i > 0 { i -= 1; if *p.add(i) == b'.' { dot = i; break; } if *p.add(i) == b'\\' { break; } }
                for (j, c) in b".ini\0".iter().enumerate() { *p.add(dot + j) = *c; }
            }
            // no work under the loader lock: start a thread
            if ct != 0 {
                let ct: FnCreateThread = core::mem::transmute(ct);
                ct(core::ptr::null_mut(), 0, worker, core::ptr::null_mut(), 0, core::ptr::null_mut());
            }
        }
    }
    1
}
