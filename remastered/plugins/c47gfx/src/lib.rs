//! c47gfx: an honest Options > Graphics screen for Hitman: Codename 47 (scripts\c47gfx.asi via the ASI loader).
//!
//! What the stock screen does (HitmanDlc StateConfigDisplay, vtable 0xfeb5b88; RE notes in tasks/FIXES.md):
//!   the screen keeps its settings at this+0x11f (w, h, depth, fullscreen, shadows 0..2, texture 0..3, then bytes
//!   0x137 anisotropy, 0x138 antialias, 0x139 DisableDXT, 0x13a DisablePAL, 0x13b DisableLight = vertex lighting);
//!   vfunc 0xe0 fills them from ZSysInterface, 0xdc shows them, 0x90 handles a slider, 0xd4 applies, 0xd8 = "Load
//!   default". EngineData's config writer (vtable slot 0xff901d4) then rewrites Hitman.ini.
//! What was wrong, and what this plugin does about it:
//!   Modes       the Resolution slider lists RenderOpenGL's fixed table 0xfba6d28 (640x480 .. 1600x1200, all 4:3)
//!               and picks the entry by WIDTH only. -> RenderOpenGL's "mode list" vfunc (0xfb9be70, mov eax,table)
//!               returns our table: every mode EnumDisplaySettings reports (widescreen too) plus the running one;
//!               the slider position is matched by width AND height (after the screen's own refresh).
//!   Real size   the screen reads ZSysInterface+0x19/0x1d, which c47hud scales down for the HUD (1280x720 showed
//!               "853x480" -> no entry -> "640 x 480") and which the widescreen fix (h1w) overrides. -> the screen
//!               shows the real size: h1w's h47.ini Width/Height when h1w.asi is loaded, else the renderer's
//!               +0x21/+0x25. With h1w a new pick is written to h47.ini (h1w reads it at start: "(restart)").
//!               Without h1w a non-4:3 pick is shown as "(stretched)": the engine has no wide field of view.
//!   Saving      the writer saved +0x19/+0x1d right after Apply, before the renderer switched (a picked size was
//!               never saved; with c47hud it would save 853x480). -> it saves the real / chosen size.
//!   Checkboxes  "Texture compression" / "Palette compression" / "Use vertex lighting" were ticked = LOWER quality.
//!               -> shown inverted with new labels ("Uncompressed textures", "Full-colour textures", "Detailed
//!               light maps"): ticked = better, like every other box. Same ini keys underneath.
//!   Antialias   the OpenGL renderer has no antialiasing (its caps never set bit 2: the box was always greyed).
//!               -> with OpenGL that box is "Trilinear filtering" (ini TrilinearFiltering, ZSysInterface+0x11:
//!               min filter GL_LINEAR_MIPMAP_LINEAR instead of ..._NEAREST, RenderOpenGL 0xfb83214).
//!   Default     "Load default" set 800x600 16-bit, no anisotropy, shadows "Hitman" only, texture quality High.
//!               -> maximum: desktop size, 32-bit, every quality option on, all shadows, full textures.
//! The new labels are new locale keys (RR*, added by tools/build_mod.py): without this plugin the screen keeps its
//! original labels and meaning. Every patch checks the original bytes first; another game version is left alone.
#![no_std]
#![no_main]

use core::arch::asm;
use core::panic::PanicInfo;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

#[path = "../../common/build_map.rs"] mod build_map;          // per-build address shifts (GOG / Steam), generated
#[path = "../../common/vprot.rs"] mod vprot;                  // patching that can't crash at start-up (Q28)
pub(crate) use build_map::rb;
mod focus;
mod startlog;                                        // Feedback\startup_<hhmmss>.txt start-up stages (startlog.rs)
mod borderless;                                      // DisplayMode=1: borderless window (borderless.rs)
mod sway;
mod cloud;
mod post;
mod pixfmt;
mod png;
mod glcount;                                          // dev probe (env C47GFX_GLCOUNT)
mod texrep;
mod rast;
mod smooth;                                          // smooth shading of the CPU-lit character polygons (default off)
mod stencil;                                         // stencil shadow volumes (P3, default off)
mod trace;                                           // dev aid for post.rs (env C47GFX_TRACE)
static mut INI: [u8; 300] = [0; 300];                // c47gfx.ini next to this plugin (focus.rs settings)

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

/// The loader has finished with this module: its DllMain was called (LDR_DATA_TABLE_ENTRY +0x34 Flags bit 19,
/// ProcessAttachCalled; checked on a running game: every game DLL has it), or it has no entry point (+0x1c). A module is
/// in the PEB list as soon as it is MAPPED, before the loader binds its imports and restores page protection: playtests
/// 016 / 016b / 017 crashed on their first (cold, slow) launch in c47gfx sysi (HitmanDlc's g_pSysInterface import slot
/// still unbound) and c47menu write (VirtualProtect ok, then the loader re-protected the page) - no crash file, since
/// the crash logger installs later. Windows event log 1000, 2026-12-06.
unsafe fn loader_done(e: *const u8) -> bool { rd32(e.add(0x34)) & 0x8_0000 != 0 || rd32(e.add(0x1c)) == 0 }
unsafe fn rd16(p: *const u8) -> u16 { (p as *const u16).read_unaligned() }

unsafe fn module(name: &[u8]) -> usize {
    let ldr = rd32(peb().add(0x0C)) as *const u8;
    let head = ldr.add(0x0C);
    let mut e = rd32(head) as *const u8;
    while e != head {
        let base = rd32(e.add(0x18)) as usize;
        let len = rd16(e.add(0x2C)) as usize / 2;
        let buf = rd32(e.add(0x30)) as *const u16;
        if len == name.len() {
            let mut ok = true;
            for i in 0..len { if (*buf.add(i) as u8).to_ascii_lowercase() != name[i].to_ascii_lowercase() { ok = false; break; } }
            if ok { if !name.ends_with(b".asi") && !loader_done(e) { break; } return base; }   // still loading: not there yet
        }
        e = rd32(e) as *const u8;
    }
    0
}

unsafe fn export(base: usize, name: &[u8]) -> usize {
    if base == 0 { return 0; }
    let name = if name.last() == Some(&0) { &name[..name.len() - 1] } else { name };      // callers may pass a C string
    let base = base as *const u8;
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
type FnLoadLibraryA = unsafe extern "system" fn(*const u8) -> usize;
type FnVirtualProtect = unsafe extern "system" fn(*mut u8, usize, u32, *mut u32) -> i32;
type FnFlushIC = unsafe extern "system" fn(isize, *const u8, usize) -> i32;
type FnGetModuleFileNameA = unsafe extern "system" fn(usize, *mut u8, u32) -> u32;
type FnGetPrivateProfileIntA = unsafe extern "system" fn(*const u8, *const u8, i32, *const u8) -> u32;
type FnWritePrivateProfileStringA = unsafe extern "system" fn(*const u8, *const u8, *const u8, *const u8) -> i32;
type FnEnumDisplaySettingsA = unsafe extern "system" fn(*const u8, u32, *mut u8) -> i32;
type FnIsBadReadPtr = unsafe extern "system" fn(*const u8, usize) -> i32;

static mut SLEEP: Option<FnSleep> = None;
static mut VPROT: Option<FnVirtualProtect> = None;
static mut FLUSH: usize = 0;
static mut GMFN: Option<FnGetModuleFileNameA> = None;
static mut GPPI: Option<FnGetPrivateProfileIntA> = None;
static mut WPPS: Option<FnWritePrivateProfileStringA> = None;
static mut ENUM_DS: Option<FnEnumDisplaySettingsA> = None;
static mut BADPTR: Option<FnIsBadReadPtr> = None;
static mut H47: [u8; 300] = [0; 300];              // the widescreen fix's h47.ini (next to h1w.asi), if loaded
// The "Resolution WxH" line of the Hitman.ini this game started with (0 = unknown). With the widescreen fix that
// line must stay a stock 4:3 mode: the game's own fullscreen switch uses it, RenderOpenGL only knows 640x480 ..
// 1600x1200 4:3, and h1w sets the real size from h47.ini. Writing the h47 size there ("Resolution 1920x1080") made
// the next start fail with "OpenGL: Unable to switch to fullscreen" (owner, 2026-11-30).
static mut INI_RES: (i32, i32) = (0, 0);

type FnGetCommandLineA = unsafe extern "system" fn() -> *const u8;
type FnCreateFileA = unsafe extern "system" fn(*const u8, u32, u32, usize, u32, u32, usize) -> isize;
type FnReadFile = unsafe extern "system" fn(isize, *mut u8, u32, *mut u32, usize) -> i32;
type FnCloseHandle = unsafe extern "system" fn(isize) -> i32;

/// The started-with Hitman.ini's Resolution: the file after "@" on the command line (as headless passes it), else
/// Hitman.ini next to hitman.exe.
unsafe fn read_ini_resolution() {
    let k = module(b"kernel32.dll");
    let (gcl, cf, rf, ch) = (export(k, b"GetCommandLineA"), export(k, b"CreateFileA"), export(k, b"ReadFile"), export(k, b"CloseHandle"));
    if gcl == 0 || cf == 0 || rf == 0 || ch == 0 || GMFN.is_none() { return; }
    let mut path = [0u8; 300];
    let cl = (core::mem::transmute::<usize, FnGetCommandLineA>(gcl))();
    let mut at = None;
    if !cl.is_null() {
        let mut i = 0usize; let mut q = false;
        while i < 2000 { let c = *cl.add(i); if c == 0 { break; } if c == b'"' { q = !q; } if c == b'@' && !q { at = Some(i + 1); break; } i += 1; }
    }
    if let Some(s) = at {
        let mut j = 0usize;
        while j < 299 { let c = *cl.add(s + j); if c == 0 || c == b' ' || c == b'"' { break; } path[j] = c; j += 1; }
    } else {
        let n = (GMFN.unwrap())(0, path.as_mut_ptr(), 260) as usize;
        let mut i = n; while i > 0 && path[i - 1] != b'\\' && path[i - 1] != b'/' { i -= 1; }
        if i == 0 { return; }
        for (j, c) in b"Hitman.ini\0".iter().enumerate() { path[i + j] = *c; }
    }
    (*core::ptr::addr_of_mut!(INI_PATH)).copy_from_slice(&path);      // for save_drawdll
    let h = (core::mem::transmute::<usize, FnCreateFileA>(cf))(path.as_ptr(), 0x8000_0000, 1, 0, 3, 0x80, 0);
    if h == -1 { return; }
    let mut buf = [0u8; 4096]; let mut got = 0u32;
    let ok_ = (core::mem::transmute::<usize, FnReadFile>(rf))(h, buf.as_mut_ptr(), 4095, &mut got, 0) != 0;
    (core::mem::transmute::<usize, FnCloseHandle>(ch))(h);
    if !ok_ { return; }
    let t = &buf[..got as usize];
    let key = b"resolution";
    let mut i = 0usize;
    while i + key.len() < t.len() {
        let line_start = i == 0 || t[i - 1] == b'\n';
        if line_start && t[i..i + key.len()].iter().zip(key.iter()).all(|(a, b)| a.to_ascii_lowercase() == *b) {
            let mut p = i + key.len();
            while p < t.len() && (t[p] == b' ' || t[p] == b'\t') { p += 1; }
            let mut w = 0i32; while p < t.len() && t[p].is_ascii_digit() { w = w * 10 + (t[p] - b'0') as i32; p += 1; }
            if p < t.len() && (t[p] == b'x' || t[p] == b'X') { p += 1; }
            let mut hh = 0i32; while p < t.len() && t[p].is_ascii_digit() { hh = hh * 10 + (t[p] - b'0') as i32; p += 1; }
            if w >= 320 && hh >= 200 { INI_RES = (w, hh); }
            return;
        }
        i += 1;
    }
}

unsafe fn api() -> bool {
    let k = module(b"kernel32.dll");
    let f = |n: &[u8]| export(k, n);
    let (sl, vp, fi, gm, gp, wp, ll, bp) = (f(b"Sleep"), f(b"VirtualProtect"), f(b"FlushInstructionCache"),
        f(b"GetModuleFileNameA"), f(b"GetPrivateProfileIntA"), f(b"WritePrivateProfileStringA"), f(b"LoadLibraryA"),
        f(b"IsBadReadPtr"));
    if sl == 0 || vp == 0 || gm == 0 || gp == 0 || wp == 0 || ll == 0 || bp == 0 { return false; }
    let load: FnLoadLibraryA = core::mem::transmute(ll);
    let user = load(b"user32.dll\0".as_ptr());
    let ed = export(user, b"EnumDisplaySettingsA");
    if ed == 0 { return false; }
    vprot::init(vp, f(b"WriteProcessMemory"), f(b"GetEnvironmentVariableA"), sl, f(b"VirtualQuery"));   // Q28: no plugin re-protects a page
    SLEEP = Some(core::mem::transmute(sl)); VPROT = Some(vprot::vp_fn()); FLUSH = fi;
    GMFN = Some(core::mem::transmute(gm)); GPPI = Some(core::mem::transmute(gp)); WPPS = Some(core::mem::transmute(wp));
    ENUM_DS = Some(core::mem::transmute(ed)); BADPTR = Some(core::mem::transmute(bp));
    read_ini_resolution();                              // before the game can rewrite the file
    true
}

unsafe fn ok(p: usize, n: usize) -> bool { p > 0x10000 && BADPTR.map_or(false, |bp| bp(p as *const u8, n) == 0) }
unsafe fn u32at(p: usize) -> usize { (p as *const u32).read_unaligned() as usize }
unsafe fn i32at(p: usize) -> i32 { (p as *const i32).read_unaligned() }
unsafe fn put32(p: usize, v: i32) { (p as *mut i32).write_unaligned(v) }
unsafe fn put8(p: usize, v: u8) { *(p as *mut u8) = v }

/// Write `new` over `orig` at `site` (code or read-only data) if the bytes there are exactly `orig`.
unsafe fn patch(site: usize, orig: &[u8], new: &[u8]) -> bool {
    let p = site as *mut u8;
    let mut same = true; let mut done = true;
    for i in 0..orig.len() { if *p.add(i) != orig[i] { same = false; } if *p.add(i) != new[i] { done = false; } }
    if done { return true; }
    if !same { return false; }
    if VPROT.is_none() { return false; }
    if !vprot::write_code(p, new) { return false; }                 // Q28: never faults (common/vprot.rs)
    if FLUSH != 0 { let f: FnFlushIC = core::mem::transmute(FLUSH); f(-1, p, new.len()); }
    true
}

/// Point a vtable slot at `new` if it holds `orig`; returns the original function (0 = not hooked).
unsafe fn hook_slot(slot: usize, orig: usize, new: usize) -> usize {
    let cur = u32at(slot);
    if cur == new { return orig; }
    if cur != orig { return 0; }
    if patch(slot, &(orig as u32).to_le_bytes(), &(new as u32).to_le_bytes()) { orig } else { 0 }
}

// ---------------------------------------------------------------- addresses (preferred bases)
const DLC_PREF: usize = 0x0fcc_0000;
const RGL_PREF: usize = 0x0fb7_0000;
const ED_PREF: usize = 0x0ff6_0000;
const SYS_IAT: usize = 0x0feb_000c;                  // HitmanDlc import slot: Globals.dll g_pSysInterface
const VT_CFG: usize = 0x0feb_5b88;                   // StateConfigDisplay vtable
const STR_PREV: usize = 0x0fee_79ec;                 // "strPrevSettings"
const STR_SLIDER_RES: usize = 0x0fee_7b64;           // "SliderResolution"
const RGL_MODES_FN: usize = 0x0fb9_be70;             // mov eax, 0xfba6d28 ; ret   (render config vfunc 0x10)
const RGL_MODES: usize = 0x0fba_6d28;                // the fixed 5-mode table
const RGL_VT: usize = 0x0fb9_f340;                   // render config vtable (ZSysInterface+0x37e5)
const RGL_CAPS: usize = 0x0fb7_2410;                 // its vfunc 0x14: caps (1 = anisotropy, 8 = texture compression)
const ED_WRITER_SLOT: usize = 0x0ff9_01d4;           // EngineData config object vtable slot -> the Hitman.ini writer
const ED_WRITER: usize = 0x0ff6_19a0;

static DLC: AtomicUsize = AtomicUsize::new(0);
static STATE: AtomicUsize = AtomicUsize::new(0);     // test export: bits of what is installed (see c47gfx_state)
static GL: AtomicUsize = AtomicUsize::new(0);        // 1 = OpenGL renderer active (antialias box -> trilinear)
static mut O_FILL: usize = 0;
static mut O_REFRESH: usize = 0;
static mut O_APPLY: usize = 0;
static mut O_DEFAULT: usize = 0;
static mut O_SLIDER: usize = 0;
static mut O_WRITER: usize = 0;
static mut O_CAPS: usize = 0;

fn rl(va: usize, pref: usize, base: usize) -> usize { rb(va, pref, base) }          // + the Steam build's code shift (build_map.rs)
unsafe fn sysi() -> usize {
    let d = DLC.load(SeqCst);
    if d == 0 { return 0; }
    let p = u32at(rl(SYS_IAT, DLC_PREF, d));          // &g_pSysInterface
    // an unbound import slot holds an RVA (< HitmanDlc's size) - the playtest 016/017 first-launch crash read it
    if p < 0x0040_0000 || !ok(p, 4) { return 0; }
    let si = u32at(p);
    if ok(si, 0x3910) { si } else { 0 }
}

// ---------------------------------------------------------------- display modes
const MAXM: usize = 64;
static mut MODES: [[i32; 4]; MAXM + 1] = [[0; 4]; MAXM + 1];      // {w, h, depth, 0}; ends with w = 0
static mut NMODES: usize = 0;
static mut DESKTOP: (i32, i32) = (0, 0);

unsafe fn add_mode(w: i32, h: i32) {
    if w < 640 || h < 480 || w > 16384 || h > 16384 { return; }
    let n = NMODES;
    let mut at = n;
    for i in 0..n {
        let (mw, mh) = (MODES[i][0], MODES[i][1]);
        if mw == w && mh == h { return; }
        if (w, h) < (mw, mh) { at = i; break; }
    }
    if n >= MAXM { return; }
    let mut i = n;
    while i > at { MODES[i] = MODES[i - 1]; i -= 1; }
    MODES[at] = [w, h, 32, 0];
    NMODES = n + 1;
    MODES[NMODES] = [0; 4];
}

unsafe fn enum_modes() {
    let f = ENUM_DS.unwrap();
    let mut dm = [0u8; 220];
    let mut i = 0u32;
    loop {
        memset(dm.as_mut_ptr(), 0, dm.len());
        (dm.as_mut_ptr().add(36) as *mut u16).write_unaligned(156);           // DEVMODEA.dmSize
        if f(core::ptr::null(), i, dm.as_mut_ptr()) == 0 || i > 2000 { break; }
        let bpp = rd32(dm.as_ptr().add(104)); let w = rd32(dm.as_ptr().add(108)) as i32; let h = rd32(dm.as_ptr().add(112)) as i32;
        if bpp >= 15 { add_mode(w, h); }
        i += 1;
    }
    memset(dm.as_mut_ptr(), 0, dm.len());
    (dm.as_mut_ptr().add(36) as *mut u16).write_unaligned(156);
    if f(core::ptr::null(), 0xFFFF_FFFF, dm.as_mut_ptr()) != 0 {                  // ENUM_CURRENT_SETTINGS = desktop
        DESKTOP = (rd32(dm.as_ptr().add(108)) as i32, rd32(dm.as_ptr().add(112)) as i32);
        add_mode(DESKTOP.0, DESKTOP.1);
    }
    for &(w, h) in &[(640, 480), (800, 600), (1024, 768)] { add_mode(w, h); }    // the game's own sizes stay pickable
}

unsafe fn find_mode(w: i32, h: i32) -> Option<usize> {
    for i in 0..NMODES { if MODES[i][0] == w && MODES[i][1] == h { return Some(i); } }
    None
}

// ---------------------------------------------------------------- the real size (widescreen fix aware)
unsafe fn h1w_loaded() -> bool { H47[0] != 0 && module(b"h1w.asi") != 0 }
unsafe fn h47_size() -> (i32, i32) {
    let g = GPPI.unwrap();
    let ini = core::ptr::addr_of!(H47) as *const u8;
    (g(b"MAIN\0".as_ptr(), b"Width\0".as_ptr(), 0, ini) as i32, g(b"MAIN\0".as_ptr(), b"Height\0".as_ptr(), 0, ini) as i32)
}
/// The size the game really runs at / will start with: h1w's h47.ini when the widescreen fix is loaded, else the
/// renderer's own copy (+0x21/+0x25; +0x19/+0x1d may be c47hud's scaled HUD size).
unsafe fn real_size(si: usize) -> (i32, i32) {
    if h1w_loaded() { let (w, h) = h47_size(); if w >= 320 && h >= 200 { return (w, h); } }
    let (w, h) = (i32at(si + 0x21), i32at(si + 0x25));
    if w > 0 && h > 0 { (w, h) } else { (i32at(si + 0x19), i32at(si + 0x1d)) }
}
unsafe fn running_size(si: usize) -> (i32, i32) {
    let (w, h) = (i32at(si + 0x21), i32at(si + 0x25));
    if w > 0 && h > 0 { (w, h) } else { (i32at(si + 0x19), i32at(si + 0x1d)) }
}

fn fmt_int(out: &mut [u8], at: &mut usize, mut v: i32) {
    if v < 0 { v = 0; }
    let mut d = [0u8; 10]; let mut n = 0;
    loop { d[n] = b'0' + (v % 10) as u8; n += 1; v /= 10; if v == 0 { break; } }
    while n > 0 { n -= 1; out[*at] = d[n]; *at += 1; }
}
fn put_str(out: &mut [u8], at: &mut usize, s: &[u8]) { for &c in s { out[*at] = c; *at += 1; } }

// ---------------------------------------------------------------- engine calls
unsafe fn vf(obj: usize, off: usize) -> usize { u32at(u32at(obj) + off) }

/// Does `p` (0x9d bytes of settings) differ from the copy saved when the screen opened? (what vfunc 0xe0 returns)
unsafe fn differs_from_prev(p: usize) -> bool {
    let d = DLC.load(SeqCst); let si = sysi();
    if si == 0 { return true; }
    let mgr = u32at(si + 0x59);
    if !ok(mgr, 4) { return true; }
    let get_store: extern "thiscall" fn(usize) -> usize = core::mem::transmute(vf(mgr, 0x2c));
    let store = get_store(mgr);
    if !ok(store, 4) { return true; }
    let name = rl(STR_PREV, DLC_PREF, d);
    let has: extern "thiscall" fn(usize, usize, i32) -> u32 = core::mem::transmute(vf(store, 0xc4));
    if has(store, name, 0) & 0xff == 0 { return false; }
    let mut buf = [0u8; 0xa0];
    let get: extern "thiscall" fn(usize, usize, *mut u8) -> u32 = core::mem::transmute(vf(store, 0x8c));
    get(store, name, buf.as_mut_ptr());
    memcmp(buf.as_ptr(), p as *const u8, 0x9d) != 0
}

static mut LABEL: [u8; 64] = [0; 64];
/// The Resolution value text: "1920x1080", "+ (restart)" when h1w will switch to it at the next start, "+
/// (stretched)" for a non-4:3 size without the widescreen fix.
unsafe fn set_label(this: usize) {
    let si = sysi();
    if si == 0 || !ok(this, 0x1d8) { return; }
    let label = u32at(this + 0x103);
    if !ok(label, 8) { return; }
    let (w, h) = (i32at(this + 0x11f), i32at(this + 0x123));
    if w <= 0 || h <= 0 { return; }
    let out = &mut *core::ptr::addr_of_mut!(LABEL);
    let mut n = 0;
    fmt_int(out, &mut n, w); put_str(out, &mut n, b"x"); fmt_int(out, &mut n, h);
    if h1w_loaded() {
        if (w, h) != running_size(si) { put_str(out, &mut n, b" (restart)"); }
    } else if w * 3 != h * 4 {
        put_str(out, &mut n, b" (stretched)");
    }
    out[n] = 0;
    let settext: extern "thiscall" fn(usize, *const u8, i32) -> u32 = core::mem::transmute(vf(label, 0x4e0));
    settext(label, out.as_ptr(), 0);
}

/// Put the Resolution slider on the entry that matches width AND height (the stock code matched width only).
unsafe fn fix_slider(this: usize) {
    let d = DLC.load(SeqCst);
    if !ok(this, 0x1d8) { return; }
    let (w, h) = (i32at(this + 0x11f), i32at(this + 0x123));
    let idx = match find_mode(w, h) { Some(i) => i, None => return };
    if i32at(this + 0xe7) == idx as i32 { return; }
    put32(this + 0xe7, idx as i32);
    let ui = u32at(this + 8);
    if !ok(ui, 4) { return; }
    let find: extern "thiscall" fn(usize, usize, i32) -> usize = core::mem::transmute(vf(ui, 0x3fc));
    let slider = find(ui, rl(STR_SLIDER_RES, DLC_PREF, d), 0);
    if !ok(slider, 8) { return; }
    let setpos: extern "thiscall" fn(usize, i32, i32) -> u32 = core::mem::transmute(vf(slider, 0x4f8));
    setpos(slider, idx as i32, 1);
    // the slider's change handler (vfunc 0x90) took w, h from our table entry: the same size
}

// ---------------------------------------------------------------- the screen's vfuncs
unsafe extern "thiscall" fn fill_hook(this: usize, p: usize) -> u32 {
    let f: extern "thiscall" fn(usize, usize) -> u32 = core::mem::transmute(O_FILL);
    let mut r = f(this, p);
    let si = sysi();
    if si != 0 && ok(p, 0x9d) {
        let (w, h) = real_size(si);
        add_mode(w, h);                                                       // the running size is always listed
        if w > 0 && (i32at(p) != w || i32at(p + 4) != h) {
            put32(p, w); put32(p + 4, h);
            r = (r & !0xff) | differs_from_prev(p) as u32;
        }
    }
    r
}

unsafe extern "thiscall" fn refresh_hook(this: usize) {
    let f: extern "thiscall" fn(usize) = core::mem::transmute(O_REFRESH);
    f(this);
    fix_slider(this);
    set_label(this);
}

unsafe extern "thiscall" fn slider_hook(this: usize, a: usize, b: usize, c: usize) -> u32 {
    let f: extern "thiscall" fn(usize, usize, usize, usize) -> u32 = core::mem::transmute(O_SLIDER);
    let r = f(this, a, b, c);
    set_label(this);
    r
}

static APPLIED: AtomicUsize = AtomicUsize::new(0);   // test export: last size applied (w << 16 | h)
static APPLIED_DEPTH: AtomicUsize = AtomicUsize::new(0);
unsafe extern "thiscall" fn apply_hook(this: usize, p: usize) {
    let f: extern "thiscall" fn(usize, usize) = core::mem::transmute(O_APPLY);
    let si = sysi();
    if si == 0 || !ok(p, 0x9d) { return f(this, p); }
    let (tw, th) = (i32at(p), i32at(p + 4));
    let run = running_size(si);
    let (s19, s1d) = (i32at(si + 0x19), i32at(si + 0x1d));
    let wide = h1w_loaded();
    if wide {
        // the widescreen fix sets the size at start from h47.ini: save the pick there, keep the engine where it is
        if (tw, th) != h47_size() && tw > 0 && th > 0 {
            let mut a = [0u8; 12]; let mut n = 0; fmt_int(&mut a, &mut n, tw); a[n] = 0;
            let mut b = [0u8; 12]; let mut m = 0; fmt_int(&mut b, &mut m, th); b[m] = 0;
            let w = WPPS.unwrap(); let ini = core::ptr::addr_of!(H47) as *const u8;
            w(b"MAIN\0".as_ptr(), b"Width\0".as_ptr(), a.as_ptr(), ini);
            w(b"MAIN\0".as_ptr(), b"Height\0".as_ptr(), b.as_ptr(), ini);
        }
        put32(p, run.0); put32(p + 4, run.1);
    }
    // the renderer's set-mode compares with +0x19/+0x1d (c47hud's scaled size): compare with the real one
    put32(si + 0x19, run.0); put32(si + 0x1d, run.1);
    f(this, p);
    put32(si + 0x19, s19); put32(si + 0x1d, s1d);
    if wide { put32(p, tw); put32(p + 4, th); }
    let dep = i32at(p + 8);
    if dep == 16 || dep == 32 { APPLIED_DEPTH.store(dep as usize, SeqCst); }
    APPLIED.store(((tw as usize & 0xffff) << 16) | (th as usize & 0xffff), SeqCst);
    // what only a restart applies: another display driver (+0x1d = its DLL name; the running one is loaded), or
    // with the widescreen fix a new size (h1w reads h47.ini at start). Cancel also re-applies the old settings,
    // which clears this again. Asked about after the ini is written (writer_hook).
    let mut why = 0;
    if ok(p + 0x1d, 32) && *((p + 0x1d) as *const u8) != 0 {
        let mut n = 0; while n < 31 && *((p + 0x1d + n) as *const u8) != 0 { n += 1; }
        let name = core::slice::from_raw_parts((p + 0x1d) as *const u8, n);
        if module(name) == 0 {
            why |= 1;
            let d = &mut *core::ptr::addr_of_mut!(PICKED);
            d[..n].copy_from_slice(name); d[n] = 0;
        }
    }
    if wide && (tw, th) != run && tw > 0 && th > 0 { why |= 2; }
    RESTART_WHY.store(why, SeqCst);
    // Playtest 005: ask on Apply as well (before, only after Ok's ini write). Apply and Ok both end up here; Ok's
    // writer runs after the answer (writer_hook keeps the picked DrawDll). Cancel re-applies the old settings:
    // a driver pick saved by an earlier Apply goes back to the running one.
    if why == 0 && PICK_SAVED.swap(0, SeqCst) != 0 {
        for n in [&b"RenderOpenGL.dll"[..], b"RenderD3D.dll", b"Render3DFX.dll"] {
            if module(n) != 0 {
                let d = &mut *core::ptr::addr_of_mut!(PICKED); d[..n.len()].copy_from_slice(n); d[n.len()] = 0;
                save_drawdll(); break;
            }
        }
    }
    ask_restart(false);
}

// ---------------------------------------------------------------- "Restart now?"
// Playtest 003: a new display driver (or, with the widescreen fix, a new size) silently waited for the next start.
// After Ok has saved Hitman.ini the plugin asks (Windows Yes/No box, on the game thread so the game waits). Yes =
// quit the game (the player starts it again). Until 2026-12-14 Yes restarted it through a rundll32 helper running
// this plugin; Windows Defender's ML model then flagged c47gfx as a trojan (Bearfoos.A!ml), so no helper any more.
// Env C47GFX_RELAUNCH_DRY=1 (tests): answer recorded, the game keeps running.
static SELF: AtomicUsize = AtomicUsize::new(0);        // this plugin's module handle
static RESTART_WHY: AtomicUsize = AtomicUsize::new(0);   // 1 driver, 2 size (h1w)
static RESTART_ASKED: AtomicUsize = AtomicUsize::new(0); // test export, answers so far: 1 No, 2 Yes (dry run), 4 Yes (relaunch failed); 8 = left fullscreen for the box, 16 = back (topmost, not minimised) after No
type FnMessageBoxA = unsafe extern "system" fn(usize, *const u8, *const u8, u32) -> i32;
type FnGetEnvA = unsafe extern "system" fn(*const u8, *mut u8, u32) -> u32;
type FnU32 = unsafe extern "system" fn() -> u32;
type FnTerminate = unsafe extern "system" fn(isize, u32) -> i32;
type FnCurProc = unsafe extern "system" fn() -> isize;

unsafe fn push(out: &mut [u8], n: &mut usize, s: &[u8]) { for &c in s { if c == 0 { break; } if *n + 1 < out.len() { out[*n] = c; *n += 1; } } }
unsafe fn cstr(p: *const u8, max: usize) -> &'static [u8] {
    if p.is_null() { return &[]; }
    let mut n = 0; while n < max && *p.add(n) != 0 { n += 1; } core::slice::from_raw_parts(p, n)
}

// The driver pick never reached Hitman.ini: EngineData's writer saves "DrawDll" from the RUNNING renderer
// (ZSysInterface +0x38f9 -> +4), so after a restart the game came back on the old driver (test_graphics_restart:
// "DrawDll RenderOpenGL.dll" after picking Direct3D). Hitman.ini is "Key value" lines, not an INI section: replace
// the first live "DrawDll ..." line (commented "//DrawDll" ones stay) or add one. Runs right after the writer.
static PICK_SAVED: AtomicUsize = AtomicUsize::new(0);     // a picked driver is in Hitman.ini already (box on Apply)
static mut PICKED: [u8; 32] = [0; 32];                  // driver DLL picked on the screen (when not the running one)
static mut INI_PATH: [u8; 300] = [0; 300];              // the Hitman.ini this game started with
type FnWriteFile = unsafe extern "system" fn(isize, *const u8, u32, *mut u32, usize) -> i32;
static mut INI_BUF: [u8; 16384] = [0; 16384];
static mut INI_OUT: [u8; 16500] = [0; 16500];
unsafe fn save_drawdll() {
    let name = cstr(core::ptr::addr_of!(PICKED) as *const u8, 31);
    let path = core::ptr::addr_of!(INI_PATH) as *const u8;
    if name.is_empty() || *path == 0 { return; }
    let k = module(b"kernel32.dll");
    let (cf, rf, wf, ch) = (export(k, b"CreateFileA"), export(k, b"ReadFile"), export(k, b"WriteFile"), export(k, b"CloseHandle"));
    if cf == 0 || rf == 0 || wf == 0 || ch == 0 { return; }
    let (cf, rf, wf, ch) = (core::mem::transmute::<usize, FnCreateFileA>(cf), core::mem::transmute::<usize, FnReadFile>(rf),
                            core::mem::transmute::<usize, FnWriteFile>(wf), core::mem::transmute::<usize, FnCloseHandle>(ch));
    let h = cf(path, 0x8000_0000, 1, 0, 3, 0x80, 0);
    if h == -1 { return; }
    let buf = &mut *core::ptr::addr_of_mut!(INI_BUF);
    let mut got = 0u32;
    let okr = rf(h, buf.as_mut_ptr(), buf.len() as u32 - 1, &mut got, 0) != 0;
    ch(h);
    if !okr || got as usize >= buf.len() - 1 { return; }               // unreadable or too big: leave it alone
    let t = &buf[..got as usize];
    let out = &mut *core::ptr::addr_of_mut!(INI_OUT);
    let mut n = 0; let mut done = false; let mut i = 0;
    while i < t.len() {
        let mut e = i; while e < t.len() && t[e] != b'\n' { e += 1; }
        let line = &t[i..e];
        let key = b"drawdll";
        let live = !done && line.len() > key.len() && line[..key.len()].iter().zip(key.iter()).all(|(a, b)| a.to_ascii_lowercase() == *b)
            && (line[key.len()] == b' ' || line[key.len()] == b'\t');
        if live {
            push(out, &mut n, b"DrawDll "); push(out, &mut n, name);
            if line.last() == Some(&b'\r') { push(out, &mut n, b"\r"); }
            done = true;
        } else { push(out, &mut n, line); }
        if e < t.len() { push(out, &mut n, b"\n"); }
        i = e + 1;
    }
    if !done {
        if n > 0 && out[n - 1] != b'\n' { push(out, &mut n, b"\r\n"); }
        push(out, &mut n, b"DrawDll "); push(out, &mut n, name); push(out, &mut n, b"\r\n");
    }
    let h = cf(path, 0x4000_0000, 0, 0, 2, 0x80, 0);                  // GENERIC_WRITE, CREATE_ALWAYS
    if h == -1 { return; }
    let mut put = 0u32;
    wf(h, out.as_ptr(), n as u32, &mut put, 0);
    ch(h);
}

static OWNER: AtomicUsize = AtomicUsize::new(0);        // test export c47gfx_box_owner: owner of the last box
static FOUND_WIN: AtomicUsize = AtomicUsize::new(0);
type FnEnumWindows = unsafe extern "system" fn(unsafe extern "system" fn(usize, isize) -> i32, isize) -> i32;
type FnGetClassNameA = unsafe extern "system" fn(usize, *mut u8, i32) -> i32;
static mut GCN: Option<FnGetClassNameA> = None;
static mut GWTP: Option<unsafe extern "system" fn(usize, *mut u32) -> u32> = None;
static mut ME_PID: u32 = 0;
unsafe fn is_game_win(h: usize) -> bool {
    let mut pid = 0u32; (GWTP.unwrap())(h, &mut pid);
    if pid != ME_PID { return false; }
    let mut b = [0u8; 32];
    let n = (GCN.unwrap())(h, b.as_mut_ptr(), 32) as usize;
    n >= 12 && &b[..12] == b"ZSystemClass"
}
unsafe extern "system" fn find_game_cb(h: usize, _: isize) -> i32 {
    if is_game_win(h) { FOUND_WIN.store(h, SeqCst); return 0; }
    1
}
/// a3-frame: the last window found. Borderless mode and the background focus code ask every 10 ms; EnumWindows over
/// every desktop window (+ 4 export look-ups) each time was 0.2-0.6 ms. A handle that is no longer a ZSystemClass
/// window of this process (closed, or reused by another window) fails is_game_win and the full search runs again.
static WIN_CACHE: AtomicUsize = AtomicUsize::new(0);
/// The game window (System.dll's "ZSystemClass..." top-level window of this process; measured: not on the thread
/// that runs the ini writer, so EnumThreadWindows there finds nothing).
unsafe fn game_window(u: usize) -> usize {
    let c = WIN_CACHE.load(SeqCst);
    if c != 0 && GCN.is_some() && GWTP.is_some() && is_game_win(c) { return c; }
    let (ew, gc, tp, pid) = (export(u, b"EnumWindows"), export(u, b"GetClassNameA"), export(u, b"GetWindowThreadProcessId"),
                             export(module(b"kernel32.dll"), b"GetCurrentProcessId"));
    if ew == 0 || gc == 0 || tp == 0 || pid == 0 { return 0; }
    GCN = Some(core::mem::transmute(gc)); GWTP = Some(core::mem::transmute(tp));
    ME_PID = (core::mem::transmute::<usize, FnU32>(pid))(); FOUND_WIN.store(0, SeqCst);
    (core::mem::transmute::<usize, FnEnumWindows>(ew))(find_game_cb, 0);
    let w = FOUND_WIN.load(SeqCst); WIN_CACHE.store(w, SeqCst);
    w
}
/// Test export: make the game window topmost like a fullscreen game (from inside the process); returns its ex style.
#[no_mangle]
pub extern "system" fn c47gfx_test_topmost() -> usize {
    unsafe {
        let u = module(b"user32.dll");
        let (sp, gl) = (export(u, b"SetWindowPos"), export(u, b"GetWindowLongA"));
        let w = game_window(u);
        if w == 0 || sp == 0 || gl == 0 { return 0; }
        (core::mem::transmute::<usize, FnSetWindowPos>(sp))(w, -1, 0, 0, 0, 0, 0x1 | 0x2 | 0x10 | 0x4000);   // async: the game thread is busy
        (core::mem::transmute::<usize, FnGetWindowLongA>(gl))(w, -20) as u32 as usize
    }
}
/// Test export: the owner window of the last "Restart now?" box (0 = none).
#[no_mangle]
pub extern "system" fn c47gfx_box_owner() -> usize { OWNER.load(SeqCst) }

type FnSetWindowPos = unsafe extern "system" fn(usize, isize, i32, i32, i32, i32, u32) -> i32;
type FnShowWindow = unsafe extern "system" fn(usize, i32) -> i32;
type FnGetWindowLongA = unsafe extern "system" fn(usize, i32) -> i32;
type FnChangeDisplay = unsafe extern "system" fn(*const u8, u32) -> i32;
type FnEnumDisp = unsafe extern "system" fn(*const u8, u32, *mut u8) -> i32;
type FnSetFg = unsafe extern "system" fn(usize) -> i32;

/// What leaving fullscreen for the box changed, to put back after a "No".
struct FsState { win: usize, mode: [u8; 160], mode_changed: bool, w: i32, h: i32 }

/// Playtest 005: in real fullscreen even the owned, topmost box stayed behind the game until the Windows key was
/// pressed (the exclusive display mode / the game's topmost window beats it). So for the box the game steps aside:
/// the window becomes non-topmost and minimised, and a display mode that differs from the desktop's (the game
/// switched it) is set back. The box then has no owner (MB_TOPMOST + MB_SETFOREGROUND + MB_TASKMODAL). Windowed games
/// (not topmost) keep the owned box. `leave_fullscreen` returns None when the game is windowed.
unsafe fn leave_fullscreen(u: usize, win: usize) -> Option<FsState> {
    let (gl, sp, sw, cd, ed) = (export(u, b"GetWindowLongA"), export(u, b"SetWindowPos"), export(u, b"ShowWindow"),
                                export(u, b"ChangeDisplaySettingsA"), export(u, b"EnumDisplaySettingsA"));
    if win == 0 || gl == 0 || sp == 0 || sw == 0 || cd == 0 || ed == 0 { return None; }
    if (core::mem::transmute::<usize, FnGetWindowLongA>(gl))(win, -20) & 0x8 == 0 { return None; }   // GWL_EXSTYLE, WS_EX_TOPMOST
    let mut st = FsState { win, mode: [0; 160], mode_changed: false, w: 0, h: 0 };
    let enum_disp = core::mem::transmute::<usize, FnEnumDisp>(ed);
    let mut reg = [0u8; 160];
    st.mode[36] = 156; reg[36] = 156;                                    // dmSize
    enum_disp(core::ptr::null(), 0xFFFF_FFFF, st.mode.as_mut_ptr());     // ENUM_CURRENT_SETTINGS
    enum_disp(core::ptr::null(), 0xFFFF_FFFE, reg.as_mut_ptr());         // ENUM_REGISTRY_SETTINGS (the desktop's)
    let f = |m: &[u8; 160], o: usize| u32::from_le_bytes([m[o], m[o + 1], m[o + 2], m[o + 3]]);
    st.w = f(&st.mode, 108) as i32; st.h = f(&st.mode, 112) as i32;      // dmPelsWidth, dmPelsHeight
    // HWND_NOTOPMOST (-2), no move / size / activation; then minimise (SW_MINIMIZE 6)
    (core::mem::transmute::<usize, FnSetWindowPos>(sp))(win, -2, 0, 0, 0, 0, 0x1 | 0x2 | 0x10);
    (core::mem::transmute::<usize, FnShowWindow>(sw))(win, 6);
    if f(&st.mode, 104) != f(&reg, 104) || st.w != f(&reg, 108) as i32 || st.h != f(&reg, 112) as i32 {
        st.mode_changed = true;
        (core::mem::transmute::<usize, FnChangeDisplay>(cd))(core::ptr::null(), 0);   // back to the desktop's mode
    }
    Some(st)
}
/// After "No": the game's display mode, its window restored, topmost and in front again.
unsafe fn back_to_fullscreen(u: usize, st: &FsState) {
    let (sp, sw, cd, fg) = (export(u, b"SetWindowPos"), export(u, b"ShowWindow"), export(u, b"ChangeDisplaySettingsA"),
                            export(u, b"SetForegroundWindow"));
    if st.mode_changed && cd != 0 { (core::mem::transmute::<usize, FnChangeDisplay>(cd))(st.mode.as_ptr(), 4); }   // CDS_FULLSCREEN
    if sw != 0 { (core::mem::transmute::<usize, FnShowWindow>(sw))(st.win, 9); }                  // SW_RESTORE
    // HWND_TOPMOST (-1) at the top left in the game's mode, SWP_SHOWWINDOW
    if sp != 0 { (core::mem::transmute::<usize, FnSetWindowPos>(sp))(st.win, -1, 0, 0, st.w, st.h, 0x40); }
    if fg != 0 { (core::mem::transmute::<usize, FnSetFg>(fg))(st.win); }
    // test record: 16 = the window is topmost and not minimised again
    let (gl, ic) = (export(u, b"GetWindowLongA"), export(u, b"IsIconic"));
    if gl != 0 && ic != 0 && (core::mem::transmute::<usize, FnGetWindowLongA>(gl))(st.win, -20) & 8 != 0
        && (core::mem::transmute::<usize, FnSetFg>(ic))(st.win) == 0 { RESTART_ASKED.fetch_or(16, SeqCst); }
}

/// Writes Hitman.ini like the Ok button does (EngineData's writer, through the config object the options screen uses:
/// ZSysInterface +0x59 -> slot 0x2c). For a Yes on Apply, whose settings were never saved. False = not found.
unsafe fn write_ini_now() -> bool {
    let si = sysi();
    if si == 0 || O_WRITER == 0 { return false; }
    let o = u32at(si + 0x59);
    if o == 0 || !ok(o, 4) { return false; }
    let vt = u32at(o);
    if vt == 0 || !ok(vt + 0x2c, 4) { return false; }
    let get: extern "thiscall" fn(usize) -> usize = core::mem::transmute(u32at(vt + 0x2c));
    let cfg = get(o);
    if cfg == 0 || !ok(cfg, 4) { return false; }
    let cvt = u32at(cfg);
    let slot = rl(ED_WRITER_SLOT, ED_PREF, module(b"enginedata.dll"));
    if cvt == 0 || slot < cvt || slot - cvt > 0x400 { return false; }
    let w: extern "thiscall" fn(usize) -> u32 = core::mem::transmute(u32at(slot));
    w(cfg);                                                  // = writer_hook: the original writer, no second box
    true
}

unsafe fn ask_restart(from_writer: bool) {
    let why = RESTART_WHY.swap(0, SeqCst);
    if why == 0 { return; }
    if why & 1 != 0 { save_drawdll(); PICK_SAVED.store(1, SeqCst); }
    let k = module(b"kernel32.dll");
    let ll = export(k, b"LoadLibraryA");
    if ll == 0 { return; }
    let u = (core::mem::transmute::<usize, FnLoadLibraryA>(ll))(b"user32.dll\0".as_ptr());
    let mb = export(u, b"MessageBoxA");
    if mb == 0 { return; }
    let text: &[u8] = if why & 1 != 0 {
        b"The new display driver is used the next time you start the game.\n\nQuit the game now?\0"
    } else {
        b"The new screen size is used the next time you start the game.\n\nQuit the game now?\0"
    };
    // Playtest 004: the box (no owner) opened BEHIND the game - in fullscreen the game window is WS_EX_TOPMOST too
    // (RenderOpenGL window setup 0xfb9bb..: ex style 0x208 when sysinterface+0x12) and stayed in front. Owned by the
    // game window it is always above it (Windows keeps owned windows over their owner, topmost owners included).
    // MB_YESNO | MB_ICONQUESTION | MB_SETFOREGROUND | MB_TOPMOST (+ MB_TASKMODAL only without an owner)
    let win = game_window(u);
    let fs = leave_fullscreen(u, win);                               // fullscreen: step aside, box without an owner
    let owner = if fs.is_some() { 0 } else { win };
    OWNER.store(owner, SeqCst);
    if fs.is_some() { RESTART_ASKED.fetch_or(8, SeqCst); }
    let r = (core::mem::transmute::<usize, FnMessageBoxA>(mb))(owner, text.as_ptr(), b"Hitman: Codename 47\0".as_ptr(),
        0x4 | 0x20 | 0x10000 | 0x40000 | if owner == 0 { 0x2000 } else { 0 });
    if r != 6 {
        RESTART_ASKED.fetch_or(1, SeqCst);
        if let Some(st) = fs { back_to_fullscreen(u, &st); }         // No: the game goes on, fullscreen again
        return;
    }                                                                // IDYES = 6
    let ge = export(k, b"GetEnvironmentVariableA");
    let mut b = [0u8; 8];
    if ge != 0 && (core::mem::transmute::<usize, FnGetEnvA>(ge))(b"C47GFX_RELAUNCH_DRY\0".as_ptr(), b.as_mut_ptr(), 8) > 0 {
        RESTART_ASKED.fetch_or(2, SeqCst);
        if let Some(st) = fs { back_to_fullscreen(u, &st); }
        return;
    }
    RESTART_ASKED.fetch_or(4, SeqCst);
    if !from_writer { write_ini_now(); if why & 1 != 0 { save_drawdll(); } }   // Apply: save the other settings too
    // Hitman.ini is saved: end here (no DLL teardown mid-frame); Windows restores the display mode
    let (tp, gcp) = (export(k, b"TerminateProcess"), export(k, b"GetCurrentProcess"));
    if tp != 0 && gcp != 0 {
        (core::mem::transmute::<usize, FnTerminate>(tp))((core::mem::transmute::<usize, FnCurProc>(gcp))(), 0);
    }
    if let Some(st) = fs { back_to_fullscreen(u, &st); }             // it failed: the game goes on
}

/// Test export: the restart question's answers so far (bits: 1 No, 2 Yes in a dry run, 4 Yes) | pending reason << 8.
#[no_mangle]
pub extern "system" fn c47gfx_restart() -> usize { RESTART_ASKED.load(SeqCst) | (RESTART_WHY.load(SeqCst) << 8) }

unsafe extern "thiscall" fn default_hook(this: usize) {
    let f: extern "thiscall" fn(usize) = core::mem::transmute(O_DEFAULT);
    f(this);
    if !ok(this, 0x1d8) { return; }
    // maximum quality instead of the stock 800x600 16-bit / no anisotropy / "Hitman" shadows / High textures
    let (mut w, mut h) = DESKTOP;
    if w <= 0 { let si = sysi(); if si != 0 { let r = real_size(si); w = r.0; h = r.1; } }
    if w > 0 { add_mode(w, h); put32(this + 0x11f, w); put32(this + 0x123, h); }
    put32(this + 0x127, 32);
    put32(this + 0x12f, 2);                                  // shadows: all characters
    put32(this + 0x133, 3);                                  // texture quality: full
    put8(this + 0x137, 1);                                   // anisotropic filtering
    put8(this + 0x138, (STATE.load(SeqCst) & 8 != 0) as u8);               // OpenGL: trilinear filtering (else antialias off)
    put8(this + 0x139, 1);                                   // DisableDXT: uncompressed textures
    put8(this + 0x13a, 1);                                   // DisablePAL: full-colour textures
    put8(this + 0x13b, 0);                                   // light maps, not vertex lighting
    let r: extern "thiscall" fn(usize) = core::mem::transmute(vf(this, 0xdc));
    r(this);
    let changed: extern "thiscall" fn(usize) = core::mem::transmute(vf(this, 0xc0));
    changed(this);                                           // enables Apply like any other change
}

// ---------------------------------------------------------------- EngineData's Hitman.ini writer
unsafe extern "thiscall" fn writer_hook(this: usize) -> u32 {
    let f: extern "thiscall" fn(usize) -> u32 = core::mem::transmute(O_WRITER);
    let si = sysi();
    if si == 0 { return f(this); }
    // it writes "Resolution %dx%d" from +0x19/+0x1d: give it the size the game really uses / will start with
    // (and "ColorDepth %d" from +0x29, which also changes only after the switch: the depth just applied)
    let (s19, s1d, s29) = (i32at(si + 0x19), i32at(si + 0x1d), i32at(si + 0x29));
    let (w, h) = if h1w_loaded() {
        // widescreen fix: the line keeps the stock 4:3 mode the game started with (the real size is in h47.ini);
        // unknown -> 640x480, which every display and RenderOpenGL's table have
        let r = INI_RES; if r.0 > 0 { r } else { (640, 480) }
    } else { real_size(si) };
    if w > 0 && h > 0 { put32(si + 0x19, w); put32(si + 0x1d, h); }
    let dep = APPLIED_DEPTH.load(SeqCst) as i32;
    if dep != 0 { put32(si + 0x29, dep); }
    let r = f(this);
    put32(si + 0x19, s19); put32(si + 0x1d, s1d);
    if dep != 0 && i32at(si + 0x29) == dep { put32(si + 0x29, s29); }
    if PICK_SAVED.load(SeqCst) != 0 { save_drawdll(); }      // the writer saved the RUNNING driver: put the pick back
    ask_restart(true);                                       // Hitman.ini is written: "Restart now?" if needed
    r
}

unsafe extern "thiscall" fn caps_hook(this: usize, out: *mut u32) {
    let f: extern "thiscall" fn(usize, *mut u32) = core::mem::transmute(O_CAPS);
    f(this, out);
    if !out.is_null() { *out |= 2; }                         // "antialias" box (= trilinear filtering) usable
}

// ---------------------------------------------------------------- install
static KEY_TEX: &[u8] = b"RRTexturesFull\0";
static KEY_PAL: &[u8] = b"RRPaletteFull\0";
static KEY_LIGHT: &[u8] = b"RRLightMaps\0";
static KEY_TRI: &[u8] = b"RRTrilinear\0";
static KEY_SCREEN: &[u8] = b"RRScreen\0";
static KEY_TRI_INI: &[u8] = b"TrilinearFiltering\0";
static TXT_OPENGL: &[u8] = b"OpenGL (recommended)\0";

fn le(v: usize) -> [u8; 4] { (v as u32).to_le_bytes() }
fn op_imm(op: &[u8], v: usize) -> ([u8; 8], usize) {
    let mut b = [0u8; 8]; let n = op.len();
    b[..n].copy_from_slice(op); b[n..n + 4].copy_from_slice(&le(v)); (b, n + 4)
}
/// Replace the 32-bit immediate of `op imm32` at `site` (orig = HitmanDlc string at its preferred address).
unsafe fn repoint(site: usize, op: &[u8], orig: usize, new: usize) -> bool {
    let (a, n) = op_imm(op, orig); let (b, _) = op_imm(op, new);
    patch(site, &a[..n], &b[..n])
}

/// HitmanDlc: the screen's vtable, checkbox meanings and labels. Bits: 1 vtable hooks, 2 checkboxes, 4 labels,
/// 8 antialias -> trilinear.
/// The screen's vtable hooks (bit 1). Under the real ASI loader the slots can still hold HitmanDlc's PREFERRED-base
/// addresses when the module is already listed as loaded (3 of 6 starts, 2026-12-12, A2 probe_h1w_state.py: slot
/// 0x0fd29eb0 with the module at 0x166b0000; later the stock relocated value): then nothing matches, so the worker
/// retries this every pass until the slots hold the relocated originals (SCREEN_TRIES counts the passes).
unsafe fn hook_screen(d: usize) -> usize {
    let r = |va: usize| rl(va, DLC_PREF, d);
    let vt = r(VT_CFG);
    if u32at(vt + 0xe0) == r(0x0fd2_9eb0) || u32at(vt + 0xe0) == fill_hook as usize {
        O_FILL = hook_slot(vt + 0xe0, r(0x0fd2_9eb0), fill_hook as usize);
        O_REFRESH = hook_slot(vt + 0xdc, r(0x0fd2_ac30), refresh_hook as usize);
        O_APPLY = hook_slot(vt + 0xd4, r(0x0fd2_9c30), apply_hook as usize);
        O_DEFAULT = hook_slot(vt + 0xd8, r(0x0fd2_b830), default_hook as usize);
        O_SLIDER = hook_slot(vt + 0x90, r(0x0fd2_b420), slider_hook as usize);
        if O_FILL != 0 && O_REFRESH != 0 && O_APPLY != 0 && O_DEFAULT != 0 && O_SLIDER != 0 { return 1; }
    }
    0
}
/// HitmanDlc is relocated far enough to patch: the screen's vtable slot holds the relocated original (or our hook).
/// install_dlc's other patches compare relocated immediates too (labels, antialias box, driver label): with them done
/// against a half-relocated module the start-up state was 0x173 instead of 0x3ff (2 of 6 real-loader starts).
unsafe fn dlc_ready(d: usize) -> bool {
    let v = u32at(rl(VT_CFG, DLC_PREF, d) + 0xe0);
    v == rl(0x0fd2_9eb0, DLC_PREF, d) || v == fill_hook as usize
}
static SCREEN_TRIES: AtomicUsize = AtomicUsize::new(0);
/// Test export: worker passes (2 ms) until the Graphics screen was hooked (1 = at once; 0 = not hooked yet).
#[no_mangle]
pub extern "system" fn c47gfx_screen_tries() -> usize { SCREEN_TRIES.load(SeqCst) }

unsafe fn install_dlc(d: usize, gl: bool) -> usize {
    let r = |va: usize| rl(va, DLC_PREF, d);
    let mut bits = hook_screen(d);
    // inverted checkboxes: shown ticked when the quality option is ON (the state bytes keep their meaning)
    let mut cb = true;
    cb &= patch(r(0x0fd2_ae5a), &[0x6a, 0x01], &[0x6a, 0x08]);                // texture compression: show
    cb &= patch(r(0x0fd2_ae66), &[0x6a, 0x08], &[0x6a, 0x01]);
    cb &= patch(r(0x0fd2_ae80), &[0x6a, 0x01], &[0x6a, 0x08]);                // palette compression: show
    cb &= patch(r(0x0fd2_ae8c), &[0x6a, 0x08], &[0x6a, 0x01]);
    cb &= patch(r(0x0fd2_aea6), &[0x6a, 0x08], &[0x6a, 0x01]);                // vertex lighting: show
    cb &= patch(r(0x0fd2_aeb2), &[0x6a, 0x01], &[0x6a, 0x08]);
    // clicks: texture / palette: neg al; sbb al,al; inc al (byte = !ticked) -> ...; neg al (byte = ticked)
    cb &= patch(r(0x0fd2_b2c5), &[0xf6, 0xd8, 0x1a, 0xc0, 0xfe, 0xc0], &[0xf6, 0xd8, 0x1a, 0xc0, 0xf6, 0xd8]);
    cb &= patch(r(0x0fd2_b2f0), &[0xf6, 0xd8, 0x1a, 0xc0, 0xfe, 0xc0], &[0xf6, 0xd8, 0x1a, 0xc0, 0xf6, 0xd8]);
    // vertex lighting click (0xfd2b319): mov edx,[ebx]; mov ecx,ebx; mov [ebx+0x13b],al; call [edx+0xc0];
    // pop edi; pop esi; pop ebp; pop ebx; ret 8  ->  xor al,1; mov [ebx+0x13b],al; mov ecx,ebx; mov edx,[ebx];
    // call [edx+0xc0]; jmp 0xfd2b304 (the previous case's identical epilogue)
    cb &= patch(r(0x0fd2_b319),
        &[0x8b, 0x13, 0x8b, 0xcb, 0x88, 0x83, 0x3b, 0x01, 0x00, 0x00, 0xff, 0x92, 0xc0, 0x00, 0x00, 0x00,
          0x5f, 0x5e, 0x5d, 0x5b, 0xc2, 0x08, 0x00],
        &[0x34, 0x01, 0x88, 0x83, 0x3b, 0x01, 0x00, 0x00, 0x8b, 0xcb, 0x8b, 0x13, 0xff, 0x92, 0xc0, 0x00, 0x00, 0x00,
          0xeb, 0xd7, 0x90, 0x90, 0x90]);
    if cb { bits |= 2; }
    // labels for the inverted boxes and the resolution caption (new locale keys, so the original text is untouched)
    let mut lb = true;
    for &(push_site, mov_site, orig, key) in &[(0x0fd2_a583usize, 0x0fd2_a597usize, 0x0fee_7aa0usize, KEY_TEX),
                                                (0x0fd2_a659, 0x0fd2_a66d, 0x0fee_7a94, KEY_PAL),
                                                (0x0fd2_a72f, 0x0fd2_a743, 0x0fee_7a88, KEY_LIGHT)] {
        lb &= repoint(r(push_site), &[0x68], r(orig), key.as_ptr() as usize);
        lb &= repoint(r(mov_site), &[0xc7, 0x44, 0x24, 0x28], r(orig), key.as_ptr() as usize);
    }
    lb &= repoint(r(0x0fd2_aa07), &[0x68], r(0x0fee_7a38), KEY_SCREEN.as_ptr() as usize);   // "DisplayMode"
    lb &= repoint(r(0x0fd2_aa15), &[0xb8], r(0x0fee_7a38), KEY_SCREEN.as_ptr() as usize);
    if lb { bits |= 4; }
    // display driver radio boxes: the OpenGL one is built from the literal "OpenGL" (push 0xfee7ad0 at 0xfd2a2db, in
    // the screen's setup 0xfd2a060) -> "OpenGL (recommended)" (the mod's anisotropy, trilinear, messages, DPI and
    // widescreen work is OpenGL; see tasks/FIXES.md "Renderers")
    if repoint(r(0x0fd2_a2db), &[0x68], r(0x0fee_7ad0), TXT_OPENGL.as_ptr() as usize) { bits |= 512; }
    if gl {
        // antialias box -> trilinear filtering: fill reads +0x11 (was +0xa), apply writes +0x11; label RRTrilinear
        let mut tr = patch(r(0x0fd2_9ed7), &[0x8a, 0x51, 0x0a], &[0x8a, 0x51, 0x11]);
        tr &= patch(r(0x0fd2_9ca6), &[0x88, 0x42, 0x0a], &[0x88, 0x42, 0x11]);
        tr &= repoint(r(0x0fd2_a4ad), &[0x68], r(0x0fee_7aac), KEY_TRI.as_ptr() as usize);
        tr &= repoint(r(0x0fd2_a4c1), &[0xc7, 0x44, 0x24, 0x28], r(0x0fee_7aac), KEY_TRI.as_ptr() as usize);
        if tr { bits |= 8; }
    }
    bits
}

/// RenderOpenGL: our mode list, and the caps bit that enables the (trilinear) box. Bits: 16 modes, 32 caps.
unsafe fn install_rgl(g: usize) -> usize {
    let r = |va: usize| rl(va, RGL_PREF, g);
    let mut bits = 0;
    let mut a = [0xb8u8, 0, 0, 0, 0, 0xc3]; a[1..5].copy_from_slice(&le(r(RGL_MODES)));
    let mut b = a; b[1..5].copy_from_slice(&le(core::ptr::addr_of!(MODES) as usize));
    if patch(r(RGL_MODES_FN), &a, &b) { bits |= 16; }
    O_CAPS = hook_slot(r(RGL_VT) + 0x14, r(RGL_CAPS), caps_hook as usize);
    if O_CAPS != 0 { bits |= 32; }
    bits
}

/// EngineData: the Hitman.ini writer saves the real size; with OpenGL the "AntiAlias" line becomes
/// "TrilinearFiltering" (from +0x11). Bits: 64 writer, 128 trilinear key.
unsafe fn install_ed(e: usize, gl: bool) -> usize {
    let r = |va: usize| rl(va, ED_PREF, e);
    let mut bits = 0;
    O_WRITER = hook_slot(r(ED_WRITER_SLOT), r(ED_WRITER), writer_hook as usize);
    if O_WRITER != 0 { bits |= 64; }
    if gl {
        let mut t = patch(r(0x0ff6_1a94), &[0x8a, 0x50, 0x0a], &[0x8a, 0x50, 0x11]);
        t &= repoint(r(0x0ff6_1bde), &[0xc7, 0x44, 0x24, 0x3a], r(0x0ff9_3674), KEY_TRI_INI.as_ptr() as usize);
        if t { bits |= 128; }
    }
    bits
}

unsafe extern "system" fn worker(_: *mut u8) -> u32 {
    // nothing that may take the loader lock until the game DLL is in (other plugins may still be loading now)
    let k = module(b"kernel32.dll");
    let sl = export(k, b"Sleep");
    if sl == 0 { return 1; }
    let sleep: FnSleep = core::mem::transmute(sl);
    RGL0.store((module(b"renderopengl.dll") != 0) as usize | ((module(b"hitmandlc.dlc") != 0) as usize) << 1 | ((module(b"system.dll") != 0) as usize) << 2, core::sync::atomic::Ordering::SeqCst);
    let mut t = 0u32;
    while module(b"hitmandlc.dlc") == 0 && module(b"renderopengl.dll") == 0 { sleep(1); t += 1; if t > 300_000 { return 1; } }
    if !api() { return 1; }
    focus::early();                                          // the display mode gate, before any file is read
    if startlog::init() { startlog::stage(b"c47gfx loaded (worker running), game DLLs mapped:", Some(RGL0.load(SeqCst))); startlog::hook_exit(); }
    focus::setup(core::ptr::addr_of!(INI) as *const u8);   // window focus / background (focus.rs)
    post::setup(core::ptr::addr_of!(INI) as *const u8);    // post-processing settings (post.rs)
    pixfmt::setup(core::ptr::addr_of!(INI) as *const u8);  // [Render] BetterDepth (pixfmt.rs)
    texrep::setup(core::ptr::addr_of!(INI) as *const u8);  // [Render] TextureReplace (texrep.rs)
    rast::setup(core::ptr::addr_of!(INI) as *const u8);    // [Light] rasteriser table probe / character light / shadow softening (rast.rs)
    glcount::setup();                                      // env C47GFX_GLCOUNT
    // hooks that must be in before the renderer makes its window / first uploads: poll fast right now (the 10 ms watcher is too late)
    { let mut n = 0u32; while n < 3000 && module(b"renderopengl.dll") == 0 { sleep(0); n += 1; if n > 200 { sleep(1); } }
      for _ in 0..50 { pixfmt::tick(); texrep::tick(); sleep(0); } }
    let ct = export(k, b"CreateThread");
    if ct != 0 {
        let ct: FnCreateThread = core::mem::transmute(ct);
        ct(core::ptr::null_mut(), 0, focus::watcher, core::ptr::null_mut(), 0, core::ptr::null_mut());
    }
    enum_modes();
    // the widescreen fix's ini sits next to h1w.asi
    let mut waited = 0u32;
    let (mut dlc_done, mut rgl_done, mut ed_done) = (false, false, false);
    let mut tries = 0usize;
    while waited < 120_000 && !(dlc_done && ed_done && STATE.load(SeqCst) & 1 != 0) {
        let h1 = module(b"h1w.asi");
        if h1 != 0 && H47[0] == 0 {
            let p = core::ptr::addr_of_mut!(H47) as *mut u8;
            let n = (GMFN.unwrap())(h1, p, 260) as usize;
            let mut i = n; while i > 0 && *p.add(i - 1) != b'\\' && *p.add(i - 1) != b'/' { i -= 1; }
            if i > 0 { for (j, c) in b"h47.ini\0".iter().enumerate() { *p.add(i + j) = *c; } } else { *p = 0; }
        }
        let g = module(b"renderopengl.dll");
        if g != 0 && !rgl_done { startlog::stage(b"renderopengl.dll loader ready, patching", None); STATE.fetch_or(install_rgl(g), SeqCst); rgl_done = true; GL.store(1, SeqCst); startlog::stage(b"renderopengl patches done, state", Some(STATE.load(SeqCst))); }
        let d = module(b"hitmandlc.dlc");
        if d != 0 && !dlc_done && tries < 2500 && !dlc_ready(d) { tries += 1; }   // not relocated yet: wait (5 s, then as before)
        else if d != 0 && !dlc_done {
            DLC.store(d, SeqCst);
            startlog::stage(b"hitmandlc.dlc loader ready, patching", None);
            STATE.fetch_or(install_dlc(d, g != 0 && STATE.load(SeqCst) & 32 != 0), SeqCst);
            dlc_done = true; tries += 1;
            if STATE.load(SeqCst) & 1 != 0 { SCREEN_TRIES.store(tries, SeqCst); }
            startlog::stage(b"hitmandlc patches done, state", Some(STATE.load(SeqCst)));
        } else if d != 0 && STATE.load(SeqCst) & 1 == 0 {
            tries += 1;                                       // the screen's slots were not relocated yet: again
            if hook_screen(d) != 0 { STATE.fetch_or(1, SeqCst); SCREEN_TRIES.store(tries, SeqCst); startlog::stage(b"screen hooks in after retries", Some(tries)); }
        }
        let e = module(b"enginedata.dll");
        if e != 0 && !ed_done && dlc_done { startlog::stage(b"enginedata.dll loader ready, patching", None); STATE.fetch_or(install_ed(e, GL.load(SeqCst) != 0 && STATE.load(SeqCst) & 8 != 0), SeqCst); ed_done = true; startlog::stage(b"enginedata patches done, state", Some(STATE.load(SeqCst))); }
        sleep(2); waited += 2;
    }
    0
}

/// Test export: what is installed. 1 screen hooks, 2 checkboxes inverted, 4 labels, 8 antialias->trilinear (menu),
/// 16 mode list, 32 trilinear box enabled (caps), 64 ini writer, 128 TrilinearFiltering ini key, 256 = h1w seen,
/// 512 OpenGL driver label "(recommended)".
#[no_mangle]
pub extern "system" fn c47gfx_state() -> usize { unsafe { STATE.load(SeqCst) | if h1w_loaded() { 256 } else { 0 } } }
/// Test export (Q28, test_vp_race): two threads each patch one page `iters` times the way every patch site did
/// (unprotect, write, put the protection back) through this plugin's VirtualProtect. Returns the loops both ran
/// (2 x iters = no fault); with C47_RAW_VP=1 the game dies of an access violation instead. 0 = could not set up.
#[no_mangle]
pub extern "system" fn c47gfx_vp_race(iters: usize) -> usize {
    unsafe {
        type FnVA = unsafe extern "system" fn(*mut u8, usize, u32, u32) -> *mut u8;
        let k = module(b"kernel32.dll");
        let (va, ct) = (export(k, b"VirtualAlloc"), export(k, b"CreateThread"));
        let Some(sleep) = SLEEP else { return 0 };
        if va == 0 || ct == 0 { return 0; }
        let page = (core::mem::transmute::<usize, FnVA>(va))(core::ptr::null_mut(), 4096, 0x3000, 0x04);
        if page.is_null() { return 0; }
        RACE_PAGE.store(page as usize, SeqCst); RACE_ITERS.store(iters, SeqCst); RACE_DONE.store(usize::MAX, SeqCst);
        unsafe extern "system" fn other(_: *mut u8) -> u32 {
            let n = vprot::race_loop(RACE_PAGE.load(SeqCst) as *mut u8, RACE_ITERS.load(SeqCst), 2);
            RACE_DONE.store(n, SeqCst); 0
        }
        let ct: FnCreateThread = core::mem::transmute(ct);
        if ct(core::ptr::null_mut(), 0, other, core::ptr::null_mut(), 0, core::ptr::null_mut()).is_null() { return 0; }
        let mine = vprot::race_loop(page, iters, 1);
        let mut w = 0; while RACE_DONE.load(SeqCst) == usize::MAX && w < 60_000 { sleep(1); w += 1; }
        let theirs = RACE_DONE.load(SeqCst);
        if theirs == usize::MAX { 0 } else { mine + theirs }
    }
}
static RACE_PAGE: AtomicUsize = AtomicUsize::new(0);
static RACE_ITERS: AtomicUsize = AtomicUsize::new(0);
static RACE_DONE: AtomicUsize = AtomicUsize::new(0);
/// Test export (Q28): [0] protection restores skipped, [1] write retries, [2] write failures, 3 = 1 when C47_RAW_VP=1.
#[no_mangle]
pub extern "system" fn c47gfx_vp_counts(i: usize) -> usize {
    if i == 3 { return vprot::raw() as usize; }
    if i < 3 { vprot::COUNTS[i].load(SeqCst) } else { usize::MAX }
}
/// Test export: number of listed modes.
#[no_mangle]
pub extern "system" fn c47gfx_modes() -> usize { unsafe { NMODES } }
/// Test export: address of the mode table ({w, h, depth, 0} x n, then zeros).
#[no_mangle]
pub extern "system" fn c47gfx_table() -> usize { core::ptr::addr_of!(MODES) as usize }
/// Test export: last size applied by the screen (w << 16 | h).
#[no_mangle]
pub extern "system" fn c47gfx_applied() -> usize { APPLIED.load(SeqCst) }

// ---------------------------------------------------------------- DPI awareness
// Playtest 003 (1440p, Windows display scaling 125-150 %): hitman.exe has no DPI manifest, so Windows treats the game
// as DPI-unaware and stretches its window by the scale factor - "everything too big" and a fullscreen-size window
// spilling onto the second monitor. Declaring the process per-monitor DPI aware before the game makes its window
// (plugins load long before System.dll creates it) gives it real pixels. Same call a manifest entry would make.
// Fallbacks: per-monitor (V1, -3), then Vista's SetProcessDPIAware (system aware). c47gfx_dpi() reports the result.
type FnSetCtx = unsafe extern "system" fn(isize) -> i32;
type FnSetAware = unsafe extern "system" fn() -> i32;
static DPI: AtomicUsize = AtomicUsize::new(0);        // 0 not tried / failed, 4 per-monitor v2, 3 per-monitor, 1 system
// Env C47GFX_NO_DPI (set by the test harness tools/re/headless.py): leave it unaware. The harness steers the menu
// cursor with posted mouse moves calibrated on a DPI-unaware game; on this 125 % desktop an aware game's menus missed
// every click (test_graphics_menu "screen opened" FAIL with this plugin, PASS with the previous build). Real input is
// unaffected: the Direct3D path has always run per-monitor aware (DDrawCompat sets it), mouse included.
unsafe fn dpi_aware() {
    let k = module(b"kernel32.dll");
    let ge = export(k, b"GetEnvironmentVariableA");
    let mut b = [0u8; 8];
    if ge != 0 && (core::mem::transmute::<usize, FnGetEnvA>(ge))(b"C47GFX_NO_DPI\0".as_ptr(), b.as_mut_ptr(), 8) > 0 { return; }
    let mut u = module(b"user32.dll");
    if u == 0 {
        let ll = export(module(b"kernel32.dll"), b"LoadLibraryA");
        if ll == 0 { return; }
        u = (core::mem::transmute::<usize, FnLoadLibraryA>(ll))(b"user32.dll\0".as_ptr());
    }
    let ctx = export(u, b"SetProcessDpiAwarenessContext");
    if ctx != 0 {
        let f: FnSetCtx = core::mem::transmute(ctx);
        if f(-4) != 0 { DPI.store(4, SeqCst); return; }
        if f(-3) != 0 { DPI.store(3, SeqCst); return; }
    }
    let old = export(u, b"SetProcessDPIAware");
    if old != 0 && (core::mem::transmute::<usize, FnSetAware>(old))() != 0 { DPI.store(1, SeqCst); }
}
/// Test export: DPI awareness this plugin set (4 per-monitor v2, 3 per-monitor, 1 system, 0 none / already set).
#[no_mangle]
pub extern "system" fn c47gfx_dpi() -> usize { DPI.load(SeqCst) }

#[no_mangle]
pub extern "system" fn DllMainCRTStartup(h: usize, reason: u32, _r: *mut u8) -> i32 {
    if reason == 0 && !_r.is_null() { unsafe { startlog::detach(); } }   // process exit (Q40): the start-up record says so
    if reason == 1 {
        unsafe {
            dpi_aware();
            let k = module(b"kernel32.dll");
            let ct = export(k, b"CreateThread");
            SELF.store(h, SeqCst);
            let gmfn = export(k, b"GetModuleFileNameA");
            if gmfn != 0 {                                   // c47gfx.ini = this DLL's path with .ini
                let p = core::ptr::addr_of_mut!(INI) as *mut u8;
                let n = (core::mem::transmute::<usize, FnGetModuleFileNameA>(gmfn))(h, p, 260) as usize;
                let mut dot = n;
                let mut i = n; while i > 0 { i -= 1; if *p.add(i) == b'.' { dot = i; break; } if *p.add(i) == b'\\' { break; } }
                if n > 0 && n < 260 { for (j, c) in b".ini\0".iter().enumerate() { *p.add(dot + j) = *c; } } else { *p = 0; }
            }
            if ct != 0 {                                     // no work under the loader lock: start a thread
                let ct: FnCreateThread = core::mem::transmute(ct);
                ct(core::ptr::null_mut(), 0, worker, core::ptr::null_mut(), 0, core::ptr::null_mut());
            }
        }
    }
    1
}

static RGL0: core::sync::atomic::AtomicUsize = core::sync::atomic::AtomicUsize::new(9);
/// Test export: at worker start bit0 renderopengl.dll, bit1 hitmandlc.dlc, bit2 system.dll already mapped (9 = worker not started).
#[no_mangle]
pub extern "system" fn c47gfx_started() -> usize { RGL0.load(core::sync::atomic::Ordering::SeqCst) }
