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
//!   MenuKeys        arrow keys move the menu cursor to the nearest shown button in that direction (main menu,
//!                   level list rows, options, laptop - generic, from the engine's object table), Enter clicks it
//!                   (button down on key-down, up on key-up). Only while a menu pointer is shown, so arrows still
//!                   reach the game in missions. Enter without a fresh arrow choice works as before.
//!   FirstPerson     V in a mission toggles a first-person camera (the gameplay camera's follow distance 150/100 cm
//!                   -> 0, live; the game eases between them). Ignored while a menu pointer is shown.
//!   QuickItems      number keys in a mission (Quick1..4 / Quick1Key..4; default 3 = wire / knives, 4 = pistols,
//!                   6 = SMGs / rifles / shotguns) pick the next carried item of that kind through the item menu
//!                   (PageDown, then the selection set directly - or the bar stepped - and a click; see
//!                   the QuickItems section). WheelItems: the mouse wheel steps through the item menu and takes
//!                   the highlighted item 0.7 s after the last notch.
//!   Messages        short text drawn by the plugin itself (OpenGL renderer): "Fast forward xN" while the key is
//!                   held, "Nothing of that kind" for a quick key with no such item, the camera view V picked
//!                   (see the Messages section).
//!   QuickRestartKey F9 twice in a mission = restart it the game's own way (see QuickRestart).
//!   MaxAnisotropy   "Anisotropic filtering" in Options > Graphics gives 16x instead of the game's 2x.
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
type FnGetPrivateProfileStringA = unsafe extern "system" fn(*const u8, *const u8, *const u8, *mut u8, u32, *const u8) -> u32;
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

struct Code { b: [u8; 512], n: usize }       // stubs are built here; overflow = panic = a stuck worker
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
    let mut c = Code { b: [0; 512], n: 0 };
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

// ---------------------------------------------------------------- MenuKeys: arrows + Enter in every menu
// Window objects (HitmanDlc): +0x08/+0x0c position (relative to the parent, 640x480 layout units), +0x20/+0x24 half
// size, +0x34 name, +0x3c flags (0x00100000 = shown), +0x44 parent. The ZWindows root keeps the cursor as doubles at
// +0xd6 / +0xde (window pixels; 0xfd45550 clamps them, moves MousePointer_* and runs the hover test). Buttons
// (ZBUTTON, also the level-list rows and laptop buttons) are found in the engine's object table (g_pSysMem +0xd).
const VT_POINTER: usize = 0x0feb_3ce0;
const VT_WINDOWS: usize = 0x0feb_86e8;
const VT_BUTTON: usize = 0x0feb_8be8;
const SHOWN: usize = 0x0010_0000;
type FnIsBadReadPtr = unsafe extern "system" fn(*const u8, usize) -> i32;
type FnPostMessageA = unsafe extern "system" fn(usize, u32, usize, isize) -> i32;
type FnGetClientRect = unsafe extern "system" fn(usize, *mut [i32; 4]) -> i32;
struct Nav {
    dlc: usize, sysi_var: usize, sysmem_var: usize, bad: Option<FnIsBadReadPtr>, post: Option<FnPostMessageA>,
    rect: Option<FnGetClientRect>, tx: f32, ty: f32, valid: bool, k: (f64, f64),
}
static mut NAV: Option<Nav> = None;
static EAT_ENTER_UP: AtomicUsize = AtomicUsize::new(0);

unsafe fn ok(p: usize, n: usize) -> bool {
    match &NAV { Some(nv) => p >= 0x10000 && p < 0x8000_0000 && (nv.bad.unwrap())(p as *const u8, n) == 0, None => false }
}
unsafe fn u32at(p: usize) -> usize { (p as *const u32).read_unaligned() as usize }
unsafe fn f32at(p: usize) -> f32 { (p as *const f32).read_unaligned() }
fn rl(nv: &Nav, va: usize) -> usize { va - PREF_BASE + nv.dlc }

/// Sum of the ancestors' positions and the ZWindows root above `p` (0 = none).
unsafe fn ancestry(nv: &Nav, mut p: usize) -> (f32, f32, usize) {
    let (mut x, mut y) = (0.0f32, 0.0f32);
    for _ in 0..24 {
        let par = u32at(p + 0x44);
        if par == 0 || !ok(par, 0x48) { return (x, y, 0); }
        if u32at(par) == rl(nv, VT_WINDOWS) { return (x, y, par); }
        x += f32at(par + 8); y += f32at(par + 0xc); p = par;
    }
    (x, y, 0)
}

unsafe fn for_objects(nv: &Nav, f: &mut dyn FnMut(usize)) {
    let sm = u32at(nv.sysmem_var);
    if !ok(sm, 0x20) { return; }
    let tab = u32at(sm + 0xd);
    if !ok(tab, 0x40000 * 4) { return; }
    for i in 0..0x40000usize {
        let p = u32at(tab + 4 * i);
        if p == 0 || p == 0xffff_ffff || !ok(p, 0x48) { continue; }
        f(p);
    }
}

/// The shown menu pointer: (pointer object, its position, ZWindows root). The position is the pointer's own +8/+0xc,
/// already in screen layout units: its parents' offsets don't apply (the widescreen fix centres the 640x480 menus
/// with a (320,120) offset on the StateController, which the pointer is drawn without).
/// The shown menu pointer. Cheap on the common paths: the last one found is re-checked directly (still a shown
/// MousePointer?), and while none is shown (a mission: arrows may be movement keys, with key repeat) the full scan of
/// the object table runs at most every 300 ms.
static PTR_CACHE: AtomicUsize = AtomicUsize::new(0);
static PTR_MISS_AT: AtomicUsize = AtomicUsize::new(0);
unsafe fn pointer(nv: &Nav) -> Option<(usize, f32, f32, usize)> {
    let vt = rl(nv, VT_POINTER);
    let is_ptr = |p: usize| -> bool {
        if !ok(p, 0x48) || u32at(p) != vt { return false; }
        let nm = u32at(p + 0x34);
        ok(nm, 12) && core::slice::from_raw_parts(nm as *const u8, 12) == b"MousePointer"
    };
    let c = PTR_CACHE.load(SeqCst);
    if c != 0 && is_ptr(c) {
        if u32at(c + 0x3c) & SHOWN != 0 {
            let (_, _, root) = ancestry(nv, c);
            if root != 0 { return Some((c, f32at(c + 8), f32at(c + 0xc), root)); }
        }
    }
    if let Some(t) = TICKS {
        let now = t() as usize; let miss = PTR_MISS_AT.load(SeqCst);
        if miss != 0 && now.wrapping_sub(miss) < 300 { return None; }
    }
    let found = pointer_scan(nv, vt);
    match found { Some(f) => { PTR_CACHE.store(f.0, SeqCst); PTR_MISS_AT.store(0, SeqCst); }
                  None => { if let Some(t) = TICKS { PTR_MISS_AT.store(t() as usize | 1, SeqCst); } } }
    found
}

unsafe fn pointer_scan(nv: &Nav, vt: usize) -> Option<(usize, f32, f32, usize)> {
    let mut found = None;
    for_objects(nv, &mut |p| {
        if found.is_some() || u32at(p) != vt || u32at(p + 0x3c) & SHOWN == 0 { return; }
        let nm = u32at(p + 0x34);
        if !ok(nm, 12) || core::slice::from_raw_parts(nm as *const u8, 12) != b"MousePointer" { return; }
        let (_, _, root) = ancestry(nv, p);
        if root != 0 { found = Some((p, f32at(p + 8), f32at(p + 0xc), root)); }
    });
    found
}

/// Write the cursor so the pointer lands on (tx, ty): cursor = layout units * k (learned from the live pointer
/// whenever it is away from the corner; 1 until then - the layout spans the logical screen, ZSysInterface
/// +0x19/+0x1d: 640x480 stock, the full window with the widescreen fix, where the 640x480 menus sit centred).
unsafe fn put_cursor(nv: &mut Nav, root: usize, px: f32, py: f32, tx: f32, ty: f32) {
    let (cx, cy) = ((root + 0xd6) as *mut f64, (root + 0xde) as *mut f64);
    if nv.k.0 == 0.0 { nv.k = (1.0, 1.0); }
    if px > 8.0 && py > 8.0 { nv.k = (cx.read_unaligned() / px as f64, cy.read_unaligned() / py as f64); }
    if nv.k.0 <= 0.0 || nv.k.1 <= 0.0 { nv.k = (1.0, 1.0); }
    cx.write_unaligned(tx as f64 * nv.k.0); cy.write_unaligned(ty as f64 * nv.k.1);
    nv.tx = tx; nv.ty = ty; nv.valid = true;
}

// sliders: Left/Right on a selected slider knob drag it (button down on the knob now, the cursor moves a step
// ~50 ms later, more steps on key repeat, button up ~50 ms after the key-up) - spread over frames, because the
// game must see the button go down while the cursor is still on the knob
const VT_SLIDER: usize = 0x0feb_bab0;
static SLIDE_ROOT: AtomicUsize = AtomicUsize::new(0);
static SLIDE_STEPS: AtomicIsize = AtomicIsize::new(0);        // pending cursor steps (signed)
static SLIDE_PX: AtomicUsize = AtomicUsize::new(0);           // one step in window pixels x 1000
static SLIDE_UP_AT: AtomicUsize = AtomicUsize::new(0);        // GetTickCount when to release (0 = not yet)
static SLIDE_HWND: AtomicUsize = AtomicUsize::new(0);
static SLIDER_SEL: AtomicUsize = AtomicUsize::new(0);         // the slider whose knob the arrows selected
static SLIDE_DOWN_AT: AtomicUsize = AtomicUsize::new(0);      // when to press (cursor placed first)
static SLIDE_MOVE_AT: AtomicUsize = AtomicUsize::new(0);      // when moves may start (press registered)

unsafe fn knob_of(nv: &Nav, slider: usize, root: usize) -> Option<(f32, f32)> {
    let vt = rl(nv, VT_BUTTON);
    let mut out = None;
    for_objects(nv, &mut |b| {
        if out.is_some() || u32at(b) != vt || u32at(b + 0x44) != slider || u32at(b + 0x3c) & SHOWN == 0 { return; }
        let (ox, oy, r) = ancestry(nv, b);
        if r == root { out = Some((f32at(b + 8) + ox + f32at(b + 0x20), f32at(b + 0xc) + oy + f32at(b + 0x24))); }
    });
    out
}

/// Left/Right while a slider knob is selected: start or extend a drag. true = handled.
unsafe fn slide(h: usize, dx: f32, repeat: bool, px: f32, py: f32, root: usize) -> bool {
    let nv = match &mut NAV { Some(n) => n, None => return false };
    let s = SLIDER_SEL.load(SeqCst);
    if s == 0 || !ok(s, 0x48) || u32at(s) != rl(nv, VT_SLIDER) { return false; }
    let (kx, ky) = match knob_of(nv, s, root) { Some(k) => k, None => return false };
    let step = { let w = f32at(s + 0x20) * 2.0 / 8.0; if w < 4.0 { 4.0 } else { w } };
    if SLIDE_ROOT.load(SeqCst) == 0 {                // new drag: cursor onto the knob now, button down ~50 ms later
        if repeat { return true; }
        put_cursor(nv, root, px, py, kx, ky);
        let c = click_lparam(nv, h, kx, ky);
        if let Some(t) = TICKS { SLIDE_DOWN_AT.store(t().wrapping_add(50) as usize, SeqCst); }
        CLICK_AT.store(c as usize, SeqCst); SLIDE_HWND.store(h, SeqCst);
        SLIDE_PX.store((step as f64 * nv.k.0 * 1000.0) as usize, SeqCst);
        SLIDE_ROOT.store(root, SeqCst);
    }
    SLIDE_UP_AT.store(0, SeqCst);
    SLIDE_STEPS.fetch_add(if dx < 0.0 { -1 } else { 1 }, SeqCst);
    true
}

/// Worker side of a drag: apply pending steps, then release.
unsafe fn slide_tick(now: u32) {
    let root = SLIDE_ROOT.load(SeqCst);
    if root == 0 { return; }
    let due = |at: usize| at != 0 && now.wrapping_sub(at as u32) < 0x8000_0000;
    let down = SLIDE_DOWN_AT.load(SeqCst);
    if down != 0 {                                                   // 1. press on the (now hovered) knob
        if !due(down) { return; }
        if let Some(nv) = &NAV {
            (nv.post.unwrap())(SLIDE_HWND.load(SeqCst), 0x0201, 1, CLICK_AT.load(SeqCst) as isize);
        }
        SLIDE_DOWN_AT.store(0, SeqCst); SLIDE_MOVE_AT.store(now.wrapping_add(50) as usize, SeqCst);
        return;
    }
    if !due(SLIDE_MOVE_AT.load(SeqCst)) { return; }                  // 2. let the press register first
    let n = SLIDE_STEPS.swap(0, SeqCst);
    if n != 0 {
        let cx = (root + 0xd6) as *mut f64;
        cx.write_unaligned(cx.read_unaligned() + n as f64 * SLIDE_PX.load(SeqCst) as f64 / 1000.0);
        return;
    }
    let up = SLIDE_UP_AT.load(SeqCst);
    if up != 0 && now.wrapping_sub(up as u32) < 0x8000_0000 {
        if let Some(nv) = &mut NAV {
            (nv.post.unwrap())(SLIDE_HWND.load(SeqCst), 0x0202, 0, CLICK_AT.load(SeqCst) as isize);
            nv.valid = false;
        }
        SLIDE_ROOT.store(0, SeqCst); SLIDE_UP_AT.store(0, SeqCst); SLIDE_MOVE_AT.store(0, SeqCst);
    }
}

/// Arrow key: move to the nearest shown button in that direction. false = no menu up (key goes to the game).
/// For tests: last arrow step - bit 0 pointer found, bits 8-15 shown buttons under the menu root, bits 16-23 of them
/// inside the 640x480 layout, bit 31 a button was picked.
static NAV_DBG: AtomicUsize = AtomicUsize::new(0);
#[no_mangle]
pub extern "system" fn c47menu_navdbg() -> usize { NAV_DBG.load(SeqCst) }

unsafe fn nav_step(h: usize, dx: f32, dy: f32, repeat: bool) -> bool {
    let nv = match &mut NAV { Some(n) => n, None => return false };
    NAV_DBG.store(0, SeqCst);
    let (_, px, py, root) = match pointer(nv) { Some(v) => v, None => return false };
    NAV_DBG.store(1, SeqCst);
    if dx != 0.0 && slide(h, dx, repeat, px, py, root) { return true; }
    if SLIDE_ROOT.load(SeqCst) != 0 { return true; }                 // mid-drag: ignore Up/Down
    let nv = match &mut NAV { Some(n) => n, None => return false };
    let (sx, sy) = if nv.valid { (nv.tx, nv.ty) } else { (px, py) };
    let vt = rl(nv, VT_BUTTON);
    // the layout's size = the logical screen (640x480 stock; e.g. 1280x720 with the widescreen fix)
    let si = u32at(nv.sysi_var);
    let (lw, lh) = if ok(si, 0x30) {
        let w = ((si + 0x19) as *const i32).read_unaligned() as f32;
        let hh = ((si + 0x1d) as *const i32).read_unaligned() as f32;
        if w >= 320.0 && hh >= 240.0 { (w, hh) } else { (640.0, 480.0) }
    } else { (640.0, 480.0) };
    let mut best: Option<(f32, f32, f32, usize)> = None;
    let mut nearest: Option<(f32, f32, f32, usize)> = None;
    for_objects(nv, &mut |b| {
        if u32at(b) != vt || u32at(b + 0x3c) & SHOWN == 0 { return; }
        let (ox, oy, r) = ancestry(nv, b);
        if r != root { return; }
        let (hx, hy) = (f32at(b + 0x20), f32at(b + 0x24));
        if hx <= 0.0 || hy <= 0.0 { return; }
        NAV_DBG.fetch_add(1 << 8, SeqCst);
        let (bx, by) = (f32at(b + 8) + ox + hx, f32at(b + 0xc) + oy + hy);
        if !(bx >= 0.0 && bx <= lw && by >= 0.0 && by <= lh) { return; }    // on screen (layout = logical screen)
        NAV_DBG.fetch_add(1 << 16, SeqCst);
        let (rx, ry) = (bx - sx, by - sy);
        let d = rx * rx + ry * ry;
        if nearest.map_or(true, |n| d < n.0) { nearest = Some((d, bx, by, b)); }
        let along = rx * dx + ry * dy;
        // sideways: distance from the cursor to the button's extent (0 inside it), so left-aligned rows of
        // different widths (level list) count as straight below each other
        let (ax, ay) = (if rx < 0.0 { -rx } else { rx }, if ry < 0.0 { -ry } else { ry });
        let perp = if dx != 0.0 { if ay > hy { ay - hy } else { 0.0 } } else { if ax > hx { ax - hx } else { 0.0 } };
        if along > 2.0 {
            let score = along + 2.0 * perp;
            if best.map_or(true, |c| score < c.0) { best = Some((score, bx, by, b)); }
        }
    });
    // first press with the cursor away from every button: go to the nearest one
    let pick = if !nv.valid && nearest.map_or(false, |n| n.0 > 100.0) { nearest } else { best };
    if let Some((_, bx, by, b)) = pick {
        NAV_DBG.fetch_or(1 << 31, SeqCst);
        put_cursor(nv, root, px, py, bx, by);
        let par = u32at(b + 0x44);
        SLIDER_SEL.store(if ok(par, 0x48) && u32at(par) == rl(nv, VT_SLIDER) { par } else { 0 }, SeqCst);
    }
    true
}

/// After the arrow's key-up (a few frames later): nudge the cursor if the pointer landed off target.
unsafe fn nav_settle() {
    let nv = match &mut NAV { Some(n) => n, None => return };
    if !nv.valid { return; }
    if let Some((_, px, py, root)) = pointer(nv) {
        let (ex, ey) = (nv.tx - px, nv.ty - py);
        if ex * ex + ey * ey > 1.0 && ex * ex + ey * ey < 400.0 {
            let (cx, cy) = ((root + 0xd6) as *mut f64, (root + 0xde) as *mut f64);
            cx.write_unaligned(cx.read_unaligned() + ex as f64 * nv.k.0);
            cy.write_unaligned(cy.read_unaligned() + ey as f64 * nv.k.1);
        }
    }
}

/// Enter after the arrows picked a button and the pointer is still on it: click it (button messages at the window
/// centre = no mouse movement). false = let Enter through.
/// Mouse-button lParam: the window centre. The game moves its cursor by the change in mouse-message position, so a
/// click anywhere else would knock the pointer off the button (by ~0.64 x the pixel difference at 1600x900).
unsafe fn click_lparam(nv: &Nav, h: usize, _x: f32, _y: f32) -> isize {
    let mut r = [0i32; 4]; (nv.rect.unwrap())(h, &mut r);
    (((r[3] / 2) as isize) << 16) | (r[2] / 2) as isize
}

unsafe fn nav_click(h: usize) -> bool {
    let nv = match &mut NAV { Some(n) => n, None => return false };
    if !nv.valid { return false; }
    let (_, px, py, _) = match pointer(nv) { Some(v) => v, None => { nv.valid = false; return false } };
    if (px - nv.tx) * (px - nv.tx) + (py - nv.ty) * (py - nv.ty) > 16.0 { nv.valid = false; return false; }
    let c = click_lparam(nv, h, nv.tx, nv.ty);
    (nv.post.unwrap())(h, 0x0201, 1, c);                         // button down now, up with Enter's key-up
    CLICK_AT.store(c as usize, SeqCst);
    nv.valid = false;
    true
}
static CLICK_AT: AtomicUsize = AtomicUsize::new(0);

// ---------------------------------------------------------------- QuickItems: number keys pick an item category
// The in-mission item menu (HitmanDlc ZWindows list "InventoryList", vtable 0xfeb41c8) has no pointer: SelectNext /
// SelectPrev (PageDown / PageUp) move a highlight bar, the fire button takes the highlighted item. Its rows are
// ZBUTTON children named after the item objects (GunHardBaller, CloseCombatPianoWire, ...; only owned items are shown,
// plus InvNothing = holster and InvCancel), 16 layout units apart with a gap between weapons and items. The bar's
// y is InventoryList +0xd4 (= row y + 4), and the first PageDown opens the menu with the bar on the item in hand.
// A quick key: PageDown (opens the menu), read the rows and the held item, pick the next owned item of the key's
// category after the held one (so pressing again cycles), step the bar there with PageDown / PageUp one press per
// ~50 ms (the game's own path; writing +0xd4 only moves the picture), then a left click takes it. All posted to the
// game window from the worker; the key itself never reaches the game.
const VT_INVLIST: usize = 0x0feb_41c8;
// The item menu's selection object (vtable 0xfeb3a3c): +0x50 = the selected row's ZBUTTON, which the fire button
// takes. Its slot +0x1c (0xfd15b00) runs every frame while the menu is shown; a stub there records `this`, so a pick
// can set the selection directly instead of stepping the bar (slot +0x7c, 0xfd16a90, is the PageDown/PageUp step).
const VT_SELCTL: usize = 0x0feb_3a3c;
const SELCTL_UPDATE: usize = 0x0fd1_5b00;
static QI_CTL: AtomicUsize = AtomicUsize::new(0);
static QI_REQ: AtomicUsize = AtomicUsize::new(0);                 // jump request: target row button (0 = none)
static QI_REQ_UNTIL: AtomicUsize = AtomicUsize::new(0);           // give the stub until then
static QI_HOOKED: AtomicUsize = AtomicUsize::new(0);              // 1 = the stub is in place
static mut QI_SELBAR: usize = 0;                                   // the menu's Inventory_Select highlight

/// Stub for the selection object's slot +0x1c: mov [QI_CTL], ecx ; jmp original.
unsafe fn qi_hook(mem: *mut u8, dlc: usize, vprot: FnVirtualProtect) -> bool {
    let slot = (VT_SELCTL + 0x1c - PREF_BASE + dlc) as *mut u32;
    let orig = SELCTL_UPDATE - PREF_BASE + dlc;
    if slot.read_unaligned() as usize != orig { return false; }
    let req = QI_REQ.as_ptr() as usize;
    let mut c = Code { b: [0; 512], n: 0 };
    c.put(&[0x89, 0x0d]); c.u32(QI_CTL.as_ptr() as usize);           // mov [QI_CTL],ecx
    c.put(&[0x83, 0x3d]); c.u32(req); c.put(&[0x00]);                // cmp dword [QI_REQ],0
    c.put(&[0x74, 0x00]); let j_none = c.n;                          // je orig
    c.put(&[0x56, 0x8b, 0xf1]);                                      // push esi ; mov esi,ecx
    c.put(&[0x80, 0x7e, 0x24, 0x00]);                                // cmp byte [esi+0x24],0  (menu active, as the step checks)
    c.put(&[0x74, 0x00]); let j_off = c.n;                           // je done (request stays pending)
    c.put(&[0x8b, 0x4e, 0x50, 0x85, 0xc9]);                          // mov ecx,[esi+0x50] ; test ecx,ecx
    c.put(&[0x74, 0x00]); let j_noold = c.n;                         // je set
    c.put(&[0x8b, 0x01, 0x6a, 0x00, 0x6a, 0x00]);                    // mov eax,[ecx] ; push 0 ; push 0
    c.put(&[0xff, 0xb6, 0xd8, 0x00, 0x00, 0x00]);                    // push dword [esi+0xd8]
    c.put(&[0xff, 0x90, 0x68, 0x02, 0x00, 0x00]);                    // call [eax+0x268]   old row off
    c.b[j_noold - 1] = (c.n - j_noold) as u8;
    c.put(&[0x8b, 0x0d]); c.u32(req);                                // mov ecx,[QI_REQ]
    c.put(&[0x89, 0x4e, 0x50]);                                      // mov [esi+0x50],ecx
    c.put(&[0x8b, 0x01, 0x6a, 0x00, 0x6a, 0x01]);                    // mov eax,[ecx] ; push 0 ; push 1
    c.put(&[0xff, 0xb6, 0xd8, 0x00, 0x00, 0x00]);                    // push dword [esi+0xd8]
    c.put(&[0xff, 0x90, 0x68, 0x02, 0x00, 0x00]);                    // call [eax+0x268]   new row on
    c.put(&[0x8b, 0x06, 0x8b, 0xce]);                                // mov eax,[esi] ; mov ecx,esi
    c.put(&[0xff, 0x90, 0xa4, 0x00, 0x00, 0x00]);                    // call [eax+0xa4]    (as the step ends)
    c.put(&[0xc7, 0x05]); c.u32(req); c.u32(0);                      // mov dword [QI_REQ],0
    c.b[j_off - 1] = (c.n - j_off) as u8;
    c.put(&[0x8b, 0xce, 0x5e]);                                      // done: mov ecx,esi ; pop esi
    c.b[j_none - 1] = (c.n - j_none) as u8;
    c.put(&[0xe9]); let at = mem as usize + c.n; c.u32(0);           // orig: jmp original
    let rel = (orig as i32).wrapping_sub((at + 4) as i32);
    c.b[c.n - 4..c.n].copy_from_slice(&rel.to_le_bytes());
    for i in 0..c.n { *mem.add(i) = c.b[i]; }
    let mut old = 0u32;
    if vprot(slot as *mut u8, 4, 0x04, &mut old) == 0 { return false; }
    slot.write_unaligned(mem as u32);
    vprot(slot as *mut u8, 4, old, &mut old);
    true
}
const QI_SLOTS: usize = 4;
static mut QI_KEY: [usize; QI_SLOTS] = [0; QI_SLOTS];             // virtual key per slot (0 = unused)
static mut QI_PAT: [[u8; 256]; QI_SLOTS] = [[0; 256]; QI_SLOTS];  // "A,B*,-C" patterns, case-insensitive
static QI_READY: AtomicUsize = AtomicUsize::new(0);
static QI_SLOT: AtomicUsize = AtomicUsize::new(0);                // pending slot + 1 (0 = idle)
static QI_PHASE: AtomicUsize = AtomicUsize::new(0);
static QI_AT: AtomicUsize = AtomicUsize::new(0);                  // next action (GetTickCount)
static QI_UNTIL: AtomicUsize = AtomicUsize::new(0);               // give up after this
static QI_HWND: AtomicUsize = AtomicUsize::new(0);
static QI_LIST: AtomicUsize = AtomicUsize::new(0);                // cached InventoryList object
static QI_PRESSES: AtomicUsize = AtomicUsize::new(0);
static QI_TARGET: AtomicUsize = AtomicUsize::new(0);              // target row y (f32 bits)
static QI_DIR: AtomicUsize = AtomicUsize::new(0);                 // key held down in phase 4 (0x22 / 0x21)
static mut QI_ROWS: [(f32, usize); 64] = [(0.0, 0); 64];          // (row y, button) sorted by y
static mut QI_NROWS: usize = 0;
/// Last pick for tests: bit 31 = done, low bits = rows seen; QI_LAST_NAME = the picked button's name pointer.
static QI_LAST: AtomicUsize = AtomicUsize::new(0);
#[no_mangle]
pub extern "system" fn c47menu_quick() -> usize { QI_LAST.load(SeqCst) }

fn lower(c: u8) -> u8 { c.to_ascii_lowercase() }

/// Does the item name (C string at `nm`) match one pattern (`p`, no commas; trailing '*' = prefix)?
unsafe fn qi_match(nm: usize, p: &[u8]) -> bool {
    let (pre, star) = if p.last() == Some(&b'*') { (&p[..p.len() - 1], true) } else { (p, false) };
    for (i, &c) in pre.iter().enumerate() {
        let x = *((nm + i) as *const u8);
        if x == 0 || lower(x) != lower(c) { return false; }
    }
    star || *((nm + pre.len()) as *const u8) == 0
}

/// Patterns of a slot: calls f(pattern, excluded) for each comma-separated entry.
unsafe fn qi_patterns(slot: usize, f: &mut dyn FnMut(&[u8], bool)) {
    let s = &QI_PAT[slot];
    let n = s.iter().position(|&c| c == 0).unwrap_or(s.len());
    for part in s[..n].split(|&c| c == b',') {
        let mut a = 0; let mut b = part.len();
        while a < b && part[a] == b' ' { a += 1; }
        while b > a && part[b - 1] == b' ' { b -= 1; }
        if a == b { continue; }
        if part[a] == b'-' { if b > a + 1 { f(&part[a + 1..b], true); } } else { f(&part[a..b], false); }
    }
}

/// Rank of a row's item in the slot's list (pattern order), None = not in this category.
unsafe fn qi_rank(slot: usize, nm: usize) -> Option<usize> {
    let mut excluded = false; let mut rank = None; let mut i = 0;
    qi_patterns(slot, &mut |p, ex| {
        if qi_match(nm, p) { if ex { excluded = true; } else if rank.is_none() { rank = Some(i); } }
        i += 1;
    });
    if excluded { None } else { rank }
}

unsafe fn qi_list(nv: &Nav) -> usize {
    let vt = rl(nv, VT_INVLIST);
    let c = QI_LIST.load(SeqCst);
    if c != 0 && ok(c, 0xd8) && u32at(c) == vt { return c; }
    let mut found = 0;
    for_objects(nv, &mut |p| {
        if found != 0 || u32at(p) != vt { return; }
        let nm = u32at(p + 0x34);
        if ok(nm, 14) && core::slice::from_raw_parts(nm as *const u8, 14) == b"InventoryList\0" { found = p; }
    });
    QI_LIST.store(found, SeqCst);
    found
}

/// The rows of the open menu, sorted by y.
unsafe fn qi_rows(nv: &Nav, list: usize) {
    let vt = rl(nv, VT_BUTTON);
    QI_NROWS = 0; QI_SELBAR = 0;
    for_objects(nv, &mut |b| {
        if u32at(b + 0x44) == list && u32at(b) != vt {
            let nm = u32at(b + 0x34);
            if ok(nm, 17) && core::slice::from_raw_parts(nm as *const u8, 17) == b"Inventory_Select\0" { QI_SELBAR = b; }
        }
        if QI_NROWS >= 64 || u32at(b) != vt || u32at(b + 0x44) != list || u32at(b + 0x3c) & SHOWN == 0 { return; }
        if !ok(u32at(b + 0x34), 1) { return; }
        let y = f32at(b + 0xc);
        let mut i = QI_NROWS;
        while i > 0 && QI_ROWS[i - 1].0 > y { QI_ROWS[i] = QI_ROWS[i - 1]; i -= 1; }
        QI_ROWS[i] = (y, b); QI_NROWS += 1;
    });
}

/// Index of the row under the highlight bar.
unsafe fn qi_cur(list: usize) -> usize {
    let bar = f32at(list + 0xd4) - 4.0;
    let mut best = 0; let mut bd = f32::MAX;
    for i in 0..QI_NROWS { let d = (QI_ROWS[i].0 - bar).abs(); if d < bd { bd = d; best = i; } }
    best
}

/// The row to pick for `slot` with row `held` in hand: the next owned item of the category after the held one in the
/// slot's order (wrapping), else its first; None = nothing of that kind owned.
unsafe fn qi_pick(slot: usize, held: usize) -> Option<usize> {
    let nm_of = |i: usize| u32at(QI_ROWS[i].1 + 0x34);
    let key = |i: usize| qi_rank(slot, nm_of(i)).map(|r| r * 64 + i);     // pattern order, then menu order
    let mut first: Option<(usize, usize)> = None; let mut next: Option<(usize, usize)> = None;
    let hk = if held < QI_NROWS { key(held) } else { None };
    for i in 0..QI_NROWS {
        let k = match key(i) { Some(k) => k, None => continue };
        if first.map_or(true, |f| k < f.0) { first = Some((k, i)); }
        if let Some(h) = hk { if k > h && next.map_or(true, |n| k < n.0) { next = Some((k, i)); } }
    }
    next.or(first).map(|v| v.1)
}

unsafe fn qi_key(h: usize, vk: usize, up: bool) {
    if let Some(nv) = &NAV {
        let sc: isize = if vk == 0x22 { 0x51 } else { 0x49 };
        let lp = 1 | (sc << 16) | (1 << 24) | if up { 3 << 30 } else { 0 };
        (nv.post.unwrap())(h, if up { 0x0101 } else { 0x0100 }, vk, lp);
    }
}

/// Worker side (every ~10 ms): open the menu, read it, step the bar, click.
unsafe fn qi_tick(now: u32) {
    let slot = QI_SLOT.load(SeqCst);
    if slot == 0 { return; }
    let due = |at: usize| now.wrapping_sub(at as u32) < 0x8000_0000;
    if !due(QI_AT.load(SeqCst)) { return; }
    let h = QI_HWND.load(SeqCst);
    let nv = match &NAV { Some(n) => n, None => { QI_SLOT.store(0, SeqCst); return } };
    let stop = |release: bool| {
        if release { let d = QI_DIR.swap(0, SeqCst); if d != 0 { qi_key(h, d, true); } }
        QI_SLOT.store(0, SeqCst); QI_PHASE.store(0, SeqCst);
    };
    if due(QI_UNTIL.load(SeqCst)) && QI_PHASE.load(SeqCst) != 0 { stop(true); return; }
    let list = qi_list(nv);
    let open = list != 0 && u32at(list + 0x3c) & SHOWN != 0;
    match QI_PHASE.load(SeqCst) {
        0 => {                                                   // open the menu (unless it already is)
            QI_UNTIL.store(now.wrapping_add(3000) as usize, SeqCst);
            QI_PRESSES.store(0, SeqCst);
            if open { QI_PHASE.store(2, SeqCst); return; }
            qi_key(h, 0x22, false); QI_DIR.store(0x22, SeqCst);
            QI_PHASE.store(1, SeqCst); QI_AT.store(now.wrapping_add(40) as usize, SeqCst);
        }
        1 => { qi_key(h, 0x22, true); QI_DIR.store(0, SeqCst); QI_PHASE.store(2, SeqCst);
               QI_AT.store(now.wrapping_add(30) as usize, SeqCst); }
        2 => {                                                   // wait for the menu, read rows + held item
            if !open { QI_AT.store(now.wrapping_add(10) as usize, SeqCst); return; }
            qi_rows(nv, list);
            if QI_NROWS == 0 { stop(false); return; }
            let held = qi_cur(list);
            let pick = qi_pick(slot - 1, held);
            if pick.is_none() { toast(TOAST_NOTHING); }
            let target = pick.unwrap_or(held);                        // none owned: take what's in hand (closes)
            QI_TARGET.store(QI_ROWS[target].0.to_bits() as usize, SeqCst);
            QI_LAST.store(QI_NROWS, SeqCst);
            // fast path: ask the stub to move the selection to the target on the game thread (what a PageDown step
            // does, in one go), then click. Only if the selection object looks right: its vtable, and +0x50 holding
            // one of this menu's rows. Target = item in hand: no jump, the click below takes it.
            let c = QI_CTL.load(SeqCst);
            if target != held && QI_HOOKED.load(SeqCst) == 1 && c != 0 && ok(c, 0x60) && u32at(c) == rl(nv, VT_SELCTL) {
                let cur = u32at(c + 0x50);
                if (0..QI_NROWS).any(|i| QI_ROWS[i].1 == cur) {
                    QI_REQ.store(QI_ROWS[target].1, SeqCst);
                    QI_REQ_UNTIL.store(now.wrapping_add(500) as usize, SeqCst);
                    QI_PHASE.store(6, SeqCst); QI_AT.store(now.wrapping_add(10) as usize, SeqCst);
                    return;
                }
            }
            QI_PHASE.store(3, SeqCst);
        }
        3 => {                                                   // bar on the target? click : one more press
            if !open { stop(false); return; }
            let cur = qi_cur(list);
            let ty = f32::from_bits(QI_TARGET.load(SeqCst) as u32);
            let ti = (0..QI_NROWS).find(|&i| QI_ROWS[i].0 == ty).unwrap_or(cur);
            if ti == cur {
                let mut r = [0i32; 4]; (nv.rect.unwrap())(h, &mut r);
                let c = (((r[3] / 2) as isize) << 16) | (r[2] / 2) as isize;
                (nv.post.unwrap())(h, 0x0201, 1, c); CLICK_AT.store(c as usize, SeqCst);
                QI_LAST.store(QI_NROWS | (ti << 8) | 0x8000_0000, SeqCst);
                QI_PHASE.store(5, SeqCst); QI_AT.store(now.wrapping_add(50) as usize, SeqCst);
                return;
            }
            if QI_PRESSES.fetch_add(1, SeqCst) > 80 { stop(false); return; }
            // the bar wraps at both ends: go the shorter way round
            let fwd = (ti + QI_NROWS - cur) % QI_NROWS;
            let vk = if fwd * 2 <= QI_NROWS { 0x22 } else { 0x21 };
            qi_key(h, vk, false); QI_DIR.store(vk, SeqCst);
            QI_PHASE.store(4, SeqCst); QI_AT.store(now.wrapping_add(25) as usize, SeqCst);
        }
        // (a press the game missed - down and up in one frame - costs a retry: the bar is re-read every step)
        4 => { let d = QI_DIR.swap(0, SeqCst); if d != 0 { qi_key(h, d, true); }
               QI_PHASE.store(3, SeqCst); QI_AT.store(now.wrapping_add(25) as usize, SeqCst); }
        6 => {                                                   // jump done on the game thread? then click
            if QI_REQ.load(SeqCst) != 0 {
                if !open || now.wrapping_sub(QI_REQ_UNTIL.load(SeqCst) as u32) < 0x8000_0000 {
                    QI_REQ.store(0, SeqCst);                         // not taken: step the bar instead
                    QI_PHASE.store(if open { 3 } else { 0 }, SeqCst);
                    if !open { stop(false); }
                    return;
                }
                QI_AT.store(now.wrapping_add(10) as usize, SeqCst); return;
            }
            let ty = f32::from_bits(QI_TARGET.load(SeqCst) as u32);
            let ti = (0..QI_NROWS).find(|&i| QI_ROWS[i].0 == ty).unwrap_or(0);
            let by = QI_ROWS[ti].0 + 4.0;
            ((list + 0xd4) as *mut f32).write_unaligned(by);
            if QI_SELBAR != 0 && ok(QI_SELBAR, 0x10) { ((QI_SELBAR + 0xc) as *mut f32).write_unaligned(by); }
            let mut r = [0i32; 4]; (nv.rect.unwrap())(h, &mut r);
            let cc = (((r[3] / 2) as isize) << 16) | (r[2] / 2) as isize;
            (nv.post.unwrap())(h, 0x0201, 1, cc); CLICK_AT.store(cc as usize, SeqCst);
            QI_LAST.store(QI_NROWS | (ti << 8) | 0x4000_0000 | 0x8000_0000, SeqCst);   // bit 30 = jumped
            QI_PHASE.store(5, SeqCst); QI_AT.store(now.wrapping_add(50) as usize, SeqCst);
        }
        _ => {                                                   // release the click
            (nv.post.unwrap())(h, 0x0202, 0, CLICK_AT.load(SeqCst) as isize);
            stop(false);
        }
    }
}

// ---------------------------------------------------------------- FirstShotAccurate: no spread on the first shot
// Modern Hitman rule: a shot taken after a pause goes exactly where you aim; follow-up shots get the weapon's normal
// spread. The shot code (HitmanDlc 0xfdb0220) asks the weapon for its spread (Precision(deg), vfunc 0x4e4 ->
// accessor 0xfdafaa0 reads +0x140) and holds it in st0 at 0xfdb07fc, where ebx = the held Item object and
// [Item+0x48] = whoever holds it (found with register traces). Hook there: holder = the player (vtable 0xfec9eb4) and
// his previous shot at least FS_GAP seconds of game time ago (System.GetTime, ZSysInterface +0x37c5) -> spread 0.
// NPC shots are untouched.
const FS_SITE: usize = 0x0fdb_07fc;
const FS_ORIG: [u8; 7] = [0x8b, 0x84, 0x24, 0x80, 0x00, 0x00, 0x00];   // mov eax,[esp+0x80]
const HERO_VT: usize = 0x0fec_9eb4;
static FS_COUNT: AtomicUsize = AtomicUsize::new(0);              // first shots made exact (tests)
#[no_mangle]
pub extern "system" fn c47menu_firstshots() -> usize { FS_COUNT.load(SeqCst) }

unsafe fn fs_hook(mem: *mut u8, dlc: usize, vprot: FnVirtualProtect, fic: usize, gap: f32) -> bool {
    let site = FS_SITE - PREF_BASE + dlc;
    if !same(site as *const u8, &FS_ORIG) { return false; }
    let d = mem as usize;                                        // data: [0] last shot (f64), [8] gap (f32)
    (d as *mut f64).write_unaligned(-1000.0); ((d + 8) as *mut f32).write_unaligned(gap);
    let code = d + 16;
    let mut c = Code { b: [0; 512], n: 0 };
    c.put(&[0x8b, 0x43, 0x48, 0x85, 0xc0]);                          // mov eax,[ebx+0x48] ; test eax,eax
    c.put(&[0x74, 0x00]); let j1 = c.n;                              // jz orig
    c.put(&[0x81, 0x38]); c.u32(HERO_VT - PREF_BASE + dlc);           // cmp dword [eax],HERO_VT
    c.put(&[0x75, 0x00]); let j2 = c.n;                              // jne orig
    c.put(&[0xa1]); c.u32(SYS_IAT - PREF_BASE + dlc);                 // mov eax,[g_pSysInterface import]
    c.put(&[0x8b, 0x00]);                                            // mov eax,[eax]
    c.put(&[0xdd, 0x80, 0xc5, 0x37, 0x00, 0x00]);                    // fld qword [eax+0x37c5]   now
    c.put(&[0xd9, 0xc0]);                                            // fld st0
    c.put(&[0xdc, 0x25]); c.u32(d);                                  // fsub qword [last]
    c.put(&[0xd8, 0x1d]); c.u32(d + 8);                              // fcomp dword [gap]
    c.put(&[0xdf, 0xe0]);                                            // fnstsw ax
    c.put(&[0xdd, 0x1d]); c.u32(d);                                  // fstp qword [last] = now
    c.put(&[0xf6, 0xc4, 0x01]);                                      // test ah,1  (C0: now-last < gap)
    c.put(&[0x75, 0x00]); let j3 = c.n;                              // jnz orig (a follow-up shot)
    c.put(&[0xdd, 0xd8, 0xd9, 0xee]);                                // fstp st0 ; fldz  -> spread 0
    c.put(&[0xff, 0x05]); c.u32(FS_COUNT.as_ptr() as usize);          // inc dword [count]
    let orig = c.n;
    c.b[j1 - 1] = (orig - j1) as u8; c.b[j2 - 1] = (orig - j2) as u8; c.b[j3 - 1] = (orig - j3) as u8;
    c.put(&FS_ORIG);
    c.put(&[0xe9]); let at = code + c.n; c.u32(0);
    let back = (site + FS_ORIG.len()) as i32 - (at + 4) as i32;
    c.b[c.n - 4..c.n].copy_from_slice(&back.to_le_bytes());
    for i in 0..c.n { *mem.add(16 + i) = c.b[i]; }
    let mut j = [0xe9, 0, 0, 0, 0, 0x90, 0x90];
    j[1..5].copy_from_slice(&((code as i32) - (site as i32 + 5)).to_le_bytes());
    write(site as *mut u8, &j, vprot, fic)
}

// ---------------------------------------------------------------- FastForward: hold a key to speed time up
// Like Phantom Pain's cigar: while the key is held in a mission, the game runs FF_SPEED times faster (the engine scales
// every frame's time step by the float at ZSysInterface +0x398d, normally 1.0; one step is capped at 0.1 s, so very
// low frame rates get less). Released, focus lost, or a menu / laptop / console comes up -> normal speed again.
// Only ever writes 1.0 back, and only if it set the speed itself.
static FF_ON: AtomicUsize = AtomicUsize::new(0);
static FF_KEY: AtomicUsize = AtomicUsize::new(0);
static FF_ACTIVE: AtomicUsize = AtomicUsize::new(0);
static mut FF_SPEED: f32 = 4.0;

unsafe fn ff_set(active: bool) {
    let nv = match &NAV { Some(n) => n, None => return };
    let si = u32at(nv.sysi_var);
    if !ok(si, 0x3991) { return; }
    let f = (si + 0x398d) as *mut f32;
    if active {
        if FF_ACTIVE.load(SeqCst) == 0 && f.read_unaligned() == 1.0 { f.write_unaligned(FF_SPEED); FF_ACTIVE.store(1, SeqCst); }
    } else if FF_ACTIVE.swap(0, SeqCst) != 0 {
        f.write_unaligned(1.0);
    }
}

// ---------------------------------------------------------------- WheelItems: the mouse wheel cycles items
// The game ignores WM_MOUSEWHEEL. In a mission the wheel now steps through the item menu like modern Hitman: the first
// notch opens it (PageDown - the bar starts on the item in hand) and every notch steps one row (down = PageDown =
// next, up = PageUp); 0.7 s after the last notch a left click takes the highlighted item. The game's own keys do
// all the work (posted to the window by the worker, one press per ~50 ms). Not while a quick key runs.
static WHEEL_ON: AtomicUsize = AtomicUsize::new(0);
static W_PEND: AtomicIsize = AtomicIsize::new(0);                 // notches not stepped yet (+ = down / next)
static W_LAST: AtomicUsize = AtomicUsize::new(0);                 // last notch (GetTickCount)
static W_STATE: AtomicUsize = AtomicUsize::new(0);                // 0 idle, 1 opening, 2 open, 3 key down, 4 click down
static W_AT: AtomicUsize = AtomicUsize::new(0);
static W_UNTIL: AtomicUsize = AtomicUsize::new(0);
static W_DIR: AtomicUsize = AtomicUsize::new(0);
static W_HWND: AtomicUsize = AtomicUsize::new(0);
static W_OPEN_AT: AtomicUsize = AtomicUsize::new(0);              // when the menu was first seen open (0 = not yet)
const WHEEL_TAKE_MS: u32 = 700;

unsafe fn wheel_reset() { W_STATE.store(0, SeqCst); W_PEND.store(0, SeqCst); W_OPEN_AT.store(0, SeqCst); }

unsafe fn wheel_tick(now: u32) {
    let st = W_STATE.load(SeqCst);
    if st == 0 && W_PEND.load(SeqCst) == 0 { return; }
    let due = |at: usize| now.wrapping_sub(at as u32) < 0x8000_0000;
    if !due(W_AT.load(SeqCst)) { return; }
    let nv = match &NAV { Some(n) => n, None => { wheel_reset(); return } };
    let h = W_HWND.load(SeqCst);
    let list = qi_list(nv);
    let open = list != 0 && u32at(list + 0x3c) & SHOWN != 0;
    match st {
        0 => {
            W_UNTIL.store(now.wrapping_add(3000) as usize, SeqCst);
            if open { W_STATE.store(2, SeqCst); W_OPEN_AT.store(now as usize | 1, SeqCst); return; }   // already open: no wait
            W_OPEN_AT.store(0, SeqCst);
            qi_key(h, 0x22, false); W_STATE.store(1, SeqCst); W_AT.store(now.wrapping_add(40) as usize, SeqCst);
        }
        1 => { qi_key(h, 0x22, true); W_STATE.store(2, SeqCst); W_AT.store(now.wrapping_add(30) as usize, SeqCst); }
        2 => {
            if !open {                                           // not open (yet), or closed by the player
                if due(W_UNTIL.load(SeqCst)) || W_PEND.load(SeqCst) == 0 { wheel_reset(); }
                W_AT.store(now.wrapping_add(10) as usize, SeqCst); return;
            }
            W_UNTIL.store(now.wrapping_add(3000) as usize, SeqCst);
            // a step right after the menu appears is lost: let it run ~60 ms first
            let oa = W_OPEN_AT.load(SeqCst);
            if oa == 0 { W_OPEN_AT.store(now as usize | 1, SeqCst); W_AT.store(now.wrapping_add(60) as usize, SeqCst); return; }
            let p = W_PEND.load(SeqCst);
            if p != 0 {
                let vk = if p > 0 { 0x22 } else { 0x21 };
                W_PEND.fetch_sub(if p > 0 { 1 } else { -1 }, SeqCst);
                qi_key(h, vk, false); W_DIR.store(vk, SeqCst);
                W_STATE.store(3, SeqCst); W_AT.store(now.wrapping_add(25) as usize, SeqCst); return;
            }
            if now.wrapping_sub(W_LAST.load(SeqCst) as u32) >= WHEEL_TAKE_MS {   // quiet: take the highlighted item
                let mut r = [0i32; 4]; (nv.rect.unwrap())(h, &mut r);
                let c = (((r[3] / 2) as isize) << 16) | (r[2] / 2) as isize;
                (nv.post.unwrap())(h, 0x0201, 1, c); CLICK_AT.store(c as usize, SeqCst);
                W_STATE.store(4, SeqCst); W_AT.store(now.wrapping_add(50) as usize, SeqCst);
            } else { W_AT.store(now.wrapping_add(20) as usize, SeqCst); }
        }
        3 => { qi_key(h, W_DIR.load(SeqCst), true); W_STATE.store(2, SeqCst); W_AT.store(now.wrapping_add(25) as usize, SeqCst); }
        _ => {
            (nv.post.unwrap())(h, 0x0202, 0, CLICK_AT.load(SeqCst) as isize);
            wheel_reset();
        }
    }
}

// ---------------------------------------------------------------- FirstPerson: V toggles a first-person camera
// The gameplay camera (MouseConCam update, HitmanDlc 0xfce714f / 0xfce7158) sets its follow distance [esi+0x55] to
// 150.0 (or 100.0); the camera eases to it and sits that far behind its target at 47's eye height. 0.0 = the camera
// stays at the target: a first-person view (no head in the way, the game's own aiming). Toggled by rewriting the
// two immediates; only while no menu pointer is shown (in a mission).
const FP_SITES: [(usize, [u8; 4]); 2] = [(0x0fce_7152, [0x00, 0x00, 0x16, 0x43]), (0x0fce_715b, [0x00, 0x00, 0xc8, 0x42])];
static FP_READY: AtomicUsize = AtomicUsize::new(0);           // 1 = sites checked
static NAV_LOOKUP_ONLY: AtomicUsize = AtomicUsize::new(0);    // NAV set up for the pointer check only (MenuKeys off)
static FP_ON: AtomicUsize = AtomicUsize::new(0);
static mut FP_DLC: usize = 0;
static mut FP_VPROT: Option<FnVirtualProtect> = None;

// Lower the first-person camera a little so the gun shows when 47 raises it: a hook just before the camera's
// set call (0xfce7ea1: mov ecx,[esi+8] ; mov edx,[ecx] ; lea eax,[ebp-0x68]) subtracts DROP from the position's y
// ([ebp-0x64]) while first person is on.
const FP_HOOK: usize = 0x0fce_7ea1;
const FP_HOOK_ORIG: [u8; 8] = [0x8b, 0x4e, 0x08, 0x8b, 0x11, 0x8d, 0x45, 0x98];
static mut FP_DATA: *mut u32 = core::ptr::null_mut();        // [0] first person on, [1] drop (f32, cm)
static mut FP_FORWARD: f32 = 0.0;                             // cm in front of the target (ini FirstPersonForward)

/// Hook data d: [0] on, [1] drop (f32), [2] forward (f32, view row 0), [3] side (f32, view row 2 = right);
/// d+0x800 cos(pitch), d+0x804 sin(pitch) (first-person up/down look, kept current by the worker).
const PITCH_AT: usize = 0x800;
// Walls: our offsets move the camera after the game's own wall check (it only guards the follow distance), so with
// 47 pressed against a wall the first-person camera (30 cm ahead) could end up behind it - you'd see the void
// outside the level (found in C1_4). fp_clamp runs at the end of the hook: it casts the game's own camera ray
// (scene vfunc 0x3c0(ray, 5, -1), as the camera update at 0xfce7dcc does: ray +0 origin, +0xc delta, +0x38 double
// 1.0, +0x44 byte 1, +0x45 dword 0; hit -> al, hit point at +0x2c) from the position before our offsets to the
// offset one plus a margin, and on a hit pulls the camera back to the margin in front of it.
static mut FP_P0: [f32; 3] = [0.0; 3];
static mut FP_RAY: [u8; 0x100] = [0; 0x100];
static mut FP_SCENE_IAT: usize = 0;
static mut FP_DBG: [f32; 8] = [0.0; 8];                             // tests: last offset length, hit distance, p0, cam
#[no_mangle]
pub extern "system" fn c47menu_fpdbg(i: u32) -> u32 { unsafe { FP_DBG[(i & 7) as usize].to_bits() } }                                // g_pSysInterface import slot (relocated)
static mut FP_MASK: i32 = 5;                                       // ray mask (ini FirstPersonWallMask)
const FP_MARGIN: f32 = 15.0;                                       // cm kept in front of the wall ray hit: facades can sit ~10 cm in front of the collision surface the ray finds (C1_4)

fn sqrt_f(x: f32) -> f32 {                                         // no_std: bit guess + Newton
    if x <= 0.0 { return 0.0; }
    let mut y = f32::from_bits((x.to_bits() >> 1) + 0x1fbd_1df5);
    for _ in 0..4 { y = 0.5 * (y + x / y); }
    y
}

/// Tests read this exported block straight from memory (no remote call): the view the camera set call gets in the
/// non-stock views, after our changes - [0..9] 3x3 matrix (row 0 forward, row 1 up, row 2 right), [9..12] position,
/// [12] frame counter.
#[no_mangle]
pub static mut c47menu_fpview: [f32; 16] = [0.0; 16];

unsafe extern "C" fn fp_clamp(ebp: usize) {
    fp_clamp_ray(ebp);
    let v = core::ptr::addr_of_mut!(c47menu_fpview) as *mut f32;
    let m = (ebp - 0x104) as *const f32; let pos = (ebp - 0x68) as *const f32;
    for i in 0..9 { *v.add(i) = *m.add(i); }
    for i in 0..3 { *v.add(9 + i) = *pos.add(i); }
    *v.add(12) += 1.0;
    if FP_ON.load(SeqCst) == 2 { fp_mouse_on(); }
}

// First person: the mouse always looks. 47's input handler turns him by mouse only while byte hero+0x900 is set
// (HitmanDlc 0xfdf102f); the ToggleMouseControl key flips it (0xfdf0f8e; F1 in the playtest Hitman.cfg) and the
// level start restores it from the campaign value "lMouseCon" (0xfd069b2 -> player vfunc 0x940), so one stray press
// keeps the mouse dead through later missions - with it off nothing turns in any view, which reads as "can't look
// left / right" in first person. No script reaches it (only that level-start caller), so first person keeps it on
// every frame. The hero pointer is cached (object table scan) and re-found at most every 64 frames when the cached
// one no longer has the player vtable (new level). Leaving first person leaves it on.
static mut FP_HERO: usize = 0;
static mut FP_HERO_WAIT: u32 = 0;
unsafe fn fp_mouse_on() {
    let nv = match &NAV { Some(n) => n, None => return };
    let vt = rl(nv, VT_PLAYER);
    if FP_HERO == 0 || !ok(FP_HERO, 0x904) || u32at(FP_HERO) != vt {
        if FP_HERO_WAIT > 0 { FP_HERO_WAIT -= 1; return; }
        FP_HERO = hero(nv); FP_HERO_WAIT = 64;
        if FP_HERO == 0 { return; }
    }
    let p = (FP_HERO + 0x900) as *mut u8;
    if *p == 0 { *p = 1; }
}

unsafe fn fp_clamp_ray(ebp: usize) {
    if FP_SCENE_IAT == 0 { return; }
    let pos = (ebp - 0x68) as *mut f32;
    let p0 = FP_P0;
    let d = [*pos - p0[0], *pos.add(1) - p0[1], *pos.add(2) - p0[2]];
    let len = sqrt_f(d[0] * d[0] + d[1] * d[1] + d[2] * d[2]);
    if !(len > 0.5) { return; }
    let dir = [d[0] / len, d[1] / len, d[2] / len];
    let si = *((*(FP_SCENE_IAT as *const usize)) as *const usize);
    if si < 0x10000 { return; }
    let x = *((si + 0x59) as *const usize);
    if x < 0x10000 { return; }
    let scene = *((x + 0x10a) as *const usize);
    if scene < 0x10000 { return; }
    let r = core::ptr::addr_of_mut!(FP_RAY) as *mut u8;
    for i in 0..0x100 { *r.add(i) = 0; }
    let reach = len + FP_MARGIN;
    for i in 0..3 {
        (r.add(4 * i) as *mut f32).write_unaligned(p0[i]);
        (r.add(0xc + 4 * i) as *mut f32).write_unaligned(dir[i] * reach);
    }
    (r.add(0x38) as *mut f64).write_unaligned(1.0);
    *r.add(0x44) = 1;
    let cast: extern "thiscall" fn(usize, *mut u8, i32, i32) -> u32 =
        core::mem::transmute(*((*(scene as *const usize) + 0x3c0) as *const usize));
    FP_DBG[0] = len; FP_DBG[1] = -1.0; for i in 0..3 { FP_DBG[2 + i] = p0[i]; FP_DBG[5 + i] = *pos.add(i); }
    if cast(scene, r, FP_MASK, -1) & 0xff == 0 { return; }
    let h = [(r.add(0x2c) as *const f32).read_unaligned(), (r.add(0x30) as *const f32).read_unaligned(),
             (r.add(0x34) as *const f32).read_unaligned()];
    let hd = sqrt_f((h[0] - p0[0]) * (h[0] - p0[0]) + (h[1] - p0[1]) * (h[1] - p0[1]) + (h[2] - p0[2]) * (h[2] - p0[2]));
    FP_DBG[1] = hd;
    let keep = hd - FP_MARGIN;
    if keep >= len { return; }
    let k = if keep > 0.0 { keep } else { 0.0 };
    for i in 0..3 { *pos.add(i) = p0[i] + dir[i] * k; }
}

unsafe fn fp_hook(mem: *mut u8, dlc: usize, vprot: FnVirtualProtect, fic: usize) -> bool {
    FP_SCENE_IAT = SYS_IAT - PREF_BASE + dlc;
    let d = mem as usize; let code = d + 16;
    for i in 0..4 { *((d + 4 * i) as *mut u32) = 0; }
    *((d + PITCH_AT) as *mut f32) = 1.0; *((d + PITCH_AT + 4) as *mut f32) = 0.0;
    let site = FP_HOOK - PREF_BASE + dlc;
    let mut c = Code { b: [0; 512], n: 0 };
    c.put(&[0x83, 0x3d]); c.u32(d); c.put(&[0x00]);                  // cmp dword [on],0
    c.put(&[0x0f, 0x84]); let j = c.n; c.u32(0);                     // je orig (near)
    // pitch angle from the live vertical mouse, every frame on the game thread:
    //   a = clamp(-(mouse_y - base) * k_rad, -max, +max) ; cos/sin via fsincos   (identity unless enabled)
    let (cs, sn) = (d + PITCH_AT, d + PITCH_AT + 4);
    let (en, base, kr, mx, nmx) = (d + PITCH_AT + 8, d + PITCH_AT + 12, d + PITCH_AT + 16, d + PITCH_AT + 20, d + PITCH_AT + 24);
    c.put(&[0x83, 0x3d]); c.u32(en); c.put(&[0x00]);                 // cmp dword [enabled],0
    c.put(&[0x74, 0x00]); let jp = c.n;                              // je skip angle (keeps cos 1 / sin 0)
    c.put(&[0xa1]); c.u32(SYS_IAT - PREF_BASE + dlc);                 // mov eax,[g_pSysInterface import]
    c.put(&[0x8b, 0x00]);                                            // mov eax,[eax]
    c.put(&[0xd9, 0x80, 0x99, 0x0a, 0x00, 0x00]);                    // fld dword [eax+0xa99]  (mouse y)
    c.put(&[0xd8, 0x25]); c.u32(base);                               // fsub dword [base]
    c.put(&[0xd8, 0x0d]); c.u32(kr);                                 // fmul dword [-k rad]
    c.put(&[0xd9, 0x05]); c.u32(mx);                                 // fld [max]
    c.put(&[0xdb, 0xf1, 0xdb, 0xc1, 0xdd, 0xd9]);                    // fcomi ; fcmovnb ; fstp st1  -> min
    c.put(&[0xd9, 0x05]); c.u32(nmx);                                // fld [-max]
    c.put(&[0xdb, 0xf1, 0xda, 0xc1, 0xdd, 0xd9]);                    // fcomi ; fcmovb ; fstp st1   -> max
    c.put(&[0xd9, 0xfb]);                                            // fsincos (st0 cos, st1 sin)
    c.put(&[0xd9, 0x1d]); c.u32(cs); c.put(&[0xd9, 0x1d]); c.u32(sn);  // fstp [cos] ; fstp [sin]
    c.b[jp - 1] = (c.n - jp) as u8;
    // pitch: forward' = f*c + u*s ; up' = u*c - f*s   (rows 0 / 1 of the view matrix)
    for i in 0..3usize {
        let (f, u) = ((-0x104i32 + 4 * i as i32) as u32 as usize, (-0x104i32 + 4 * (3 + i) as i32) as u32 as usize);
        c.put(&[0xd9, 0x85]); c.u32(f); c.put(&[0xd8, 0x0d]); c.u32(cs);   // f*c
        c.put(&[0xd9, 0x85]); c.u32(u); c.put(&[0xd8, 0x0d]); c.u32(sn);   // u*s
        c.put(&[0xde, 0xc1]);                                               // faddp  -> f'
        c.put(&[0xd9, 0x85]); c.u32(u); c.put(&[0xd8, 0x0d]); c.u32(cs);   // u*c
        c.put(&[0xd9, 0x85]); c.u32(f); c.put(&[0xd8, 0x0d]); c.u32(sn);   // f*s
        c.put(&[0xde, 0xe9]);                                               // fsubp  -> u' = u*c - f*s
        c.put(&[0xd9, 0x9d]); c.u32(u);                                     // fstp [u]
        c.put(&[0xd9, 0x9d]); c.u32(f);                                     // fstp [f]
    }
    // remember the camera position before our offsets (fp_clamp casts a ray from it)
    let p0 = core::ptr::addr_of_mut!(FP_P0) as usize;
    for i in 0..3usize {
        c.put(&[0x8b, 0x45, (0x98 + 4 * i) as u8]);                   // mov eax,[ebp-0x68+4i]
        c.put(&[0xa3]); c.u32(p0 + 4 * i);                            // mov [p0+4i],eax
    }
    // pos[i] += fwd * view[0][i] + side * view[2][i]   (view = 3x3 at [ebp-0x104], row-major)
    for i in 0..3usize {
        let (r0, r2) = ((-0x104i32 + 4 * i as i32) as u32, (-0x104i32 + 4 * (6 + i) as i32) as u32);
        c.put(&[0xd9, 0x85]); c.u32(r0 as usize);                     // fld dword [ebp+row0]
        c.put(&[0xd8, 0x0d]); c.u32(d + 8);                           // fmul dword [fwd]
        c.put(&[0xd9, 0x85]); c.u32(r2 as usize);                     // fld dword [ebp+row2]
        c.put(&[0xd8, 0x0d]); c.u32(d + 12);                          // fmul dword [side]
        c.put(&[0xde, 0xc1]);                                         // faddp st(1)
        c.put(&[0xd8, 0x45, (0x98 + 4 * i) as u8]);                   // fadd dword [ebp-0x68+4i]
        c.put(&[0xd9, 0x5d, (0x98 + 4 * i) as u8]);                   // fstp dword [ebp-0x68+4i]
    }
    c.put(&[0xd9, 0x45, 0x9c, 0xd8, 0x25]); c.u32(d + 4);            // fld [ebp-0x64] ; fsub [drop]
    c.put(&[0xd9, 0x5d, 0x9c]);                                      // fstp [ebp-0x64]
    // keep the offset camera out of walls: pushad ; push ebp ; call fp_clamp ; add esp,4 ; popad
    c.put(&[0x60, 0x55, 0xb8]); c.u32(fp_clamp as usize);
    c.put(&[0xff, 0xd0, 0x83, 0xc4, 0x04, 0x61]);
    let rel = (c.n - (j + 4)) as i32; c.b[j..j + 4].copy_from_slice(&rel.to_le_bytes());
    c.put(&FP_HOOK_ORIG); c.put(&[0xe9]);
    let at = code + c.n; c.u32(0);
    let v = (site + 8) as i32 - (at + 4) as i32; c.b[c.n - 4..c.n].copy_from_slice(&v.to_le_bytes());
    for i in 0..c.n { *mem.add(16 + i) = c.b[i]; }
    let mut jmp = [0xe9, 0, 0, 0, 0, 0x90, 0x90, 0x90];
    jmp[1..5].copy_from_slice(&((code as i32) - (site as i32 + 5)).to_le_bytes());
    FP_DATA = mem as *mut u32;
    write(site as *mut u8, &jmp, vprot, fic)
}

// First-person up/down look: the worker turns the accumulated vertical mouse (sysinterface +0xa99, raw counts)
// into a pitch (degrees per count PITCH_K, clamped to +-PITCH_MAX; the baseline follows at the limits so
// reversing reacts at once) and stores cos/sin for the hook. Identity outside first person.
static mut PITCH_ON: bool = true;
static mut PITCH_K: f32 = 0.08;
static mut PITCH_MAX: f32 = 50.0;
static mut PITCH_BASE: f32 = 0.0;
static mut PITCH_INIT: bool = false;

fn sin_cos(x: f32) -> (f32, f32) {                       // |x| <= ~1 rad: series is plenty
    let x2 = x * x;
    (x * (1.0 - x2 / 6.0 * (1.0 - x2 / 20.0 * (1.0 - x2 / 42.0))),
     1.0 - x2 / 2.0 * (1.0 - x2 / 12.0 * (1.0 - x2 / 30.0)))
}

/// Keeps the hook's pitch inputs: enabled flag, baseline (follows the mouse past the limits), -k in radians,
/// +-max in radians. The angle itself is computed by the hook every frame from the live mouse value.
unsafe fn pitch_tick() {
    if FP_DATA.is_null() { return; }
    let p = (FP_DATA as usize + PITCH_AT) as *mut f32;
    let en = p.add(2) as *mut u32;
    let nv = match &NAV { Some(n) => n, None => return };
    if !PITCH_ON || FP_ON.load(SeqCst) != 2 { *en = 0; *p = 1.0; *p.add(1) = 0.0; PITCH_INIT = false; return; }
    let si = u32at(nv.sysi_var);
    if !ok(si, 0xaa0) { return; }
    let my = f32at(si + 0xa99);
    if !PITCH_INIT { PITCH_BASE = my; PITCH_INIT = true; }
    let deg = -(my - PITCH_BASE) * PITCH_K;
    if deg > PITCH_MAX { PITCH_BASE = my + PITCH_MAX / PITCH_K; }
    if deg < -PITCH_MAX { PITCH_BASE = my - PITCH_MAX / PITCH_K; }
    let rad = 0.017_453_292f32;
    *p.add(3) = PITCH_BASE; *p.add(4) = -PITCH_K * rad; *p.add(5) = PITCH_MAX * rad; *p.add(6) = -PITCH_MAX * rad;
    *en = 1;
}

/// Camera views: 0 = stock, 1 = over the shoulder, 2 = first person.
/// (follow distance, forward, side, drop) per view; set from the ini at start.
static mut VIEWS: [(f32, f32, f32, f32); 3] = [(150.0, 0.0, 0.0, 0.0), (80.0, 0.0, 35.0, 0.0), (0.0, 30.0, 0.0, 40.0)];
static mut SHOULDER: bool = true;

unsafe fn fp_set(view: usize) {
    let (dist, fwd, side, drop) = VIEWS[view];
    if !FP_DATA.is_null() {
        *FP_DATA.add(1) = drop.to_bits(); *FP_DATA.add(2) = fwd.to_bits(); *FP_DATA.add(3) = side.to_bits();
        *FP_DATA = (view != 0) as u32;
    }
    let vp = match FP_VPROT { Some(f) => f, None => return };
    for (k, (va, orig)) in FP_SITES.iter().enumerate() {
        let p = (va - PREF_BASE + FP_DLC) as *mut u8;
        let mut old = 0u32;
        if vp(p, 4, 0x40, &mut old) == 0 { return; }
        // stock: the original 150 / 100; other views: their distance (the 100 slot scaled the same way)
        let bytes = if view == 0 { *orig } else { (if k == 0 { dist } else { dist * 100.0 / 150.0 }).to_le_bytes() };
        for i in 0..4 { *p.add(i) = bytes[i]; }
        vp(p, 4, old, &mut old);
    }
    FP_ON.store(view, SeqCst);
}

// The in-game console (the key below Esc, scan code 0x29 on every layout): while it is open every key is typing -
// none of our keys may act (V, arrows, Enter, Esc). No game flag tracks it outside the renderer's draw state
// (searched every game DLL's data, ZSysInterface, ZSysCom), so the hook follows it: that key toggles, Esc closes.
static CONSOLE: AtomicUsize = AtomicUsize::new(0);

// ---------------------------------------------------------------- DamageMul at every range (balance fix)
// A weapon's damage for a hit (HitmanDlc 0xfdaf9b0, ZItems.cpp; weapon vfunc 0x4e0(distance), called by the hit
// handler 0xfddf800): distance <= NearRange (+0x144) -> the ammo's NearDamage (ammo vfunc 0x4ac) AS IS; between Near
// and FarRange -> interpolated NearDamage..FarDamage x DamageMul (+0x14c); beyond -> 0.1. So DamageMul (the mod's
// sniper / knife buffs) never counted at close range - and the R93's NearRange is 50 m, knives are always "near".
// The near branch's `call [edx+0x4ac]` (0xfdafa0f) now goes through a stub that also multiplies by DamageMul
// (edi = the weapon there). Weapons keep DamageMul 1.0 unless the mod sets it, so nothing else changes.
const DM_SITE: usize = 0x0fda_fa0f;
const DM_ORIG: [u8; 6] = [0xff, 0x92, 0xac, 0x04, 0x00, 0x00];

unsafe fn dm_hook(mem: *mut u8, dlc: usize, vprot: FnVirtualProtect, fic: usize) -> bool {
    let site = (DM_SITE - PREF_BASE + dlc) as *mut u8;
    if !same(site, &DM_ORIG) { return false; }
    let stub: [u8; 13] = [0xff, 0x92, 0xac, 0x04, 0x00, 0x00,       // call [edx+0x4ac]  (ammo NearDamage)
                          0xd8, 0x8f, 0x4c, 0x01, 0x00, 0x00,       // fmul dword [edi+0x14c]  (weapon DamageMul)
                          0xc3];                                    // ret
    for (i, b) in stub.iter().enumerate() { *mem.add(i) = *b; }
    let rel = (mem as i32 - (site as usize + 5) as i32).to_le_bytes();
    write(site, &[0xe8, rel[0], rel[1], rel[2], rel[3], 0x90], vprot, fic)
}

// ---------------------------------------------------------------- QuickRestart: F9 twice = restart the mission
// The game's own route, nothing forced: 47 dies the way a fatal hit ends him (the bullet-hit handler, HitmanDlc
// 0xfddf965: health 0, then this->vfunc 0x920(1)); the death screen pops the mission and pushes its briefing laptop
// (Enter skips the wait); on the laptop the power button (Esc, LaptopKeys) asks to restart and Enter = OK, which
// reloads the level from scratch (StatePreScene). The worker presses those keys. Calling the scene switch directly
// ([sysi+0x59]->vfunc 0x88) mid-frame ends the process (tools/scratch/restart_probe.py) - this is why.
// This is also the "load" half of the planned checkpoints (tasks/FIXES.md, In-mission save / load).
const VT_PLAYER: usize = 0x0fec_9eb4;
static RS_KEY: AtomicUsize = AtomicUsize::new(0);
static RS_ARMED: AtomicUsize = AtomicUsize::new(0);               // GetTickCount of the first press (0 = not armed)
static RS_STATE: AtomicUsize = AtomicUsize::new(0);               // 0 idle, 1 dying, 2 laptop: power pressed, 3 OK pressed
static RS_AT: AtomicUsize = AtomicUsize::new(0);                  // next action due (GetTickCount)
static RS_UNTIL: AtomicUsize = AtomicUsize::new(0);               // give up then
static RS_HWND: AtomicUsize = AtomicUsize::new(0);
const TOAST_RS_ARM: usize = 5;
const TOAST_RS_GO: usize = 6;

unsafe fn hero(nv: &Nav) -> usize {
    let vt = rl(nv, VT_PLAYER);
    let mut out = 0;
    for_objects(nv, &mut |p| { if out == 0 && u32at(p) == vt { out = p; } });
    out
}

/// Game thread (window hook): end 47 the way a fatal hit does. true = done.
unsafe fn rs_kill() -> bool {
    let nv = match &NAV { Some(n) => n, None => return false };
    let h = hero(nv);
    if h == 0 || !ok(h, 0x3030) { return false; }
    if ((h + 0x3024) as *const i32).read_unaligned() <= 0 { return false; }       // already dead
    ((h + 0x3024) as *mut i32).write_unaligned(0);
    let f: unsafe extern "thiscall" fn(usize, i32) = core::mem::transmute(u32at(u32at(h) + 0x920));
    f(h, 1);
    true
}

/// The shown button named `name` (the laptop's power button, the restart OK), if one is up.
unsafe fn button_named(nv: &Nav, name: &[u8]) -> Option<usize> {
    let vt = rl(nv, VT_BUTTON);
    let mut hit = None;
    for_objects(nv, &mut |b| {
        if hit.is_some() || u32at(b) != vt || u32at(b + 0x3c) & SHOWN == 0 { return; }
        let nm = u32at(b + 0x34);
        if ok(nm, name.len() + 1) && core::slice::from_raw_parts(nm as *const u8, name.len()) == name
            && *((nm + name.len()) as *const u8) == 0 { hit = Some(b); }
    });
    hit
}
unsafe fn button_shown(nv: &Nav, name: &[u8]) -> bool { button_named(nv, name).is_some() }

unsafe fn rs_press(h: usize, vk: usize, sc: isize) {
    if let Some(nv) = &NAV {
        (nv.post.unwrap())(h, 0x0100, vk, 1 | (sc << 16));
        (nv.post.unwrap())(h, 0x0101, vk, 1 | (sc << 16) | (3 << 30));
    }
}

static RS_DBG: AtomicUsize = AtomicUsize::new(0);
/// For tests: state | power button seen (bit 8) | OK seen (bit 9) | ticks run (bits 16+).
#[no_mangle]
pub extern "system" fn c47menu_rs() -> usize { RS_DBG.load(SeqCst) | RS_STATE.load(SeqCst) }

/// Worker side (every ~10 ms): press through the death screen and the laptop's restart.
unsafe fn rs_tick(now: u32) {
    let st = RS_STATE.load(SeqCst);
    if st == 0 { return; }
    let due = |at: usize| now.wrapping_sub(at as u32) < 0x8000_0000;
    if due(RS_UNTIL.load(SeqCst)) { RS_STATE.store(0, SeqCst); return; }
    if !due(RS_AT.load(SeqCst)) { return; }
    let nv = match &NAV { Some(n) => n, None => { RS_STATE.store(0, SeqCst); return } };
    let h = RS_HWND.load(SeqCst);
    RS_DBG.fetch_add(1 << 16, SeqCst);
    match st {
        1 => {                                       // death screen: Enter until the briefing laptop is up
            if button_shown(nv, b"ButtonPower") {
                RS_DBG.fetch_or(1 << 8, SeqCst);
                rs_press(h, 0x1b, 0x01);             // power (LaptopKeys: Esc) -> "restart?" box
                RS_STATE.store(2, SeqCst); RS_AT.store(now.wrapping_add(1200) as usize, SeqCst);
            } else {
                rs_press(h, 0x0d, 0x1c);
                RS_AT.store(now.wrapping_add(1500) as usize, SeqCst);
            }
        }
        2 => {                                       // OK: the laptop polls the real keyboard, so click it (like MenuKeys)
            let b = button_named(nv, b"ButtonOk");
            let p = pointer(nv);
            if let (Some(b), Some((_, px, py, root))) = (b, p) {
                RS_DBG.fetch_or(1 << 9, SeqCst);
                let (ox, oy, _) = ancestry(nv, b);
                let (bx, by) = (f32at(b + 8) + ox + f32at(b + 0x20), f32at(b + 0xc) + oy + f32at(b + 0x24));
                if let Some(nvm) = &mut NAV { put_cursor(nvm, root, px, py, bx, by); nvm.valid = false; }
                RS_STATE.store(3, SeqCst); RS_AT.store(now.wrapping_add(500) as usize, SeqCst);
            } else { RS_AT.store(now.wrapping_add(300) as usize, SeqCst); }
        }
        3 => {                                       // button down (window centre = no cursor movement), then up
            let c = click_lparam(nv, h, 0.0, 0.0);
            (nv.post.unwrap())(h, 0x0201, 1, c);
            RS_STATE.store(4, SeqCst); RS_AT.store(now.wrapping_add(250) as usize, SeqCst);
        }
        4 => {
            let c = click_lparam(nv, h, 0.0, 0.0);
            (nv.post.unwrap())(h, 0x0202, 0, c);
            RS_STATE.store(0, SeqCst);
        }
        _ => RS_STATE.store(0, SeqCst),
    }
}

unsafe extern "system" fn menu_proc(h: usize, msg: u32, wp: usize, lp: isize) -> isize {
    if msg == 0x0100 && lp & (1 << 30) == 0 {
        if (lp >> 16) & 0xff == 0x29 { CONSOLE.fetch_xor(1, SeqCst); }
        else if wp == 0x1B && CONSOLE.load(SeqCst) == 1 {
            CONSOLE.store(0, SeqCst);
            return (CALL_PROC.unwrap())(OLD_PROC.load(SeqCst), h, msg, wp, lp);
        }
    }
    if (msg == 0x0100 || msg == 0x0101) && CONSOLE.load(SeqCst) == 1 {
        return (CALL_PROC.unwrap())(OLD_PROC.load(SeqCst), h, msg, wp, lp);
    }
    if msg == 0x0200 && FP_ON.load(SeqCst) == 2 {          // mouse move in first person: let the game take it,
        let r = (CALL_PROC.unwrap())(OLD_PROC.load(SeqCst), h, msg, wp, lp);   // then update the pitch at once
        pitch_tick();                                      // (game thread: always current for the next frame)
        return r;
    }
    let rk = RS_KEY.load(SeqCst);
    if msg == 0x0100 && rk != 0 && wp == rk && lp & (1 << 30) == 0 && RS_STATE.load(SeqCst) == 0 {   // F9: restart
        let menu = match &NAV { Some(nv) => pointer(nv).is_some(), None => true };
        if !menu && !laptop_up() {
            if let Some(t) = TICKS {
                let now = t();
                let armed = RS_ARMED.load(SeqCst);
                if armed != 0 && now.wrapping_sub(armed as u32) < 2500 {
                    RS_ARMED.store(0, SeqCst);
                    if rs_kill() {
                        toast(TOAST_RS_GO);
                        RS_HWND.store(h, SeqCst); RS_AT.store(now.wrapping_add(2500) as usize, SeqCst);
                        RS_UNTIL.store(now.wrapping_add(60_000) as usize, SeqCst); RS_STATE.store(1, SeqCst);
                    }
                } else { RS_ARMED.store(now as usize | 1, SeqCst); toast(TOAST_RS_ARM); }
            }
            return 0;
        }
    }
    if msg == 0x0100 && wp == 0x56 && lp & (1 << 30) == 0 && FP_READY.load(SeqCst) == 1 {   // V: next view
        let menu = match &NAV { Some(nv) => pointer(nv).is_some(), None => false };
        if !menu {
            let cur = FP_ON.load(SeqCst);
            let next = match cur { 0 => if SHOULDER { 1 } else { 2 }, 1 => 2, _ => 0 };
            fp_set(next); toast(TOAST_VIEW0 + next); return 0;
        }
    }
    if FF_ON.load(SeqCst) == 1 {                                     // fast forward key (held)
        if msg == 0x0008 || (msg == 0x001C && wp == 0) { ff_set(false); }   // WM_KILLFOCUS / deactivated
        if (msg == 0x0100 || msg == 0x0101) && wp == FF_KEY.load(SeqCst) && CONSOLE.load(SeqCst) == 0 {
            if msg == 0x0101 { ff_set(false); return 0; }
            let menu = match &NAV { Some(nv) => pointer(nv).is_some(), None => true };
            if menu || laptop_up() { ff_set(false); }
            else if lp & (1 << 30) == 0 { ff_set(true); }
            return 0;
        }
    }
    if msg == 0x020A && WHEEL_ON.load(SeqCst) == 1 && CONSOLE.load(SeqCst) == 0 {   // mouse wheel: cycle items
        let menu = match &NAV { Some(nv) => pointer(nv).is_some(), None => true };
        if !menu && !laptop_up() && QI_SLOT.load(SeqCst) == 0 {
            let delta = ((wp >> 16) & 0xffff) as u16 as i16;
            if delta != 0 {
                W_HWND.store(h, SeqCst);
                if let Some(t) = TICKS { W_LAST.store(t() as usize, SeqCst); }
                W_PEND.fetch_add(if delta < 0 { 1 } else { -1 }, SeqCst);
                return 0;
            }
        }
    }
    if (msg == 0x0100 || msg == 0x0101) && QI_READY.load(SeqCst) == 1 {    // quick item keys (never reach the game)
        if let Some(slot) = (0..QI_SLOTS).find(|&i| QI_KEY[i] != 0 && QI_KEY[i] == wp) {
            if msg == 0x0101 { return 0; }
            let menu = match &NAV { Some(nv) => pointer(nv).is_some(), None => true };
            if menu || laptop_up() { return (CALL_PROC.unwrap())(OLD_PROC.load(SeqCst), h, msg, wp, lp); }
            if lp & (1 << 30) == 0 && QI_SLOT.load(SeqCst) == 0 && W_STATE.load(SeqCst) == 0 && W_PEND.load(SeqCst) == 0 {
                QI_HWND.store(h, SeqCst); QI_PHASE.store(0, SeqCst);
                if let Some(t) = TICKS { QI_AT.store(t() as usize, SeqCst); }
                QI_SLOT.store(slot + 1, SeqCst);
            }
            return 0;
        }
    }
    if NAV.is_some() && NAV_LOOKUP_ONLY.load(SeqCst) == 0 && (msg == 0x0100 || msg == 0x0101) {
        let dir = match wp { 0x25 => Some((-1.0, 0.0)), 0x26 => Some((0.0, -1.0)), 0x27 => Some((1.0, 0.0)),
                             0x28 => Some((0.0, 1.0)), _ => None };
        if let Some((dx, dy)) = dir {
            if msg == 0x0100 { if nav_step(h, dx, dy, lp & (1 << 30) != 0) { return 0; } }
            else if SLIDE_ROOT.load(SeqCst) != 0 {
                if let Some(t) = TICKS { SLIDE_UP_AT.store(t().wrapping_add(60) as usize, SeqCst); }
                return 0;
            }
            else { nav_settle(); }
        }
        if wp == 0x0D {
            if msg == 0x0100 && lp & (1 << 30) == 0 && nav_click(h) { EAT_ENTER_UP.store(1, SeqCst); return 0; }
            if msg == 0x0101 && EAT_ENTER_UP.swap(0, SeqCst) != 0 {
                if let Some(nv) = &NAV { (nv.post.unwrap())(h, 0x0202, 0, CLICK_AT.load(SeqCst) as isize); }
                return 0;
            }
        }
    }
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

// ---------------------------------------------------------------- Messages: short text on screen (OpenGL renderer)
// The game has no way for a plugin to show HUD text (see tasks/FIXES.md, "HUD messages"), so the plugin draws its own:
// RenderOpenGL.dll's import of GDI32 SwapBuffers is pointed at ov_swap, which draws the current message with the
// game's GL context (GDI font -> wglUseFontBitmaps display lists, all GL state pushed and popped) and then swaps.
// Other renderers: no messages. Shown: "Fast forward xN" while T is held; a quick key with nothing of its kind.
type FnGl0 = unsafe extern "system" fn();
type FnGl1 = unsafe extern "system" fn(u32);
type FnGl2i = unsafe extern "system" fn(u32, i32);
type FnGl2f = unsafe extern "system" fn(f32, f32);
type FnGl4f = unsafe extern "system" fn(f32, f32, f32, f32);
type FnGl4i = unsafe extern "system" fn(i32, i32, i32, i32);
type FnGlOrtho = unsafe extern "system" fn(f64, f64, f64, f64, f64, f64);
type FnGlCallLists = unsafe extern "system" fn(i32, u32, *const u8);
type FnGlGenLists = unsafe extern "system" fn(i32) -> u32;
type FnGlDeleteLists = unsafe extern "system" fn(u32, i32);
type FnUseFont = unsafe extern "system" fn(usize, u32, u32, u32) -> i32;
type FnGetCtx = unsafe extern "system" fn() -> usize;
type FnSwap = unsafe extern "system" fn(usize) -> i32;
type FnCreateFontA = unsafe extern "system" fn(i32, i32, i32, i32, i32, u32, u32, u32, u32, u32, u32, u32, u32, *const u8) -> usize;
type FnSelectObject = unsafe extern "system" fn(usize, usize) -> usize;
type FnDeleteObject = unsafe extern "system" fn(usize) -> i32;
type FnTextExtent = unsafe extern "system" fn(usize, *const u8, i32, *mut [i32; 2]) -> i32;
type FnWindowFromDC = unsafe extern "system" fn(usize) -> usize;

struct Gl {
    push_attrib: FnGl1, pop_attrib: FnGl0, push_cattrib: FnGl1, pop_cattrib: FnGl0, matrix_mode: FnGl1,
    push_matrix: FnGl0, pop_matrix: FnGl0, load_identity: FnGl0, ortho: FnGlOrtho, disable: FnGl1,
    color: FnGl4f, raster: FnGl2f, list_base: FnGl1, call_lists: FnGlCallLists, gen_lists: FnGlGenLists,
    delete_lists: FnGlDeleteLists, viewport: FnGl4i, pixel_store: FnGl2i, use_font: FnUseFont, get_ctx: FnGetCtx,
    create_font: FnCreateFontA, select: FnSelectObject, delete_obj: FnDeleteObject, extent: FnTextExtent,
    win_from_dc: FnWindowFromDC, client_rect: FnGetClientRect,
}
static mut GL: Option<Gl> = None;
static mut OV_REAL: usize = 0;                                     // the real SwapBuffers
static mut OV_CTX: usize = 0;                                      // context + font height the lists were made for
static mut OV_FH: i32 = 0;
static mut OV_FONT: usize = 0;
static mut OV_LISTS: u32 = 0;
static OV_FRAMES: AtomicUsize = AtomicUsize::new(0);              // frames a message was drawn on (tests)
static TOAST: AtomicUsize = AtomicUsize::new(0);                   // message id (index into toast_text)
static TOAST_UNTIL: AtomicUsize = AtomicUsize::new(0);             // GetTickCount when it goes away
static mut FF_TEXT: [u8; 24] = *b"Fast forward x4\0\0\0\0\0\0\0\0\0";
const TOAST_NOTHING: usize = 1;
const TOAST_VIEW0: usize = 2;                                      // 2..4: the camera view V just picked
const TOAST_MS: u32 = 1500;

unsafe fn toast(id: usize) {
    if let Some(t) = TICKS { TOAST_UNTIL.store(t().wrapping_add(TOAST_MS) as usize, SeqCst); TOAST.store(id, SeqCst); }
}

/// For tests: show message `id` (1 = the quick-key one); returns frames drawn with a message so far.
#[no_mangle]
pub extern "system" fn c47menu_toast(id: usize) -> usize { unsafe { if id != 0 { toast(id); } } OV_FRAMES.load(SeqCst) }

/// The text to draw now (zero-terminated), if any.
unsafe fn ov_text() -> Option<&'static [u8]> {
    if FF_ACTIVE.load(SeqCst) != 0 { return Some(&*core::ptr::addr_of!(FF_TEXT)); }
    let id = TOAST.load(SeqCst);
    if id == 0 { return None; }
    if let Some(t) = TICKS {
        if t().wrapping_sub(TOAST_UNTIL.load(SeqCst) as u32) < 0x8000_0000 { TOAST.store(0, SeqCst); return None; }
    }
    match id { TOAST_NOTHING => Some(b"Nothing of that kind\0"), 2 => Some(b"Classic camera\0"),
               3 => Some(b"Over the shoulder\0"), 4 => Some(b"First person\0"),
               TOAST_RS_ARM => Some(b"Press F9 again to restart the mission\0"), TOAST_RS_GO => Some(b"Restarting the mission\0"),
               _ => None }
}

unsafe fn ov_draw(g: &Gl, hdc: usize, text: &[u8]) {
    let n = text.iter().position(|&c| c == 0).unwrap_or(text.len());
    if n == 0 { return; }
    let mut r = [0i32; 4];
    let w = (g.win_from_dc)(hdc);
    if w == 0 || (g.client_rect)(w, &mut r) == 0 || r[2] < 64 || r[3] < 48 { return; }
    let (cw, ch) = (r[2], r[3]);
    let fh = if ch / 24 < 14 { 14 } else { ch / 24 };
    let ctx = (g.get_ctx)();
    if ctx == 0 { return; }
    if ctx != OV_CTX || fh != OV_FH || OV_LISTS == 0 {             // new context or size: (re)make the font lists
        if OV_LISTS != 0 && ctx == OV_CTX { (g.delete_lists)(OV_LISTS, 96); }
        if OV_FONT != 0 { (g.delete_obj)(OV_FONT); }
        OV_FONT = (g.create_font)(-fh, 0, 0, 0, 700, 0, 0, 0, 0, 0, 0, 4, 0, b"Arial\0".as_ptr());
        OV_LISTS = (g.gen_lists)(96);
        OV_CTX = ctx; OV_FH = fh;
        if OV_FONT == 0 || OV_LISTS == 0 { return; }
        (g.push_cattrib)(1);                                        // GL_CLIENT_PIXEL_STORE_BIT
        for (p, v) in [(0x0cf5u32, 4i32), (0x0cf2, 0), (0x0cf3, 0), (0x0cf4, 0), (0x0cf1, 0), (0x0cf0, 0)] { (g.pixel_store)(p, v); }
        let old = (g.select)(hdc, OV_FONT);
        let made = (g.use_font)(hdc, 32, 96, OV_LISTS);
        (g.select)(hdc, old);
        (g.pop_cattrib)();
        if made == 0 { (g.delete_lists)(OV_LISTS, 96); OV_LISTS = 0; return; }
    }
    let mut ext = [0i32; 2];
    let old = (g.select)(hdc, OV_FONT);
    (g.extent)(hdc, text.as_ptr(), n as i32, &mut ext);
    (g.select)(hdc, old);
    let x = ((cw - ext[0]) / 2) as f32;
    let y = (ch - ch / 6) as f32;                                   // baseline 1/6 down from the top
    (g.push_attrib)(0x000f_ffff);                                   // GL_ALL_ATTRIB_BITS
    (g.push_cattrib)(1);
    (g.matrix_mode)(0x1701); (g.push_matrix)(); (g.load_identity)();
    (g.ortho)(0.0, cw as f64, 0.0, ch as f64, -1.0, 1.0);
    (g.matrix_mode)(0x1700); (g.push_matrix)(); (g.load_identity)();
    (g.viewport)(0, 0, cw, ch);
    for cap in [0x0de1u32, 0x0b71, 0x0b50, 0x0b60, 0x0bc0, 0x0be2, 0x0b44, 0x0b90, 0x0c11, 0x0de0] { (g.disable)(cap); }
    (g.list_base)(OV_LISTS - 32);
    let sh = (fh / 12 + 1) as f32;
    (g.color)(0.0, 0.0, 0.0, 1.0); (g.raster)(x + sh, y - sh); (g.call_lists)(n as i32, 0x1401, text.as_ptr());
    (g.color)(0.92, 0.92, 0.88, 1.0); (g.raster)(x, y); (g.call_lists)(n as i32, 0x1401, text.as_ptr());
    (g.matrix_mode)(0x1700); (g.pop_matrix)();
    (g.matrix_mode)(0x1701); (g.pop_matrix)();
    (g.pop_cattrib)();
    (g.pop_attrib)();
    OV_FRAMES.fetch_add(1, SeqCst);
}

unsafe extern "system" fn ov_swap(hdc: usize) -> i32 {
    if let Some(g) = &GL { if let Some(t) = ov_text() { ov_draw(g, hdc, t); } }
    let real: FnSwap = core::mem::transmute(OV_REAL);
    real(hdc)
}

/// The import slot `dll!func` of module `base` (0 = none).
unsafe fn iat_slot(base: *const u8, dll: &[u8], func: &[u8]) -> usize {
    let pe = base.add(rd32(base.add(0x3c)) as usize);
    let rva = rd32(pe.add(0x80)) as usize;
    if rva == 0 { return 0; }
    let mut d = base.add(rva);
    while rd32(d.add(12)) != 0 {
        let nm = base.add(rd32(d.add(12)) as usize);
        let mut same_dll = true;
        for i in 0..dll.len() { if (*nm.add(i)).to_ascii_lowercase() != dll[i] { same_dll = false; break; } }
        if same_dll && *nm.add(dll.len()) == 0 {
            let oft = rd32(d) as usize; let ft = rd32(d.add(16)) as usize;
            let names = base.add(if oft != 0 { oft } else { ft });
            let mut i = 0;
            loop {
                let e = rd32(names.add(4 * i)) as usize;
                if e == 0 { break; }
                if e & 0x8000_0000 == 0 {
                    let s = base.add(e + 2);
                    let mut j = 0; let mut m = true;
                    while j < func.len() { if *s.add(j) != func[j] { m = false; break; } j += 1; }
                    if m && *s.add(func.len()) == 0 { return base as usize + ft + 4 * i; }
                }
                i += 1;
            }
        }
        d = d.add(20);
    }
    0
}

// Anisotropic filtering: the Graphics menu's checkbox is the ini's Anisotropy (system.dll clamps it to 0..2) and
// RenderOpenGL passes that number straight on as glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAX_ANISOTROPY_EXT, n)
// (0xfb724cf) - so "on" meant 2x. RenderOpenGL's glTexParameteri import goes through af_tex: any anisotropy above 1
// becomes MaxAnisotropy (ini, default 16; the driver clamps it to what the card supports).
type FnTexParami = unsafe extern "system" fn(u32, u32, i32);
static mut AF_REAL: usize = 0;
static AF_MAX: AtomicUsize = AtomicUsize::new(16);
static AF_SEEN: AtomicUsize = AtomicUsize::new(0);                // for tests: last anisotropy asked for / set (lo/hi)
static AF_SYSI: AtomicUsize = AtomicUsize::new(0);               // &g_pSysInterface (its +0x45 = the menu setting)
unsafe extern "system" fn af_tex(target: u32, pname: u32, param: i32) {
    let real: FnTexParami = core::mem::transmute(AF_REAL);
    let m = AF_MAX.load(SeqCst) as i32;
    if pname == 0x84fe && param > 1 {
        let v = if m > param { m } else { param };
        AF_SEEN.store((param as usize & 0xffff) | ((v as usize & 0xffff) << 16), SeqCst);
        return real(target, pname, v);
    }
    real(target, pname, param);
    // the setter above only runs when the setting is applied (on the texture bound then); every texture gets its
    // filter set when it is created - add the anisotropy there, while the menu's setting is on
    if pname == 0x2801 {
        let sv = AF_SYSI.load(SeqCst);
        let si = if sv != 0 { u32at(sv) } else { 0 };
        if si != 0 && ok(si, 0x50) && ((si + 0x45) as *const i32).read_unaligned() > 0 {
            real(target, 0x84fe, m);
            AF_SEEN.store((AF_SEEN.load(SeqCst) & 0xffff) | ((m as usize & 0xffff) << 16) | (1 << 31), SeqCst);
        }
    }
}
#[no_mangle]
pub extern "system" fn c47menu_af() -> usize { AF_SEEN.load(SeqCst) }

unsafe fn af_install(vprot: FnVirtualProtect) -> bool {
    let rgl = module(b"renderopengl.dll");
    if rgl.is_null() { return false; }
    let slot = iat_slot(rgl, b"opengl32.dll", b"glTexParameteri");
    if slot == 0 { return false; }
    let p = slot as *mut usize;
    if p.read() == af_tex as usize { return true; }
    AF_REAL = p.read();
    let mut old = 0u32;
    if vprot(p as *mut u8, 4, 0x04, &mut old) == 0 { return false; }
    p.write(af_tex as usize);
    vprot(p as *mut u8, 4, old, &mut old);
    true
}

/// Once RenderOpenGL.dll is loaded: resolve the GL / GDI functions and redirect its SwapBuffers import.
unsafe fn ov_install(vprot: FnVirtualProtect) -> bool {
    let rgl = module(b"renderopengl.dll");
    let (gl, gdi, user) = (module(b"opengl32.dll"), module(b"gdi32.dll"), module(b"user32.dll"));
    if rgl.is_null() || gl.is_null() || gdi.is_null() || user.is_null() { return false; }
    let slot = iat_slot(rgl, b"gdi32.dll", b"SwapBuffers");
    if slot == 0 { return false; }
    let f = |m: *const u8, n: &[u8]| export(m, n);
    let names: [(*const u8, &[u8]); 26] = [(gl, b"glPushAttrib"), (gl, b"glPopAttrib"), (gl, b"glPushClientAttrib"),
        (gl, b"glPopClientAttrib"), (gl, b"glMatrixMode"), (gl, b"glPushMatrix"), (gl, b"glPopMatrix"),
        (gl, b"glLoadIdentity"), (gl, b"glOrtho"), (gl, b"glDisable"), (gl, b"glColor4f"), (gl, b"glRasterPos2f"),
        (gl, b"glListBase"), (gl, b"glCallLists"), (gl, b"glGenLists"), (gl, b"glDeleteLists"), (gl, b"glViewport"),
        (gl, b"glPixelStorei"), (gl, b"wglUseFontBitmapsA"), (gl, b"wglGetCurrentContext"), (gdi, b"CreateFontA"),
        (gdi, b"SelectObject"), (gdi, b"DeleteObject"), (gdi, b"GetTextExtentPoint32A"), (user, b"WindowFromDC"),
        (user, b"GetClientRect")];
    let mut a = [0usize; 26];
    for i in 0..26 { a[i] = f(names[i].0, names[i].1); if a[i] == 0 { return false; } }
    let t = |i: usize| a[i];
    GL = Some(Gl { push_attrib: core::mem::transmute(t(0)), pop_attrib: core::mem::transmute(t(1)),
        push_cattrib: core::mem::transmute(t(2)), pop_cattrib: core::mem::transmute(t(3)),
        matrix_mode: core::mem::transmute(t(4)), push_matrix: core::mem::transmute(t(5)),
        pop_matrix: core::mem::transmute(t(6)), load_identity: core::mem::transmute(t(7)),
        ortho: core::mem::transmute(t(8)), disable: core::mem::transmute(t(9)), color: core::mem::transmute(t(10)),
        raster: core::mem::transmute(t(11)), list_base: core::mem::transmute(t(12)),
        call_lists: core::mem::transmute(t(13)), gen_lists: core::mem::transmute(t(14)),
        delete_lists: core::mem::transmute(t(15)), viewport: core::mem::transmute(t(16)),
        pixel_store: core::mem::transmute(t(17)), use_font: core::mem::transmute(t(18)),
        get_ctx: core::mem::transmute(t(19)), create_font: core::mem::transmute(t(20)),
        select: core::mem::transmute(t(21)), delete_obj: core::mem::transmute(t(22)),
        extent: core::mem::transmute(t(23)), win_from_dc: core::mem::transmute(t(24)),
        client_rect: core::mem::transmute(t(25)) });
    let p = slot as *mut usize;
    OV_REAL = p.read();
    if OV_REAL == ov_swap as usize { return true; }
    let mut old = 0u32;
    if vprot(p as *mut u8, 4, 0x04, &mut old) == 0 { GL = None; return false; }
    p.write(ov_swap as usize);
    vprot(p as *mut u8, 4, old, &mut old);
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
    let w = match win_api(k) { Some(w) => w, None => { STATE = state; return 0 } };
    if on(b"MenuKeys\0") {
        let g = module(b"globals.dll");
        let user = module(b"user32.dll");
        let (si, sm) = (export(g, b"?g_pSysInterface@@3PAVZSysInterface@@A"), export(g, b"?g_pSysMem@@3PAVZSysMem@@A"));
        let (bad, post, rect) = (export(k, b"IsBadReadPtr"), export(user, b"PostMessageA"), export(user, b"GetClientRect"));
        // the three vtables must look like vtables of this game version (first entries point into HitmanDlc)
        let vt_ok = [VT_POINTER, VT_WINDOWS, VT_BUTTON].iter().all(|&v| {
            let e = rd32(at(v)) as usize; e > dlc && e < dlc + 0x300000 });
        if si != 0 && sm != 0 && bad != 0 && post != 0 && rect != 0 && vt_ok {
            NAV = Some(Nav { dlc, sysi_var: si, sysmem_var: sm, bad: Some(core::mem::transmute(bad)),
                             post: Some(core::mem::transmute(post)), rect: Some(core::mem::transmute(rect)),
                             tx: 0.0, ty: 0.0, valid: false, k: (0.0, 0.0) });
            state |= 8;
        }
    }
    if on(b"FirstPerson\0") && FP_SITES.iter().all(|(va, orig)| same(at(*va), orig)) {
        FP_DLC = dlc; FP_VPROT = Some(vprot);
        // the toggle needs to know whether a menu is up: set up the menu pointer lookup even when MenuKeys is off
        if NAV.is_none() {
            let g = module(b"globals.dll"); let user = module(b"user32.dll");
            let (si, sm, bad) = (export(g, b"?g_pSysInterface@@3PAVZSysInterface@@A"),
                                 export(g, b"?g_pSysMem@@3PAVZSysMem@@A"), export(k, b"IsBadReadPtr"));
            if si != 0 && sm != 0 && bad != 0 { NAV_LOOKUP_ONLY.store(1, SeqCst);
                NAV = Some(Nav { dlc, sysi_var: si, sysmem_var: sm, bad: Some(core::mem::transmute(bad)),
                                 post: Some(core::mem::transmute(export(user, b"PostMessageA"))),
                                 rect: Some(core::mem::transmute(export(user, b"GetClientRect"))),
                                 tx: 0.0, ty: 0.0, valid: false, k: (0.0, 0.0) }); }
        }
        let ini_int = |key: &[u8], def: i32| -> f32 {
            if gpi == 0 { return def as f32; }
            let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
            f(b"Menu\0".as_ptr(), key.as_ptr(), def, core::ptr::addr_of!(INI) as *const u8) as i32 as f32
        };
        // placement measured headless (tools/scratch/try_fps_combo.py): 30 cm ahead / 40 cm down (eye ~141 cm) =
        // no head or body in view while walking, running, strafing, sneaking; 47's hand and pistol show at the
        // bottom with the gun drawn and when firing (20/25 shows the gun only when firing; 15/15 clips the head).
        // View matrix row 0 = forward (scratch/fps_axis_measure.py).
        // Over the shoulder (view row 2 = right, measured; scratch/try_shoulder.py): 110 cm behind, 35 cm to the right (45 at 4:3 is too far left at 16:9),
        // 40 cm lower = 47's head and shoulders on the left third (raising it pushes him out of frame: the view
        // direction is computed before the offset).
        VIEWS[2] = (0.0, ini_int(b"FirstPersonForward\0", 30), 0.0, ini_int(b"FirstPersonDrop\0", 40));
        VIEWS[1] = (ini_int(b"ShoulderDistance\0", 110), 0.0, ini_int(b"ShoulderSide\0", 35), ini_int(b"ShoulderDrop\0", 40));
        SHOULDER = ini_int(b"ShoulderView\0", 1) != 0.0;
        PITCH_ON = ini_int(b"FirstPersonPitch\0", 1) != 0.0;
        PITCH_K = ini_int(b"PitchSpeed\0", 8) / 100.0;                   // degrees per 100 mouse counts
        PITCH_MAX = ini_int(b"PitchMax\0", 50);
        FP_MASK = ini_int(b"FirstPersonWallMask\0", 5) as i32;
        if same(at(FP_HOOK), &FP_HOOK_ORIG) {
            let mem = valloc(core::ptr::null_mut(), 0x1000, 0x3000, 0x40);
            if !mem.is_null() { fp_hook(mem, dlc, vprot, fic); }
        }
        FP_READY.store(1, SeqCst); state |= 16;
    }
    let gps = export(k, b"GetPrivateProfileStringA");
    // (both vtables must look like vtables of this game version: first entries point into HitmanDlc)
    if on(b"QuickItems\0") && gps != 0 && gpi != 0 && gtc != 0
        && [VT_INVLIST, VT_BUTTON].iter().all(|&v| { let e = rd32(at(v)) as usize; e > dlc && e < dlc + 0x300000 }) {
        if NAV.is_none() {
            let g = module(b"globals.dll"); let user = module(b"user32.dll");
            let (si, sm, bad) = (export(g, b"?g_pSysInterface@@3PAVZSysInterface@@A"),
                                 export(g, b"?g_pSysMem@@3PAVZSysMem@@A"), export(k, b"IsBadReadPtr"));
            if si != 0 && sm != 0 && bad != 0 { NAV_LOOKUP_ONLY.store(1, SeqCst);
                NAV = Some(Nav { dlc, sysi_var: si, sysmem_var: sm, bad: Some(core::mem::transmute(bad)),
                                 post: Some(core::mem::transmute(export(user, b"PostMessageA"))),
                                 rect: Some(core::mem::transmute(export(user, b"GetClientRect"))),
                                 tx: 0.0, ty: 0.0, valid: false, k: (0.0, 0.0) }); }
        }
        let gps: FnGetPrivateProfileStringA = core::mem::transmute(gps);
        let gpi: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
        let ini = core::ptr::addr_of!(INI) as *const u8;
        // defaults: 3 = fibre wire / knives, 4 = pistols (silenced first), 6 = SMGs, rifles, shotguns
        const KEYS: [&[u8]; QI_SLOTS] = [b"Quick1Key\0", b"Quick2Key\0", b"Quick3Key\0", b"Quick4Key\0"];
        const NAMES: [&[u8]; QI_SLOTS] = [b"Quick1\0", b"Quick2\0", b"Quick3\0", b"Quick4\0"];
        const DEF_KEY: [i32; QI_SLOTS] = [0x33, 0x34, 0x36, 0];
        const DEF: [&[u8]; QI_SLOTS] = [b"CloseCombatPianoWire,CloseCombat*,PoisonInjection,Stun*\0",
            b"GunBeretta92Silenced,GunHardBaller,-GunSawnOffShotgun,Gun*\0",
            b"Sub*,Rifle*,GunSawnOffShotgun\0", b"\0"];
        for i in 0..QI_SLOTS {
            QI_KEY[i] = gpi(b"Menu\0".as_ptr(), KEYS[i].as_ptr(), DEF_KEY[i], ini) as usize & 0xff;
            gps(b"Menu\0".as_ptr(), NAMES[i].as_ptr(), DEF[i].as_ptr(), QI_PAT[i].as_mut_ptr(), 255, ini);
            if QI_PAT[i][0] == 0 { QI_KEY[i] = 0; }
        }
        if NAV.is_some() {
            QI_READY.store(1, SeqCst); state |= 32;
            if gpi(b"Menu\0".as_ptr(), b"WheelItems\0".as_ptr(), 1, ini) != 0 { WHEEL_ON.store(1, SeqCst); state |= 128; }
            let ffk = gpi(b"Menu\0".as_ptr(), b"FastForwardKey\0".as_ptr(), 0x54, ini) as usize & 0xff;   // T
            let ffs = gpi(b"Menu\0".as_ptr(), b"FastForwardSpeed\0".as_ptr(), 4, ini);
            if ffk != 0 && ffs > 1 { FF_KEY.store(ffk, SeqCst); FF_SPEED = (if ffs > 8 { 8 } else { ffs }) as f32; FF_ON.store(1, SeqCst); state |= 256;
                FF_TEXT[14] = b'0' + FF_SPEED as u8; }
            let mem = valloc(core::ptr::null_mut(), 0x1000, 0x3000, 0x40);      // fast path (else the bar is stepped)
            if !mem.is_null() && qi_hook(mem, dlc, vprot) { QI_HOOKED.store(1, SeqCst); state |= 64; }
        }
    }
    if on(b"FirstShotAccurate\0") {
        let mem = valloc(core::ptr::null_mut(), 0x1000, 0x3000, 0x40);
        let gap = if gpi != 0 { let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
            f(b"Menu\0".as_ptr(), b"FirstShotPauseMs\0".as_ptr(), 800, core::ptr::addr_of!(INI) as *const u8) as f32 / 1000.0 } else { 0.8 };
        if !mem.is_null() && fs_hook(mem, dlc, vprot, fic, gap) { state |= 512; }
    }
    if on(b"DamageMulAllRanges\0") {
        let mem = valloc(core::ptr::null_mut(), 0x1000, 0x3000, 0x40);
        if !mem.is_null() && dm_hook(mem, dlc, vprot, fic) { state |= 8192; }
    }
    let msgs = on(b"Messages\0");
    let af = if gpi != 0 { let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
        f(b"Menu\0".as_ptr(), b"MaxAnisotropy\0".as_ptr(), 16, core::ptr::addr_of!(INI) as *const u8) as usize } else { 16 };
    if af > 1 { AF_MAX.store(if af > 16 { 16 } else { af }, SeqCst);
        AF_SYSI.store(export(module(b"globals.dll"), b"?g_pSysInterface@@3PAVZSysInterface@@A"), SeqCst); }
    // QuickRestart needs the laptop's Esc = power (LaptopKeys) and the object lookups (NAV)
    if state & 2 != 0 && NAV.is_some() && gpi != 0 {
        let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
        let k = f(b"Menu\0".as_ptr(), b"QuickRestartKey\0".as_ptr(), 0x78, core::ptr::addr_of!(INI) as *const u8) as usize & 0xff;
        if k != 0 { RS_KEY.store(k, SeqCst); state |= 2048; }
    }
    STATE = state;
    if state & (2 | 8 | 16 | 32) == 0 { return 0; }
    if TICKS.is_none() && gtc != 0 { TICKS = Some(core::mem::transmute(gtc)); }
    // keep the window hooked (it can be recreated, e.g. on a resolution or driver change); run slider drags
    let mut hooked = 0usize;
    let mut n = 0u32;
    loop {
        if n % 50 == 0 { if hook_window(&w, &mut hooked) { STATE |= 4; } else { STATE &= !4; } }
        if msgs && n % 50 == 25 && STATE & 1024 == 0 && ov_install(vprot) { STATE |= 1024; }
        if af > 1 && n % 5 == 2 && STATE & 4096 == 0 && af_install(vprot) { STATE |= 4096; }
        if let Some(t) = TICKS { slide_tick(t()); qi_tick(t()); wheel_tick(t()); rs_tick(t()); }
        if FF_ACTIVE.load(SeqCst) != 0 && n % 10 == 0 {
            let menu = match &NAV { Some(nv) => pointer(nv).is_some(), None => false };
            if menu || laptop_up() || CONSOLE.load(SeqCst) != 0 { ff_set(false); }
        }
        pitch_tick();
        n = n.wrapping_add(1);
        sleep(10);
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
